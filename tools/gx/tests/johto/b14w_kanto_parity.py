"""Lot 14w: Kanto is unchanged on the DEBUG ROM (the release ROM is byte-identical, a test of b124_converter pins its SHA). One seeded session on the
debug build of the base commit (b5fd717a, `GX_W_BASE_DIR`, default /var/tmp/gx/14w/base: its pokered_debug.gbc and .sym) and one on this build give
the same log. `Random` is a seeded LCG (the calls from VBlank and the NPCs are no-ops). Logged:

  wild       LoadWildData of every Kanto map with wild data at the three periods (rate, the 20 bytes of each table, the 20 high bytes)
  encounter  TryDoWildEncounter on grass (a Route 1 tile) and on grass and water (Route 21) for every third random byte: result, level, species
  fishing    ReadSuperRodData of every map of the table (40 draws each), RodResponse of four bites, the three rods end to end on a Kanto shore
  water      IsNextTileShoreOrWater for every tileset x the tiles $14, $32, $48, $00
  fieldmoves GetMonFieldMoves for mons that know CUT / SURF / STRENGTH / FLASH / DIG / HEADBUTT / TACKLE (a Kanto mon never lists a Johto move)
Skipped (exit 0) when the base build is missing.  usage: b14w_kanto_parity.py"""
import os
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2]))
from harness import GX, REPO  # noqa: E402
import wild_data  # noqa: E402

BASE = pathlib.Path(os.environ.get("GX_W_BASE_DIR", "/var/tmp/gx/14w/base"))
if not (BASE / "pokered_debug.gbc").exists():
    print(f"SKIP: no base debug build at {BASE}")
    sys.exit(0)


