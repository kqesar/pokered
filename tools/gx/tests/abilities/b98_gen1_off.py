"""B9.8: under the GEN 1 rules the abilities do nothing (docs/abilities.md "In battle").

The caches wPlayerAbility / wEnemyAbility are filled by the test (a build that read them would act), then 29 ability /
move pairs are played as a turn of FIGHT with the ability on each side, as the target and as the user, in a wild and a
trainer battle: the HP, the statuses, the stat stages and the texts of the turn must be those of the same turn without
an ability. CacheBattleAbility must store 0, and the entry hooks, the hit test and the other routines changed nothing."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from ability_battle import AbilityRun, SIDES

ok = True


def report(cond, text):
    global ok
    ok &= bool(cond)
    print(("OK   " if cond else "FAIL ") + text)


r = AbilityRun("b98_gen1_off")
gx = r.gx
C = r.C
CARRY = 0x10

PAIRS = (("LEVITATE", "EARTHQUAKE"), ("WATER_ABSORB", "SURF"), ("VOLT_ABSORB", "THUNDERSHOCK"), ("FLASH_FIRE", "EMBER"),
         ("LIGHTNING_ROD", "THUNDERSHOCK"), ("MOTOR_DRIVE", "THUNDERSHOCK"), ("STURDY", "FISSURE"), ("SOUNDPROOF", "SING"),
         ("DAMP", "EXPLOSION"), ("LIMBER", "THUNDER_WAVE"), ("INSOMNIA", "SLEEP_POWDER"), ("IMMUNITY", "POISONPOWDER"),
         ("OWN_TEMPO", "CONFUSE_RAY"), ("CLEAR_BODY", "GROWL"), ("HYPER_CUTTER", "GROWL"), ("KEEN_EYE", "SAND_ATTACK"),
         ("COMPETITIVE", "GROWL"), ("RATTLED", "LICK"), ("STATIC", "TACKLE"), ("THICK_FAT", "EMBER"), ("BLAZE", "EMBER"),
         ("MAGIC_GUARD", "TACKLE"), ("PIXILATE", "TACKLE"), ("COMPOUND_EYES", "TACKLE"), ("ROCK_HEAD", "TAKE_DOWN"),
         ("SHED_SKIN", "TACKLE"), ("EARLY_BIRD", "SLEEP_POWDER"), ("SYNCHRONIZE", "THUNDER_WAVE"), ("GUTS", "TACKLE"))


def key(res):
    return (res.hp, res.status, res.mods[0], res.mods[1], tuple(res.texts))


BASE = {}
for kind in ("wild", "trainer"):
    for side in SIDES:
        for ab, mv in PAIRS:
            for atk in (1 - side, side):
                kw = dict(move=mv, atk=atk, modern=False)
                bkey = (kind, side, mv, atk)
                if bkey not in BASE:
                    BASE[bkey] = r.play(kind, side, 0, **kw)
                base = BASE[bkey]
                got = r.play(kind, side, ab, **kw)
                report(key(base) == key(got),
                       f"GEN 1, {kind}, {'player' if side == 0 else 'enemy'} holds {ab} ({'user' if atk == side else 'target'}) vs {mv}: "
                       f"{'same turn as without it' if key(base) == key(got) else (base.hp, got.hp, base.texts[:3], got.texts[:3])}")

# ---------------------------------------------------------------- the routines, one by one
def live(**kw):
    r.setup_ab("trainer", False, **kw)
    gx.w8("wLinkState", 0)
    gx.w8("hWhoseTurn", 0)


def call(label, **regs):
    r.held_rnd = []
    return gx.call(label, regs=regs or None)


live(p_ab="INTIMIDATE", e_ab="TRACE")
call("AbilityEntryPlayer")
call("AbilityEntryEnemy")
report(gx.r8("wEnemyMonAttackMod") == 7 and gx.r8("wEnemyAbility") == C("ABILITY_TRACE"), "GEN 1: the entry abilities do nothing")
live(p_ab="COMPOUND_EYES")
report(call("HeldAccuracy", B=100)["B"] == 100, "GEN 1: COMPOUND EYES leaves the accuracy")
live(e_ab="BATTLE_ARMOR")
report(not call("AbilityCritBlock")["F"] & CARRY, "GEN 1: BATTLE ARMOR blocks nothing")
live(e_ab="ARENA_TRAP", p_ab="RUN_AWAY")
report(call("AbilityEscape")["A"] == 0 and not call("AbilityTrap")["F"] & CARRY, "GEN 1: no escape, no trap")
live(p_ab="MAGIC_GUARD")
report(not call("AbilityResidual")["F"] & CARRY, "GEN 1: MAGIC GUARD skips nothing")
live(p_ab="LEVITATE", e_ab="LEVITATE")
gx.w8("wEnemyMoveNum", C("EARTHQUAKE"))
gx.w8("wEnemyMovePower", 100)
gx.w8("wEnemyMoveType", C("GROUND"))
report(not call("AbilityAI")["F"] & CARRY, "GEN 1: the AI does not avoid a Ground move into LEVITATE")
live(p_ab="LEVITATE")
gx.w8("hWhoseTurn", 1)
gx.w8("wEnemyMoveNum", C("EARTHQUAKE"))
gx.w8("wEnemyMovePower", 100)
gx.w8("wEnemyMoveType", C("GROUND"))
report(not call("AbilityHitTest")["F"] & CARRY, "GEN 1: the hit test lets a Ground move through LEVITATE")
# CacheBattleAbility stores 0 under GEN 1, the ability of the species under MODERN
for modern in (False, True):
    r.setup_ab("trainer", modern)
    gx.w8("wPlayerAbility", 99)
    gx.w8("wEnemyAbility", 99)
    gx.w8("wLinkState", 0)
    call("CacheBattleAbility", E=0)
    call("CacheBattleAbility", E=1)
    a, b = gx.r8("wPlayerAbility"), gx.r8("wEnemyAbility")
    report((a, b) == (0, 0) if not modern else (0 < a <= C("ABILITY_LAST_ACTIVE") or a == 0) and b <= C("ABILITY_LAST_ACTIVE"),
           f"CacheBattleAbility, {'MODERN' if modern else 'GEN 1'}: {a}, {b}")

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
