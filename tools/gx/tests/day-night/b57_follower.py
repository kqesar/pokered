"""B5.7: the follower Pokémon's palette (object palette 6, loaded from the lead's species,
by FollowerOverworldTick / LoadFollowerPalette) is tinted like every other object palette:
day = its colours, morning and night = the formula on them, in the 3 palette styles, for a
new lead and for a shiny lead, and on screen the follower is drawn in the tinted colours."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
from tint import *

gx = GX("b57_follower")
gx.boot_debug()
gx.encounters = False
C = gx.const
P = Pal(gx)
ok = True
FOLLOWER_PALETTE = 6


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def oam():
    base = gx.addr("wShadowOAM")
    return [tuple(gx.mem(base + 4 * i + k) for k in range(4)) for i in range(40)]


def follower_oam():
    return [e for e in oam() if e[3] & 0x0F == 0x08 | FOLLOWER_PALETTE and 0 < e[0] < 160]


def pal6(words):
    return words[4 * FOLLOWER_PALETTE:4 * FOLLOWER_PALETTE + 4]


def follower_screen_colors():
    f = follower_oam()
    x0, y0 = min(e[1] for e in f) - 8, min(e[0] for e in f) - 16
    img = gx.pb.screen.image.convert("RGB").crop((x0, y0, x0 + 16, y0 + 16))
    return {c for _, c in img.getcolors(maxcolors=1 << 16)}


def walk_a_bit():
    for d in ("right", "left"):
        gx.step(d)
    gx.tick(10)


walk_a_bit()
check("a follower is on screen (4 OAM entries, palette 6)", len(follower_oam()) == 4, len(follower_oam()))
lead = gx.r8("wFollowerTilesSpecies")
print("    lead:", gx.species.get(lead, lead), "palette id", gx.r8("wFollowerPalette"))

for style, sname in enumerate(CLASSIC):
    for hour, tod in ((12, DAY), (7, MORN), (22, NITE)):
        go_time(gx, hour)
        set_palette_style(gx, style)
        walk_a_bit()
        data = pal6(P.spr_data())
        buf = pal6(P.spr())
        want = [tint(w, FILTERS[tod]) for w in data]
        check(f"{sname} {NAMES[tod]}: follower palette = the formula on its colours" + (" (= its colours)" if tod == DAY else ""),
              buf == want and (tod != DAY or buf == data), ([hex(w) for w in data], [hex(w) for w in buf]))
        check(f"{sname} {NAMES[tod]}: the follower is on screen", len(follower_oam()) == 4)
        if tod != DAY and style == 0:
            shown = follower_screen_colors()
            tinted_body = {rgb(w) for w in buf[1:3]}
            plain_body = {rgb(w) for w in data[1:3]} - tinted_body
            check(f"{sname} {NAMES[tod]}: on screen the body colours are the tinted ones",
                  tinted_body & shown and not (plain_body & shown), (sorted(shown), sorted(plain_body)))
        if style == 0:
            gx.snap(f"follower_{NAMES[tod]}")

# a new lead and a shiny one, at night (the palette is reloaded by FollowerOverworldTick)
set_palette_style(gx, 0)
go_time(gx, 22)
gx.w8("wPartySpecies", C("PIKACHU"))
walk_a_bit()
check("new lead (Pikachu): its palette is tinted", gx.r8("wFollowerTilesSpecies") == C("PIKACHU") and
      pal6(P.spr()) == [tint(w, FILTERS[NITE]) for w in pal6(P.spr_data())] and pal6(P.spr()) != pal6(P.spr_data()))
gx.snap("pikachu_night")
gx.w8("wPartyMon1DVs", 0xAA)
gx.w8("wPartyMon1DVs", 0xAA, 1)
gx.w8("wFollowerTilesSpecies", 0)
walk_a_bit()
check("shiny lead: shiny flag set", gx.r8("wFollowerFlags") >> C("BIT_FOLLOWER_SHINY") & 1)
check("shiny lead: its shiny colours are tinted too", pal6(P.spr()) == [tint(w, FILTERS[NITE]) for w in pal6(P.spr_data())]
      and pal6(P.spr()) != pal6(P.spr_data()), [hex(w) for w in pal6(P.spr())])
gx.snap("shiny_night")
go_time(gx, 12)
walk_a_bit()
check("shiny lead at day: its colours as they are", pal6(P.spr()) == pal6(P.spr_data()))

# the follower follows the fade: every frame of an evening fade has palette 6 = the filter of the step
go_time(gx, 12)
gx.set_rtc(0, 17, 59, 59)
gx.tick(4)
seen = []
for _ in range(120):
    gx.tick()
    seen.append((gx.r8("wTimeOfDay"), tuple(pal6(P.spr())), tuple(pal6(P.spr_data()))))
steps = []
for tod, buf, data in seen:
    if tod == NITE and (not steps or steps[-1] != buf):
        steps.append(buf)
want = [tuple(tint(w, f) for w in pal6(P.spr_data())) for f in fade(DAY, NITE)]
dedup = [w for i, w in enumerate(want) if i == 0 or w != want[i - 1]]
check("during the evening fade, the follower's palette goes through the formula's steps", steps[-len(dedup):] == dedup,
      (len(steps), len(dedup)))

gx.close()
print("ALL OK" if ok else "FAILURES")
