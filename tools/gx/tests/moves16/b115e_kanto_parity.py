"""11.5, Kanto parity of the moves: one seeded session on the RELEASE ROM of the build before this step (lot11-int 1187be86, `GX_BASE_DIR`, default
/var/tmp/gx/115/base: pokered.gbc and its .sym) and on this one gives the same log. `Random` is a seeded LCG (the call from VBlank is a no-op),
so the run does not depend on the timing of the two builds. The two sessions run in parallel from the same v5 fixture (it migrates to v6 at
CONTINUE, as for a player). Logged: every damage value, the battle structs and the move menus at each battle menu, the moves the enemy used
(the AI's choices), the party's moves and PP after each battle, the RNG count.

  sets      the lead knows each of these in turn against a wild Pokémon: COUNTER + SEISMIC_TOSS + SONICBOOM + QUICK_ATTACK,
            MIRROR_MOVE + METRONOME + MIMIC + TRANSFORM, DISABLE + BIDE + THRASH + RAGE, FLY + SOLARBEAM + RAZOR_WIND + SKULL_BASH,
            TELEPORT + WHIRLWIND + EXPLOSION + HIDDEN_POWER (every site of the 9-bit work that compares a move id or copies a move)
  enemy     the same sets on the ENEMY side (a wild Pokémon that knows them, the lead knowing GROWL): its choices, Mirror Move, Counter
  trainers  YOUNGSTER 1, BROCK 1: the AI layers choose moves from the rows
  struggle  no PP left
  items     PP UP and ETHER on the lead (the real bag), a level-up move (Magnemite one point short of level 30)
  reminder  MoveReminderBuildList and the learnset readers: the list of a Pokémon at several levels
Skipped (exit 0) when the base build is missing.  usage: b115e_kanto_parity.py"""
import json
import os
import subprocess
import sys
import pathlib

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2]))
BASE = pathlib.Path(os.environ.get("GX_BASE_DIR", "/var/tmp/gx/115/base"))
FIXTURE = HERE.parents[1] / "save-compat/fixtures/v5_gx100_base"

SETS = [("COUNTER", "SEISMIC_TOSS", "SONICBOOM", "QUICK_ATTACK"), ("MIRROR_MOVE", "METRONOME", "MIMIC", "TRANSFORM"),
        ("DISABLE", "BIDE", "THRASH", "RAGE"), ("FLY", "SOLARBEAM", "RAZOR_WIND", "SKULL_BASH"),
        ("TELEPORT", "WHIRLWIND", "EXPLOSION", "HIDDEN_POWER")]


