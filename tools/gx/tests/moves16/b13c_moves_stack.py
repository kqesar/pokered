"""13c: the battle stack ($df00-$dfff, 256 bytes; the rule of the abilities is at least 32 free, 40 were free at the deepest ability path
of 9.14: 216 used) at the deepest paths of the new moves, measured in real turns: the enemy's BATON PASS (SwitchEnemyMon ->
EnemySendOut -> HOOK_J_ENTRY with PICOTS: the HP bar animates inside the send-out), the player's BATON PASS through the party menu,
PRESCIENCE hitting at the end of a turn, MIRROR COAT, the end-of-turn hook with every effect at once, and (13c review, minor 1) the real worst case:
the enemy's BATON PASS in a real trainer turn into a Pokemon with IMPOSTEUR (217 bytes, 39 free; the entry hook is reached at 57 bytes, against 37 on
the AI's withdrawal). Not tools/gx/tests/abilities/b13c_stack.py: the two tests had the same name, and the logs of run_tests.sh are keyed on it."""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import johto_moves_tools as T
from johto_moves_tools import Johto13c, TEXTS

T.install_text_capture()
from harness import GX

gx = GX("b13c_moves_stack")
gx.boot_debug()
gx.encounters = False
J = Johto13c(gx)
C = gx.const
ok = True
LIMIT = 224  # 32 free


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


def leave():
    if gx.in_battle():
        for k in range(28):
            gx.set_mem(gx.addr("wGXMoveBattleState") + k, 0)
        gx.run_away(tries=8)
    gx.settle(stable=40, max_frames=3000)


def measured(label, fn):
    gx.stack_paint()
    fn()
    d = gx.stack_depth()
    print(f"     {label}: {d} bytes used, {256 - d} free")
    check(f"{label}: at most {LIMIT} bytes (32 free)", d <= LIMIT, d)
    return d


gx.guard_species_hi()

# the enemy's BATON PASS in a trainer battle (the AI has a second Pokemon), PICOTS on its side
J.wild(["SPLASH"], ["BATON_PASS"], hp=300, ehp=500)
gx.w8("wEnemyPartyCount", 2)
gx.w16("wEnemyMon1HP", 500, 0)
gx.w16("wEnemyMon1HP", 500, 44)
gx.w8("wEnemyMonPartyPos", 0)
gx.w8("wEnemyPartySpecies", C("RATTATA"), 0)
gx.w8("wEnemyPartySpecies", C("RATTATA"), 1)
gx.w8("wEnemyMoveState" if False else "wGXMoveBattleState", 0)
gx.set_mem(gx.addr("wPlayerMoveState") + 9, 3)  # three layers on the player's side (irrelevant here)
gx.set_mem(gx.addr("wEnemyMoveState") + 9, 3)  # ... and on the enemy's: the newcomer is hurt
measured("the enemy's BATON PASS with PICOTS", lambda: J.use("enemy", "BATON_PASS"))
leave()

# PRESCIENCE at the end of a turn, NIGHTMARE, CURSE and PERISH at once
J.wild(["SPLASH"], ["SPLASH"], hp=300, ehp=500)
J.set_state("player", "FUTURE", 1)
J.set_state("player", "PERISH", 2)
gx.w8("wBattleMonStatus", 4)
J.set_state("player", "FLAGS", 0x30)  # nightmare + curse on the player
gx.set_mem(gx.addr("wPlayerMoveState") + 12, 20)


def end_turn():
    gx.w8("hWhoseTurn", 0)
    gx.call("JohtoEndTurn", max_frames=3000)


measured("the end of a turn with every lingering effect", end_turn)
leave()

# a whole turn with MIRROR COAT against SURF and a whole turn of the player's PURSUIT
J.wild(["MIRROR_COAT"], ["SURF"], hp=900, ehp=900, player="SNORLAX", enemy="SNORLAX", plevel=60, level=60)
measured("a turn of MIRROR COAT against SURF", lambda: J.turn(0))
leave()
J.wild(["TRIPLE_KICK"], ["SPLASH"], hp=900, ehp=900, player="SNORLAX", enemy="SNORLAX", plevel=60, level=60)
measured("a turn of TRIPLE PIED", lambda: J.turn(0))
leave()

