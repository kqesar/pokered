"""B5.7, 10.6b: the colours across map changes and battles, at night (debug ROM, GBC style: Crystal's rows). Every
frame is sampled and its on-screen colours checked against the palettes it may use:
- into Red's house: the house keeps the day colours (palette buffers = the data, tint off)
  and the screen never shows the town's day colours or the house in night colours, not even
  during the fade to white and back;
- out of the house: the town is night at once (tint on, the night's tables from the first
  frame, no fade, wCurTimeOfDay unchanged);
- walking over the connection Viridian City -> Route 1: tinted all along;
- a FLY warp from Pallet Town to Viridian City: night all along;
- a wild battle: BG and object palettes untinted, the battle looks as at day, the overworld
  is night again afterwards (and the clock may have moved: it fades then, or at once)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
from tint import *

gx = GX("b57_transitions")
gx.boot_debug()
gx.encounters = False
P = Pal(gx)
M = gx.pb.memory
ok = True
WHITE, BLACK = rgb(0x7FFF), rgb(0)


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def snap_frame():
    return {"map": gx.cur_map(), "on": P.tint_on(), "tables": tuple(M[2, P.tables:P.tables + 96]),
            "colors": P.screen_colors(), "battle": gx.in_battle(), "cur": gx.r8("wCurTimeOfDay")}


def hold(button, frames, rec):
    gx.pb.button_press(button)
    for _ in range(frames):
        gx.tick()
        rec.append(snap_frame())
    gx.pb.button_release(button)


def watch(frames, rec):
    for _ in range(frames):
        gx.tick()
        rec.append(snap_frame())


def palette_colors(words_bg, words_spr, params):
    """Screen colours a map may show: filtered BG 0-6 and objects, text palette as is."""
    out = {rgb(tint(w, params)) for w in words_bg[:28]} | {rgb(tint(w, params)) for w in words_spr}
    return out | {rgb(w) for w in words_bg[28:]}


def day_colors(words_bg, words_spr):
    return palette_colors(words_bg, words_spr, FILTERS[DAY])


def night_colors(words_bg, words_spr):
    return palette_colors(words_bg, words_spr, FILTERS[NITE])


def outdoor_sets():
    """(day, night) colours the current outdoor map may show on screen. GBC style: the loaders' data of
    each period (the follower's palette 6 is filtered, not loaded); classic styles: the filter."""
    bg, spr = P.bg_data(), P.spr_data()
    if not P.gbc_style():
        return day_colors(bg, spr), night_colors(bg, spr)
    follower = gx.r8("wFollowerTilesSpecies") != 0
    pal6 = spr[24:28] if follower else []
    day = P.target_bg_data(DAY) + P.target_spr_data(DAY) + pal6
    night = P.target_bg_data(NITE) + P.target_spr_data(NITE) + [tint(w, FILTERS[NITE]) for w in pal6]
    return {rgb(w) for w in day}, {rgb(w) for w in night}


def never(rec, forbidden, label):
    bad = [i for i, s in enumerate(rec) if s["colors"] & forbidden]
    check(label, not bad and len(forbidden) >= 4,
          f"{len(rec)} frames, {len(forbidden)} forbidden colours" if not bad else f"first at frame {bad[0]} of {len(rec)}")


go_time(gx, 22)
gx.snap("0_town_night")
out_bg, out_spr = P.bg_data(), P.spr_data()
out_day, out_night = outdoor_sets()
check("Pallet Town at night: tint on", P.tint_on() == 1 and gx.r8("wCurTimeOfDay") == NITE)

# ---------------------------------------------------------------- into the house
wy, wx = gx.r8("wWarpEntries", 0), gx.r8("wWarpEntries", 1)
gx.walk_to(wx, wy + 1)
gx.settle(stable=10)
check("standing below the door of Red's house", gx.pos() == (wx, wy + 1), gx.pos())
rec = []
hold("up", 40, rec)
inside = next((i for i, s in enumerate(rec) if s["map"] != 0), None)
check("walked through the door", inside is not None)
watch(90, rec)
gx.wait_ready()
in_bg, in_spr = P.bg_data(), P.spr_data()
check("inside: tint off, buffers = the palette data, nothing pending",
      P.tint_on() == 0 and P.bg() == in_bg and P.spr() == in_spr and not P.pending(), P.tint_on())
check("inside: the data is that of the house (not the town's)", in_bg != out_bg)
check("inside: wCurTimeOfDay still NITE (noted, not faded)", gx.r8("wCurTimeOfDay") == NITE)
gx.snap("1_house_at_night")
forbidden = (out_day - out_night - day_colors(in_bg, in_spr) - {WHITE, BLACK}) \
    | (night_colors(in_bg, in_spr) - day_colors(in_bg, in_spr) - out_night - {WHITE, BLACK})
check("the colour sets used to look for a flash are not empty", len(forbidden) > 8, len(forbidden))
never(rec, forbidden, "into the house: no frame in the town's day colours or the house's night colours")
before = [s for s in rec[:inside]]
check("into the house: night colours until the map changes (tint on)", all(s["on"] == 1 for s in before), len(before))
white = max(i for i, s in enumerate(rec) if s["colors"] == {WHITE})
check("into the house: tint off by the time the white screen ends (the fade in is in day colours)",
      all(s["on"] == 0 for s in rec[white + 1:]) and white > inside - 20, (inside, white, len(rec)))

# ---------------------------------------------------------------- out of the house
ey, ex = gx.r8("wWarpEntries", 0), gx.r8("wWarpEntries", 1)   # first exit of the house
gx.walk_to(ex, ey - 1)
gx.settle(stable=10)
rec = []
hold("down", 40, rec)
outside = next((i for i, s in enumerate(rec) if s["map"] == 0), None)
check("walked out of the house", outside is not None)
watch(90, rec)
gx.wait_ready()
check("outside again: night at once (tint on, the night's tables, no refresh pending)",
      P.tint_on() == 1 and P.tint_tables() == tables(FILTERS[NITE]) and P.bg() == P.expect_bg(FILTERS[NITE])
      and not P.pending())
check("outside: the town's data is the one from before", (P.bg_data(), P.spr_data()) == (out_bg, out_spr))
white = max(i for i, s in enumerate(rec) if s["colors"] == {WHITE})
tail = rec[white + 1:]
check("out of the house: from the end of the white screen the tint is on with the night's tables (no fade)",
      tail and all(s["on"] == 1 and s["tables"] == tuple(tables(FILTERS[NITE])) for s in tail), (outside, white, len(rec)))
never(rec, forbidden, "out of the house: no frame in the town's day colours or the house's night colours")
check("out of the house: wCurTimeOfDay never leaves NITE", all(s["cur"] == NITE for s in rec))
gx.snap("2_town_again")

# ---------------------------------------------------------------- FLY
gx.w8("wDestinationMap", gx.const("VIRIDIAN_CITY"))
gx.set_bit("wStatusFlags6", gx.const("BIT_FLY_WARP"))
rec = []
for _ in range(600):
    watch(1, rec)
    if gx.cur_map() == gx.const("VIRIDIAN_CITY") and gx.ready():
        break
watch(60, rec)
v_bg, v_spr = P.bg_data(), P.spr_data()
v_day, v_night = outdoor_sets()
check("flew to Viridian City", gx.cur_map() == gx.const("VIRIDIAN_CITY"))
check("Viridian City: night (tint on, buffers = the formula)",
      P.tint_on() == 1 and P.bg() == P.expect_bg(FILTERS[NITE]) and P.spr() == P.expect_spr(FILTERS[NITE]))
never(rec, (out_day | v_day) - out_night - v_night - {WHITE, BLACK}, "fly: the screen never shows a day colour")
white = max(i for i, s in enumerate(rec) if s["colors"] == {WHITE})
check("fly: no fade once the map is drawn (the night's tables from the end of the white screen)",
      all(s["on"] == 1 and s["tables"] == tuple(tables(FILTERS[NITE])) for s in rec[white + 1:]), (white, len(rec)))
gx.snap("3_viridian_night")

# ---------------------------------------------------------------- the connection to Route 1
gx.settle(stable=10)
bottom = 2 * gx.r8("wCurMapHeight") - 1
grid = gx._walk_grid()
exits = sorted(x for (x, y), free in grid.items() if y == bottom and free)
gx.walk_to(exits[len(exits) // 2], bottom - 1)
gx.settle(stable=10)
rec = []
for _ in range(5):
    hold("down", 16, rec)
route = gx.cur_map()
check("walked onto Route 1 (a connection: no warp, no fade to white)", route == gx.const("ROUTE_1"), route)
gx.settle(stable=10)
r_bg, r_spr = P.bg_data(), P.spr_data()
r_day, r_night = outdoor_sets()
check("Route 1 at night: tint on, the night's tables, buffers = the formula",
      P.tint_on() == 1 and P.bg() == P.expect_bg(FILTERS[NITE]) and P.spr() == P.expect_spr(FILTERS[NITE]))
check("connection: tint on with the night's tables on every frame", all(
    s["on"] == 1 and s["tables"] == tuple(tables(FILTERS[NITE])) for s in rec))
never(rec, (v_day | r_day) - v_night - r_night - {WHITE, BLACK}, "connection: the screen never shows a day colour")
gx.snap("4_route1_night")

# ---------------------------------------------------------------- a wild battle
gx.encounters = False
gx.w8("wCurEnemyLevel", 3)
gx.w8("wCurOpponent", gx.const("RATTATA"))
gx.watch("DisplayBattleMenu")
asked = gx.hits["DisplayBattleMenu"]
rec = []
for _ in range(1500):
    watch(1, rec)
    if gx.hits["DisplayBattleMenu"] > asked:
        break
gx.battle_menu()
check("in the wild battle", gx.in_battle())
check("battle: tint off, BG and object buffers = the palette data (no night in a battle)",
      P.tint_on() == 0 and P.bg() == P.bg_data() and P.spr() == P.spr_data() and not P.pending(), P.tint_on())
b_bg, b_spr = P.bg_data(), P.spr_data()
check("battle: the data is the battle's, not the route's", b_bg != r_bg)
gx.snap("5_battle_at_night")
first = next(i for i, s in enumerate(rec) if s["on"] == 0)
check("battle intro: the transition runs in the route's night colours (tint on) for a while, then the battle's own",
      first > 30 and all(s["on"] == 0 for s in rec[first:]), (first, len(rec)))
never(rec, (r_day - r_night) - day_colors(b_bg, b_spr) - {WHITE, BLACK},
      "battle intro: never the route in day colours")
rec = []
gx.run_away()
watch(40, [])
gx.settle(stable=20, max_frames=900)
watch(10, rec)
check("after the battle: night again (tint on, tables, buffers = the formula)",
      P.tint_on() == 1 and P.tint_tables() == tables(FILTERS[NITE]) and P.bg() == P.expect_bg(FILTERS[NITE]),
      (P.tint_on(), gx.r8("wCurTimeOfDay")))
check("after the battle: wCurTimeOfDay = NITE", gx.r8("wCurTimeOfDay") == NITE)
gx.snap("6_after_battle")

gx.close()
print("ALL OK" if ok else "FAILURES")