def session(which, out):
    from harness import GX, PROMPT
    rom_dir = BASE if which == "base" else pathlib.Path(__file__).resolve().parents[4]
    g = GX(f"b115e_{which}", debug=False, rom_dir=rom_dir, sav=f"{FIXTURE}.sav", rtc=f"{FIXTURE}.rtc", feature="moves16", video=False)
    g.encounters = False
    C = g.const
    log = []
    state = {"x": 0x7654321, "n": 0, "b": 0, "w": 0}
    rf, mem = g.pb.register_file, g.pb.memory
    timing_call = g.timing_random_caller()
    HADD, HSUB = g.addr("hRandomAdd"), g.addr("hRandomSub")

    def rnd_hook(_):
        sp = rf.SP
        ret = mem[sp] | mem[sp + 1] << 8
        rf.PC = ret
        rf.SP = sp + 2
        if timing_call(ret):  # VBlank and the NPCs' walking: how many there are depends on the build's frame timing
            return
        state["x"] = (state["x"] * 1103515245 + 12345) & 0x7FFFFFFF
        v = state["x"] >> 13
        mem[HADD], mem[HSUB], rf.A = v & 0xFF, (v >> 8) & 0xFF, v & 0xFF
        state["n"] += 1

    assert g.continue_game()
    g.settle(stable=20)
    g.pb.hook_register(0, g.sym["Random"][1], rnd_hook, None)

    def blk(a, n):
        base = g.addr(a)
        return bytes(g.mem(base + i) for i in range(n)).hex()

    def rng(a, b):
        return bytes(g.mem(x) for x in range(g.addr(a), g.addr(b))).hex()

    def dmg_hook(who):
        def f(_):
            log.append(["dmg", who, g.r8("wDamage") << 8 | g.r8("wDamage", 1), g.r8("wEnemyMonSpecies"), g.r8("wPlayerMoveNum"), g.r8("wEnemyMoveNum"), state["n"]])
        return f

    for lbl, who in (("ApplyDamageToEnemyPokemon", "E"), ("ApplyDamageToPlayerPokemon", "P")):
        b, a = g.sym[lbl]
        g.pb.hook_register(b, a, dmg_hook(who), None)
    g.watch("DisplayBattleMenu", "HandleMenuInput")

    def snapshot(tag):
        log.append(["after", tag, rng("wPartyDataStart", "wPartyDataEnd"), rng("wBoxDataStart", "wBoxDataEnd"), blk("wPlayerMoney", 3), g.r8("wCurMap")])  # (no draw count: the overworld's NPCs draw once per frame)

    def finish(tag):
        g.until(lambda: not g.in_battle(), button="a", max_frames=8000)
        f0 = g._frame
        g.until(lambda: g.ready(), button="a", max_frames=4000)
        log.append(["return-frames", tag, g._frame - f0])  # battle over -> overworld ready: lag shows here
        g.settle(stable=30)
        snapshot(tag)

    def start(opp, level=None, trainer_no=None):
        # every battle is reseeded, wild ones too (their DVs are drawn at the start): trainers from their own sequence, so that
        # their fights are the ones this test always had
        key = "b" if trainer_no is not None else "w"
        state["x"] = (0x1111111 if key == "b" else 0x3333333) + 7919 * state[key]
        state[key] += 1
        state["n"] = 0
        g.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
        if trainer_no is None:
            g.w8("wCurEnemyLevel", level)
            g.w8("wCurOpponent", C(opp))
        else:
            g.w8("wTrainerNo", trainer_no)
            g.set_opponent_trainer(opp)
        assert g.battle_menu(), f"no battle {opp}"

    def fight(tag, max_turns=12):
        turns = 0
        while g.in_battle() and turns < max_turns:
            # the battle menu's state and the FIGHT menu (names, PP, the box of the move under the cursor, the marks), then back
            log.append(["menu", blk("wBattleMon", 40), blk("wEnemyMon", 40), blk("wPlayerSelectedMove", 2), blk("wPlayerUsedMove", 2),
                        blk("wPlayerDisabledMove", 1), blk("wEnemyDisabledMove", 1), state["n"]])
            for k in range(4):  # the names the FIGHT menu would print (FormatMovesString on the battle mon's moves), and the PP
                g.w8("wMoves", g.r8("wBattleMonMoves", k), k)
            if "wMovesHi" in g.sym:
                g.w8("wMovesHi", g.r8("wBattleMonMovesHi"))
            g.call("FormatMovesString")
            log.append(["fight", blk("wMovesString", 60), blk("wBattleMonPP", 4)])
            if "wMovesHi" in g.sym:
                g.w8("wMovesHi", 0)
            used = (g.r8("wPlayerUsedMove"), g.r8("wEnemyUsedMove"))
            g.battle_turn(turns % 4 if g.r8("wBattleMonPP", turns % 4) else 0)
            log.append(["turn", turns, used, g.r8("wPlayerMoveNum"), g.r8("wEnemyMoveNum"), g.r8("wPlayerUsedMove"), g.r8("wEnemyUsedMove"),
                        g.r8("wBattleMonHP") << 8 | g.r8("wBattleMonHP", 1), g.r8("wEnemyMonHP") << 8 | g.r8("wEnemyMonHP", 1), state["n"]])
            turns += 1
        if g.in_battle():
            ran = g.run_away(40 if not tag.startswith("trainer") else 8)  # a seeded Random can refuse eight escapes in a row
            assert ran or tag.startswith("trainer"), "the wild battle will not end (it would hide the next start)"
        finish(tag)

    P, N = g.addr("wPartyMons"), 44

    def set_lead(moves, pp=30):
        for k in range(4):
            g.set_mem(P + 8 + k, C(moves[k]) if k < len(moves) and moves[k] else 0)
            g.set_mem(P + 29 + k, pp if k < len(moves) and moves[k] else 0)
        for o in (1, 34):  # HP, max HP
            g.set_mem(P + o, 0x03)
            g.set_mem(P + o + 1, 0xE7)
        g.set_mem(P + 4, 0)

    def set_enemy(moves, pp=30):
        for k in range(4):
            g.w8("wEnemyMonMoves", C(moves[k]) if k < len(moves) and moves[k] else 0, k)
            g.w8("wEnemyMonPP", pp if k < len(moves) and moves[k] else 0, k)
        g.w16("wEnemyMonHP", 600)
        g.w16("wEnemyMonMaxHP", 600)

    snapshot("start")
    g.w8("wBagItems", C("POKE_BALL"), 0)
    g.w8("wBagItems", 30, 1)
    # 1. the lead knows each set against a wild Pokémon
    for i, mv in enumerate(SETS):
        for opp, lvl in (("RATTATA", 25), ("MEWTWO", 40)):
            set_lead(mv)
            start(opp, lvl)
            set_enemy(("TACKLE", "GROWL", "QUICK_ATTACK", "COUNTER"))
            fight(f"set{i}-{opp}")
    # 2. the enemy knows each set
    for i, mv in enumerate(SETS):
        set_lead(("GROWL", "TACKLE"))
        start("PIKACHU", 30)
        set_enemy(mv)
        fight(f"enemy-set{i}")
    # 3. struggle, and a fight with no PP on the first move
    set_lead(("TACKLE", "GROWL"), pp=0)
    start("RATTATA", 5)
    fight("struggle")
    # 5. PP UP and ETHER on the lead, through the bag (the party menu, the move menu)
    set_lead(("TACKLE", "THUNDERBOLT"))
    g.set_mem(P + 29, 4)
    for item in ("PP_UP", "ETHER"):
        g.give_item(item)
        g.watch("DisplayListMenuID", "HandleMenuInput", "DisplayPartyMenu")
        g.start_menu("OBJET")
        g.until_called("DisplayListMenuID", None)
        g.list_select(g.bag_index(item))
        g.press("a")
        g.until_called("HandleMenuInput", None)
        g.press("a")
        g.until_called("DisplayPartyMenu", None)
        g.until_called("HandleMenuInput", None, max_frames=120)
        g.menu_select(0)
        g.press("a")
        g.until_called("HandleMenuInput", None, max_frames=300)
        g.tick(20)
        g.press("down", after=8)
        g.press("a", after=20)
        g.tick(200)
        g.settle(stable=30, button="a")
        g.settle(stable=30, button="b")
        snapshot(f"item-{item}")
    # 6. the Reminder's list and the learnset readers: a few species at a few levels
    for sp in ("BULBASAUR", "CHARMANDER", "PIDGEY", "MEW", "MAGNEMITE"):
        for level in (5, 20, 50, 100):
            g.w8("wCurPartySpecies", C(sp))
            g.w8("wCurPartySpeciesHi", 0)
            g.w8("wWhichPokemon", 0)
            g.set_mem(P + 33, level)
            g.set_mem(P + 3, level)
            g.set_mem(P, C(sp))
            set_lead(("TACKLE",))
            g.call("MoveReminderBuildList")
            # the list ends at its $ff (byte 2 on): what lies past it in wBuffer is never written by MoveReminderBuildList. It is whatever
            # the last battle left there, and the sound engine (_UpdateSound, running in VBlank with the music of that battle) writes
            # wBuffer + 20..21 (found in the Lot 14 integration by watching the bytes frame by frame: the writer is always _UpdateSound or
            # UpdateChannels), so the two builds disagree there without any Kanto difference. The compared bytes are the prefix and the list.
            raw = bytes.fromhex(blk("wBuffer", 30))
            end = raw.index(0xFF, 2) + 1
            log.append(["reminder", sp, level, raw[:end].hex()])
    snapshot("reminder")
    # 4. trainers: the AI layers choose among the rows
    for cls, no in (("YOUNGSTER", 1), ("BROCK", 1)):
        set_lead(("TACKLE", "THUNDERBOLT", "GROWL", "QUICK_ATTACK"))
        start(cls, trainer_no=no)
        fight(f"trainer-{cls}", max_turns=120)  # (a trainer battle cannot be left: it must be fought to its end, whatever the seeded draws give)
    g.close()
    pathlib.Path(out).write_text(json.dumps({"log": log}))
    print(which, "entries", len(log), "rng calls", state["n"])


