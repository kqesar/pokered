"""11.4 (f), Kanto parity of wild data, fishing, generated trainers, gifts, trades and the Hall of Fame: one seeded session on the RELEASE ROM of
the build before this sub-step (lot11-int without (f): after (g) merged, build 59ce3f80; `GX_BASE_DIR`, default /var/tmp/gx/114f/base: pokered.gbc and its .sym) and on this one gives the same
log. `Random` is a seeded LCG (the call from VBlank is a no-op). Both sessions run in parallel from the same v5 fixture. Logged:

  wild       LoadWildData of every map with wild data at the three periods (the rate and the 20 bytes of each table), then TryDoWildEncounter on
             Route 1 (grass) and Route 21 (grass and surf) for every random byte: encounter, level, species
  fishing    ReadSuperRodData on every map of the table, seeded, many draws; RodResponse of a bite: the level and the opponent it requests
  random     the post-game random trainer (ReadTrainer, RANDOM_TRAINER_NO) at 12 party levels and the mirror match: the whole enemy party
  gifts      GivePokemon of a Kanto species to the party and, with a full party, to the box: the structs
  trades     the NPC trade table decoded (the 14-byte entries of the base, the 16-byte ones here), and two real trades (NIDORINO for NIDORINA, and
             SPEAROW for FARFETCHD that arrives holding a stick): the party, the nicknames, the owner, the flags
  hall       a Hall of Fame induction of a Kanto party: wHallOfFame, the screens (tile map, picture, types), wNumHoFTeams, then SAUVER, a power
             cycle and the League PC: the screens again
  old        the SAVE written by the BASE build (a Hall of Fame team in SRAM) is opened by THIS build's League PC: the same team, the same screens
Skipped (exit 0) when the base build is missing.  usage: b114f_kanto_parity.py"""
import hashlib
import json
import os
import subprocess
import sys
import pathlib

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2]))
sys.path.insert(0, str(HERE.parents[1] / "happiness"))
BASE = pathlib.Path(os.environ.get("GX_BASE_DIR", "/var/tmp/gx/114f/base"))
FIXTURE = HERE.parents[1] / "save-compat/fixtures/v5_gx100_base"


