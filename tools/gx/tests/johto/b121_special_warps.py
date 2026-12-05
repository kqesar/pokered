"""Lot 12.1: special warps with a region (docs/regions.md, "Special warps"), on the DEBUG ROM.

The heal point is a (region, map) pair: wLastBlackoutRegion beside wLastBlackoutMap, set together by the nurse
(SetLastBlackoutMap). A blackout, Teleport, Dig and Escape Rope go to it; Fly goes to a town of Kanto's list (Johto's fly
points are 12.5's); a new game goes to Red's house.

  nurse      SetLastBlackoutMap in region 0 and in region 1 stores the map and its region together; a Safari rest house
             leaves both; a Kanto rest house id read in region 1 is no rest house; the Hall of Fame heal point is Kanto's
  blackout   in Johto with a Johto heal point (the arrival is the point's fly warp, region 1), in Johto with a Kanto point,
             in Kanto with a Johto point, in Kanto with a Kanto point (as ever); a Johto point region 1 does not have, or
             without a fly warp, falls back to Pallet Town; a region byte of 2 is Kanto
  rope, Dig  the same arrivals, from a cave of region 1 (its environment rewritten in the ROM image) and from a Kanto cave
  menu       START > POKéMON > a Pokémon with VOL, TELEPORT, TUNNEL: Fly and Teleport work outdoors in Johto and are
             refused in Elm's lab (the tileset says nothing, the environment does); Fly lands in Kanto, region 0
  follower   the same map id in the other region is not the same map: the follower snaps onto the player
Screenshots in ~/Images/pokemon-gx-tests/johto/b121_special_warps_*.png."""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from harness import GX  # noqa: E402
from region_tools import Region, KANTO, JOHTO  # noqa: E402

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


gx = GX("b121_special_warps", feature="johto")
R = Region(gx)
C = gx.const
R.boot()
BIT_FLY_WARP, BIT_ESCAPE_WARP = C("BIT_FLY_WARP"), C("BIT_ESCAPE_WARP")
PEWTER, PEWTER_PC = C("PEWTER_CITY"), C("PEWTER_POKECENTER")
VIRIDIAN = C("VIRIDIAN_CITY")
NB_FLY = (13, 6)  # Crystal's spawn point of New Bark Town (Region1FlyWarpDataPtr)
PALLET_FLY = (5, 6)
PEWTER_FLY = (13, 26)
VIRIDIAN_FLY = (23, 26)


def heal(region, map_id):
    gx.w8("wLastBlackoutRegion", region)
    gx.w8("wLastBlackoutMap", map_id)


def heal_point():
    return gx.r8("wLastBlackoutRegion"), gx.r8("wLastBlackoutMap")


def set_nurse(cur_map, last_map, rest_house_alias=False):
    """SetLastBlackoutMap as if standing in `cur_map` having come from `last_map`: wCurMap and wLastMap are rewritten only while
    the routine runs (the game's frames in between must not see a map the region does not have)."""
    saved = {}

    def start():
        for k, v in (("wCurMap", cur_map), ("wLastMap", last_map)):
            saved[k] = gx.r8(k)
            gx.w8(k, v)

    def back():
        for k, v in saved.items():
            gx.w8(k, v)

    gx.call("SetLastBlackoutMap", on_start=start, on_return=back)


def blackout():
    """The whole party poisoned with 1 HP: poison damage every 4th step faints it, the game blacks out."""
    for i in range(gx.r8("wPartyCount")):
        gx.w16("wPartyMon1HP", 1, i * 44)
        gx.w8("wPartyMon1Status", 8, i * 44)
    for _ in range(4):
        gx.step("left") or gx.step("right") or gx.step("up") or gx.step("down")
        if gx.in_battle() or not gx.ready():
            break


def after_blackout(region, map_id, frames=2400):
    """A through the blackout text until the player is controllable at (region, map)."""
    gx.a_until(lambda: gx.r8("wCurRegion") == region and gx.cur_map() == map_id and gx.ready(), 60, gap=40)
    gx.wait_ready(extra=60)
    gx.settle()
    return R.state()


def revive():
    for i in range(gx.r8("wPartyCount")):
        gx.w16("wPartyMon1HP", 100, i * 44)
        gx.w8("wPartyMon1Status", 0, i * 44)


