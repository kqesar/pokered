"""10.6b: Crystal-style nights on Kanto (debug ROM, GBC colour style).

Per place and period (morning 7:30, day 12:30, night 22:30): the palette buffers equal Crystal's rows (the model reads
the source files, tint.py): Pallet Town, Viridian City, Celadon City (roofs, lit windows), Route 1, Route 23 and the
Indigo Plateau (PLATEAU tileset), Viridian Forest (its own rows); the state the loaders and SetColor use
(W2_PeriodRows, W2_TintPalMask, W2_TintOn) in every place; a cave (Mt. Moon) and an interior (Red's house) look the
same at every hour; the lit windows really are on screen at night (yellow (30,30,11), tile $0a-$0c on the YELLOW row)
and not by day; the morning is Crystal's (colour 0 = (28,31,16)); the RED and YELLOW styles keep the computed filter
(period rows 0, the mask reaches every palette but the text); the follower's palette is the one thing filtered in the
GBC style; the clock crossing 17:59 -> 18:00 while the player walks fades to the night rows; a battle and a menu
brought back to the map keep the night. No new saved byte: tools/gx/tests/save-compat is unchanged."""
import io, sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
from tint import *

gx = GX("b106b_crystal_nights")
gx.boot_debug()
gx.encounters = False
P = Pal(gx)
M = gx.pb.memory
C = gx.const
ok = True
HOURS = ((MORN, 7), (DAY, 12), (NITE, 22))
ROWS, MASK = C("W2_PeriodRows"), C("W2_TintPalMask")
YELLOW_LIT = pack(30, 30, 11)  # Crystal's night YELLOW row, colour 0


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def rows():
    return M[2, ROWS]


def mask():
    return [M[2, MASK + i] for i in range(16)]


gx.set_bit("wOptions3", gx.const("BIT_FOLLOWER_OFF"), True)  # no follower unless a test asks for it
gx.fly_to("PALLET_TOWN")
gx.settle(stable=10)
spots = {}


def save_spot(name):
    gx.settle(stable=10)
    state = io.BytesIO()
    gx.pb.save_state(state)
    spots[name] = state


def goto(name, hour):
    spots[name].seek(0)
    gx.pb.load_state(spots[name])
    gx.tick(2)
    go_time(gx, hour, ticks=100)
    gx.tick(10)


save_spot("PALLET_TOWN")
for town in ("VIRIDIAN_CITY", "CELADON_CITY", "INDIGO_PLATEAU", "ROUTE_23", "ROUTE_1"):
    gx.fly_to(town)
    save_spot(town)
gx.fly_to("PALLET_TOWN")
x, y = gx.warp_door(0, "VIRIDIAN_FOREST", 1)
gx.walk_to(x, y)
gx.tick(120)
save_spot("VIRIDIAN_FOREST")
gx.fly_to("PALLET_TOWN")
x, y = gx.warp_door(0, "MT_MOON_1F", 1)
gx.walk_to(x, y)
gx.tick(120)
save_spot("MT_MOON_1F")
gx.fly_to("PALLET_TOWN")
x, y = gx.warp_door(0, "REDS_HOUSE_1F", 1)
gx.walk_to(x, y)
gx.tick(120)
save_spot("REDS_HOUSE_1F")

