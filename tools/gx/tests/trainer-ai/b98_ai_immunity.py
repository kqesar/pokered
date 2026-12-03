"""B9.8: the Smart AI knows the player's ability (docs/abilities.md "In battle"): AIEnemyTrainerChooseMoves does not
rate a move the ability makes useless (Ground into LEVITATE, Electric into LIGHTNING ROD / VOLT ABSORB / MOTOR DRIVE,
Water into WATER ABSORB, Fire into FLASH FIRE, a one-hit KO into STURDY), under the MODERN rules only; and a trapped
Pokémon (ARENA TRAP, MAGNET PULL on the player's side) is not withdrawn by SwitchEnemyMon (AbilityWithdrawEnemy)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

gx = GX("b98_ai_immunity")
gx.boot_debug()
ok = True
C = gx.const
CARRY = 0x10


def report(cond, text):
    global ok
    ok &= bool(cond)
    print(("OK   " if cond else "FAIL ") + text)


def setup(moves, ability, types=("NORMAL", "NORMAL"), modern=True, link=False):
    gx.set_bit("wOptions2", C("BIT_GEN1_BATTLE_RULES"), not modern)
    gx.w8("wLinkState", C("LINK_STATE_BATTLING") if link else 0)
    gx.w8("wTrainerClass", C("LANCE"))
    for i in range(4):
        gx.w8("wEnemyMonMoves", C(moves[i]) if i < len(moves) else 0, i)
    gx.w8("wBattleMonType1", C(types[0]))
    gx.w8("wBattleMonType2", C(types[-1]))
    gx.w8("wBattleMonStatus", 0)
    for name in ("wPlayerBattleStatus1", "wPlayerBattleStatus3", "wEnemyBattleStatus1", "wEnemyBattleStatus2",
                 "wPlayerBattleStatus2", "wEnemyBattleStatus3", "wEnemyDisabledMove", "wAILayer2Encouragement"):
        gx.w8(name, 0)
    for i in range(7):
        gx.w8("wEnemyMonStatMods", 7, i)
        gx.w8("wPlayerMonStatMods", 7, i)
    gx.w16("wEnemyMonHP", 100)
    gx.w16("wEnemyMonMaxHP", 200)
    gx.w16("wEnemyMonSpeed", 100)
    gx.w16("wBattleMonSpeed", 50)
    gx.w8("wPlayerAbility", C("ABILITY_" + ability) if ability else 0)
    gx.w8("wEnemyAbility", 0)


def choice():
    r = gx.call("AIEnemyTrainerChooseMoves")
    hl = r["HL"]
    return sorted(m for i in range(4) for m in [gx.r8(hl, i)] if m)


def names(ids):
    inv = {}
    for n in ("EARTHQUAKE", "THUNDERBOLT", "SURF", "FLAMETHROWER", "FISSURE", "BODY_SLAM", "TACKLE", "SING", "SWIFT", "ICE_BEAM",
              "HYPNOSIS", "THUNDER_WAVE", "TOXIC", "CONFUSE_RAY", "GROWL"):
        inv[C(n)] = n
    return [inv.get(i, hex(i)) for i in ids]


CASES = (("LEVITATE", "EARTHQUAKE"), ("LIGHTNING_ROD", "THUNDERBOLT"), ("VOLT_ABSORB", "THUNDERBOLT"),
         ("MOTOR_DRIVE", "THUNDERBOLT"), ("WATER_ABSORB", "SURF"), ("FLASH_FIRE", "FLAMETHROWER"), ("STURDY", "FISSURE"),
         # status moves: the effect the ability stops, the sound moves
         ("SOUNDPROOF", "SING"), ("INSOMNIA", "HYPNOSIS"), ("LIMBER", "THUNDER_WAVE"), ("IMMUNITY", "TOXIC"))
for ab, useless in CASES:
    moves = [useless, "BODY_SLAM"]
    setup(moves, 0)
    base = choice()
    setup(moves, ab)
    got = choice()
    report(C(useless) in base and C(useless) not in got and C("BODY_SLAM") in got,
           f"MODERN, player has {ab}: {useless} / BODY_SLAM -> {names(got)} (without the ability {names(base)})")
    setup(moves, ab, modern=False)
    report(choice() == base, f"GEN 1: {ab} changes nothing -> {names(choice())}")
    setup(moves, ab, link=True)
    report(choice() == base, f"link: {ab} changes nothing -> {names(choice())}")
    # another type's move is still rated
    setup(["TACKLE", "SWIFT"], ab)
    report(len(choice()) >= 1, f"{ab}: ordinary moves are still chosen {names(choice())}")

# an ability that does not make the move useless
setup(["EARTHQUAKE", "BODY_SLAM"], "THICK_FAT")
report(C("EARTHQUAKE") in choice(), "THICK FAT: EARTHQUAKE still rated")
# only useless moves: the AI still picks one (it has to move)
setup(["EARTHQUAKE"], "LEVITATE")
report(choice() == [C("EARTHQUAKE")], f"LEVITATE with a single move: still picked {names(choice())}")

# ---------------------------------------------------------------- the trapped Pokémon is not withdrawn
for ab, types, modern, link, want in (("ARENA_TRAP", ("NORMAL", "NORMAL"), True, False, False),
                                       ("MAGNET_PULL", ("STEEL", "STEEL"), True, False, True),
                                       ("MAGNET_PULL", ("NORMAL", "NORMAL"), True, False, False),
                                       ("ARENA_TRAP", ("NORMAL", "NORMAL"), False, False, False),
                                       ("ARENA_TRAP", ("NORMAL", "NORMAL"), True, True, False)):
    # the player's ability traps the enemy: the enemy's types are what counts
    setup(["BODY_SLAM"], ab, modern=modern, link=link)
    gx.w8("wEnemyMonType1", C(types[0]))
    gx.w8("wEnemyMonType2", C(types[-1]))
    gx.w8("wEnemyMonSpecies", C("RHYDON"))
    # arena trap holds a grounded Pokémon (NORMAL), magnet pull a Steel one
    got = bool(gx.call("AbilityWithdrawEnemy")["F"] & CARRY)
    if ab == "ARENA_TRAP":
        want_trap = modern and not link
    else:
        want_trap = want and modern and not link
    report(got == want_trap, f"AbilityWithdrawEnemy: player {ab}, enemy {types[0]}, {'MODERN' if modern else 'GEN 1'}{', link' if link else ''}: trapped {got} (want {want_trap})")

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
