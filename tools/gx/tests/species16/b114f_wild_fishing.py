"""11.4 (f), wild data of a species of 256 and above (docs/species16.md "11.4 (f)"). The debug ROM's unused map $0B has wild data that names the
test species (data/wild/debug_big.asm: grass in the three periods, a surf table; data/wild/super_rod.asm: a fishing group), written with the
`wild_mon` macro: bit 7 of the level byte carries the high byte. Checked against the SOURCE, parsed here independently:

  load        LoadWildData and the period change fill wGrassMons / wWaterMons with the clean (level, low byte) rows and wGrassMonsHi / wWaterMonsHi
              with the high bytes, for the three periods; every Kanto map still loads its own rows with high bytes of 0
  encounter   TryDoWildEncounter (grass and surf), slot by slot: level, wCurPartySpecies / Hi and wEnemyMonSpecies2 / Hi are the row's
  battle      a real grass encounter on Route 1 with the debug table in the buffers: the enemy is the word of the row, then everything is 0 at rest
  fishing     ReadSuperRodData reads the group's rows; RodResponse splits the level byte into wCurEnemyLevel and wCurOpponentHi
  Pokédex     FindWildLocationsOfMon lists map $0B for the word of a test species (grass, surf, rod) and not for the Kanto species that shares its
              low byte; wPokedexNumHi is left as it was
usage: b114f_wild_fishing.py"""
import re
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO
import wild_data

gx = GX("b114f_wild_fishing")
gx.boot_debug()
gx.encounters = False
C = gx.const
MORN, DAY, NITE = C("MORN_F", "DAY_F", "NITE_F")
T1, T2, T3 = C("TEST_MON_1", "TEST_MON_2", "TEST_MON_3")
MAP_B = C("UNUSED_MAP_0B")
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


def rows(text):
    """[(level, species word)] of the `db L, SPECIES` and `wild_mon L, SPECIES` lines of a source block."""
    out = []
    for kind, lv, sp in re.findall(r"^\s*(db|wild_mon)\s+(\d+),\s*(\w+)", text, re.M):
        out.append((int(lv), C(sp)))
    return out


src = (REPO / "data/wild/debug_big.asm").read_text()
grass_src = src.split("def_grass_wildmons")[1].split("end_grass_wildmons")[0]
water_src = src.split("def_water_wildmons")[1].split("end_water_wildmons")[0]
grass = rows(grass_src)
water = rows(water_src)
assert len(grass) == 30 and len(water) == 10
tables = {MORN: grass[0:10], DAY: grass[10:20], NITE: grass[20:30]}
rod = rows(re.search(r"\.GroupDebug:\n\s+db 4\n((?:\s+(?:db|wild_mon) .*\n)+)", (REPO / "data/wild/super_rod.asm").read_text()).group(1))
check("the source: 256+ rows exist in every table (the test is not vacuous)",
      all(any(sp > 255 for _, sp in t) for t in (tables[MORN], tables[DAY], tables[NITE], water, rod)))

def slot_ok(base_lv, base_hi, i, row):
    lv, sp = row
    return gx.r8(base_lv, 2 * i) == lv and gx.r8(base_lv, 2 * i + 1) == sp & 0xFF and gx.r8(base_hi, i) == sp >> 8


def load_map(const, tod):
    gx.w8("wCurMap", C(const) if isinstance(const, str) else const)
    gx.w8("wTimeOfDay", tod)
    gx.call("LoadWildData")


