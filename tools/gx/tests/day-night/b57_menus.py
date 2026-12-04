"""B5.7: menus and text boxes at night (Pallet Town, debug ROM). The text palette (BG
palette 7) is never tinted: the START menu, the bag and a dialogue (the SAVE question)
drawn over the night map show only the text palette's colours inside their boxes, in the 3
palette styles. Screens that have their own palettes (party menu, status screen, Pokédex,
trainer card, OPTION) are not tinted at all (tint off, buffers = data) and the night is back
on the map when they close. The emote palette (OBJ 5, the "!" bubble) and the player's
palette stay readable: their white / black keep a strong contrast."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
from tint import *

gx = GX("b57_menus")
gx.boot_debug()
gx.encounters = False
P = Pal(gx)
ok = True

# The two walking NPCs of Pallet Town (the girl and the fisher) wander at random, and where they stand when a dialogue
# opens depends on the cycle count of the build: one overlapped the SAVE box and added a sprite colour to it. They stand
# still instead (as b105c_script_vm does): every sprite that is ready to move goes back to waiting before each frame.
_tick = gx.tick


def _hold_tick(n=1):
    for _ in range(n):
        for npc in (2, 3):
            if gx.r8("wSpriteStateData1", npc * 16 + 1) == 1 and gx.r8("wSpriteStateData2", npc * 16 + 6) >= 0xFE:
                gx.w8("wSpriteStateData1", 2, npc * 16 + 1)
                gx.w8("wSpriteStateData2", 0xFF, npc * 16 + 8)
        _tick(1)


gx.tick = _hold_tick


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def box_colors(x0, y0, x1, y1):
    img = gx.pb.screen.image.convert("RGB").crop((x0, y0, x1, y1))
    return {c for _, c in img.getcolors(maxcolors=1 << 16)}


def text_colors():
    return {rgb(w) for w in P.bg_data()[28:]}


def invariant():
    """Either no tint at all, or the filter with the text palette left alone."""
    on = P.tint_on()
    return (on == 0 and P.bg() == P.bg_data() and P.spr() == P.spr_data()) or \
           (on == 1 and P.bg() == P.expect_bg(FILTERS[NITE]) and P.spr() == P.expect_spr(FILTERS[NITE]))


def close_all():
    for _ in range(5):
        gx.press("b", after=20)
    gx.settle(stable=10)


go_time(gx, 22)

for style, sname in enumerate(CLASSIC):
    set_palette_style(gx, style)
    check(f"{sname}: night on the map", P.tint_on() == 1 and P.bg() == P.expect_bg(FILTERS[NITE]))
    text = text_colors()

    # ---- the START menu over the map (box: tile columns 11-18, rows 1-12)
    gx.watch("HandleMenuInput")
    gx.settle(stable=10)
    gx.press("start")
    gx.until_called("HandleMenuInput", None)
    gx.tick(20)
    check(f"{sname} START menu: tint still on, the text palette is the data",
          P.tint_on() == 1 and P.bg()[28:] == P.bg_data()[28:], [hex(w) for w in P.bg()[28:]])
    inside = box_colors(88, 8, 152, 96)
    check(f"{sname} START menu: the box shows only text-palette colours", inside <= text and len(inside) >= 2,
          sorted(inside))
    side = box_colors(0, 8, 72, 96)
    check(f"{sname} START menu: the map beside it is dark (night colours, not the text palette's)",
          len(side - text) > 0 or style > 0, len(side))
    gx.snap(f"{sname.lower()}_start_menu")
    gx.press("b", after=20)
    gx.settle(stable=10)

    # ---- a dialogue: the SAVE question in the bottom box (tile rows 12-17)
    gx.start_menu("SAUVER")
    gx.tick(30)
    inside = box_colors(8, 104, 152, 136)
    check(f"{sname} dialogue box: the SAVE question shows only text-palette colours", inside <= text and len(inside) >= 2,
          sorted(inside))
    check(f"{sname} dialogue box: tint on, text palette untouched",
          P.tint_on() == 1 and P.bg()[28:] == P.bg_data()[28:])
    gx.snap(f"{sname.lower()}_save_dialogue")
    close_all()
    check(f"{sname}: back on the map, night", P.tint_on() == 1 and P.bg() == P.expect_bg(FILTERS[NITE]))

set_palette_style(gx, 0)

# ---- the bag over the map (a list in a box, same palette as the map)
gx.start_menu("OBJET")
gx.tick(40)
check("bag: tint on, text palette untouched", P.tint_on() == 1 and P.bg()[28:] == P.bg_data()[28:] and invariant())
check("bag: the list box shows only text-palette colours", box_colors(48, 32, 144, 80) <= text_colors(),
      sorted(box_colors(48, 32, 144, 80) - text_colors()))
gx.snap("bag_at_night")
close_all()

# ---- OPTION: a full-screen text box over the map (no palette command): the night stays behind it
gx.start_menu("OPTION")
gx.tick(40)
check("OPTION: tint on, text palette untouched, the screen is all text-palette colours",
      P.tint_on() == 1 and P.bg()[28:] == P.bg_data()[28:] and P.screen_colors() <= text_colors(),
      sorted(P.screen_colors() - text_colors())[:4])
gx.snap("option")
close_all()
check("after OPTION: night on the map", P.tint_on() == 1 and P.bg() == P.expect_bg(FILTERS[NITE]))

# ---- screens with their own palettes: not tinted (what they show is the palette data's colours)
untinted = lambda: {rgb(w) for w in P.bg_data() + P.spr_data()} | {rgb(0x7FFF), rgb(0)}
for label, entry in (("party menu", "POKéMON"), ("Pokedex", "POKéDEX"), ("trainer card", 3)):
    gx.start_menu(entry)
    gx.tick(60)
    colors = P.screen_colors()
    check(f"{label}: tint off, only the screen's own (day) colours", P.tint_on() == 0 and colors <= untinted(),
          (P.tint_on(), sorted(colors - untinted())[:4]))
    gx.snap(label.lower().replace(" ", "_"))
    close_all()
    check(f"after the {label}: night on the map again",
          P.tint_on() == 1 and P.bg() == P.expect_bg(FILTERS[NITE]) and P.spr() == P.expect_spr(FILTERS[NITE]))
gx.start_menu("POKéMON")
gx.tick(30)
gx.press("a", after=20)
gx.press("a", after=60)                                   # STATS
check("status screen: no tint", P.tint_on() == 0 and P.screen_colors() <= untinted(), P.tint_on())
gx.snap("status_screen")
close_all()
check("after the status screen: night again", P.tint_on() == 1 and P.bg() == P.expect_bg(FILTERS[NITE]))

# ---- readability of the palettes that carry little ink
spr = P.spr()
data = P.spr_data()
emote = data[5 * 4:5 * 4 + 4]
tinted = spr[5 * 4:5 * 4 + 4]
print("    emote palette (OBJ 5) data:", [hex(w) for w in emote], "at night:", [hex(w) for w in tinted])
lo, hi = min(map(luminance, tinted)), max(map(luminance, tinted))
check("emote palette: its brightest and darkest colours stay at least 10 levels apart at night", hi - lo >= 10, (round(lo, 1), round(hi, 1)))
player = spr[0:4]
lo, hi = min(map(luminance, player)), max(map(luminance, player))
check("player's palette (OBJ 0): contrast kept at night", hi - lo >= 8, (round(lo, 1), round(hi, 1)))
dark_ink = [w for w in P.bg()[:28] if luminance(w) < 3]
check("BG ink (darkest colours) never becomes lighter than the day's (the outlines stay)",
      all(luminance(a) <= luminance(b) + 0.6 for a, b in zip(P.bg()[:28], P.bg_data()[:28])), len(dark_ink))

gx.close()
print("ALL OK" if ok else "FAILURES")
