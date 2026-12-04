"""11.4 (c), Kanto parity of the battle: one seeded session on the RELEASE ROM of the build before this sub-step (lot11-int, `GX_BASE_DIR`,
default /var/tmp/gx/114d/base: pokered.gbc and its .sym) and on this one gives the same log. `Random` is a seeded LCG (the call from
VBlank is a no-op), so the run does not depend on the timing of the two builds. The two sessions run in parallel from the same v5 fixture
(it migrates to v6 at CONTINUE, as for a player). Logged: every damage value, the battle structs at each menu, party / box / money /
Pokédex after each battle, the RNG count.

  level-up     Magnemite one point short of level 30: the level-up move and the evolution into Magneton
  wild         PIKACHU, MEW, SYLVEON, ANNIHILAPE, NIDORAN_F, AERODACTYL, MAGMORTAR, PORYGON_Z, KABUTOPS, SNORLAX, CHANSEY, DITTO (its Transform)
  Mega         PIDGEOT leads with the KEY STONE and PIDGEOTITE: START chooses the form, the mega evolves, the mega fights
  catch        POKé BALLs at a RATTATA until it is caught (the party is full: the box)
  trainers     YOUNGSTER 1, BROCK 1 (a send-out of the second Pokémon), BUG_CATCHER 2 (prize money)
One difference is expected and checked on its own: since 11.4 (d) a default nickname follows the species at an evolution (the Magnemite -> Magneton
level-up above: the base build kept the old name), so the party's nicknames are compared apart from the rest.
Skipped (exit 0) when the base build is missing.  usage: b114h_kanto_parity_battle.py"""
import json
import os
import subprocess
import sys
import pathlib

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2]))
BASE = pathlib.Path(os.environ.get("GX_BASE_DIR", "/var/tmp/gx/114d/base"))
FIXTURE = HERE.parents[1] / "save-compat/fixtures/v5_gx100_base"


