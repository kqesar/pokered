"""B9.13: the trainer AI and the weather (docs/weather.md "The trainer AI").

HOOK_WEATHER_AI (WeatherAI, layer 4 of the trainer AI) rates the move in wEnemyMove*: a weather move while its own weather is
on is useless (+10), a Fire move in the rain and a Water move in the sun +1, SOLARBEAM in the sun, THUNDER in the rain and
BLIZZARD in the snow -1; nothing else, and nothing under a CIEL GRIS except the useless cast. The routine is called with
each move, then the whole choice (AIEnemyTrainerChooseMoves) drops a weather move whose weather is on, under both rule
sets, and a weather move is not read as a type effectiveness by layer 3."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

gx = GX("b913_ai_weather")
gx.boot_debug()
ok = True
C = gx.const
WEATHERS = ("NONE", "RAIN", "SUN", "SAND", "SNOW")


def report(cond, text):
    global ok
    ok &= bool(cond)
    print(("OK   " if cond else "FAIL ") + text)


def setup(moves, weather="NONE", modern=True, player_ab=0):
    gx.set_bit("wOptions2", C("BIT_GEN1_BATTLE_RULES"), not modern)
    gx.w8("wLinkState", 0)
    gx.w8("wTrainerClass", C("LANCE"))
    for i in range(4):
        gx.w8("wEnemyMonMoves", C(moves[i]) if i < len(moves) else 0, i)
    gx.w8("wBattleMonType1", C("NORMAL"))
    gx.w8("wBattleMonType2", C("NORMAL"))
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
    gx.w8("wPlayerAbility", player_ab)
    gx.w8("wEnemyAbility", 0)
    gx.w8("wBattleWeather", 0 if weather == "NONE" else WEATHERS.index(weather) | 4 << 3)


def rate(move, weather, power=None, mtype=None, ab_p=0, ab_e=0):
    """WeatherAI for `move` as the enemy's chosen move (signed result)."""
    setup([move], weather)
    gx.w8("wPlayerAbility", ab_p)
    gx.w8("wEnemyAbility", ab_e)
    gx.w8("wEnemyMoveNum", C(move))
    effect = {"RAIN_DANCE": "WEATHER_EFFECT", "SUNNY_DAY": "WEATHER_EFFECT", "SANDSTORM": "WEATHER_EFFECT",
              "SNOWSCAPE": "WEATHER_EFFECT"}.get(move, "NO_ADDITIONAL_EFFECT")
    gx.w8("wEnemyMoveEffect", C(effect))
    gx.w8("wEnemyMovePower", power if power is not None else (0 if effect == "WEATHER_EFFECT" else 90))
    gx.w8("wEnemyMoveType", C(mtype or "NORMAL"))
    a = gx.call("WeatherAI")["A"]
    return a - 256 if a > 127 else a


for w in WEATHERS[1:]:
    mv = {"RAIN": "RAIN_DANCE", "SUN": "SUNNY_DAY", "SAND": "SANDSTORM", "SNOW": "SNOWSCAPE"}
    for w2, m2 in mv.items():
        got = rate(m2, w)
        report(got == (10 if w2 == w else 0), f"{m2} while the weather is {w}: {got}")
for m in mv.values():
    report(rate(m, "NONE") == 0, f"{m} without weather: 0")
    report(rate(m, "RAIN", ab_p=C("ABILITY_CLOUD_NINE")) == (10 if m == "RAIN_DANCE" else 0),
           f"{m} under the foe's CIEL GRIS in the rain: still useless only for the same weather")

for mv, mtype, w, want in (("FLAMETHROWER", "FIRE", "RAIN", 1), ("FLAMETHROWER", "FIRE", "SUN", 0), ("SURF", "WATER", "SUN", 1),
                           ("SURF", "WATER", "RAIN", 0), ("SOLARBEAM", "GRASS", "SUN", -1), ("SOLARBEAM", "GRASS", "RAIN", 0),
                           ("THUNDER", "ELECTRIC", "RAIN", -1), ("THUNDER", "ELECTRIC", "SUN", 0), ("BLIZZARD", "ICE", "SNOW", -1),
                           ("BLIZZARD", "ICE", "RAIN", 0), ("TACKLE", "NORMAL", "SAND", 0), ("FLAMETHROWER", "FIRE", "NONE", 0)):
    got = rate(mv, w, mtype=mtype)
    report(got == want, f"{mv} in the {w}: {got} for {want}")
    # under a CIEL GRIS (either side) the weather does nothing
    report(rate(mv, w, mtype=mtype, ab_e=C("ABILITY_CLOUD_NINE")) == 0, f"{mv} in the {w} under a CIEL GRIS: 0")
report(rate("FLAMETHROWER", "RAIN", power=0, mtype="FIRE") == 0, "a Fire move without power is not rated")


# ---------------------------------------------------------------- the whole choice
def choice():
    r = gx.call("AIEnemyTrainerChooseMoves")
    hl = r["HL"]
    return sorted(m for i in range(4) for m in [gx.r8(hl, i)] if m)


for modern in (True, False):
    tag = "MODERN" if modern else "GEN 1"
    for w, m in (("RAIN", "RAIN_DANCE"), ("SUN", "SUNNY_DAY"), ("SAND", "SANDSTORM"), ("SNOW", "SNOWSCAPE")):
        setup([m, "BODY_SLAM"], "NONE", modern)
        base = choice()
        setup([m, "BODY_SLAM"], w, modern)
        got = choice()
        report(C(m) in base and C(m) not in got and C("BODY_SLAM") in got, f"{tag}: {m} is dropped once its weather is on: {base} -> {got}")
        other = "SAND" if w != "SAND" else "RAIN"
        setup([m, "BODY_SLAM"], other, modern)
        report(C(m) in choice(), f"{tag}: {m} is still chosen while {other} is on")
    # layer 3 rates the type effectiveness of each move: a weather move (RAIN_DANCE is Water) is skipped, SURF is encouraged
    setup(["RAIN_DANCE", "SURF"], "NONE", modern)
    gx.w8("wBattleMonType1", C("ROCK"))
    gx.w8("wBattleMonType2", C("ROCK"))
    for i in range(4):
        gx.w8("wBuffer", 10, i)
    gx.call("AIMoveChoiceModification3")
    got = [gx.r8("wBuffer", i) for i in range(2)]
    report(got == [10, 9], f"{tag}: layer 3 leaves RAIN_DANCE alone and encourages SURF against a Rock type: {got}")

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