# the player's BATON PASS through the party menu: the second Pokemon is chosen by the keys
J.B.make_party((C("PIKACHU"), 50), (C("PIDGEY"), 20))
J.V.set_party_moves(0, [C("BATON_PASS")], 20)
J.B.start_wild(C("RATTATA"), 30)
gx.w16("wEnemyMonHP", 500)
gx.w16("wEnemyMonMaxHP", 500)
J.V.set_battle_moves("enemy", [C("SPLASH")], 35)
gx.w8("wPlayerMonStatMods", 10)
n = gx.hits["DisplayPartyMenu"] if "DisplayPartyMenu" in gx.hits else 0
gx.watch("DisplayPartyMenu")
gx.stack_paint()
gx.press("a", after=10)
gx.until_called("HandleMenuInput", None, max_frames=120)
gx.tick(10)
gx.menu_select(1)
gx.press("a", after=10)
gx.until(lambda: gx.hits["DisplayPartyMenu"] > n, max_frames=2000)
gx.tick(30)
gx.press("down", after=10)
gx.press("a", after=20)
gx.until(lambda: gx.r8("wPlayerMonNumber") == 1, max_frames=3000, step=1) if False else None
gx.tick(600)
for _ in range(40):
    if gx.r8("wPlayerMonNumber") == 1:
        break
    gx.press("a", after=20)
d = gx.stack_depth()
print(f"     the player's BATON PASS: {d} bytes used, {256 - d} free")
check("the player's BATON PASS: at most 224 bytes", d <= LIMIT, d)
check("... and the newcomer (PIDGEY, slot 1) kept the stat stage the first one had", gx.r8("wPlayerMonNumber") == 1 and gx.r8("wPlayerMonStatMods") == 10,
      (gx.r8("wPlayerMonNumber"), gx.r8("wPlayerMonStatMods")))
leave()

# the enemy's BATON PASS into IMPOSTEUR, in a real turn of a trainer battle (the AI withdrawal measured by the abilities' b914_stack is 216 bytes)
gx.close()
from ability_battle import AbilityRun
from moves16_tools import Moves16

r = AbilityRun("b13c_moves_stack_bp")
gx2 = r.gx
C2 = r.C
r.setup_ab("trainer", True, p_moves=("SPLASH",), e_moves=("SPLASH",))
n = C2("PARTYMON_STRUCT_LENGTH")
base = gx2.sym["wEnemyMons"][1]
gx2.w8("wEnemyPartyCount", 2)
gx2.w8("wEnemyPartySpecies", C2("ARBOK"), 1)
gx2.w8("wEnemyPartySpecies", 0xFF, 2)
for i in range(n):
    gx2.pb.memory[base + n + i] = gx2.pb.memory[base + i]
gx2.pb.memory[base + n] = C2("ARBOK")
gx2.w8("wEnemyMonPartyPos", 0)
Moves16(gx2).set_battle_moves("enemy", [C2("BATON_PASS")], 20)
eb, ea = gx2.sym["AbilityEntryEnemyIV"]
gx2.pb.hook_register(eb, ea, lambda _: gx2.w8("wEnemyAbility", C2("ABILITY_IMPOSTER")), None)  # the newcomer has IMPOSTEUR
gx2.stack_paint()
r.turn(max_frames=6000)
d = gx2.stack_depth()
print(f"     the enemy's BATON PASS into IMPOSTEUR in a real turn: {d} bytes used, {256 - d} free")
check("the enemy's BATON PASS into IMPOSTEUR (real turn): at most 224 bytes (32 free)", d <= LIMIT, d)
gx2.close()

print("OK" if ok else "FAIL")
sys.exit(0 if ok else 1)