home = gx.cur_map()
bad = []
with gx.stub("OverworldLoopDelay"), gx.stub("RunMapScript"):  # wCurMap is a map the player is not on
    for tod, name in ((MORN, "morning"), (DAY, "day"), (NITE, "night")):
        for k in range(10):
            gx.w8("wGrassMonsHi", 0x77, k)
            gx.w8("wWaterMonsHi", 0x77, k)
        load_map(MAP_B, tod)
        if gx.r8("wGrassRate") != 25 or gx.r8("wWaterRate") != 10:
            bad.append((name, "rates", gx.r8("wGrassRate"), gx.r8("wWaterRate")))
        for i, row in enumerate(tables[tod]):
            if not slot_ok("wGrassMons", "wGrassMonsHi", i, row):
                bad.append((name, "grass", i, gx.r8("wGrassMons", 2 * i), gx.r8("wGrassMons", 2 * i + 1), gx.r8("wGrassMonsHi", i), row))
        for i, row in enumerate(water):
            if not slot_ok("wWaterMons", "wWaterMonsHi", i, row):
                bad.append((name, "water", i, gx.r8("wWaterMons", 2 * i), gx.r8("wWaterMons", 2 * i + 1), gx.r8("wWaterMonsHi", i), row))
    gx.w8("wCurMap", home)
check("LoadWildData of map $0B, three periods: rates, clean (level, low byte) rows and high bytes of both tables are the source's", not bad, bad[:3])
check("the tables really hold 256+ rows (high byte 1 in the RAM table)", sum(gx.r8("wGrassMonsHi", i) for i in range(10)) == 10 and
      sum(gx.r8("wWaterMonsHi", i) for i in range(10)) == 5)

# a period change on the map reloads the grass table (UpdateTime -> ReloadGrassWildData): the high bytes follow
gx.w8("wCurMap", MAP_B)
bad = []
with gx.stub("OverworldLoopDelay"), gx.stub("RunMapScript"):
    for tod in (DAY, NITE, MORN):
        gx.w8("wTimeOfDay", tod)
        gx.call("ReloadGrassWildData")
        bad += [(tod, i) for i, row in enumerate(tables[tod]) if not slot_ok("wGrassMons", "wGrassMonsHi", i, row)]
gx.w8("wCurMap", home)
check("ReloadGrassWildData (the period changes): the grass table and its high bytes of each period", not bad, bad[:3])

# ---- every Kanto map, three periods: the rows of the source, high bytes 0
maps = wild_data.wild_maps()
bad = []
with gx.stub("OverworldLoopDelay"), gx.stub("RunMapScript"):
    for const, rec in sorted(maps.items()):
        if C(const) == MAP_B:
            continue
        for tod in (MORN, DAY, NITE):
            for k in range(10):
                gx.w8("wGrassMonsHi", 0x55, k)
                gx.w8("wWaterMonsHi", 0x55, k)
            load_map(const, tod)
            if rec["grass"]:
                want = rec["grass"][tod]
                got = [(gx.r8("wGrassMons", 2 * i), gx.species.get(gx.r8("wGrassMons", 2 * i + 1))) for i in range(10)]
                if got != want or any(gx.r8("wGrassMonsHi", i) for i in range(10)):
                    bad.append((const, tod, "grass"))
            if rec["water_rate"]:
                got = [(gx.r8("wWaterMons", 2 * i), gx.species.get(gx.r8("wWaterMons", 2 * i + 1))) for i in range(10)]
                if got != rec["water"] or any(gx.r8("wWaterMonsHi", i) for i in range(10)):
                    bad.append((const, tod, "water"))
    gx.w8("wCurMap", home)
check(f"{len(maps)} Kanto maps x 3 periods: LoadWildData gives the source's rows and high bytes of 0", not bad, bad[:3])

# ---- TryDoWildEncounter slot by slot, in the grass of Route 1 with the debug table in the buffers
cell = wild_data.go_to_route1_grass(gx)
gx.encounters = False
ODDS = [51, 51, 39, 25, 25, 25, 13, 13, 11, 3]
CUM = [sum(ODDS[:i + 1]) - 1 for i in range(10)]
gx.set_rtc(0, 12, 0)
gx.tick(8)
route = gx.cur_map()
with gx.stub("OverworldLoopDelay"), gx.stub("RunMapScript"):
    load_map(MAP_B, DAY)
    gx.w8("wCurMap", route)
gx.w8("wGrassRate", 255)
gx.w8("wWaterRate", 255)
HADD, HSUB = "hRandomAdd", "hRandomSub"