def session(which, out):
    from harness import GX, PROMPT, REPO
    rom_dir = BASE if which == "base" else REPO
    g = GX(f"b114h_{which}", debug=False, rom_dir=rom_dir, sav=f"{FIXTURE}.sav", rtc=f"{FIXTURE}.rtc", feature="species16", video=False)
    g.encounters = False
    C = g.const
    import evolution_tools as E
    shown = E.display_names(g)
    names = {i: bytes(E._name_bytes(shown[c])).hex() for i, c in g.species.items() if c in shown}  # species -> its default nickname
    log, nicks = [], []
    state = {"x": 0x1234567, "n": 0}
    rf, mem = g.pb.register_file, g.pb.memory
    timing_call = g.timing_random_caller()
    HADD, HSUB = g.addr("hRandomAdd"), g.addr("hRandomSub")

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
            log.append(["dmg", who, g.r8("wDamage") << 8 | g.r8("wDamage", 1), g.r8("wEnemyMonSpecies"), state["n"]])
        return f

    for lbl, who in (("ApplyDamageToEnemyPokemon", "E"), ("ApplyDamageToPlayerPokemon", "P")):
        b, a = g.sym[lbl]
        g.pb.hook_register(b, a, dmg_hook(who), None)
    orig_hit = g._hit

    def _hit(label):
        orig_hit(label)
        if label == "DisplayBattleMenu":
            log.append(["menu", blk("wBattleMon", 40), blk("wEnemyMon", 40), blk("wPlayerMegaForm", 4), state["n"]])

    g._hit = _hit
    g.watch("DisplayBattleMenu", "HandleMenuInput")

    def snapshot(tag):
        # the party's nicknames are logged apart (see the end: a default nickname follows an evolution since 11.4 d)
        log.append(["after", tag, rng("wPartyDataStart", "wPartyMonNicks") + rng("wPartyMonNicksEnd", "wPartyDataEnd"), rng("wBoxDataStart", "wBoxDataEnd"),
                    blk("wPlayerMoney", 3), blk("wPokedexOwned", 50), blk("wPokedexSeen", 50), state["n"], g.r8("wCurMap")])
        nicks.append([tag, [[g.r8("wPartySpecies", i), bytes(g.mem(g.addr("wPartyMonNicks") + i * 11 + k) for k in range(11)).hex()]
                            for i in range(g.r8("wPartyCount"))]])

    def finish(tag):
        g.until(lambda: not g.in_battle(), button="a", max_frames=8000)
        g.until(lambda: g.ready(), button="a", max_frames=4000)
        g.settle(stable=30)
        snapshot(tag)

    def start(opp, level=None, trainer_no=None):
        g.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
        if trainer_no is None:
            g.w8("wCurEnemyLevel", level)
            g.w8("wCurOpponent", C(opp))
        else:
            g.w8("wTrainerNo", trainer_no)
            g.set_opponent_trainer(opp)
        assert g.battle_menu(), f"no battle {opp}"

    def fight(tag, max_turns=14):
        turns = 0
        while g.in_battle() and turns < max_turns:
            g.battle_turn(0)
            turns += 1
        if g.in_battle():
            g.run_away(8)
        finish(tag)

    def heal_lead():
        a = g.addr("wPartyMons")
        for o in (1, 34):  # HP, max HP
            g.set_mem(a + o, 0x03)
            g.set_mem(a + o + 1, 0xE7)
        g.set_mem(a + 4, 0)  # status
        for k in range(4):
            g.set_mem(a + 29 + k, (g.mem(a + 29 + k) & 0xC0) | 30)  # PP

    # Magnemite (slot 3) becomes the lead: swap the species list entries, the structs, the names
    P, N = g.addr("wPartyMons"), 44

    def swap_slots(i, j):
        sp = g.addr("wPartySpecies")
        for off_a, off_b, size in ((sp + i, sp + j, 1), (P + i * N, P + j * N, N), (g.addr("wPartyMonOT") + 11 * i, g.addr("wPartyMonOT") + 11 * j, 11),
                                   (g.addr("wPartyMonNicks") + 11 * i, g.addr("wPartyMonNicks") + 11 * j, 11)):
            for k in range(size):
                x, y = g.mem(off_a + k), g.mem(off_b + k)
                g.set_mem(off_a + k, y)
                g.set_mem(off_b + k, x)

    swap_slots(0, 3)
    assert g.mem(P) == C("MAGNEMITE"), hex(g.mem(P))
    g.set_mem(P + 33, 29)  # level
    g.set_mem(P + 3, 29)   # box level
    x = 27000 - 1
    for k in range(3):
        g.set_mem(P + 14 + k, x >> (16 - 8 * k) & 0xFF)
    heal_lead()
    g.w8("wBagItems", C("POKE_BALL"), 0)  # POKé BALLs first in the bag
    g.w8("wBagItems", 30, 1)
    snapshot("start")

    # 1. level 30, the move it learns, the evolution into Magneton
    start("PIDGEY", 3)
    fight("pidgey-levelup")
    log.append(["lead", g.species.get(g.mem(P), hex(g.mem(P))), g.mem(P + 33)])
    # 2. wild battles: Kanto and GX species (DITTO transforms)
    for opp, lvl in (("PIKACHU", 20), ("MEW", 30), ("SYLVEON", 25), ("ANNIHILAPE", 25), ("NIDORAN_F", 10), ("AERODACTYL", 25),
                     ("MAGMORTAR", 30), ("PORYGON_Z", 30), ("KABUTOPS", 28), ("SNORLAX", 30), ("CHANSEY", 20), ("DITTO", 20)):
        heal_lead()
        start(opp, lvl)
        fight(f"wild-{opp}")
    # 3. a Mega: PIDGEOT (slot 5) leads, the stone in the bag
    swap_slots(0, 5)
    assert g.mem(P) == C("PIDGEOT"), hex(g.mem(P))
    heal_lead()
    for it in ("KEY_STONE", "PIDGEOTITE"):
        g.give_item(it)
    start("SNORLAX", 30)
    n = g.hits["DisplayBattleMenu"]
    g.press("a", after=10)  # FIGHT
    g.until_called("HandleMenuInput", None, max_frames=120)
    g.tick(20)
    g.press("start", after=20)  # the choice: the form of PIDGEOTITE
    log.append(["mega-choice", g.r8("wPlayerMegaChoice")])
    g.press("a", after=10)  # the first move: the Mega Evolution comes first
    g.until(lambda: g.hits["DisplayBattleMenu"] > n or not g.in_battle(), "a", max_frames=4000)
    if g.in_battle():
        g.until_called("HandleMenuInput", None, max_frames=120)
        g.tick(10)
    log.append(["mega-form", g.r8("wPlayerMegaForm"), g.r8("wMegaFlags")])
    if g.in_battle():
        g.run_away(8)
    finish("mega")
    swap_slots(0, 5)  # back
    # 4. a catch (the party is full: to the box)
    heal_lead()
    start("RATTATA", 4)
    caught = False
    for attempt in range(30):
        if not g.in_battle():
            break
        n = g.hits["DisplayBattleMenu"]
        g.press("down", after=10)
        g.press("a", after=30)
        g.tick(20)
        g.list_select(0)
        g.press("a", after=20)
        for f in range(6000):
            if g.in_battle() and g.hits["DisplayBattleMenu"] > n:
                break
            if not g.in_battle() and g.ready():
                caught = True
                break
            if g.hits[PROMPT] > g._prompts_done:
                g.tick(6)
                g.press("a", after=0)
            elif f % 40 == 39:
                g.press("b", after=0)
            g.tick()
        if g.in_battle():
            g.until_called("HandleMenuInput", None, max_frames=120)
            g.tick(10)
    log.append(["caught", caught, attempt])
    finish("catch")
    # 5. trainers
    for cls, no in (("YOUNGSTER", 1), ("BROCK", 1), ("BUG_CATCHER", 2)):
        heal_lead()
        start(cls, trainer_no=no)
        fight(f"trainer-{cls}", max_turns=40)
    log.append(["rng", state["n"]])
    g.close()
    pathlib.Path(out).write_text(json.dumps({"log": log, "nicks": nicks, "names": names}))
    print(which, "entries", len(log), "rng calls", state["n"], "caught", caught)


