"""Lot 14w: Johto's wild Pokémon in the game (docs/johto-wild-engine.md), grass by period, surf and every fishing group.

  tables     LoadWildData of every converted map at the three periods: the rate, the 10 (level, species) rows of the grass table and of the
             water table, the high bytes (wGrassMonsHi / wWaterMonsHi), against data/wild/johto_wild.asm (parsed here); and that file against
             Crystal's own johto_grass / johto_water files (each Crystal slot is the GX slots that add up to its chance, within 2/256)
  encounter  TryDoWildEncounter on Route 29, 30, 31, 32, Union Cave, Ilex Forest, Ice Path: on grass at every period for each of the 10
             slots (level, species word), none on bare ground, none on ice, anywhere in a cave, the water table and Crystal's +0..+4
             levels when the tile under the player is water
  fishing    JohtoFish for the 13 fishing groups x 3 rods x 2 periods against a Python model of Crystal's Fish (data/wild/fish.asm), with the
             random numbers scripted; the three rods end to end on a shore (ItemUseOldRod / GoodRod / SuperRod, RodResponse)
Needs ~/wd/pokecrystal.  usage: b14w_wild.py"""
import os
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2]))
from harness import GX, REPO  # noqa: E402

CRYSTAL = pathlib.Path(os.environ.get("CRYSTAL_DIR", "~/wd/pokecrystal")).expanduser()
if not (CRYSTAL / "maps/NewBarkTown.blk").exists():
    print(f"SKIP: no pokecrystal clone at {CRYSTAL}")
    sys.exit(0)
import johto_wild_tools as W  # noqa: E402
from region_tools import Region  # noqa: E402
from t1_tools import Reference  # noqa: E402
from crystal_import import r1_wild  # noqa: E402

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


gx = GX("b14w_wild", feature="johto-wild")
R = Region(gx)
R.boot()
C = gx.const
assert R.enter_johto()
ref = Reference()
cls = ref.cell_class
SLOT_CUM = [50, 101, 140, 165, 190, 215, 228, 241, 252, 255]  # WildMonEncounterSlotChances, cumulative - 1 (the slot is the first >= the roll)
SLOT_W = [51, 51, 39, 25, 25, 25, 13, 13, 11, 3]
MORN, DAY, NITE = 0, 1, 2

# ------------------------------------------------------------------------------------------------ the source, parsed
src = (REPO / "data/wild/johto_wild.asm").read_text()
blocks = {}
cur = None
for line in src.split("Region1WildDataPointers:")[0].splitlines():
    m = re.match(r"^(\w+):$", line)
    if m:
        cur = blocks.setdefault(m.group(1), {"g": [], "w": [], "gr": None, "wr": None, "kind": None})
        continue
    if cur is None:
        continue
    m = re.match(r"\s+def_grass_wildmons (\d+), (\d+), (\d+)", line)
    if m:
        cur["gr"], cur["kind"] = [int(x) for x in m.groups()], "g"
        continue
    m = re.match(r"\s+def_water_wildmons (\d+)", line)
    if m:
        cur["wr"], cur["kind"] = int(m.group(1)), "w"
        continue
    m = re.match(r"\s+wild_mon\s+(\d+), (\w+)", line)
    if m and cur["kind"]:
        cur[cur["kind"]].append((int(m.group(1)), C(W.SPECIES_ALIAS.get(m.group(2), m.group(2)))))
pointers = re.findall(r"^\tdw (\w+) ; (\w+)$", src.split("Region1WildDataPointers:")[1], re.M)
check("the source: 224 pointers, 77 maps with data", len(pointers) == 224 and sum(1 for p, _ in pointers if p != "R1NothingWildMons") == 77,
      (len(pointers), sum(1 for p, _ in pointers if p != "R1NothingWildMons")))
check("the source has species of 256 and above in its tables", any(sp > 255 for b in blocks.values() for _, sp in b["g"] + b["w"]))