# ------------------------------------------------------------------------------------------------ nurse
heal(KANTO, C("PALLET_TOWN"))
set_nurse(PEWTER_PC, PEWTER)
check("nurse, Kanto: the map and region 0 are set together", heal_point() == (KANTO, PEWTER), heal_point())
R.enter_johto()
heal(KANTO, C("PALLET_TOWN"))
set_nurse(R.LAB, R.NEW_BARK)
check("nurse, region 1: New Bark Town and region 1 are set together", heal_point() == (JOHTO, R.NEW_BARK), heal_point())
heal(KANTO, PEWTER)
set_nurse(C("SAFARI_ZONE_WEST_REST_HOUSE"), VIRIDIAN)  # an id of Kanto's rest houses, read in region 1: not a rest house there
check("nurse, region 1: a Kanto rest house id is no rest house (the id is only a number here)", heal_point() == (JOHTO, VIRIDIAN),
      heal_point())
R.leave_johto()
heal(KANTO, PEWTER)
set_nurse(C("SAFARI_ZONE_WEST_REST_HOUSE"), VIRIDIAN)
check("nurse, Kanto: a Safari rest house changes neither byte", heal_point() == (KANTO, PEWTER), heal_point())
heal(JOHTO, R.NEW_BARK)
set_nurse(C("SAFARI_ZONE_WEST_REST_HOUSE"), VIRIDIAN)
check("nurse, Kanto: ... even with a Johto point set", heal_point() == (JOHTO, R.NEW_BARK), heal_point())

# ------------------------------------------------------------------------------------------------ blackout
heal(JOHTO, R.NEW_BARK)
R.goto(R.HUB, 0, None)
R.enter_johto()
gx.walk_to(10, 10)
gx.w8("wFollowerMap", R.NEW_BARK)
blackout()
st = after_blackout(JOHTO, R.NEW_BARK)
check("blackout in Johto, Johto point: region 1, New Bark Town, the point's fly warp", st == (JOHTO, R.NEW_BARK, NB_FLY), st)
check("blackout in Johto, Johto point: region 1's tables (10 x 9 blocks, its song)",
      (gx.r8("wCurMapWidth"), gx.r8("wCurMapHeight")) == (10, 9) and gx.r8("wMapMusicSoundID") == C("MUSIC_NEW_BARK_TOWN"))
check("blackout: the party is healed and the follower is on the player", gx.r16("wPartyMon1HP") > 1 and (gx.r8("wFollowerX"), gx.r8("wFollowerY")) == gx.pos(),
      (gx.r16("wPartyMon1HP"), gx.pos()))
gx.snap("blackout_johto")

heal(KANTO, PEWTER)
gx.walk_to(10, 10)
blackout()
st = after_blackout(KANTO, PEWTER)
check("blackout in Johto, Kanto point: region 0, Pewter City, its fly warp", st == (KANTO, PEWTER, PEWTER_FLY), st)
check("blackout in Johto, Kanto point: Kanto's tables (a Kanto tileset bank, not region 1's)",
      gx.r8("wTilesetBank") != gx.sym["JohtoNewBark_GFX"][0])

heal(JOHTO, R.NEW_BARK)
revive()
blackout()
st = after_blackout(JOHTO, R.NEW_BARK)
check("blackout in Kanto, Johto point: region 1, New Bark Town, its fly warp", st == (JOHTO, R.NEW_BARK, NB_FLY), st)
R.leave_johto()
revive()

heal(KANTO, PEWTER)
blackout()
st = after_blackout(KANTO, PEWTER)
check("blackout in Kanto, Kanto point: as ever", st == (KANTO, PEWTER, PEWTER_FLY), st)

# a region-1 point the region does not have, or without a fly warp: Pallet Town
for label, region, map_id in (("a map region 1 does not have", JOHTO, C("NUM_R1_MAPS")), ("a map without a fly warp (the lab)", JOHTO, R.LAB)):
    heal(region, map_id)
    revive()
    blackout()
    st = after_blackout(KANTO, R.PALLET)
    check(f"blackout, Johto point = {label}: Pallet Town of Kanto, region 0", st == (KANTO, R.PALLET, PALLET_FLY), st)
heal(2, PEWTER)
revive()
blackout()
st = after_blackout(KANTO, PEWTER)
check("blackout, heal region 2: Kanto's Pewter City (any region byte but 1 is Kanto)", st == (KANTO, PEWTER, PEWTER_FLY), st)