def session(which, out, hof_sav=None):
    from harness import GX, PROMPT, REPO
    import evolution_tools as E
    import wild_data
    rom_dir = BASE if which in ("base",) else REPO
    sav = hof_sav if which == "oldhof" else f"{FIXTURE}.sav"
    g = GX(f"b114f_{which}", debug=False, rom_dir=rom_dir, sav=sav, rtc=f"{FIXTURE}.rtc", feature="species16", video=False)
    g.encounters = False
    C = g.const
    log = []
    state = {"x": 0x2468ACE, "n": 0}
    rf, mem = g.pb.register_file, g.pb.memory
    timing_call = g.timing_random_caller()
    HADD, HSUB = g.addr("hRandomAdd"), g.addr("hRandomSub")
    S = 44

    def rnd_hook(_):
        sp = rf.SP
        ret = mem[sp] | mem[sp + 1] << 8
        rf.PC = ret
        rf.SP = sp + 2
        if timing_call(ret):
            return
        state["x"] = (state["x"] * 1103515245 + 12345) & 0x7FFFFFFF
        v = state["x"] >> 13
        mem[HADD], mem[HSUB], rf.A = v & 0xFF, (v >> 8) & 0xFF, v & 0xFF
        state["n"] += 1

    def blk(a, n):
        base = g.addr(a)
        return bytes(g.mem(base + i) for i in range(n)).hex()

    def party_dump():
        return blk("wPartyCount", 1) + blk("wPartySpecies", 8) + blk("wPartyMons", 6 * S) + blk("wPartyMonOT", 66) + blk("wPartyMonNicks", 66)

    shots = []

    def on_info(_):
        pic = bytes(g.mem(0x9000 + k) for k in range(49 * 16))
        shots.append([g.r8("wHoFMonSpecies"), g.r8("wHoFMonLevel"), hashlib.md5(pic).hexdigest(),
                      bytes(g.mem(g.addr("wTileMap") + k) for k in range(360)).hex()])

    def install():
        bank, addr = g.sym["HoFDisplayMonInfo"]
        g.pb.hook_register(bank, addr, on_info, None)
        g.pb.hook_register(0, g.sym["Random"][1], rnd_hook, None)

    def drive(label, max_ticks=16000):
        done = g.call_async(label)
        for _ in range(max_ticks):
            if done():
                return True
            if g.hits[PROMPT] > g._prompts_done:
                g.tick(6)
                g.press("a", after=0)
            g.tick()
        raise TimeoutError(label)

    assert g.continue_game()
    g.settle(stable=20)
    install()
    g.watch("DisplayPartyMenu", "DisplayTwoOptionMenu", "HandleMenuInput")

    if which == "oldhof":
        # the base build's save: the League PC of this build shows the team that build inducted
        g.w8("wNumHoFTeams", g.r8("wNumHoFTeams"))
        shots.clear()
        drive("PKMNLeaguePC")
        log.append(["league", g.r8("wNumHoFTeams"), shots])
        g.close()
        pathlib.Path(out).write_text(json.dumps({"log": log}))
        print(which, "league screens", len(shots))
        return

    # ---------------------------------------------------------------- wild data
    maps = wild_data.wild_maps()
    region_map = g.cur_map()
    tods = (C("MORN_F"), C("DAY_F"), C("NITE_F"))
    for hour, tod in zip((7, 12, 22), tods):
        g.set_rtc(0, hour, 0)
        g.tick(8)  # (the period follows the clock: the overworld loop reloads the grass of the map at every period change)
        with g.stub("OverworldLoopDelay"), g.stub("RunMapScript"):
            for const in sorted(maps):
                if not (maps[const]["grass"] or maps[const]["water_rate"]):
                    continue  # (a map with no wild data is the same NothingWildMons)
                g.w8("wCurMap", C(const))
                try:
                    g.call("LoadWildData")
                except TimeoutError:
                    sp = rf.SP
                    print("TIMEOUT", const, "stack", [hex(mem[sp + 2 * k] | mem[sp + 2 * k + 1] << 8) for k in range(8)], "bank", g.r8("hLoadedROMBank"), flush=True)
                    raise
                log.append(["wild", const, tod, blk("wGrassRate", 1), blk("wGrassMons", 20), blk("wWaterRate", 1), blk("wWaterMons", 20)])
            g.w8("wCurMap", region_map)
    route1 = g.cur_map()  # (where the player stands: the grass is written into the tile map, TryDoWildEncounter reads those two tiles)
    for name, mp, water in (("route1", route1, False), ("route21", C("ROUTE_21"), False), ("route21-surf", C("ROUTE_21"), True)):
        g.set_rtc(0, 12, 0)
        g.tick(8)
        with g.stub("OverworldLoopDelay"), g.stub("RunMapScript"):
            g.w8("wCurMap", mp)
            g.call("LoadWildData")
            g.w8("wCurMap", route1)
        g.w8("wGrassRate", 200)
        g.w8("wWaterRate", 200)
        out_enc = []
        for sub in range(0, 256, 3):
            g.w8("wRepelRemainingSteps", 0)
            g.w8("hRandomAdd", 0)
            g.w8("hRandomSub", sub)
            t = 0x14 if water else g.r8("wGrassTile")
            g.w8("wTileMap", t, 8 + 9 * 20)
            g.w8("wTileMap", t, 9 + 9 * 20)
            r = g.call("TryDoWildEncounter")
            out_enc.append([r["F"] & 0x80, g.r8("wCurEnemyLevel"), g.r8("wCurPartySpecies"), g.r8("wEnemyMonSpecies2")])
        assert sum(1 for e in out_enc if e[0]) > 20, (name, "too few encounters: the test would compare nothing")
        log.append(["encounter", name, out_enc])

    # ---------------------------------------------------------------- fishing
    rod = []
    src = (REPO / "data/wild/super_rod.asm").read_text()
    import re
    rod_maps = sorted(set(re.findall(r"dbw (\w+),\s*\.Group\d+", src)))
    with g.stub("OverworldLoopDelay"), g.stub("RunMapScript"):
        for const in rod_maps:
            if C(const) == 0:
                continue
            g.w8("wCurMap", C(const))
            res = []
            for _ in range(40):
                r = g.call("ReadSuperRodData")
                res.append([r["E"], r["B"], r["C"]])
            rod.append([const, res])
        g.w8("wCurMap", route1)
    log.append(["superrod", rod, state["n"]])
    bites = []
    for lv, sp in ((5, "MAGIKARP"), (15, "TENTACOOL"), (23, "POLIWHIRL"), (10, "GOLDEEN")):
        g.w8("wCurOpponent", 0)
        g.w8("wCurEnemyLevel", 0)
        with g.stub("FishingAnim"):
            g.call("RodResponse", regs={"A": 1, "B": lv, "C": C(sp)}, max_frames=3000)
        bites.append([g.r8("wCurEnemyLevel"), g.r8("wCurOpponent")])
        g.w8("wCurOpponent", 0)
    log.append(["rodresponse", bites])

    # ---------------------------------------------------------------- random trainers and the mirror match
    for k in range(12):
        lv = 8 + 7 * k
        E.make_mon(g, 0, "PIKACHU", min(lv, 100), 0, ["TACKLE"])
        g.w8("wTrainerNo", C("RANDOM_TRAINER_NO"))
        g.w8("wTrainerClass", C("YOUNGSTER"))
        g.call("ReadTrainer")
        log.append(["random", k, blk("wEnemyPartyCount", 1) + blk("wEnemyPartySpecies", 8) + blk("wEnemyMons", 6 * S), blk("wAmountMoneyWon", 3), state["n"]])
    g.w8("wTrainerNo", C("MIRROR_TRAINER_NO"))
    g.call("ReadTrainer")
    log.append(["mirror", blk("wEnemyPartyCount", 1) + blk("wEnemyPartySpecies", 8) + blk("wEnemyMons", 6 * S)])

    # ---------------------------------------------------------------- gifts
    def run_call(label, regs, max_ticks=3600):
        done = g.call_async(label, regs)
        for _ in range(max_ticks):
            if done():
                return done.result
            if g.on_screen("surnom") and g.on_screen("OUI") and g.on_screen("NON"):
                g.tick(10)
                g.press("down", after=6)
                g.press("a", after=20)
                continue
            if g.hits[PROMPT] > g._prompts_done:
                g.tick(6)
                g.press("a", after=0)
            g.tick()
        raise TimeoutError(label)

    g.w8("wPartyCount", 2)
    g.w8("wPartySpecies", 0xFF, 2)
    r = run_call("GivePokemon", {"B": C("EEVEE"), "C": 25})
    log.append(["gift-party", r["F"] & 0x10, party_dump(), state["n"]])
    g.w8("wPartyCount", 6)
    g.w8("wPartySpecies", 0xFF, 6)
    box = g.r8("wBoxCount")
    r = run_call("GivePokemon", {"B": C("LAPRAS"), "C": 15})
    log.append(["gift-box", r["F"] & 0x10, g.r8("wBoxCount") - box, blk("wBoxMons", 33 * 2), state["n"]])
    g.w8("wPartyCount", 4)
    g.settle(stable=20, button="b")

    # ---------------------------------------------------------------- trades
    bank, addr = g.sym["TradeMons"]
    rom = g.rom_path.read_bytes()
    off = bank * 0x4000 + (addr - 0x4000 if bank else addr)
    table = []
    for k in range(C("NUM_NPC_TRADES")):
        if which == "base":
            e = rom[off + 14 * k: off + 14 * k + 14]
            table.append([e[0], 0, e[1], 0, e[2], e[3:].hex()])
        else:
            e = rom[off + 16 * k: off + 16 * k + 16]
            table.append([e[0], e[1], e[2], e[3], e[4], e[5:].hex()])
    log.append(["trade-table", table])

    def do_trade(which_trade, slot):
        g.w8("wWhichTrade", which_trade)
        done = g.call_async("DoInGameTradeDialogue")
        yn, pm = g.hits["DisplayTwoOptionMenu"], g.hits["DisplayPartyMenu"]
        picked = False
        for _ in range(14000):
            if done():
                break
            g.tick()
            if g.hits["DisplayTwoOptionMenu"] > yn:
                yn = g.hits["DisplayTwoOptionMenu"]
                g.tick(30)
                g.press("a", after=10)
            elif g.hits["DisplayPartyMenu"] > pm and not picked:
                picked = True
                g.until_called("HandleMenuInput", None, max_frames=120)
                g.tick(20)
                g.menu_select(slot)
                g.press("a", after=10)
            elif g.hits[PROMPT] > g._prompts_done:
                g.tick(6)
                g.press("a", after=0)
        assert done() and picked

    g.w8("wCompletedInGameTradeFlags", 0)
    g.w8("wCompletedInGameTradeFlags", 0, 1)
    for tr, give, level in ((0, "NIDORINO", 17), (4, "SPEAROW", 12)):
        g.w8("wPartyCount", 3)
        g.w8("wPartySpecies", 0xFF, 3)
        E.make_mon(g, 1, give, level, 0, ["TACKLE"])
        do_trade(tr, 1)
        g.settle(stable=20, button="b")
        log.append(["trade", tr, party_dump(), blk("wCompletedInGameTradeFlags", 2), state["n"]])
        g.w8("wCompletedInGameTradeFlags", 0)
        g.w8("wCompletedInGameTradeFlags", 0, 1)

    # ---------------------------------------------------------------- Hall of Fame, the League PC after a power cycle
    g.w8("wPartyCount", 3)
    g.w8("wPartySpecies", 0xFF, 3)
    for slot, (sp, lv) in enumerate((("CHARIZARD", 55), ("PIKACHU", 40), ("SNORLAX", 48))):
        E.make_mon(g, slot, sp, lv, 0, ["TACKLE"])
        for k, byte in enumerate(E._name_bytes(sp)):
            g.w8("wPartyMonNicks", byte, 11 * slot + k)
    g.w8("wNumHoFTeams", 0)
    shots.clear()
    # wHallOfFame ($cc54) is scratch shared with the overworld map buffer: once the scene is over, the map's blocks (whose layout differs
    # between the two builds) overwrite part of it. The team is compared as SaveHallOfFameTeams copies it to the SRAM, while it is intact.
    team_at_save = []
    sb, sa = g.sym["SaveHallOfFameTeams"]
    g.pb.hook_register(sb, sa, lambda _: team_at_save.append(blk("wHallOfFame", 96)), None)
    drive("AnimateHallOfFame")
    assert len(team_at_save) == 1, team_at_save
    log.append(["hof-induct", team_at_save[0], shots[:], g.r8("wNumHoFTeams")])
    g.settle(stable=30)
    g.call("SaveGameData", max_frames=3000)  # (the write SAUVER ends with; the menu is not what is tested)
    g.reboot()
    g.boot_main_menu()
    assert g.continue_game()
    install()
    g.watch("DisplayPartyMenu", "DisplayTwoOptionMenu", "HandleMenuInput")
    shots.clear()
    drive("PKMNLeaguePC")
    log.append(["hof-league", g.r8("wNumHoFTeams"), shots[:]])
    if which == "base":  # the save with a Hall of Fame team in it, for the `oldhof` session below
        g.stop_save(str(pathlib.Path(out).with_suffix(".sav")))
    g.close()
    pathlib.Path(out).write_text(json.dumps({"log": log}))
    print(which, "entries", len(log), "rng calls", state["n"])


