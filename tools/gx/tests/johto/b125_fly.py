"""Lot 12.5: Fly to, within and out of Johto, and the fly points (docs/johto-town-map.md "Fly"), on the DEBUG ROM.

  points   visiting a Johto town sets its fly point in the Johto block (the converted maps' own `setflag ENGINE_FLYPOINT_*`, bytes 57-60 of
           the block): the twelve towns of Crystal's Flypoints, each in the bit the engine flag table names, nothing else.
  arrival  the thirteen spawn points of region 1 (Crystal's SpawnPoints: the twelve fly points and Route 32, the Pokemon Center of the
           Union Cave): a Fly warp that BIT_FLY_TO_JOHTO sends lands on the point's map in region 1 at Crystal's cell (x, y), the bit
           is used up; without the bit the same map id is Kanto's (region 0). A fly point region 1 does not know falls back to Pallet Town.
  menu     START > POKéMON > VOL: the Johto page lists the visited fly points only, UP / DOWN go through them in Crystal's order and wrap,
           B cancels (nothing moves, no flag left). Round trips: Johto to Kanto (RIGHT, A), Kanto to Johto (RIGHT, A); the page that opens
           first is the player's region's, or the other one when it has no fly point; with no fly point anywhere nothing opens.
Screenshots (Johto page, Kanto page) go to ~/Images/pokemon-gx-tests/johto-12-5-6/."""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from harness import GX  # noqa: E402
from region_tools import Region, KANTO, JOHTO  # noqa: E402
from johto_ui_tools import field_move, fly_points, landmarks  # noqa: E402

ok = True
SHOTS = []


def shot():
    SHOTS.append(gx.pb.screen.image.convert("RGB").copy())


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


gx = GX("b125_fly", feature="johto-12-5-6")
R = Region(gx)
R.boot()
C = gx.const
FLY, SPAWNS = fly_points()
NAMES = {c: n for c, _, _, n in landmarks()}
BIT_FLY_WARP, BIT_USED_FLY, BIT_FLY_TO_JOHTO = C("BIT_FLY_WARP"), C("BIT_USED_FLY"), C("BIT_FLY_TO_JOHTO")
FLAGS = C("GXJOHTO_PLAY") + 57


def flags():
    return gx.sram(1, FLAGS, 4)


def clear_flags():
    gx.set_sram(1, FLAGS, bytes(4))


def engine_flag(spawn):
    return C("ENGINE_FLYPOINT_" + {"MT_SILVER": "SILVER_CAVE"}.get(spawn, spawn)) - C("ENGINE_FLYPOINT_PLAYERS_HOUSE")


