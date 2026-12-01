"""B7.5: the nature on page 1 of the status screen, its coloured labels, the DV / EV panel.

The 25 names read back from the tile map (row 16 of the stats box); the colour of each label read
from the rendered pixels and from the palette map / palette RAM of WRAM bank 2 (the raised stat's
label red, the lowered one's blue, nothing for a neutral nature); both rule sets' layouts; the
DV / EV panel values and the total; the labels lose their colour under the panel and get it back;
a byte that is not a nature shows HARDI without colours; page 2 is clean; entry from the party menu, a battle, a box and the Day Care; the egg page
unchanged. Captures and the review sheet go to ~/Images/pokemon-gx-tests/status-screen/."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import numpy as np
from PIL import Image, ImageDraw
from harness import GX

gx = GX("b75_nature_screen", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
MENU, WAIT, PAGE2 = "HandleMenuInput", "StatusScreenWaitForButton", "StatusScreen2"
gx.watch(MENU, WAIT, PAGE2, "EggStatusScreen")
ok = True
shots = []

NAMES = ["HARDI", "SOLO", "BRAVE", "RIGIDE", "MAUVAIS", "ASSURE", "DOCILE", "RELAX", "MALIN", "LACHE",
         "TIMIDE", "PRESSE", "SERIEUX", "JOVIAL", "NAIF", "MODESTE", "DOUX", "DISCRET", "PUDIQUE", "FOUFOU",
         "CALME", "GENTIL", "MALPOLI", "PRUDENT", "BIZARRE"]
STATS = ["FOR", "DEF", "VIT", "A.SP", "D.SP"]         # Atk, Def, Spe, SpA, SpD: rows 10-14
WANT = {"red": 5, "blue": 6}
UP, DOWN = C("BG_PAL_NATURE_UP"), C("BG_PAL_NATURE_DOWN")
MAP = 0xD200                                          # W2_TilesetPaletteMap (WRAM bank 2)
PALS = 0xD000                                         # W2_BgPaletteData


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def shot(label, caption):
    shots.append((caption, gx.snap(label)))


def w2(addr):
    return gx.pb.memory[2, addr]


def map_cell(col, row):
    return w2(MAP + row * 20 + col)


def label_map(row):
    return [map_cell(c, row) for c in range(1, 5)]


def pal(i):
    """The 4 colours of BG palette i as (r, g, b) 5-bit."""
    out = []
    for k in range(4):
        v = w2(PALS + i * 8 + k * 2) | w2(PALS + i * 8 + k * 2 + 1) << 8
        out.append((v & 31, v >> 5 & 31, v >> 10 & 31))
    return out


def ink(row):
    """The darkest pixel of the 4 label tiles of `row` (the text colour as rendered), classed."""
    img = np.array(gx.pb.screen.image.convert("RGB")).astype(int)
    area = img[row * 8:row * 8 + 8, 8:40].reshape(-1, 3)
    r, g, b = area[area.sum(axis=1).argmin()]
    if r > g + 60 and r > b + 60:
        return "red"
    if b > r + 60 and b > g + 60:
        return "blue"
    return "plain" if abs(r - g) < 40 and abs(r - b) < 40 else f"?{r, g, b}"


def expected_classes(nature, gen1=False):
    up, down = divmod(nature, 5)
    cls = ["plain"] * 5
    if up != down:
        for stat, name in ((up, "red"), (down, "blue")):
            if not (gen1 and stat == 4):
                cls[stat] = name
    return cls


def check_colours(label, nature, gen1=False):
    cls = expected_classes(nature, gen1)
    maps = [label_map(10 + i) for i in range(5)]
    want_maps = [[WANT_PAL[c]] * 4 for c in cls]
    check(f"{label}: palette map of the labels", maps == want_maps, (maps, cls))
    seen = [ink(10 + i) for i in range(5)]
    check(f"{label}: rendered label colours", seen == cls, (seen, cls))


WANT_PAL = {"plain": 1, "red": UP, "blue": DOWN}


def open_status(slot=0, extra_wait=60):
    gx.start_menu("POKéMON")
    gx.until_called(MENU, None)
    gx.tick(30)
    gx.menu_select(slot)
    gx.press("a")
    gx.until_called(MENU, None)
    gx.press("a")                                   # STATS
    assert gx.until_called(WAIT, None), "no status screen"
    gx.tick(extra_wait)


def close_status():
    gx.press("b", after=30)
    gx.settle()


def rows(a=8, b=18, col=0, n=20):
    return [gx.screen_text(col, r, n) for r in range(a, b)]


def set_nature(n, slot=0):
    gx.w8("wPartyMon1Nature", 0x80 | n, slot * 44)


# Mewtwo: DVs Atk 9, Def 14, Spe 5, Spc 7 (HP 11)
gx.w8("wPartyMon1DVs", 0x9E)
gx.w8("wPartyMon1DVs", 0x57, 1)
EVS = (252, 0, 117, 17, 111, 3)                       # total 500
gx.set_evs(0, EVS)

# ---------------------------------------------------------------- the palettes
set_nature(10)                                        # TIMIDE: +VIT, -FOR
open_status()
p1, pu, pd = pal(1), pal(UP), pal(DOWN)
check("palette UP: the page's palette with a red text colour", pu[:3] == p1[:3] and pu[3] == (26, 3, 3), pu)
check("palette DOWN: the page's palette with a blue text colour", pd[:3] == p1[:3] and pd[3] == (3, 9, 27), pd)
check("text colour of the page untouched", p1[3] != pu[3] and p1[3] != pd[3], p1)
close_status()

# ---------------------------------------------------------------- the 25 names and their colours
for n in range(25):
    set_nature(n)
    open_status(extra_wait=40)
    name = gx.screen_text(1, 16, 8).strip()
    check(f"nature {n}: name {NAMES[n]}", name == NAMES[n], name)
    check(f"nature {n}: row 15 empty, box intact", gx.screen_text(1, 15, 8).strip() == "" and gx.tile(0, 16) == 0x7C
          and gx.tile(9, 16) == 0x7C, (gx.tile(0, 16), gx.tile(9, 16)))
    check_colours(f"nature {n}", n)
    if n in (0, 4, 15, 20, 23):
        shot(f"nature_{n}", f"MODERNE: {NAMES[n]}")
    close_status()

# ---------------------------------------------------------------- a byte that is not a nature
# (a cable trade before B7.6, raw bytes): marker clear, bits 0-4 at 25-31 -> HARDI, no colours
for byte in (0x0A, 0x80 | 25, 0x80 | 31, 0xFF, 0x00):
    gx.w8("wPartyMon1Nature", byte)
    open_status(extra_wait=40)
    check(f"invalid nature byte ${byte:02x}: HARDI, no colours", gx.screen_text(1, 16, 8).strip() == "HARDI"
          and all(label_map(10 + i) == [1] * 4 for i in range(5)) and all(ink(10 + i) == "plain" for i in range(5)),
          (gx.screen_text(1, 16, 8), [label_map(10 + i) for i in range(5)]))
    close_status()
# bits 5-6 set: ignored, as by NatureEffectOnStat (the stats) and InheritEggNature: the screen shows the nature the stats use
gx.w8("wPartyMon1Nature", 0xA0 | 10)
open_status(extra_wait=40)
check("nature byte $aa (bits 5-6 set): TIMIDE, as the stats read it", gx.screen_text(1, 16, 8).strip() == "TIMIDE",
      gx.screen_text(1, 16, 8))
check_colours("nature byte $aa", 10)
close_status()
set_nature(10)

# ---------------------------------------------------------------- MODERNE layout
gx.caption = "MODERNE layout"
set_nature(10)
open_status()
stats = [gx.r16("wPartyMon1Attack"), gx.r16("wPartyMon1Defense"), gx.r16("wPartyMon1Speed"),
         gx.r16("wPartyMon1Special"), gx.r16("wLoadedMonSpDef")]
want = [f"{n:<5}{v:>3}" for n, v in zip(STATS, stats)]
got = [gx.screen_text(1, 10 + i, 8) for i in range(5)]
check("MODERNE: five stats, one per row, values right-aligned", got == want, (got, want))
check("MODERNE: rows 9 and 15 empty, nature on 16", gx.screen_text(1, 9, 8).strip() == ""
      and gx.screen_text(1, 15, 8).strip() == "" and gx.screen_text(1, 16, 8).strip() == "TIMIDE")
right = " ".join(rows(9, 17, 10, 10))
check("MODERNE: the right box (types, ID, OT) in place", "TYPE1/" in right and "PSY" in right and "DO/" in right
      and "NINTEN" in right, right)
shot("moderne_timide", "MODERNE, TIMIDE (+VIT red, -FOR blue)")

# ---------------------------------------------------------------- the panel
gx.press("select", after=30)
panel = [gx.screen_text(1, r, 18) for r in range(9, 17)]
for r in panel:
    print("   ", r)
check("panel: header", panel[0].split() == ["DV", "EV"], panel[0])
want_rows = [("PV", 11, 252), ("FOR", 9, 0), ("DEF", 14, 117), ("VIT", 5, 17), ("A.SP", 7, 111), ("D.SP", 7, 3)]
for i, (name, dv, ev) in enumerate(want_rows):
    check(f"panel: {name} DV {dv} EV {ev}", panel[1 + i].split() == [name, str(dv), str(ev)], panel[1 + i])
check("panel: EV total 500", panel[7].split() == ["TOTAL", "500"], panel[7])
check("panel: A.SP and D.SP show the same DV", panel[5].split()[1] == panel[6].split()[1])
check("panel: the labels lost their colour (map and pixels)",
      all(label_map(10 + i) == [1] * 4 for i in range(5)) and all(ink(10 + i) == "plain" for i in range(5)),
      [label_map(10 + i) for i in range(5)])
check("panel: frame intact", gx.tile(0, 8) != 0x7F and gx.tile(19, 17) != 0x7F and gx.box_borders_intact((9, 12, 16)))
shot("panel", "DV / EV panel (SELECT)")
gx.press("select", after=30)
check("boxes back: nature and stats", gx.screen_text(1, 16, 8).strip() == "TIMIDE"
      and [gx.screen_text(1, 10 + i, 8) for i in range(5)] == want)
check_colours("after the panel", 10)
shot("panel_closed", "panel closed: boxes and colours back")
gx.press("select", after=30)
gx.press("a", after=60)                                # panel open: A goes on to page 2
check("page 2 from the panel", gx.hits[PAGE2] > 0)
check("page 2: the move labels are not coloured",
      all(label_map(10 + i) == [1] * 4 for i in range(5)) and all(ink(r) == "plain" for r in range(9, 17)),
      [ink(r) for r in range(9, 17)])
shot("page2", "page 2 after the panel")
gx.press("b", after=40)
close_status() if gx.on_screen("STATS") else gx.settle()

# page 2 straight from page 1 (labels coloured): the colours must not follow
open_status()
check("TIMIDE coloured on page 1", ink(10) == "blue" and ink(12) == "red")
pages = gx.hits[PAGE2]
gx.press("a", after=60)
check("A: page 2", gx.hits[PAGE2] > pages)
check("page 2 reached from page 1: labels back on the page's palette",
      all(label_map(10 + i) == [1] * 4 for i in range(5)) and all(ink(r) == "plain" for r in range(9, 17)),
      [ink(r) for r in range(9, 17)])
gx.press("b", after=40)
gx.settle()

# total above 510 (a migrated Pokémon): 4 digits
gx.set_evs(0, (252,) * 6)
open_status()
gx.press("select", after=30)
panel = [gx.screen_text(1, r, 18) for r in range(9, 17)]
check("panel: total of 6 x 252 = 1512", panel[7].split() == ["TOTAL", "1512"] and panel[1].split()[2] == "252", panel[7])
shot("panel_max", "panel, 6 x 252 EVs (migrated Pokémon)")
gx.press("select", after=20)
close_status()
gx.set_evs(0, EVS)

# ---------------------------------------------------------------- GEN 1 rules layout
BIT = C("BIT_GEN1_BATTLE_RULES")
gx.set_bit("wOptions2", BIT, True)
gx.caption = "GEN 1 layout"
for nature in (10, 15, 4, 0):                          # TIMIDE, MODESTE (+A.SP), MAUVAIS (-D.SP), HARDI
    set_nature(nature)
    open_status()
    got = [gx.screen_text(1, r, 8) for r in range(9, 17)]
    spec = gx.r16("wPartyMon1Special")
    want = ["        ", f"FOR  {gx.r16('wPartyMon1Attack'):>3}", f"DEF  {gx.r16('wPartyMon1Defense'):>3}",
            f"VIT  {gx.r16('wPartyMon1Speed'):>3}", f"SPE  {spec:>3}", "        ", "        ", f"{NAMES[nature]:<8}"]
    check(f"GEN 1, {NAMES[nature]}: four rows (FOR DEF VIT SPE), the nature on row 16", got == want, got)
    cls = expected_classes(nature, gen1=True)
    seen = [ink(10 + i) for i in range(5)]
    check(f"GEN 1, {NAMES[nature]}: colours (SPE = Sp. Atk, Sp. Def not shown)", seen[:4] == cls[:4] and
          [label_map(10 + i)[0] for i in range(4)] == [WANT_PAL[c] for c in cls[:4]], (seen, cls))
    check(f"GEN 1, {NAMES[nature]}: the unused row 14 stays plain", label_map(14) == [1] * 4 and seen[4] == "plain")
    if nature in (10, 15, 4):
        shot(f"gen1_{nature}", f"GEN 1 rules: {NAMES[nature]}")
    if nature == 10:
        gx.press("select", after=30)
        panel = [gx.screen_text(1, r, 18).split() for r in range(9, 17)]
        check("GEN 1: the same DV / EV panel", panel[1] == ["PV", "11", "252"] and panel[7] == ["TOTAL", "500"], panel)
        gx.press("select", after=30)
        check("GEN 1: colours back after the panel", ink(10) == "blue" and ink(12) == "red", (ink(10), ink(12)))
    close_status()
gx.set_bit("wOptions2", BIT, False)

# ---------------------------------------------------------------- a battle
gx.caption = "In battle"
set_nature(23)                                         # PRUDENT: +D.SP, -A.SP
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
gx.w8("wCurEnemyLevel", 20)
gx.w8("wCurOpponent", C("RATTATA"))
gx.encounters = True
assert gx.battle_menu()
gx.press("right", after=10)                            # PKMN
gx.press("a")
gx.until_called(MENU, None)
gx.tick(20)
gx.press("a")                                          # Mewtwo
gx.until_called(MENU, None)
gx.press("down", after=10)                             # STATS
gx.press("a")
assert gx.until_called(WAIT, None), "no status screen from the battle"
gx.tick(60)
check("battle: name PRUDENT", gx.screen_text(1, 16, 8).strip() == "PRUDENT")
check_colours("battle", 23)
shot("battle", "from a battle: PRUDENT (+D.SP red, -A.SP blue)")
gx.press("select", after=30)
check("battle: panel", gx.screen_text(1, 9, 18).split() == ["DV", "EV"])
gx.press("select", after=30)
check_colours("battle, after the panel", 23)
gx.press("b", after=40)                                # page 2
gx.press("b")                                          # back to the party menu
gx.until_called(MENU, None)
gx.tick(20)
gx.press("b")
gx.until_called(MENU, None)
gx.tick(30)
check("battle screen back", gx.in_battle() and "ATTAQ" in gx.screen_text(0, 14, 20) + gx.screen_text(0, 16, 20),
      [gx.screen_text(0, r) for r in (12, 14, 16)])
gx.run_away()
gx.settle()
gx.encounters = False

# ---------------------------------------------------------------- the egg page is unchanged
gx.settle()
gx.make_egg(1, cycles=30, species="EEVEE")
gx.w8("wPartyMon1Nature", 0x80 | 10, 44)
gx.start_menu("POKéMON")
gx.until_called(MENU, None)
gx.tick(30)
gx.menu_select(1)
gx.press("a")
gx.until_called(MENU, None)
eggs = gx.hits["EggStatusScreen"]
gx.press("a")                                          # STATS of the egg
check("egg: its own screen", gx.until_called("EggStatusScreen", None, max_frames=300))
gx.tick(60)
text = [gx.screen_text(0, r) for r in range(18)]
check("egg: no nature name, no stats", not any(nm in " ".join(text) for nm in NAMES if nm != "OEUF")
      and not any("FOR" in t or "A.SP" in t for t in text), text[8:17])
check("egg: OEUF and the note", "OEUF" in text[1] and any("attendre" in t or "Qu'y" in t for t in text[9:17]), text[1])
cells = [map_cell(c, r) for r in range(8, 18) for c in range(20)]
check("egg: no nature palette in the map", UP not in cells and DOWN not in cells, sorted(set(cells)))
shot("egg", "an egg: its page, unchanged")
gx.press("b", after=40)
gx.settle()

# ---------------------------------------------------------------- a box mon, through the PC
BOX_DATA, DAYCARE_DATA = C("BOX_DATA"), C("DAYCARE_DATA")
MEWTWO_ID = C("MEWTWO")


def say(until, presses=400):
    """Press A through the texts until a line of the text box contains `until`."""
    seen = []
    for k in range(presses):
        gx.tick()
        for y in (14, 16):
            line = gx.screen_text(1, y, 18).strip()
            if line and line not in seen:
                seen.append(line)
        if k % 40 == 39:
            gx.press("a", after=0)
        if any(until in l for l in seen):
            break
    return " ".join(seen)


def text_to(dst, s):
    for i, ch in enumerate(s):
        gx.set_mem(gx.addr(dst) + i, 0x80 + ord(ch) - ord("A"))
    gx.set_mem(gx.addr(dst) + len(s), 0x50)


def struct_to(dst):
    for i, v in enumerate(MEWTWO_STRUCT):
        gx.set_mem(gx.addr(dst) + i, v)


gx.caption = "PC box mon"
set_nature(15)                                         # MODESTE: +A.SP, -FOR
MEWTWO_STRUCT = gx.struct33(0)
gx.set_event("EVENT_GOT_BOX_LINK", True)
gx.start_menu("PC")
gx.until_called(MENU, None, max_frames=900)
gx.tick(20)
gx.press("a", after=30)
gx.a_until(lambda: gx.on_screen("STOCKER"), 20, gap=40)
gx.tick(20)
gx.menu_select(1)                                      # STOCKER: Mewtwo goes into the box
gx.press("a", after=1)
gx.until_called(MENU, None, max_frames=300)
gx.tick(20)
gx.menu_select(0)
gx.press("a", after=1)
gx.until_called(MENU, None, max_frames=300)
gx.tick(20)
gx.press("a", after=1)
say("stocké")
gx.tick(60)
check("PC: Mewtwo is in the box with its nature", gx.r8("wBoxCount") == 1 and gx.nature(0, "box") == 15, gx.r8("wBoxCount"))
for _ in range(3):                                     # back to the PC menu
    if gx.on_screen("RETIRER") and gx.on_screen("Que faire"):
        break
    gx.press("b", after=40)
gx.tick(30)
gx.menu_select(0)                                      # RETIRER
gx.press("a", after=1)
gx.until_called(MENU, None, max_frames=300)
gx.tick(30)
gx.menu_select(0)
gx.press("a", after=1)
gx.until_called(MENU, None, max_frames=300)
gx.tick(10)
gx.press("down", after=6)                              # STATS
gx.press("a")
if not gx.until_called(WAIT, None, max_frames=300):
    print("\n".join(gx.screen_text(0, r) for r in range(18)))
    raise AssertionError("no status screen from the PC")
gx.tick(60)
check("PC box mon: name MODESTE", gx.screen_text(1, 16, 8).strip() == "MODESTE", gx.screen_text(1, 16, 8))
check_colours("PC box mon", 15)
shot("box", "a PC box Pokémon: MODESTE (+A.SP red, -FOR blue)")
gx.press("select", after=30)
check("PC box mon: panel", gx.screen_text(1, 10, 18).split() == ["PV", "11", "252"], gx.screen_text(1, 10, 18))
gx.press("select", after=30)
check_colours("PC box mon, after the panel", 15)
gx.press("b", after=40)                                # page 2
gx.press("b", after=40)
gx.settle()

# ---------------------------------------------------------------- the Day Care mon
# No menu opens the Day Care mon's screen in the game (its DAYCARE_DATA branch is Gen 1's): StatusScreen
# is called directly. The routine runs from the overworld's frame loop, so the LCD is not redrawn: only
# the tile map and the palette map are checked.
set_nature(20)                                         # CALME: +D.SP, -FOR
MEWTWO_STRUCT = MEWTWO_STRUCT[:23] + bytes([0x80 | 20]) + MEWTWO_STRUCT[24:]
struct_to("wDayCareMon")
text_to("wDayCareMonName", "MEWTWO")
text_to("wDayCareMonOT", "NINTEN")
gx.w8("wMonDataLocation", DAYCARE_DATA)
gx.w8("wWhichPokemon", 0)
gx.w8("wCurPartySpecies", MEWTWO_ID)
n = gx.hits[WAIT]
done = gx.call_async("StatusScreen")
gx.until(lambda: gx.hits[WAIT] > n, None, max_frames=900)
gx.tick(60)
check("Day Care mon: name CALME", gx.screen_text(1, 16, 8).strip() == "CALME", gx.screen_text(1, 16, 8))
maps = [label_map(10 + i) for i in range(5)]
check("Day Care mon: palette map (-FOR blue, +D.SP red)", maps == [[DOWN] * 4, [1] * 4, [1] * 4, [1] * 4, [UP] * 4], maps)
gx.press("select", after=30)
check("Day Care mon: panel and plain map", gx.screen_text(1, 10, 18).split() == ["PV", "11", "252"]
      and all(label_map(10 + i) == [1] * 4 for i in range(5)))
gx.press("select", after=30)
check("Day Care mon: colours back", [label_map(10 + i) for i in range(5)] == maps)
gx.press("a", after=0)
gx.until(done, None, max_frames=300)
gx.tick(10)

# ---------------------------------------------------------------- the review sheet
cols = 3
w, h = 480, 432                                        # 160 x 144 at x3, nearest
n_rows = (len(shots) + cols - 1) // cols
sheet = Image.new("RGB", (cols * (w + 12) + 12, n_rows * (h + 32) + 12), (30, 30, 38))
d = ImageDraw.Draw(sheet)
for k, (caption, path) in enumerate(shots):
    im = Image.open(path).convert("RGB").crop((0, 0, w, h))
    x, y = 12 + (k % cols) * (w + 12), 12 + (k // cols) * (h + 32)
    d.text((x, y + 2), caption, fill=(255, 224, 140))
    sheet.paste(im, (x, y + 20))
sheet_path = gx.out_dir / "b75_review_sheet.png"
sheet.save(sheet_path)
print("review sheet:", sheet_path)

gx.close()
print("ALL OK" if ok else "FAILURES")