# ------------------------------------------------------------------------------------------------ rope and Dig
BIT_NO_BATTLES = C("BIT_NO_BATTLES")


def use_rope():
    """ItemUseEscapeRope as Dig uses it (wPseudoItemID set): it leaves BIT_FLY_WARP and BIT_ESCAPE_WARP set when the map
    allows it, and the overworld loop takes the warp."""
    gx.w8("wPseudoItemID", 1)
    gx.w8("wIsInBattle", 0)
    gx.call("ItemUseEscapeRope", max_frames=900, button="a")
    gx.w8("wPseudoItemID", 0)


heal(JOHTO, R.NEW_BARK)
R.goto(R.HUB, 0, None)
R.enter_johto()
gx.walk_to(10, 10)
old = R.set_environment(R.NEW_BARK, R.ENV["CAVE"])
use_rope()
st = after_blackout(JOHTO, R.NEW_BARK)
check("Dig / Escape Rope from a cave of region 1, Johto point: New Bark Town's fly warp (the player left (10, 10))", st == (JOHTO, R.NEW_BARK, NB_FLY), st)
heal(KANTO, PEWTER)
gx.walk_to(10, 10)
use_rope()
st = after_blackout(KANTO, PEWTER)
check("Dig / Escape Rope from a cave of region 1, Kanto point: Pewter City, region 0", st == (KANTO, PEWTER, PEWTER_FLY), st)
R.set_rom_byte("Region1MapAttributes", R.NEW_BARK * 4, old)

# from a Kanto cave to the Johto point
heal(JOHTO, R.NEW_BARK)
R.goto(C("MT_MOON_1F"), 0, None)
use_rope()
st = after_blackout(JOHTO, R.NEW_BARK)
check("Escape Rope from Mt. Moon (a Kanto cave), Johto point: region 1, New Bark Town", st == (JOHTO, R.NEW_BARK, NB_FLY), st)

# Teleport = the same flags, set by the menu: here set as it does
R.leave_johto()
heal(JOHTO, R.NEW_BARK)
gx.set_bit("wStatusFlags6", BIT_FLY_WARP)
gx.set_bit("wStatusFlags6", BIT_ESCAPE_WARP)
st = after_blackout(JOHTO, R.NEW_BARK)
check("Teleport from the Kanto hub to the Johto point", st == (JOHTO, R.NEW_BARK, NB_FLY), st)
heal(KANTO, VIRIDIAN)
gx.set_bit("wStatusFlags6", BIT_FLY_WARP)
gx.set_bit("wStatusFlags6", BIT_ESCAPE_WARP)
st = after_blackout(KANTO, VIRIDIAN)
check("Teleport from New Bark Town to a Kanto point (Viridian City)", st == (KANTO, VIRIDIAN, VIRIDIAN_FLY), st)

# ------------------------------------------------------------------------------------------------ Fly
R.enter_johto()
gx.w8("wFollowerMap", R.NEW_BARK)
gx.w8("wDestinationMap", VIRIDIAN)
gx.set_bit("wStatusFlags6", BIT_FLY_WARP)
st = after_blackout(KANTO, VIRIDIAN)
check("Fly from New Bark Town to Viridian City (Kanto's fly list): region 0, the town's fly warp", st == (KANTO, VIRIDIAN, VIRIDIAN_FLY), st)
check("Fly: the follower is forgotten, then on the player", (gx.r8("wFollowerX"), gx.r8("wFollowerY")) == gx.pos())
# the same id in the other region: Fly from Kanto's Pallet Town (0) lands in Pallet Town, not New Bark
heal(JOHTO, R.NEW_BARK)
R.enter_johto()
gx.w8("wDestinationMap", R.PALLET)
gx.set_bit("wStatusFlags6", BIT_FLY_WARP)
st = after_blackout(KANTO, R.PALLET)
check("Fly to Pallet Town (id 0) from New Bark Town (id 0): Kanto's Pallet Town, 3 warps", st == (KANTO, R.PALLET, PALLET_FLY) and gx.r8("wNumberOfWarps") == 3, st)

# ------------------------------------------------------------------------------------------------ the menu
gx.set_event("EVENT_GOT_POKEBALLS_FROM_OAK")
gx.w8("wObtainedBadges", 0xFF)
gx.w8("wJohtoBadges", 0xFF)  # 12.5: region 1 asks for the Johto badges (Crystal's)
for i, m in enumerate(("FLY", "TELEPORT", "DIG", "CUT")):
    gx.w8("wPartyMon1Moves", C(m), i)
