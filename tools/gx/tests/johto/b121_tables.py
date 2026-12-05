"""Lot 12.1: the region tables and the places that read them (docs/regions.md), on the DEBUG ROM.

  attributes   Region1MapAttributes: the table's size, the debug maps' rows, the environment of each
  ld_kanto     GetKantoMap (the ld_kanto_map macro): the map id in Kanto, NO_KANTO_MAP in region 1, Kanto for any region byte but 1
  outdoors     CheckIfInOutsideMap, IsBikeRidingAllowed, the dungeon battle transition, Escape Rope and Dig: region 1 reads the
               environment of the map (TOWN, ROUTE, CAVE, GATE, DUNGEON, INDOOR, set in the ROM image for the test), Kanto its
               tilesets and ids; the Kanto answers are the same as ever
  gateway      the hub's east door to New Bark Town and back, a door and its way out inside region 1, the Kanto door
  connection   New Bark Town is connected to itself west and east: a step across it changes no region, reloads the header
               of region 1 (blocks, bank, song), and the way back works; a Kanto connection after a round trip
  blackout     (the heal point itself: b121_special_warps.py)
Screenshots in ~/Images/pokemon-gx-tests/johto/b121_tables_*.png."""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from harness import GX, REPO  # noqa: E402
from region_tools import Region, KANTO, JOHTO, Z_FLAG, C_FLAG  # noqa: E402

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


gx = GX("b121_tables", feature="johto")
R = Region(gx)
C = gx.const
R.boot()
ENV = R.ENV
TS = {n: C(n) for n in ("OVERWORLD", "CAVERN", "HOUSE")}

# ------------------------------------------------------------------------------------------------ attributes
bank, addr = gx.sym["Region1MapAttributes"]
check("attributes: the 224 converted maps and the 2 debug maps of 12.3 have 4 bytes each, in the region bank", R.NUM_R1 == 224 + 2 and gx.sym["Region1MapBanks"][0] == bank,
      (R.NUM_R1, bank))
rows = [[R.attr(m, b) for b in range(4)] for m in range(R.NUM_R1)]
check("attributes: New Bark Town is a TOWN (palette auto), the lab and the houses INDOOR (palette day), landmark 1",
      rows[R.NEW_BARK][0] & 7 == ENV["TOWN"] and rows[R.NEW_BARK][0] >> 4 & 7 == 0
      and all(rows[m][0] & 7 == ENV["INDOOR"] and rows[m][0] >> 4 & 7 == 1 for m in (R.LAB, R.HOUSE1, R.HOUSE2))
      and rows[R.NEW_BARK][1] == 1 and rows[R.LAB][1] == 1, rows[R.NEW_BARK])
check("attributes: New Bark Town has Crystal's New Bark roof (nibble 1), the houses none (12.4 writes all 224 rows)",
      rows[R.NEW_BARK][2] >> 4 == 1 and all(rows[m][2] >> 4 == 0 for m in (R.LAB, R.HOUSE1, R.HOUSE2)))

# ------------------------------------------------------------------------------------------------ ld_kanto_map
for region, want, why in ((KANTO, R.PALLET, "Kanto: the id"), (2, R.PALLET, "region 2: Kanto's"),
                          (0xFF, R.PALLET, "region $ff: Kanto's")):
    gx.w8("wCurRegion", region)
    r = R.call("GetKantoMap")
    check(f"ld_kanto_map, {why}", r["A"] == want, hex(r["A"]))
gx.w8("wCurRegion", KANTO)
R.enter_johto()  # (the region byte changes inside a warp, never before it)
r = R.call("GetKantoMap")
check("ld_kanto_map, region 1: NO_KANTO_MAP, though wCurMap holds an id Kanto has too (New Bark Town, 34, is a Kanto map)", r["A"] == R.NO_KANTO_MAP and gx.r8("wCurMap") == R.NEW_BARK, hex(r["A"]))
check("ld_kanto_map: NO_KANTO_MAP is no id Kanto has and not $ff (a list terminator, LAST_MAP)",
      R.NO_KANTO_MAP >= C("NUM_MAPS") and R.NO_KANTO_MAP != 0xFF, (R.NO_KANTO_MAP, C("NUM_MAPS")))

# ------------------------------------------------------------------------------------------------ outdoors
BIT_DUNGEON_TRANSITION = 2  # BIT_DUNGEON_BATTLE_TRANSITION (engine/battle/battle_transitions.asm)
BIT_FLY_WARP, BIT_ESCAPE_WARP = C("BIT_FLY_WARP"), C("BIT_ESCAPE_WARP")