def encounter(slot_cum, water_tile):
    gx.w8("wRepelRemainingSteps", 0)
    gx.w8(HADD, 0)
    gx.w8(HSUB, slot_cum)
    t = 0x14 if water_tile else gx.r8("wGrassTile")
    gx.w8("wTileMap", t, 8 + 9 * 20)
    gx.w8("wTileMap", t, 9 + 9 * 20)
    gx.w8("wCurPartySpeciesHi", 0x66)
    gx.w8("wEnemyMonSpecies2Hi", 0x66)
    r = gx.call("TryDoWildEncounter")
    return r["F"] & 0x80, gx.r8("wCurEnemyLevel"), gx.r8("wCurPartySpecies") | gx.r8("wCurPartySpeciesHi") << 8, \
        gx.r8("wEnemyMonSpecies2") | gx.r8("wEnemyMonSpecies2Hi") << 8


bad = []
for i in range(10):
    z, lv, w1, w2 = encounter(CUM[i], False)
    want = tables[DAY][i]
    if not (z and lv == want[0] and w1 == want[1] and w2 == want[1]):
        bad.append(("grass", i, z, lv, hex(w1), hex(w2), want))
    z, lv, w1, w2 = encounter(CUM[i], True)
    want = water[i]
    if not (z and lv == want[0] and w1 == want[1] and w2 == want[1]):
        bad.append(("water", i, z, lv, hex(w1), hex(w2), want))
check("TryDoWildEncounter, the 10 grass slots and the 10 surf slots: level, wCurPartySpecies / Hi and wEnemyMonSpecies2 / Hi are the row's", not bad, bad[:3])
z, lv, w1, w2 = encounter(CUM[0], False)
check("a Kanto slot after a 256+ one: the high byte is rewritten to 0 (the slot 1 of the day table is a TEST_MON_2, slot 0 is RATTATA)",
      z and w1 == C("RATTATA") and w2 == C("RATTATA"), (hex(w1), hex(w2)))

# ---- a real grass encounter: the night table is TEST_MON_3 only
gx.set_rtc(0, 22, 0)
gx.tick(8)
with gx.stub("OverworldLoopDelay"), gx.stub("RunMapScript"):
    load_map(MAP_B, NITE)
    gx.w8("wCurMap", route)
gx.w8("wGrassRate", 255)
gx.encounters = True
for i in range(80):
    gx.w8("wGrassRate", 255)
    gx.w8("wRepelRemainingSteps", 0)
    gx.step("down" if i % 2 == 0 else "up")
    if gx.in_battle():
        break
gx.encounters = False
check("a real encounter starts on Route 1 with the debug table in the buffers", gx.in_battle())
gx.until(lambda: gx.r8("wEnemyMonSpecies") != 0, None, max_frames=1500)
levels = {lv for lv, _ in tables[NITE]}
word = gx.r8("wEnemyMonSpecies2") | gx.r8("wEnemyMonSpecies2Hi") << 8
check("the enemy is the word of TEST_MON_3 at one of the night levels, in all four bytes of the battle",
      word == T3 and gx.r8("wEnemyMonLevel") in levels
      and gx.r8("wEnemyMonSpecies") | gx.r8("wEnemyMonSpeciesHi") << 8 == T3 and gx.r8("wCurOpponentHi") == 0,
      (hex(word), gx.r8("wEnemyMonLevel"), gx.r8("wCurOpponentHi")))
gx.a_until(lambda: gx.r8("wEnemyMonSpecies") != 0, 30, gap=20)
gx.battle_menu()
gx.run_away()
gx.settle(stable=40)
check("back in the overworld: the battle's words and the scratch bytes are 0",
      not [n for n in gx.HI_GUARD_BYTES + ("wBattleMonSpeciesHi", "wEnemyMonSpeciesHi", "wEnemyMonSpecies2Hi", "wCurOpponentHi") if gx.r8(n)])
gx.set_rtc(0, 12, 0)
gx.tick(8)

# ---- fishing: the Super Rod group of map $0B
seen = set()
raw_seen = set()
no_bite = set()
gx.w8("wCurMap", MAP_B)
with gx.stub("OverworldLoopDelay"), gx.stub("RunMapScript"):
    for _ in range(160):
        r = gx.call("ReadSuperRodData")
        if r["E"] == 1:
            raw_seen.add((r["B"], r["C"]))
            seen.add((r["B"] & 0x7F, (r["B"] >> 7) << 8 | r["C"]))
        else:
            no_bite.add(r["E"])