if len(sys.argv) > 1 and sys.argv[1] == "run":
    session(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)
    sys.exit(0)

if not (BASE / "pokered.gbc").exists():
    print(f"SKIP: no base release build in {BASE}")
    sys.exit(0)
work = pathlib.Path(os.environ.get("GX_WORKDIR", "/tmp"))
outs = {w: work / f"b114f_{w}.json" for w in ("base", "branch")}
procs = {w: subprocess.Popen([sys.executable, str(HERE), "run", w, str(outs[w])]) for w in outs}
rc = {w: p.wait() for w, p in procs.items()}
if any(rc.values()):
    print(f"FAIL a session failed: {rc}")
    sys.exit(1)
da, db = (json.loads(outs[w].read_text())["log"] for w in ("base", "branch"))
bad = [i for i, (x, y) in enumerate(zip(da, db)) if x != y]
ok = len(da) == len(db) and not bad
kinds = {}
for e in da:
    kinds[e[0]] = kinds.get(e[0], 0) + 1
print(("OK  " if ok else "FAIL") + f" Kanto parity of wild data, fishing, random trainers, gifts, trades and the Hall of Fame: the two logs are equal ({len(da)} entries: {kinds})"
      + ("" if not bad else f": first difference at {bad[0]} ({da[bad[0]][0]}): {str(da[bad[0]])[:300]} / {str(db[bad[0]])[:300]}"))
# the old save: the base build's Hall of Fame (its .sav after the induction) opened by this build
sav = outs["base"].with_suffix(".sav")
ok2 = True
if sav.exists():
    out_old = work / "b114f_oldhof.json"
    rc = subprocess.call([sys.executable, str(HERE), "run", "oldhof", str(out_old), str(sav)])
    if rc:
        print("FAIL the old-save session failed")
        sys.exit(1)
    old = json.loads(out_old.read_text())["log"][0]
    league = [e for e in da if e[0] == "hof-league"][0]
    ok2 = old[1] == league[1] and old[2] == league[2] and len(old[2]) == 3
    print(("OK  " if ok2 else "FAIL") + f" the save written by the base build (a Hall of Fame team) is shown by this build's League PC exactly as the base showed it ({len(old[2])} screens)")
else:
    print("FAIL no .sav of the base session")
    ok2 = False
sys.exit(0 if ok and ok2 else 1)
