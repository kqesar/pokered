"""B9.14: the stack depth of the deepest new paths (the stack is $df00-$dfff, 256 bytes shared with the whole game):
MIROIR MAGIK (the effect runs again inside JumpMoveEffect's hook, behind a buffer exchange), AMOUR FILIAL (a hook inside
the hit loop), INFILTRATION, INCONSCIENT (the stats hook with its far call), JOLI SOURIRE (a hook that runs the item hook
first), ATTRACTION (its effect, a hit test and a gender hook), the infatuation turn, GAZ INHIBIT. and IMPOSTEUR entering
(the Transform effect with its animation). Each scenario paints the stack, plays the turn and reads the lowest address
written (gx.stack_low); the deepest must leave at least 32 bytes free."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from ability_battle import AbilityRun

r = AbilityRun("b914_stack")
gx = r.gx
C = r.C
ok = True
FREE_MIN = 32
LOVE = 1 << C("INFATUATED")
worst = 0xE000


def genders(g):
    g.w8("wPartyMon1Species", C("NIDORAN_F"))
    g.w8("wPlayerMonNumber", 0)
    g.w8("wBattleMonSpecies", C("NIDORAN_F"))
    g.w8("wEnemyMonSpecies", C("NIDORAN_M"))
    g.w8("wEnemyMonSpecies2", C("NIDORAN_M"))


def in_love(g):
    genders(g)
    g.w8("wEnemyBattleStatus2", LOVE)


def substitute(g):
    g.w8("wEnemyBattleStatus2", 1 << C("HAS_SUBSTITUTE_UP"))
    g.w8("wEnemySubstituteHP", 250)


SCEN = (
    # name, holder side, holder ability, attacker's move, attacker's ability, the other keywords
    ("MIROIR MAGIK bounces GROWL", 0, "MAGIC_BOUNCE", "GROWL", 0, {}),
    ("MIROIR MAGIK bounces ATTRACTION", 0, "MAGIC_BOUNCE", "ATTRACT", 0, {"before": genders}),
    ("AMOUR FILIAL hits twice", 1, 0, "TACKLE", "PARENTAL_BOND", {}),
    ("INFILTRATION through a substitute", 1, 0, "TACKLE", "INFILTRATOR", {"before": substitute}),
    ("INCONSCIENT defending", 1, "UNAWARE", "TACKLE", 0, {}),
    ("INCONSCIENT attacking", 1, 0, "TACKLE", "UNAWARE", {}),
    ("JOLI SOURIRE", 1, "CUTE_CHARM", "TACKLE", 0, {"held_rnd": (0,), "before": genders}),
    ("ATTRACTION", 1, 0, "ATTRACT", 0, {"before": genders}),
    ("the turn of a Pokémon in love", 1, 0, "TACKLE", 0, {"held_rnd": (0,), "before": in_love}),
)
for kind in ("wild", "trainer"):
    for name, side, ab, move, atk_ab, kw in SCEN:
        for atk in (0, 1):
            holder = 1 - atk
            kw2 = dict(kw)
            if atk == 1 and "before" in kw2:   # the gender scenarios have the player female, the enemy male: swap the user
                pass
            res = r.play(kind, holder, ab, move=move, atk=atk, foe_ab=atk_ab, paint=True, **kw2)
            used = 0xE000 - res.stack_low
            worst = min(worst, res.stack_low)
            good = used <= 256 - FREE_MIN
            ok &= good
            print(("OK   " if good else "FAIL ") + f"{kind}, {'player' if atk == 0 else 'enemy'} attacks, {name}: {used} bytes of stack (low ${res.stack_low:04X})")

# the entry routines
for ab in ("NEUTRALIZING_GAS", "IMPOSTER", "FRISK", "FOREWARN", "ANTICIPATION"):
    r.setup_ab("trainer", True, p_ab=ab, e_ab="INTIMIDATE", e_species="SNORLAX")
    gx.w8("wLinkState", 0)
    gx.w8("hWhoseTurn", 0)
    gx.stack_paint()
    gx.call("AbilityEntryPlayerIV", max_frames=3000)
    low = gx.stack_low()
    if ab == "IMPOSTER":
        imposter_low = low
    worst = min(worst, low)
    used = 0xE000 - low
    good = used <= 256 - FREE_MIN
    ok &= good
    print(("OK   " if good else "FAIL ") + f"{ab} enters: {used} bytes of stack (low ${low:04X})")

# ---------------------------------------------------------------- IMPOSTEUR entering on the trainer AI's withdrawal
# (TrainerAI -> SwitchEnemyMon -> EnemySendOut -> the entry hook -> IMPOSTEUR -> Transform): the depth of the entry
# routine (measured above, from its own frame) is added to the SP the hook is reached with in a real withdrawal.
sps = {}


def hook_sp(label):
    bank, addr = gx.sym[label]

    def h(_):
        sps.setdefault(label, gx.pb.register_file.SP)
    gx.pb.hook_register(bank, addr, h, None)
    return bank, addr


r.setup_ab("trainer", True, p_moves=("SPLASH",), e_moves=("SPLASH",))
b, a = hook_sp("TrainerAI")
r.turn()
gx.pb.hook_deregister(b, a)
sp_ai = sps["TrainerAI"]
r.setup_ab("trainer", True, p_ab="COMPETITIVE", p_moves=("SPLASH",), e_moves=("SPLASH",))
n = C("PARTYMON_STRUCT_LENGTH")
base = gx.sym["wEnemyMons"][1]
gx.w8("wEnemyPartyCount", 2)
gx.w8("wEnemyPartySpecies", C("ARBOK"), 1)
gx.w8("wEnemyPartySpecies", 0xFF, 2)
for i in range(n):
    gx.pb.memory[base + n + i] = gx.pb.memory[base + i]
gx.pb.memory[base + n] = C("ARBOK")
gx.w8("wEnemyMonPartyPos", 0)
sps.clear()
b, a = hook_sp("AbilityEntryEnemyIV")
b2, a2 = hook_sp("SwitchEnemyMon")
gx.call("SwitchEnemyMon", max_frames=3000)
real_sp_hook = sp_ai - 2 - (sps["SwitchEnemyMon"] - sps["AbilityEntryEnemyIV"])   # as the real withdrawal reaches the hook
reach = 0xE000 - real_sp_hook
used = reach + (0xE000 - imposter_low)
good = used <= 256 - FREE_MIN
ok &= good
worst = min(worst, 0xE000 - used)
print(("OK   " if good else "FAIL ") + f"AI withdrawal into IMPOSTEUR: {reach} bytes to the entry hook + {0xE000 - imposter_low} = {used} bytes of stack")

print(f"deepest: {0xE000 - worst} bytes used, {256 - (0xE000 - worst)} free (minimum {FREE_MIN})")
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