gx.w8("wCurMap", route)
check("ReadSuperRodData: no bite is e = 0 (it never reports 'no fish' on this map)", no_bite == {0}, no_bite)
check("ReadSuperRodData on map $0B: every bite is a row of the group, and all four rows turn up", seen == set(rod), (seen, rod))
rod_hi = {(lv, sp & 0xFF): sp >> 8 for lv, sp in rod}
check("the raw level byte of a 256+ row has bit 7 set, and a Kanto row's does not",
      all((b >> 7) == rod_hi[b & 0x7F, c] for b, c in raw_seen), raw_seen)

# RodResponse: a bite sets the level and the opponent's word; no bite leaves the opponent alone
bad = []
for lv, sp in rod:
    gx.w8("wCurOpponent", 0)
    gx.w8("wCurOpponentHi", 0x66)
    gx.w8("wCurEnemyLevel", 0)
    lvbyte = lv | (0x80 if sp > 255 else 0)
    with gx.stub("FishingAnim"):  # (the animation of the rod is not what is tested)
        gx.call("RodResponse", regs={"A": 1, "B": lvbyte, "C": sp & 0xFF}, max_frames=3000)
    got = (gx.r8("wCurEnemyLevel"), gx.r8("wCurOpponent"), gx.r8("wCurOpponentHi"))
    if got != (lv, sp & 0xFF, sp >> 8):
        bad.append((lv, hex(sp), got))
check("RodResponse (a bite): wCurEnemyLevel is the clean level, wCurOpponent / wCurOpponentHi the word of the row", not bad, bad)
gx.w8("wCurOpponent", 0)
gx.w8("wCurOpponentHi", 0)
with gx.stub("FishingAnim"):
    gx.call("RodResponse", regs={"A": 0, "B": 0x90, "C": 5}, max_frames=3000)
check("RodResponse (no bite): no opponent is requested", gx.r8("wCurOpponent") == 0 and gx.r8("wCurOpponentHi") == 0)
gx.w8("wCurOpponent", 0)
gx.w8("wCurOpponentHi", 0)

# ---- the Pokédex area (the wild data's reader)
LIST = "wBuffer"


def locations(sp, hi_before=None):
    gx.w8("wPokedexNum", sp & 0xFF)
    gx.w8("wPokedexNumHi", sp >> 8)
    gx.call("FindWildLocationsOfMon")
    out = []
    for i in range(30):
        v = gx.r8(LIST, i)
        if v == 0xFF:
            break
        out.append(v)
    keep = gx.r8("wPokedexNumHi") == sp >> 8
    gx.w8("wPokedexNumHi", 0)
    return out, keep


gx.set_rtc(0, 12, 0)
gx.tick(8)
for name, sp, expect in (("TEST_MON_1 (grass day, rod)", T1, True), ("TEST_MON_2 (grass, surf)", T2, True), ("TEST_MON_3 (grass day, rod)", T3, True)):
    out, keep = locations(sp)
    check(f"area of {name}: map $0B is listed, and no Kanto map (the low byte alone would list its Kanto namesake's)",
          (MAP_B in out) == expect and out == [MAP_B], out)
    check(f"area of {name}: wPokedexNumHi is left as the caller set it", keep)
rhydon = gx.const("RHYDON")
out, _ = locations(rhydon)
check("area of RHYDON (the low byte of TEST_MON_1): map $0B is NOT listed", MAP_B not in out, out)
out, _ = locations(C("PIDGEY"))
check("area of PIDGEY: map $0B IS listed (a Kanto row of the debug table), with the Kanto maps", MAP_B in out and len(out) >= 2, out)
gx.set_rtc(0, 22, 0)
gx.tick(8)
out, _ = locations(T1)
check("area of TEST_MON_1 at night: still listed (the rod group is always listed), grass only by day", out == [MAP_B], out)

gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