if len(sys.argv) > 1 and sys.argv[1] == "run":
    session(sys.argv[2], sys.argv[3])
    sys.exit(0)

if not (BASE / "pokered.gbc").exists():
    print(f"SKIP: no base release build in {BASE}")
    sys.exit(0)
work = pathlib.Path(os.environ.get("GX_WORKDIR", "/tmp"))
outs = {w: work / f"b114h_{w}.json" for w in ("base", "branch")}
procs = {w: subprocess.Popen([sys.executable, str(HERE), "run", w, str(outs[w])]) for w in outs}
rc = {w: p.wait() for w, p in procs.items()}
ok = True
if any(rc.values()):
    print(f"FAIL a session failed: {rc}")
    sys.exit(1)
da, db = (json.loads(outs[w].read_text()) for w in ("base", "branch"))
a, b = da["log"], db["log"]
bad = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
print(("OK  " if len(a) == len(b) and not bad else "FAIL") + f" Kanto parity of the battle: the two logs are equal ({len(a)} entries, {len(a[-1:])} last)"
      + ("" if not bad else f": first difference at {bad[0]}: {a[bad[0]][:2]} / {b[bad[0]][:2]}"))
# the one intended difference: the nickname field. A default nickname follows the species at an evolution since 11.4 d (the base build kept the
# old species' name: RenameEvolvedMon read the NEW species' header, a bug since 8.0). Same species everywhere; a nickname may differ only where
# this build has the default name of the species it has now (and the base build did not).
nb_ok, changed = len(da["nicks"]) == len(db["nicks"]), 0
for (ta, pa), (tb, pb) in zip(da["nicks"], db["nicks"]):
    nb_ok &= ta == tb and [x[0] for x in pa] == [x[0] for x in pb]
    for (sp, nick_a), (_, nick_b) in zip(pa, pb):
        if nick_a != nick_b:
            default = db["names"][str(sp)]
            good = nick_b[:len(default)] == default
            nb_ok &= good
            changed += good
print(("OK  " if nb_ok else "FAIL") + f" nicknames: equal, except {changed} evolved default nicknames that follow the new species here")
dmg = sum(1 for e in a if e[0] == "dmg")
menus = sum(1 for e in a if e[0] == "menu")
print(f"    {dmg} damage values, {menus} battle menus, {sum(1 for e in a if e[0] == 'after')} snapshots, rng {a[-1]}")
sys.exit(0 if len(a) == len(b) and not bad and nb_ok else 1)