def set_flag_of(spawn):
    i = engine_flag(spawn)
    b = bytearray(flags())
    b[i // 8] |= 1 << i % 8
    gx.set_sram(1, FLAGS, bytes(b))


def flag_bits():
    raw = flags()
    return {c for _, c in FLY if raw[engine_flag(c) // 8] >> (engine_flag(c) % 8) & 1}


# ------------------------------------------------------------------------------------------------ points: visiting a town
R.enter_johto()
clear_flags()
TOWNS = {"NEW_BARK": "NEW_BARK_TOWN", "CHERRYGROVE": "CHERRYGROVE_CITY", "VIOLET": "VIOLET_CITY", "AZALEA": "AZALEA_TOWN", "GOLDENROD": "GOLDENROD_CITY",
         "ECRUTEAK": "ECRUTEAK_CITY", "OLIVINE": "OLIVINE_CITY", "CIANWOOD": "CIANWOOD_CITY", "MAHOGANY": "MAHOGANY_TOWN", "LAKE_OF_RAGE": "LAKE_OF_RAGE",
         "BLACKTHORN": "BLACKTHORN_CITY", "MT_SILVER": "SILVER_CAVE_OUTSIDE"}
seen = set()
for spawn, const in TOWNS.items():
    R.goto(C(const), 0)
    seen.add(spawn)
    got = flag_bits()
    check(f"visiting {const} sets its fly point and no other", got == seen, sorted(got ^ seen))
check("the twelve towns of Crystal's Flypoints are all of them", {s for _, s in FLY} == set(TOWNS) and len(FLY) == 12, [s for _, s in FLY])

# ------------------------------------------------------------------------------------------------ arrival: the spawn points
johto_spawns = {s: v for s, v in SPAWNS.items() if v[0] in {c for c in TOWNS.values()} | {"ROUTE_32"}}
check("13 spawn points in region 1 (the twelve towns and Route 32)", len(johto_spawns) == 13, sorted(johto_spawns))
gx.set_event("EVENT_GOT_POKEBALLS_FROM_OAK")
for spawn, (mp, x, y) in sorted(johto_spawns.items()):
    # from a Kanto map, so that the region changes, and from Johto so that it does not: both land in region 1 with the bit
    gx.w8("wDestinationMap", C(mp))
    gx.set_bit("wStatusFlags6", BIT_FLY_WARP)
    gx.set_bit("wStatusFlags7", BIT_USED_FLY)
    gx.set_bit("wStatusFlags7", BIT_FLY_TO_JOHTO)
    gx.wait_until(lambda: gx.cur_map() == C(mp) and gx.r8("wCurRegion") == JOHTO and gx.pos() == (x, y), 900)
    gx.wait_ready(extra=40)
    st = R.state()
    cleared = not gx.r8("wStatusFlags7") >> BIT_FLY_TO_JOHTO & 1
    check(f"Fly to {mp} (spawn {spawn}): region 1, Crystal's cell ({x}, {y}), the bit used up", st == (JOHTO, C(mp), (x, y)) and cleared, (st, cleared))

# without the bit the id is Kanto's (from New Bark Town, map 0 of region 1 too, Pallet Town is map 0 of Kanto)
gx.w8("wDestinationMap", C("PALLET_TOWN"))
gx.set_bit("wStatusFlags6", BIT_FLY_WARP)
gx.set_bit("wStatusFlags7", BIT_USED_FLY)
gx.wait_until(lambda: gx.r8("wCurRegion") == KANTO and gx.cur_map() == R.PALLET, 900)
gx.wait_ready(extra=40)
check("Fly without the bit to map 0: Pallet Town of Kanto (region 0)", R.state()[:2] == (KANTO, R.PALLET), R.state())
gx.w8("wDestinationMap", 0x7F)  # no such map in region 1
gx.set_bit("wStatusFlags6", BIT_FLY_WARP)
gx.set_bit("wStatusFlags7", BIT_USED_FLY)
gx.set_bit("wStatusFlags7", BIT_FLY_TO_JOHTO)
gx.wait_until(lambda: gx.cur_map() == R.PALLET and gx.r8("wCurRegion") == KANTO and gx.ready(), 900)
check("Fly to a map region 1 has no fly warp for: Pallet Town, region 0 (a corrupted choice never loads a map through the wrong tables)",
      R.state()[:2] == (KANTO, R.PALLET) and not gx.r8("wStatusFlags7") >> BIT_FLY_TO_JOHTO & 1, R.state())

# ------------------------------------------------------------------------------------------------ the menu
gx.w8("wObtainedBadges", 0xFF)
gx.w8("wJohtoBadges", 0xFF)
for i, m in enumerate(("FLY", "TELEPORT", "DIG", "CUT")):
    gx.w8("wPartyMon1Moves", C(m), i)
gx.w8("wTownVisitedFlag", 0b111)  # Pallet Town, Viridian City, Pewter City
gx.watch("JohtoFlyPage", "LoadTownMap_FlyKanto", "LoadTownMap_Fly")
clear_flags()
for s in ("NEW_BARK", "GOLDENROD", "ECRUTEAK"):  # visited, in Crystal's order: New Bark, Goldenrod, Ecruteak
    set_flag_of(s)
R.enter_johto()
R.goto(C("GOLDENROD_CITY"), 0)


def name_row():
    return gx.screen_text(2, 1, 16).strip()


def open_fly():
    before = (gx.hits["JohtoFlyPage"], gx.hits["LoadTownMap_FlyKanto"])
    field_move(gx, "VOL")
    gx.tick(90)
    return gx.hits["JohtoFlyPage"] - before[0], gx.hits["LoadTownMap_FlyKanto"] - before[1]


johto, kanto = open_fly()
check("in Johto (Goldenrod City): the Fly menu opens on Johto's page", (johto, kanto) == (1, 0) and gx.screen_text(2, 0, 4).startswith("Où"), (johto, kanto, gx.screen_text(2, 0, 4)))
check("  it starts on the first visited fly point: New Bark Town", name_row() == NAMES["LANDMARK_NEW_BARK_TOWN"], name_row())
shot()
order = []
for _ in range(4):
    gx.press("up", after=14)
    gx.tick(10)
    order.append(name_row())
want = [NAMES["LANDMARK_GOLDENROD_CITY"], NAMES["LANDMARK_ECRUTEAK_CITY"], NAMES["LANDMARK_NEW_BARK_TOWN"], NAMES["LANDMARK_GOLDENROD_CITY"]]
check("  UP goes through the visited points in Crystal's order and wraps (the unvisited ones are skipped)", order == want, order)
shot()
gx.press("down", after=14)
gx.tick(10)
check("  DOWN goes back", name_row() == NAMES["LANDMARK_NEW_BARK_TOWN"], name_row())
gx.press("b", after=40)
gx.settle(button="b")
check("  B cancels: no destination, no fly flag left, still in Goldenrod", gx.cur_map() == C("GOLDENROD_CITY") and not gx.r8("wStatusFlags6") >> BIT_FLY_WARP & 1
      and not gx.r8("wStatusFlags7") >> BIT_FLY_TO_JOHTO & 1, R.state())

# Johto to Kanto: RIGHT turns to Kanto's page, A flies to its first town
johto, kanto = open_fly()
gx.press("right", after=20)
gx.tick(90)
shot()
check("RIGHT: Kanto's page", gx.hits["LoadTownMap_FlyKanto"] - 0 > kanto - 1 and gx.screen_text(1, 0, 2) != "Où", gx.screen_text(1, 0, 2))
gx.a_until(lambda: gx.r8("wCurRegion") == KANTO and gx.ready() and gx.cur_map() == R.PALLET, 30, gap=40)
gx.wait_ready(extra=60)
check("  A: Fly from Goldenrod to Pallet Town, region 0, at its fly cell", R.state() == (KANTO, R.PALLET, (5, 6)), R.state())

# Kanto opens Kanto's page first; RIGHT turns to Johto's, A flies to New Bark Town
johto, kanto = open_fly()
check("in Kanto (Pallet Town): the Fly menu opens on Kanto's page", (johto, kanto) == (0, 1), (johto, kanto))
gx.press("right", after=20)
gx.tick(90)
check("  RIGHT: Johto's page, on its first point", gx.screen_text(2, 0, 4).startswith("Où") and name_row() == NAMES["LANDMARK_NEW_BARK_TOWN"], (gx.screen_text(2, 0, 4), name_row()))
gx.a_until(lambda: gx.r8("wCurRegion") == JOHTO and gx.ready() and gx.cur_map() == C("NEW_BARK_TOWN"), 30, gap=40)
gx.wait_ready(extra=60)
check("  A: Fly to New Bark Town, region 1, Crystal's cell (13, 6)", R.state() == (JOHTO, C("NEW_BARK_TOWN"), (13, 6)), R.state())

# a player of Kanto with no Johto fly point: no Johto page (LEFT / RIGHT do nothing), and with none anywhere nothing opens
clear_flags()
R.goto(C("ROUTE_26"), 0)
R.leave_johto()
R.goto(C("PALLET_TOWN"), 0, region=KANTO)
gx.w8("wTownVisitedFlag", 0b1)
gx.w8("wTownVisitedFlag", 0, 1)
before_johto = gx.hits["JohtoFlyPage"]
johto, kanto = open_fly()
gx.press("right", after=20)
gx.tick(60)
check("Kanto with no Johto fly point: Kanto's page only, RIGHT does nothing", (johto, kanto) == (0, 1) and gx.hits["JohtoFlyPage"] == johto + before_johto,
      (johto, kanto, gx.hits["JohtoFlyPage"]))
gx.press("b", after=40)
gx.settle(button="b")
gx.w8("wTownVisitedFlag", 0)
gx.w8("wTownVisitedFlag", 0, 1)
johto, kanto = open_fly()
gx.settle(button="b")
check("no fly point anywhere: no page opens", (johto, kanto) == (0, 0), (johto, kanto))
from PIL import Image  # noqa: E402
out = pathlib.Path.home() / "Images/pokemon-gx-tests/johto-12-5-6"
out.mkdir(parents=True, exist_ok=True)
sheet = Image.new("RGB", (480 * len(SHOTS), 432))
for i, im in enumerate(SHOTS):
    sheet.paste(im.resize((480, 432), Image.NEAREST), (i * 480, 0))
sheet.save(out / "b125_fly_sheet.png")
gx.close()
sys.exit(0 if ok else 1)