def session(which):
    g = GX(f"b14w_kanto_{which}", rom_dir=BASE if which == "base" else REPO, feature="johto-wild", video=False)
    g.boot_debug()
    g.encounters = False
    C = g.const
    rf, mem = g.pb.register_file, g.pb.memory
    timing = g.timing_random_caller()
    HADD, HSUB = g.addr("hRandomAdd"), g.addr("hRandomSub")
    state = {"x": 0x2468ACE, "n": 0}

    def rnd_hook(_):
        sp = rf.SP
        ret = mem[sp] | mem[sp + 1] << 8
        rf.PC = ret
        rf.SP = sp + 2
        if timing(ret):
            return
        state["x"] = (state["x"] * 1103515245 + 12345) & 0x7FFFFFFF
        v = state["x"] >> 13
        mem[HADD], mem[HSUB], rf.A = v & 0xFF, (v >> 8) & 0xFF, v & 0xFF
        state["n"] += 1

    bank, addr = g.sym["Random"]
    g.pb.hook_register(bank, addr, rnd_hook, None)

    def blk(a, n):
        base = g.addr(a)
        return bytes(g.mem(base + i) for i in range(n)).hex()

    log = []
    maps = wild_data.wild_maps()
    here = g.cur_map()
    for hour, tod in zip((7, 12, 22), (0, 1, 2)):
        g.set_rtc(0, hour, 0)
        g.tick(8)
        with g.stub("OverworldLoopDelay"), g.stub("RunMapScript"):
            for const in sorted(maps):
                if not (maps[const]["grass"] or maps[const]["water_rate"]):
                    continue
                g.w8("wCurMap", C(const))
                g.call("LoadWildData")
                log.append(["wild", const, tod, blk("wGrassRate", 1), blk("wGrassMons", 20), blk("wGrassMonsHi", 10), blk("wWaterRate", 1),
                            blk("wWaterMons", 20), blk("wWaterMonsHi", 10)])
            g.w8("wCurMap", here)
    for name, mp, water in (("route1", here, False), ("route21", C("ROUTE_21"), False), ("route21-surf", C("ROUTE_21"), True)):
        g.set_rtc(0, 12, 0)
        g.tick(8)
        with g.stub("OverworldLoopDelay"), g.stub("RunMapScript"):
            g.w8("wCurMap", mp)
            g.call("LoadWildData")
            g.w8("wCurMap", here)
        g.w8("wGrassRate", 200)
        g.w8("wWaterRate", 200)
        out = []
        for sub in range(0, 256, 3):
            g.w8("wMovementFlags", 0)
            g.w8("wRepelRemainingSteps", 0)
            g.w8("hRandomAdd", 0)
            g.w8("hRandomSub", sub)
            t = 0x14 if water else g.r8("wGrassTile")
            g.w8("wTileMap", t, 8 + 9 * 20)
            g.w8("wTileMap", t, 9 + 9 * 20)
            r = g.call("TryDoWildEncounter")
            out.append([r["A"], g.r8("wCurEnemyLevel"), g.r8("wCurPartySpecies"), g.r8("wCurPartySpeciesHi"), g.r8("wEnemyMonSpecies2")])
        assert sum(1 for e in out if e[0] == 0) > 20, (name, "too few encounters")
        log.append(["encounter", name, out])
    # fishing
    src = (REPO / "data/wild/super_rod.asm").read_text()
    rod_maps = sorted(set(re.findall(r"dbw (\w+),\s*\.Group\d+", src)))
    rods = []
    with g.stub("OverworldLoopDelay"), g.stub("RunMapScript"):
        for const in rod_maps:
            if C(const) == 0:
                continue
            g.w8("wCurMap", C(const))
            rods.append([const, [[r["E"], r["B"], r["C"]] for r in (g.call("ReadSuperRodData") for _ in range(40))]])
        g.w8("wCurMap", here)
    log.append(["superrod", rods, state["n"]])
    bites = []
    for lv, sp in ((5, "MAGIKARP"), (15, "TENTACOOL"), (23, "POLIWHIRL"), (10, "GOLDEEN")):
        g.w8("wCurOpponent", 0)
        g.w8("wCurEnemyLevel", 0)
        with g.stub("FishingAnim"):
            g.call("RodResponse", regs={"A": 1, "B": lv, "C": C(sp)}, max_frames=3000)
        bites.append([g.r8("wCurEnemyLevel"), g.r8("wCurOpponent")])
        g.w8("wCurOpponent", 0)
    log.append(["rodresponse", bites])
    items = []
    g.w8("wCurMapTileset", 0)
    for item in ("ItemUseOldRod", "ItemUseGoodRod", "ItemUseSuperRod") * 6:
        g.w8("wTileInFrontOfPlayer", 0x14)
        g.w8("wCurOpponent", 0)
        g.w8("wCurEnemyLevel", 0)
        snap = {}

        def grab():
            snap["v"] = [g.r8("wRodResponse"), g.r8("wCurOpponent"), g.r8("wCurEnemyLevel")]
            g.w8("wCurOpponent", 0)

        with g.stub("FishingAnim"):
            g.call(item, max_frames=1500, on_return=grab)
        g.tick(4)
        items.append([item, snap.get("v"), state["n"]])
    log.append(["rods", items])
    # water tiles
    water = []
    saved = g.r8("wCurMapTileset")
    for ts in range(0, 24):
        for tile in (0x14, 0x32, 0x48, 0x00):
            g.w8("wCurMapTileset", ts)
            g.w8("wTileInFrontOfPlayer", tile)
            water.append([ts, tile, g.call("IsNextTileShoreOrWater")["F"] & 0x10])
    g.w8("wCurMapTileset", saved)
    log.append(["water", water])
    # the field moves of the party menu
    MON_MOVES = g.addr("wPartyMon1Moves")
    fm = []
    sets = (("CUT", "SURF", "STRENGTH", "FLASH"), ("DIG", "HEADBUTT", "TACKLE", "CUT"), ("TACKLE",), ("SURF", "TELEPORT", "SOFTBOILED", "FLY"),
            ("HEADBUTT",), ("ROCK_SMASH", "CUT"))
    for moves in sets:
        for i in range(4):
            m = C(moves[i]) if i < len(moves) else 0
            g.set_mem(MON_MOVES + i, m & 0xFF)
        mb = MON_MOVES + C("MON_BALL") - C("MON_MOVES")
        hi = 0
        for i, name in enumerate(moves):
            hi |= (C(name) >> 8) << (4 + i)
        g.set_mem(mb, (g.mem(mb) & 0x0F) | hi)
        for i in range(6):
            g.w8("wFieldMoves", 0, i)
        g.w8("wNumFieldMoves", 0)
        g.w8("wFieldMovesLeftmostXCoord", 12)
        g.w8("wWhichPokemon", 0)
        g.call("GetMonFieldMoves")
        fm.append([moves, [g.r8("wFieldMoves", i) for i in range(4)], g.r8("wNumFieldMoves"), g.r8("wFieldMovesLeftmostXCoord")])
    log.append(["fieldmoves", fm])
    g.close()
    return log


a = session("base")
b = session("new")
ok = a == b
diff = [(x[0], x[1] if len(x) > 1 else None) for x, y in zip(a, b) if x != y][:4]
kinds = sorted({e[0] for e in a})
print(("OK  " if ok else "FAIL") + f" Kanto parity on the debug ROM: the two logs are equal ({len(a)} entries: {kinds})" + ("" if ok else f" first differences: {diff} (lengths {len(a)}, {len(b)})"))
sys.exit(0 if ok else 1)