# ---- outdoors: every period, every kind of outdoor tileset
rowsets = period_rows()
for name in ("PALLET_TOWN", "VIRIDIAN_CITY", "CELADON_CITY", "ROUTE_1", "ROUTE_23", "INDIGO_PLATEAU", "VIRIDIAN_FOREST"):
    forest = name == "VIRIDIAN_FOREST"
    want_rows = {MORN: 3 if forest else 1, DAY: 0, NITE: 4 if forest else 2}
    day_bg = None
    for tod, hour in (HOURS[1], HOURS[0], HOURS[2]):  # the day first: the others are compared with it
        goto(name, hour)
        label = f"{name} {NAMES[tod]}"
        check(f"{label}: wCurTimeOfDay", gx.r8("wCurTimeOfDay") == tod == gx.r8("wTimeOfDay"))
        check(f"{label}: palette set {want_rows[tod]} (0 = the day's)", rows() == want_rows[tod], rows())
        check(f"{label}: BG buffer = Crystal's rows (text palette untouched)", P.bg() == P.expect_bg(FILTERS[tod]),
              [i for i in range(32) if P.bg()[i] != P.expect_bg(FILTERS[tod])[i]])
        check(f"{label}: object buffer", P.spr() == P.expect_spr(FILTERS[tod]),
              [i for i in range(32) if P.spr()[i] != P.expect_spr(FILTERS[tod])[i]])
        check(f"{label}: nothing is filtered but the follower's palette (no follower: nothing)",
              mask()[:14] == [0] * 14 and mask()[15] == 0 and P.tint_on() == (0 if tod == DAY else 1), (mask(), P.tint_on()))
        check(f"{label}: no refresh left pending", not P.pending())
        if tod == DAY:
            day_bg = P.bg()
            check(f"{label}: the day is what the map always loaded", day_bg == P.target_bg_data(DAY))
        else:
            bg = P.bg()
            check(f"{label}: BG palettes 0-6 differ from the day's", bg[:28] != day_bg[:28] and bg[28:] == day_bg[28:])
        if tod == MORN:
            check(f"{label}: Crystal's morning: colour 0 of the gray palette = (28,31,16)",
                  split(P.bg()[0]) == (28, 31, 16), split(P.bg()[0]))
        if tod == NITE:
            check(f"{label}: Crystal's night: colour 0 of the gray palette = (15,14,24)", split(P.bg()[0]) == (15, 14, 24))
            if not forest and name != "ROUTE_23":
                check(f"{label}: the YELLOW row lights its windows (colour 0 = (30,30,11))", P.bg()[16] == YELLOW_LIT,
                      split(P.bg()[16]))
        gx.snap(f"{name.lower()}_{NAMES[tod]}")

# the roof of a town at night is Crystal's pair of that town
labels, roofs = roof_labels()
for name, label in (("PALLET_TOWN", "PalletRoof"), ("VIRIDIAN_CITY", "ViridianRoof"), ("CELADON_CITY", "CeladonRoof")):
    goto(name, 22)
    check(f"{name} at night: roof pair = {label}'s night pair", P.bg()[25:27] == roofs[label][2:], [split(w) for w in P.bg()[25:27]])
    goto(name, 7)
    check(f"{name} in the morning: roof pair = the day pair", P.bg()[25:27] == roofs[label][:2])

# ---- the windows are lit on screen at night (tiles $0a-$0c are on the YELLOW palette), not by day
for name in ("PALLET_TOWN", "CELADON_CITY", "VIRIDIAN_CITY"):
    seen = {}
    for tod, hour in HOURS:
        goto(name, hour)
        seen[tod] = rgb(YELLOW_LIT) in P.screen_colors()
    check(f"{name}: lit yellow windows on screen at night only", seen == {MORN: False, DAY: False, NITE: True}, seen)

# ---- caves and interiors never follow the time of day
for name in ("MT_MOON_1F", "REDS_HOUSE_1F"):
    data = {}
    for tod, hour in HOURS:
        goto(name, hour)
        data[tod] = (tuple(P.bg()), tuple(P.spr()))
        check(f"{name} {NAMES[tod]}: untinted, no period rows", rows() == 0 and P.tint_on() == 0 and not any(mask()[:8]) or
              rows() == 0 and P.tint_on() == 0, (rows(), P.tint_on()))
    check(f"{name}: the same colours at every hour", data[MORN] == data[DAY] == data[NITE])