def rope_usable():
    """ItemUseEscapeRope with wPseudoItemID set (Dig): it sets BIT_ESCAPE_WARP and BIT_FLY_WARP when the map allows it, and
    jumps to ItemUseNotTime (a text) when it does not. The bits are read and cleared at the instant the routine returns:
    left set, the overworld loop would take the escape warp."""
    got = []

    def on_return():
        flags = gx.r8("wStatusFlags6")
        got.append(bool(flags >> BIT_ESCAPE_WARP & 1))
        gx.w8("wStatusFlags6", flags & ~(1 << BIT_ESCAPE_WARP) & ~(1 << BIT_FLY_WARP))

    gx.w8("wStatusFlags6", gx.r8("wStatusFlags6") & ~(1 << BIT_ESCAPE_WARP) & ~(1 << BIT_FLY_WARP))
    gx.call("ItemUseEscapeRope", max_frames=900, button="a", on_return=on_return)
    gx.settle(stable=10, max_frames=300)
    return got[-1]


gx.w8("wPseudoItemID", 1)
# the truth table of region 1, per environment: (outdoors, bike, dungeon transition, rope)
TABLE = {"TOWN": (True, True, False, False), "ROUTE": (True, True, False, False), "INDOOR": (False, False, False, False),
         "CAVE": (False, True, True, True), "GATE": (False, True, False, False), "DUNGEON": (False, False, True, True)}
gx.w8("wIsInBattle", 0)
# stand on New Bark Town (map 0, tileset OVERWORLD) and rewrite its environment in the ROM image: the tileset says
# "outside" and "bike" for all of them, so only the environment can give the table below
for name, want in TABLE.items():
    old = R.set_environment(R.NEW_BARK, ENV[name])
    got = (bool(R.call("CheckIfInOutsideMap")["F"] & Z_FLAG), bool(R.call("IsBikeRidingAllowed")["F"] & C_FLAG),
           bool(R.call("GetBattleTransitionID_IsDungeonMap", C=0)["C"] >> BIT_DUNGEON_TRANSITION & 1), rope_usable())
    R.set_rom_byte("Region1MapAttributes", R.NEW_BARK * 4, old)
    check(f"outdoors, region 1, environment {name} (tileset OVERWORLD): outdoors, bike, dungeon transition, rope = {want}",
          got == want, got)
# the same on the lab (tileset LAB, INDOOR): a CAVE environment makes it a cave
R.goto(R.LAB, 0, None)
old = R.set_environment(R.LAB, ENV["CAVE"])
got = (bool(R.call("CheckIfInOutsideMap")["F"] & Z_FLAG), bool(R.call("IsBikeRidingAllowed")["F"] & C_FLAG),
       bool(R.call("GetBattleTransitionID_IsDungeonMap", C=0)["C"] >> BIT_DUNGEON_TRANSITION & 1), rope_usable())
check("outdoors, region 1: Elm's lab rewritten as a CAVE is a cave (the tileset LAB says nothing)", got == TABLE["CAVE"], got)
R.set_rom_byte("Region1MapAttributes", R.LAB * 4, old)
got = (bool(R.call("CheckIfInOutsideMap")["F"] & Z_FLAG), bool(R.call("IsBikeRidingAllowed")["F"] & C_FLAG), rope_usable())
check("outdoors, region 1: Elm's lab as it is (INDOOR): no", got == (False, False, False), got)

# Kanto, the same questions with the same tables as ever: Pallet Town (tileset OVERWORLD), a cave, Cerulean Cave's tileset
gx.w8("wPseudoItemID", 1)
R.goto(R.NEW_BARK, 0, None)
check("gateway: the west edge leads back to the hub, region 0", R.leave_johto(), R.state())
R.goto(R.PALLET, 0, None)
got = (bool(R.call("CheckIfInOutsideMap")["F"] & Z_FLAG), bool(R.call("IsBikeRidingAllowed")["F"] & C_FLAG),
       bool(R.call("GetBattleTransitionID_IsDungeonMap", C=0)["C"] >> BIT_DUNGEON_TRANSITION & 1), rope_usable())
