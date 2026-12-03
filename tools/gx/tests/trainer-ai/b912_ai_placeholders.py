"""B9.12 review (I2): until B9.13 / B9.14 give DANSE PLUIE, ZENITH, TEMPETESABLE, CHUTE NEIGE and ATTRACTION an effect they are
SPLASH_EFFECT placeholders, and the Smart AI must never favour one for its type. AIMoveChoiceModification3 encouraged any move
whose type is super effective, damaging or not, so a Water placeholder against a Ground Pokémon crowded the real moves out
(Lt. Surge's rematch ZAPDOS: DANSE PLUIE, THUNDER, AGILITY, LIGHT_SCREEN kept only DANSE PLUIE). Now layer 3 skips every
SPLASH_EFFECT move: the real move stays in the choice, and the ZAPDOS case keeps what it keeps with SPLASH in the slot (the
move whose effect the placeholder shares)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

gx = GX("b912_ai_placeholders")
gx.boot_debug()
ok = True
C = gx.const


def report(cond, text):
    global ok
    ok &= bool(cond)
    print(("OK   " if cond else "FAIL ") + text)


def choice(moves, types, cls="LT_SURGE"):
    gx.set_bit("wOptions2", C("BIT_GEN1_BATTLE_RULES"), False)
    gx.w8("wLinkState", 0)
    gx.w8("wTrainerClass", C(cls))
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
    gx.w8("wPlayerAbility", 0)
    gx.w8("wEnemyAbility", 0)
    hl = gx.call("AIEnemyTrainerChooseMoves")["HL"]
    return sorted(m for i in range(4) for m in [gx.r8(hl, i)] if m)


# each placeholder against a type its own type is super effective on: the real move stays among the candidates
for move, target in (("RAIN_DANCE", "FIRE"), ("RAIN_DANCE", "GROUND"), ("RAIN_DANCE", "ROCK"), ("SUNNY_DAY", "GRASS"),
                     ("SUNNY_DAY", "ICE"), ("SANDSTORM", "FIRE"), ("SANDSTORM", "FLYING"), ("SNOWSCAPE", "GRASS"),
                     ("SNOWSCAPE", "DRAGON")):
    got = choice((move, "TACKLE"), (target, target))
    report(C("TACKLE") in got and got != [C(move)], f"{move} + TACKLE against {target}: the AI keeps TACKLE (kept {got}), not only {move}")

# the review's case: the rematch ZAPDOS against a Ground Pokémon
names = {C(n): n for n in ("RAIN_DANCE", "THUNDER", "AGILITY", "LIGHT_SCREEN", "SPLASH")}
real = choice(("RAIN_DANCE", "THUNDER", "AGILITY", "LIGHT_SCREEN"), ("GROUND", "GROUND"))
ref = choice(("SPLASH", "THUNDER", "AGILITY", "LIGHT_SCREEN"), ("GROUND", "GROUND"))
report(real != [C("RAIN_DANCE")], f"Lt. Surge's ZAPDOS against Ground: the AI no longer keeps only DANSE PLUIE ({[names.get(m, m) for m in real]})")
report([m for m in real if m != C("RAIN_DANCE")] == [m for m in ref if m != C("SPLASH")],
       f"... and the real moves it keeps are those it keeps with SPLASH in the slot ({[names.get(m, m) for m in ref]})")
# a damaging super effective move is still encouraged (the change touches only the placeholders)
got = choice(("WATER_GUN", "TACKLE"), ("FIRE", "FIRE"))
report(got == [C("WATER_GUN")], f"a real WATER_GUN against Fire is still the only choice ({got})")
gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