goto("MT_MOON_1F", 22)
check("Mt. Moon at night: the cave's dark rows (colour 0 = (15,14,24)) all day", split(P.bg()[0]) == (15, 14, 24))
goto("REDS_HOUSE_1F", 22)
check("Red's house at night: the indoor colours of the day (cream colour 0 = (30,28,26))", split(P.bg()[0]) == (30, 28, 26))

# ---- RED and YELLOW keep the computed filter, with no period rows
for style, sname in ((1, "RED"), (2, "YELLOW")):
    for name in ("PALLET_TOWN", "VIRIDIAN_FOREST"):
        for tod, hour in HOURS:
            goto(name, hour)
            set_palette_style(gx, style)
            label = f"{sname} {name} {NAMES[tod]}"
            check(f"{label}: no period rows, the filter reaches every palette but the text",
                  rows() == 0 and (mask() == [1] * 7 + [0] + [1] * 8 or tod == DAY), (rows(), mask()))
            check(f"{label}: buffers = the formula", P.bg() == P.expect_bg(FILTERS[tod]) and P.spr() == P.expect_spr(FILTERS[tod]))
        gx.snap(f"{sname.lower()}_{name.lower()}_night")
        set_palette_style(gx, 0)

# ---- the follower's palette 6 is the only thing the filter reaches in the GBC style
gx.set_bit("wOptions3", gx.const("BIT_FOLLOWER_OFF"), False)
goto("PALLET_TOWN", 22)
gx.tick(60)
if gx.r8("wFollowerTilesSpecies"):
    check("night with a follower: the mask reaches object palette 6 only", mask() == [0] * 14 + [1, 0], mask())
    want = [tint(w, FILTERS[NITE]) for w in P.spr_data()[24:28]]
    check("night with a follower: its palette is the computed night filter", P.spr()[24:28] == want)
    check("night with a follower: the rest is Crystal's night", P.bg() == P.target_bg_data(NITE))
else:
    check("the follower is shown", False, "no follower in the party")
gx.snap("follower_night")

# ---- the clock crosses a boundary while the player walks: fades to the night rows
goto("PALLET_TOWN", 17)
gx.set_bit("wOptions3", gx.const("BIT_FOLLOWER_OFF"), True)
gx.tick(60)
gx.set_rtc(0, 17, 59, 57)
gx.tick(4)
walked, ends = 0, []
for n in range(gx.rtc_frames(8) + 200):
    d = "left" if (n // 24) % 2 == 0 else "right"
    gx.pb.button_press(d)
    gx.tick()
    gx.pb.button_release(d)
    walked += gx.r8("wWalkCounter") != 0
gx.settle(stable=10)
check("walking at 17:59 -> 18:00: the player walked", walked > 20, walked)
check("walking: it is night, with Crystal's night rows", gx.r8("wCurTimeOfDay") == NITE and rows() == 2 and
      P.bg() == P.expect_bg(FILTERS[NITE]) and P.spr() == P.expect_spr(FILTERS[NITE]))
gx.snap("walking_into_night")

# ---- a battle and a menu brought back to the map keep the night
goto("PALLET_TOWN", 22)
gx.w8("wCurEnemyLevel", 3)
gx.w8("wCurOpponent", gx.const("RATTATA"))
gx.watch("DisplayBattleMenu")
asked = gx.hits["DisplayBattleMenu"]
for _ in range(1500):
    gx.tick()
    if gx.hits["DisplayBattleMenu"] > asked:
        break
gx.battle_menu()
check("in the battle: no period rows, untinted", gx.in_battle() and rows() == 0 and P.tint_on() == 0, (rows(), P.tint_on()))
gx.run_away()
gx.tick(40)
gx.settle(stable=20, max_frames=900)
check("after the battle: Crystal's night again", rows() == 2 and P.bg() == P.expect_bg(FILTERS[NITE]) and
      P.spr() == P.expect_spr(FILTERS[NITE]), rows())

gx.close()
print("ALL OK" if ok else "FAILURES")