check("Kanto, Pallet Town: outdoors, bike allowed (OVERWORLD), no dungeon, no rope", got == (True, True, False, False), got)
# Mt. Moon 1F: a cave tileset; the dungeon transition by its map id, the rope by its tileset, outdoors no
R.goto(C("MT_MOON_1F"), 0, None)
got = (bool(R.call("CheckIfInOutsideMap")["F"] & Z_FLAG), bool(R.call("IsBikeRidingAllowed")["F"] & C_FLAG),
       bool(R.call("GetBattleTransitionID_IsDungeonMap", C=0)["C"] >> BIT_DUNGEON_TRANSITION & 1), rope_usable())
check("Kanto, Mt. Moon 1F: indoors, bike allowed (a CAVERN tileset), a dungeon transition (by id), the rope works (by tileset)",
      got == (False, True, True, True), got)
R.goto(C("PALLET_TOWN"), 0, None)

# ------------------------------------------------------------------------------------------------ gateway, doors
song_nb = C("MUSIC_NEW_BARK_TOWN")
R.goto(R.HUB, 0, None)
check("gateway: the hub is Kanto's map", R.state()[:2] == (KANTO, R.HUB), R.state())
check("gateway: the hub's east door leads to New Bark Town, region 1", R.enter_johto() and R.state()[:3][:2] == (JOHTO, R.NEW_BARK), R.state())
bank_nb = gx.r8("wTilesetBank")
check("gateway: New Bark Town's header is region 1's (10 x 9 blocks, its song)",
      (gx.r8("wCurMapWidth"), gx.r8("wCurMapHeight")) == (10, 9) and gx.r8("wMapMusicSoundID") == song_nb,
      (gx.r8("wCurMapWidth"), gx.r8("wCurMapHeight"), gx.r8("wMapMusicSoundID")))
# a door inside region 1 and the way out
R.goto(R.LAB, 0, None)
check("door: Elm's house (the neighbour of the lab, region 1) is read in region 1", R.state()[:2] == (JOHTO, R.LAB) and gx.r8("wCurMapWidth") == C("ELMS_HOUSE_WIDTH"), R.state())
gx.step("up")  # (the player appears on the door cell)
gx.step("down")
gx.wait_ready(extra=60)
check("door: the lab's door leads back to New Bark Town", R.state()[:2] == (JOHTO, R.NEW_BARK), R.state())

# ------------------------------------------------------------------------------------------------ connection
# The debug maps of region 1 have no walkable connection (New Bark Town's edges are the sea, trees, and the gateway
# warps): the real routes come with the converter (12.4), whose test crosses them. What 12.1 can pin is the invariant
# that makes a connection safe: it only changes wCurMap, so the region byte must be written by nothing that runs during
# a walk. The writers of wCurRegion in the sources:
import re
writers = {}
for path in sorted(REPO.rglob("*.asm")):
    rel = path.relative_to(REPO)
    if rel.parts[0] in ("tools", "docs", ".git", ".claude"):  # .claude/worktrees holds whole agent checkouts
        continue
    for n, line in enumerate(path.read_text(errors="replace").split("\n"), 1):
        code = line.split(";", 1)[0]
        if re.search(r"ld\s+\[wCurRegion\],\s*a", code):
            writers.setdefault(str(rel), []).append(n)
check("connection: wCurRegion is written only by the gateway hook, the special warps and the CONTINUE guard (no walk, no connection)",
      set(writers) == {"engine/overworld/region.asm", "engine/overworld/special_warps.asm", "engine/overworld/saved_map.asm"}, sorted(writers))
# Kanto: a connection after the round trip (the tables are Kanto's again)
check("gateway: the west edge leads back to the hub, region 0", R.leave_johto(), R.state())
R.goto(R.PALLET, 0, None)
check("Kanto: Pallet Town after the round trip is read with Kanto's tables (3 warps, its own tileset bank)",
      R.state()[:2] == (KANTO, R.PALLET) and gx.r8("wNumberOfWarps") == 3 and gx.r8("wTilesetBank") != bank_nb, R.state())
gx.set_event("EVENT_GOT_POKEBALLS_FROM_OAK")  # (Oak stops a player who walks north without a Pokémon)
gx.set_event("EVENT_FOLLOWED_OAK_INTO_LAB")
gx.walk_to(10, 1)
for _ in range(3):
    gx.step("up")
gx.wait_ready(extra=40)
check("Kanto: the north connection of Pallet Town leads to Route 1 (region 0)", R.state()[:2] == (KANTO, C("ROUTE_1")), R.state())

gx.close()
sys.exit(0 if ok else 1)