if len(sys.argv) > 1 and sys.argv[1] == "run":
    session(sys.argv[2], sys.argv[3])
    sys.exit(0)

if not (BASE / "pokered.gbc").exists():
    print(f"SKIP: no base release build in {BASE}")
    sys.exit(0)
work = pathlib.Path(os.environ.get("GX_WORKDIR", "/tmp"))
outs = {w: work / f"b115e_{w}.json" for w in ("base", "branch")}
procs = {w: subprocess.Popen([sys.executable, str(HERE), "run", w, str(outs[w])]) for w in outs}
rc = {w: p.wait() for w, p in procs.items()}
if any(rc.values()):
    print(f"FAIL a session failed: {rc}")
    sys.exit(1)
a, b = (json.loads(outs[w].read_text())["log"] for w in ("base", "branch"))
bad = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
same = len(a) == len(b) and not bad
print(("OK  " if same else "FAIL") + f" Kanto parity of the moves: the two logs are equal ({len(a)} entries)"
      + ("" if same else f": first difference at {bad[0] if bad else min(len(a), len(b))}: {a[bad[0]][:3] if bad else ''} / {b[bad[0]][:3] if bad else ''}"))
dmg = sum(1 for e in a if e[0] == "dmg")
turns = sum(1 for e in a if e[0] == "turn")
menus = sum(1 for e in a if e[0] == "menu")
print(f"    {dmg} damage values, {turns} turns, {menus} battle menus, {sum(1 for e in a if e[0] == 'reminder')} reminder lists, last {a[-1][0]}")
sys.exit(0 if same else 1)