# ------------------------------------------------------------------------------------------------ against Crystal's own files
johto_grass = r1_wild.parse_file(CRYSTAL / "data/wild/johto_grass.asm", "grass")
kanto_grass = r1_wild.parse_file(CRYSTAL / "data/wild/kanto_grass.asm", "grass")
johto_water = r1_wild.parse_file(CRYSTAL / "data/wild/johto_water.asm", "water")
kanto_water = r1_wild.parse_file(CRYSTAL / "data/wild/kanto_water.asm", "water")
grass_c, water_c = {**johto_grass, **kanto_grass}, {**johto_water, **kanto_water}
bad = []
n_maps = 0
for label, const in pointers:
    if label == "R1NothingWildMons":
        continue
    b = blocks[label]
    g, w = grass_c.get(const), water_c.get(const)
    n_maps += 1
    if g:
        if b["gr"] != [x * 0xFF // 100 for x in g["rates"]]:
            bad.append((const, "grass rates", b["gr"], g["rates"]))
        for p in range(3):
            rows = g["rows"][p * 7:(p + 1) * 7]
            gx_rows = b["g"][p * 10:(p + 1) * 10]
            for k, targets in enumerate(r1_wild.GRASS_SLOTS):
                for t in targets:
                    if gx_rows[t] != (rows[k][0], C(W.SPECIES_ALIAS.get(rows[k][1], rows[k][1]))):
                        bad.append((const, "grass", p, k, t))
            for k, targets in enumerate(r1_wild.GRASS_SLOTS):  # the chance of a Crystal slot, within 2/256
                if abs(sum(SLOT_W[t] for t in targets) - [30, 30, 20, 10, 5, 4, 1][k] * 256 / 100) > 2.5:
                    bad.append((const, "grass chance", k))
    elif b["gr"] != [0, 0, 0]:
        bad.append((const, "grass without data"))
    if w:
        if b["wr"] != w["rates"][0] * 0xFF // 100:
            bad.append((const, "water rate", b["wr"], w["rates"]))
        for k, targets in enumerate(r1_wild.WATER_SLOTS):
            for t in targets:
                if b["w"][t] != (w["rows"][k][0], C(W.SPECIES_ALIAS.get(w["rows"][k][1], w["rows"][k][1]))):
                    bad.append((const, "water", k, t))
            if abs(sum(SLOT_W[t] for t in targets) - [60, 30, 10][k] * 256 / 100) > 2.5:
                bad.append((const, "water chance", k))
check(f"the converter's tables are Crystal's rows on {n_maps} maps (grass of the 3 periods and water: rates, levels, species, chances)", not bad, bad[:4])

# ------------------------------------------------------------------------------------------------ LoadWildData in the ROM
ids = {const: C(const) for _, const in pointers}
bad = []
with gx.stub("OverworldLoopDelay"), gx.stub("RunMapScript"):  # wCurMap is a map the player is not on
    here = gx.cur_map()
    for tod in (MORN, DAY, NITE):
        gx.w8("wTimeOfDay", tod)
        for label, const in pointers:
            b = blocks.get(label)
            for k in range(10):
                gx.w8("wGrassMonsHi", 0x77, k)
                gx.w8("wWaterMonsHi", 0x77, k)
            gx.w8("wCurMap", ids[const])
            gx.call("LoadWildData")
            grass = b["g"][tod * 10:(tod + 1) * 10] if b and b["g"] else None
            water = b["w"] if b and b["w"] else None
            exp_gr = (b["gr"][tod] if grass else 0) if b else 0
            exp_wr = b["wr"] if water else 0
            if gx.r8("wGrassRate") != exp_gr or gx.r8("wWaterRate") != exp_wr:
                bad.append((const, tod, "rates", gx.r8("wGrassRate"), gx.r8("wWaterRate"), exp_gr, exp_wr))
            for kind, rows, base, hi in (("grass", grass, "wGrassMons", "wGrassMonsHi"), ("water", water, "wWaterMons", "wWaterMonsHi")):
                if not rows:
                    continue
                for i, (lv, sp) in enumerate(rows):
                    if (gx.r8(base, 2 * i), gx.r8(base, 2 * i + 1), gx.r8(hi, i)) != (lv, sp & 0xFF, sp >> 8):
                        bad.append((const, tod, kind, i, gx.r8(base, 2 * i), gx.r8(base, 2 * i + 1), gx.r8(hi, i), (lv, sp)))
    # the two debug maps (no row in the table): no data, no crash
    for m in (C("GXJ_TEST_A"), C("GXJ_TEST_B")):
        gx.w8("wCurMap", m)
        gx.call("LoadWildData")
        if gx.r8("wGrassRate") or gx.r8("wWaterRate"):
            bad.append(("debug map", m))
    gx.w8("wCurMap", here)
check("LoadWildData of the 224 maps x 3 periods: rates, rows and high bytes = the source (and 2 debug maps: nothing)", not bad, bad[:3])
for label in ("Route29WildMons",):
    pass

# ------------------------------------------------------------------------------------------------ encounters
queue = []
script = W.script_random(gx, queue, fallback=0)
BIT_NO_BATTLES = C("BIT_NO_BATTLES")


def goto(const, warp=0):
    assert R.goto(C(const), warp), const
    gx.tick(20)


def period(tod):
    gx.set_rtc(1, (7, 12, 22)[tod], 0)
    gx.tick(12)  # the overworld loop reloads the grass of the map at the period change
    assert gx.r8("wTimeOfDay") == tod, (gx.r8("wTimeOfDay"), tod)


FEET = {"tile": 0}


def wtile(tile):
    """The tile under the player's feet, as the engine reads it (bottom-left and bottom-right of the player's cell)."""
    FEET["tile"] = tile
    for x in (8, 9):
        gx.w8("wTileMap", tile, x + 9 * 20)


def encounter(sub, add=0):
    wtile(FEET["tile"])  # (the map view is drawn again at a period change)
    gx.w8("wMovementFlags", 0)  # (left over from the door of the arrival: the step that clears it is not walked here)
    gx.w8("wRepelRemainingSteps", 0)
    gx.w8("hRandomAdd", add)
    gx.w8("hRandomSub", sub)
    seen = {}

    def grab():  # at the instant the routine returns: the game runs on to the next frame, where the guard looks at the word
        seen["w"] = (gx.r8("wCurEnemyLevel"), gx.r8("wCurPartySpecies") | gx.r8("wCurPartySpeciesHi") << 8, gx.r8("wEnemyMonSpecies2") | gx.r8("wEnemyMonSpecies2Hi") << 8)
        gx.w8("wEnemyMonSpecies2Hi", 0)  # the battle this encounter would start is not played: its end (end_of_battle.asm) clears the word

    r = gx.call("TryDoWildEncounter", on_return=grab)
    return (r["A"] == 0,) + seen["w"]


def cells_of(name, classes):
    return [c for c, v in cls(name).items() if v in classes]


def step_off():
    """Nothing: the tile under the player is written into the tile map (stand_on), which is all an encounter reads of the ground; a step
    could land on a warp. (wMovementFlags, set by the door of the arrival, is cleared by encounter().)"""
    return True


def stand_on(name, classes, avoid=()):
    """The player stands on a plain cell, and the tile map says the cell under his feet is the nearest one of these classes (the engine reads
    the tile at (8, 9): Crystal's player tile). Returns the cell of the class, or None."""
    tiles = gx.map_tiles()
    cand = [c for c in cells_of(name, classes) if c not in avoid]
    if not cand:
        return None
    cand.sort(key=lambda c: abs(c[0] - gx.pos()[0]) + abs(c[1] - gx.pos()[1]))
    wtile(tiles[cand[0]])
    return cand[0]


TALL = (0x18,)
GRASS_ANY = (0x18, 0x14)  # Crystal's CheckGrassCollision: tall and long grass
for name, const in (("Route29", "ROUTE_29"), ("Route30", "ROUTE_30"), ("Route31", "ROUTE_31"), ("Route32", "ROUTE_32")):
    goto(const)
    label = next(l for l, c in pointers if c == const)
    b = blocks[label]
    step_off()
    spot = stand_on(name, TALL)
    check(f"{name}: tall grass under the player", spot is not None, spot)
    if spot is None:
        continue
    bad = []
    for tod in (MORN, DAY, NITE):
        period(tod)
        if gx.r8("wGrassRate") != b["gr"][tod]:
            bad.append((tod, "rate", gx.r8("wGrassRate"), b["gr"][tod]))
        for i in range(10):
            got = encounter(SLOT_CUM[i])
            lv, sp = b["g"][tod * 10 + i]
            if got != (True, lv, sp, sp):
                bad.append((tod, i, got, (lv, sp)))
    check(f"{name}: grass encounters at the three periods, slot by slot (level, species word, wCurPartySpecies = wEnemyMonSpecies2)", not bad, bad[:3])
    # bare ground on the same map: no encounter at the same random numbers
    period(DAY)
    floor = stand_on(name, (0x00,))
    got = encounter(SLOT_CUM[2]) if floor else None
    check(f"{name}: a bare-ground cell {floor}: no encounter", floor is not None and got[0] is False, got)
    # the rate: a roll at the rate fails, below it succeeds
    stand_on(name, TALL)
    rate = gx.r8("wGrassRate")
    check(f"{name}: the roll must be below the rate ({rate})", encounter(0, rate - 1)[0] and not encounter(0, rate)[0])

# repel keeps working in region 1 (a strong lead blocks the weak wild level)
goto("ROUTE_29")
step_off()
stand_on("Route29", TALL)
period(DAY)
gx.w8("wRepelRemainingSteps", 5)
gx.w8("hRandomAdd", 0)
gx.w8("hRandomSub", 0)
gx.w8("wPartyMon1Level", 100)
r = gx.call("TryDoWildEncounter")
check("Route 29: a REPEL with a level 100 lead: no encounter", r["A"] != 0, r["A"])
gx.w8("wRepelRemainingSteps", 0)

# surf: the tile under the player is water (the class of the tile says it)
goto("ROUTE_32")
step_off()
period(DAY)
tiles = gx.map_tiles()
water_tiles = sorted({tiles[c] for c, v in cls("Route32").items() if v == 0x29})
grass_tile = next(tiles[c] for c, v in cls("Route32").items() if v == 0x18)
b32 = blocks[next(l for l, c in pointers if c == "ROUTE_32")]
check("Route 32 has surf data and water tiles", b32["w"] and water_tiles, water_tiles)
bad = []
gx.w8("wWaterRate", 200)
for wt in water_tiles[:3]:
    wtile(wt)
    for i in range(10):
        lvs = []
        for roll, plus in ((0, 0), (100, 1), (200, 2), (230, 3), (250, 4)):
            queue[:] = [roll]
            got = encounter(SLOT_CUM[i])
            lv, sp = b32["w"][i]
            lvs.append(got[1] - lv)
            if got[0] is not True or got[2] != sp or got[3] != sp:
                bad.append((wt, i, got, (lv, sp)))
        if lvs != [0, 1, 2, 3, 4]:
            bad.append((wt, i, "levels", lvs))
check("Route 32: on a water tile the water table answers (10 slots), the level gets Crystal's +0..+4 (35 / 30 / 20 / 10 / 5 %)", not bad, bad[:3])
wtile(grass_tile)
queue[:] = [250]
got = encounter(SLOT_CUM[0])
check("Route 32: back on grass the grass table answers, no level bonus", got[0] and got[1] == blocks[next(l for l, c in pointers if c == "ROUTE_32")]["g"][DAY * 10][0], got)

# caves: anywhere but on ice
goto("UNION_CAVE_1F")
step_off()
period(DAY)
bu = blocks[next(l for l, c in pointers if c == "UNION_CAVE_1F")]
floor = stand_on("UnionCave1F", (0x00,))
bad = []
for tod in (MORN, DAY, NITE):
    period(tod)
    for i in range(10):
        lv, sp = bu["g"][tod * 10 + i]
        got = encounter(SLOT_CUM[i])
        if got != (True, lv, sp, sp):
            bad.append((tod, i, got, (lv, sp)))
check("Union Cave: an encounter on bare floor, three periods, ten slots", floor is not None and not bad, bad[:3])
goto("ICE_PATH_B1F") if False else None

goto("ILEX_FOREST")
step_off()
period(DAY)
bi = blocks[next(l for l, c in pointers if c == "ILEX_FOREST")]
floor = stand_on("IlexForest", (0x00,))
got = encounter(SLOT_CUM[0]) if floor else None
env = gx.call("GetR1Environment")["A"]
cave = env in (C("R1_ENV_CAVE"), C("R1_ENV_DUNGEON"))
check(f"Ilex Forest (environment {env}, a cave: Crystal's rule): an encounter on bare ground, the day table", floor is not None and cave
      and got == (True, bi["g"][DAY * 10][0], bi["g"][DAY * 10][1], bi["g"][DAY * 10][1]), got)
trees = stand_on("IlexForest", (0x15,))
queue[:] = []
got = encounter(SLOT_CUM[0]) if trees else None
check("Ilex Forest: a headbutt tree tile under the player is no grass, but the cave rule still holds", trees is not None and got[0] is True, got)

# ice: a cave map, but the ice class refuses
goto("ICE_PATH_B1F")
step_off()
period(DAY)
tiles = gx.map_tiles()
ice = [tiles[c] for c, v in cls("IcePathB1F").items() if v in (0x23, 0x2B)]
check("Ice Path B1F has ice tiles", bool(ice))
if ice:
    wtile(ice[0])
    got = encounter(SLOT_CUM[0])
    check("Ice Path: standing on ice: no encounter even in a cave", got[0] is False, got)
    wtile(tiles[next(c for c, v in cls("IcePathB1F").items() if v == 0x00)])
    got = encounter(SLOT_CUM[0])
    check("Ice Path: bare floor next to it: an encounter", got[0] is True, got)

# a town has no wild data: nothing (the rate is 0)
goto("CHERRYGROVE_CITY")
step_off()
period(DAY)
spot = stand_on("CherrygroveCity", TALL) or stand_on("CherrygroveCity", (0x00,))
got = encounter(SLOT_CUM[0])
check("Cherrygrove City: no wild data, no encounter", got[0] is False, got)

# ------------------------------------------------------------------------------------------------ fishing
groups, time_rows = W.crystal_fish()
attrs = re.findall(r"region1_map [^;\n]*?FISHGROUP_(\w+), \d+ ; (\w+)", (REPO / "data/maps/johto/r1_maps.inc").read_text())
GROUP_NAMES = ["SHORE", "OCEAN", "LAKE", "POND", "DRATINI", "QWILFISH_SWARM", "REMORAID_SWARM", "GYARADOS", "DRATINI_2", "WHIRL_ISLANDS",
               "QWILFISH", "REMORAID", "QWILFISH_NO_SWARM"]
map_of_group = {}
for g, const in attrs:
    if g != "NONE":
        map_of_group.setdefault(GROUP_NAMES.index(g), const)
check("every fishing group the maps name is one of Crystal's 13 (and 9 of them are named)", len(map_of_group) >= 9, sorted(map_of_group))
# GetR1MapAttr answers the group under test (the swarm groups are named by no map: the flags that pick them are not in GX yet)
rf, mem = gx.pb.register_file, gx.pb.memory
attr_bank, attr_addr = gx.sym["GetR1MapAttr"]
forced = {"group": 1}


def attr_hook(_):
    sp = rf.SP
    rf.PC = mem[sp] | mem[sp + 1] << 8
    rf.SP = sp + 2
    rf.A = forced["group"] | 0x30  # a roof nybble too: JohtoFish must mask it


gx.pb.hook_register(attr_bank, attr_addr, attr_hook, None)
bad = []
n = 0
for tod in (DAY, NITE):
    period(tod)
    for group in range(13):
        forced["group"] = group + 1
        chance, rods = groups[group]
        for rod in range(3):
            rolls_pick = sorted({0, 255} | {t for t, *_ in rods[rod]} | {t + 1 for t, *_ in rods[rod] if t < 255})
            for rb in (0, chance - 1, chance, 255):
                for rp in rolls_pick:
                    queue[:] = [rb, rp]
                    r = gx.call("JohtoFish", regs={"D": rod})
                    exp = W.fish_model(groups, time_rows, group, rod, tod, rb, rp)
                    n += 1
                    if exp[0] == "nobite":
                        got = (r["HL"] & 0xFF) == 0
                    else:
                        lvb, spl = r["D"], r["E"]
                        word = spl | (lvb >> 7) << 8
                        got = ((r["HL"] & 0xFF) == 1 and lvb & 0x7F == exp[2] and word == W.species(C, exp[1]))
                    if not got:
                        bad.append((group, rod, tod, rb, rp, exp, hex(r["HL"]), r["D"], r["E"]))
forced["group"] = 0
r = gx.call("JohtoFish", regs={"D": 1})
check("a map of FISHGROUP_NONE: 'nothing here' (2)", (r["HL"] & 0xFF) == 2, hex(r["HL"]))
gx.pb.hook_deregister(attr_bank, attr_addr)
check(f"JohtoFish: {n} draws over the 13 groups x 3 rods x 2 periods = Crystal's Fish (bite chance, table, time groups)", not bad and n > 1500, (n, bad[:3]))
# the rods end to end, on the shore of Route 32 (the water tile in front)
goto("ROUTE_32")
period(DAY)
gx.w8("wCurMap", C("ROUTE_32"))
group32 = GROUP_NAMES.index(next(g for g, c in attrs if c == "ROUTE_32"))
spot = None
tiles = gx.map_tiles()
for c, v in cls("Route32").items():
    if v == 0x29:
        for d, (dx, dy) in (("down", (0, 1)), ("up", (0, -1)), ("left", (-1, 0)), ("right", (1, 0))):
            n_ = (c[0] - dx, c[1] - dy)
            if gx._walk_grid().get(n_):
                spot = (n_, d, tiles[c])
                break
    if spot:
        break
check("Route 32 has a shore cell", spot is not None)
bad = []
for rod, item in ((0, "ItemUseOldRod"), (1, "ItemUseGoodRod"), (2, "ItemUseSuperRod")):
    for rb, rp in ((0, 0), (0, 255), (255, 0)):
        gx.w8("wTileInFrontOfPlayer", spot[2])
        gx.w8("wCurOpponent", 0)
        gx.w8("wCurOpponentHi", 0)
        gx.w8("wCurEnemyLevel", 0)
        queue[:] = [rb, rp]
        snap = {}

        def grab():  # at the instant the rod returns: a bite starts a battle at the next frame, so read and clear now
            snap["resp"] = gx.r8("wRodResponse")
            snap["word"] = gx.r8("wCurOpponent") | gx.r8("wCurOpponentHi") << 8
            snap["lvl"] = gx.r8("wCurEnemyLevel")
            gx.w8("wCurOpponent", 0)
            gx.w8("wCurOpponentHi", 0)

        gx.call(item, max_frames=1500, on_return=grab)
        gx.tick(4)
        assert not gx.in_battle()
        exp = W.fish_model(groups, time_rows, group32, rod, DAY, rb, rp)
        resp, word_now, lvl_now = snap["resp"], snap["word"], snap["lvl"]
        if exp[0] == "nobite":
            if resp != 0 or word_now:
                bad.append((item, rb, rp, "nobite", resp))
        else:
            if resp != 1 or word_now != W.species(C, exp[1]) or lvl_now != exp[2]:
                bad.append((item, rb, rp, exp, resp, word_now, lvl_now))
check("the old, good and super rod of Route 32 (ItemUse*Rod, RodResponse): a bite sets the opponent word and the level, no bite sets none", not bad, bad[:3])
gx.w8("wTileInFrontOfPlayer", tiles[next(c for c, v in cls("Route32").items() if v == 0x00)])
queue[:] = [0, 0]
resp_before = gx.call("IsNextTileShoreOrWater")
check("IsNextTileShoreOrWater in region 1: bare ground is not water (carry)", resp_before["F"] & 0x10)
gx.w8("wTileInFrontOfPlayer", spot[2])
check("IsNextTileShoreOrWater in region 1: a water tile (no carry)", not gx.call("IsNextTileShoreOrWater")["F"] & 0x10)

script()
gx.close()
print(("OK  " if ok else "FAIL ") + "Lot 14w wild encounters")
sys.exit(0 if ok else 1)