FIELD_MOVES = ("VOL", "TELEPORT", "TUNNEL")


def field_move(label, wait_text=False):
    """START > POKéMON > the first Pokémon > `label` (a French name of a move in the submenu)."""
    gx.start_menu("POKéMON")
    gx.tick(40)
    gx.press("a", after=30)  # the first Pokémon: its submenu
    gx.tick(20)
    entries = []
    for r in range(0, 18):
        t = gx.screen_text(11, r, 8).strip()
        if t and "│" not in t and "─" not in t and gx.screen_text(9, r, 1) == "│":
            entries.append((r, t))
    rows = [t for _, t in entries]
    if label not in rows:
        return False, rows
    row = [r for r, t in entries if t == label][0]
    first = entries[0][0]
    for _ in range((row - first) // 2):  # (the entries are two rows apart)
        gx.press("down", after=6)
    gx.press("a", after=30)
    return True, rows


def refused():
    """The 'cannot use here' text of a field move, then back to the overworld."""
    gx.tick(60)
    txt = " ".join(gx.screen_text(1, r, 18) for r in (14, 16))
    gx.settle(button="b")
    return txt


heal(JOHTO, R.NEW_BARK)
R.enter_johto()
gx.walk_to(10, 10)
gx.w8("wTownVisitedFlag", 0b11)  # Pallet Town and Viridian City visited: Kanto's page of the Fly menu has towns
found, rows = field_move("VOL")
check("menu: the submenu of the first Pokémon offers VOL (Fly), TELEPORT, TUNNEL", found and "TELEPORT" in rows and "TUNNEL" in rows, rows)
gx.tick(60)
txt = gx.screen_text(2, 0, 6)
gx.press("b", after=60)  # 12.5: the Fly menu opens on Johto's page (New Bark Town is a fly point); B cancels it, nothing moves (b125_fly has the flights)
gx.settle(button="b")
st = R.state()
check("menu: Fly from New Bark Town (a TOWN of region 1) opens the Fly menu on Johto's page, B cancels it", txt.startswith("Où") and st[:2] == (JOHTO, R.NEW_BARK), (txt, st))

R.enter_johto()
R.goto(R.LAB, 0, None)
found, rows = field_move("VOL")
txt = refused()
check("menu: Fly inside Elm's lab (INDOOR): refused, the player stays", found and R.state()[:2] == (JOHTO, R.LAB), (R.state(), txt))
found, rows = field_move("TELEPORT")
txt = refused()
check("menu: Teleport inside Elm's lab: refused", found and R.state()[:2] == (JOHTO, R.LAB), (R.state(), txt))

R.goto(R.NEW_BARK, 0, None)
heal(KANTO, VIRIDIAN)
found, rows = field_move("TELEPORT")
gx.a_until(lambda: gx.r8("wCurRegion") == KANTO and gx.cur_map() == VIRIDIAN and gx.ready(), 40, gap=40)
gx.wait_ready(extra=60)
gx.settle()
check("menu: Teleport from New Bark Town (a TOWN) to the Kanto point", R.state()[:2] == (KANTO, VIRIDIAN), R.state())
heal(JOHTO, R.NEW_BARK)
found, rows = field_move("TELEPORT")
gx.a_until(lambda: gx.r8("wCurRegion") == JOHTO and gx.cur_map() == R.NEW_BARK and gx.ready(), 40, gap=40)
gx.wait_ready(extra=60)
gx.settle()
check("menu: Teleport from Viridian City to the Johto point", R.state()[:2] == (JOHTO, R.NEW_BARK), R.state())
# Dig in a cave of region 1
old = R.set_environment(R.NEW_BARK, R.ENV["CAVE"])
heal(KANTO, PEWTER)
found, rows = field_move("TUNNEL")
gx.a_until(lambda: gx.r8("wCurRegion") == KANTO and gx.cur_map() == PEWTER and gx.ready(), 40, gap=40)
gx.wait_ready(extra=60)
gx.settle()
check("menu: Dig in a CAVE of region 1: the Kanto point", R.state()[:2] == (KANTO, PEWTER), R.state())
R.set_rom_byte("Region1MapAttributes", R.NEW_BARK * 4, old)
gx.snap("end")

gx.close()
sys.exit(0 if ok else 1)
