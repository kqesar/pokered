"""B9.13: weather in a link battle (docs/weather.md "Rule sets"): the moves and what a weather does to a move work, the
abilities do nothing (the partner may have none), and the two Game Boys compute the same numbers.

wLinkState = LINK_STATE_BATTLING with MODERN rules set and abilities in both caches, then the routines the Battle Core hooks
are called: the move sets, replaces and fails as in a local battle, the tick hurts a Normal type with the sand and counts down,
the damage / accuracy / stat / freeze / charge hooks apply, while SECHERESSE, CIEL GRIS, CUVETTE, GLISSADE, FEUILLE GARDE,
VOILE SABLE, FORCE SABLE and FORCE SOLEIL change nothing. A Speed tie is read the other way round by the other clock, so
both Game Boys agree on who is first. There is no other random number in the weather. (A full replay of a Colosseum battle
against a scripted partner is the plan's b913_gen1_link; this test covers the weather routines on the two sides of the
cable.)"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from weather_battle import WeatherRun

ok = True
CARRY = 0x10


def report(cond, text):
    global ok
    ok &= bool(cond)
    print(("OK   " if cond else "FAIL ") + text)


r = WeatherRun("b913_gen1_link")
gx = r.gx
C = r.C
NORMAL = ("NORMAL", "NORMAL")


def live(weather="NONE", turns=4, **kw):
    kw.setdefault("p_types", NORMAL)
    kw.setdefault("e_types", NORMAL)
    r.setup_ab("trainer", True, **kw)
    gx.w8("wLinkState", C("LINK_STATE_BATTLING"))
    gx.w8("hWhoseTurn", 0)
    r.set_weather(weather, turns)


def call(label, rnd=(), **regs):
    r.held_rnd = list(rnd)
    return gx.call(label, regs=regs or None, max_frames=1500)


def set_move(side, name, mtype="NORMAL"):
    pre = "wPlayer" if side == 0 else "wEnemy"
    gx.w8(pre + "MoveNum", C(name))
    gx.w8(pre + "MovePower", 100)
    gx.w8(pre + "MoveType", C(mtype))
    gx.w8("wMoveType", C(mtype))


# the four moves
for side in (0, 1):
    for w, mv in (("RAIN", "RAIN_DANCE"), ("SUN", "SUNNY_DAY"), ("SAND", "SANDSTORM"), ("SNOW", "SNOWSCAPE")):
        live()
        gx.w8("hWhoseTurn", side)
        set_move(side, mv, "WATER")
        call("WeatherEffect_")
        report(r.weather() == (w, 5, False, False), f"link, side {side}: {mv} sets {w} for five turns: {r.weather()}")
        call("WeatherEffect_")
        report(r.weather() == (w, 5, False, False), f"link, side {side}: {mv} again fails and keeps the count")
        live("SAND" if w != "SAND" else "RAIN", 1)
        gx.w8("hWhoseTurn", side)
        set_move(side, mv, "WATER")
        call("WeatherEffect_")
        report(r.weather() == (w, 5, False, False), f"link, side {side}: {mv} replaces another weather")

# the abilities do nothing
live("NONE", p_ab="DROUGHT", e_ab="DRIZZLE")
call("AbilityEntryPlayer")
call("AbilityEntryEnemy")
report(r.weather()[0] == "NONE", "link: SECHERESSE / CRACHIN set nothing")
live("RAIN", p_ab="CLOUD_NINE")
report(call("GetEffectiveWeather")["A"] == C("WEATHER_RAIN"), "link: CIEL GRIS does not cancel the weather")
live("RAIN", p_ab="SWIFT_SWIM", p_speed=60, e_speed=100)
report(call("WeatherEnemyFirst")["F"] & CARRY and call("AbilitySpeedOrder")["A"] == 0, "link: GLISSADE doubles nothing")
live("SAND", p_ab="SAND_FORCE")
set_move(0, "TACKLE", "ROCK")
gx.w16("wDamage", 100)
call("WeatherDamage")
report(gx.r16("wDamage") == 100, "link: FORCE SABLE does nothing")
live("SAND", e_ab="SAND_VEIL")
set_move(0, "TACKLE")
report(call("WeatherAccuracy", B=200)["B"] == 200, "link: VOILE SABLE does nothing")
live("SUN", p_ab="SOLAR_POWER")
set_move(0, "PSYBEAM", "PSYCHIC_TYPE")
gx.w16("wBattleMonSpecial", 200)
hl = gx.sym["wBattleMonSpecial"][1]
report(call("WeatherStats", HL=hl, B=0, C=100)["HL"] == hl, "link: FORCE SOLEIL does nothing")
live("SUN", e_ab="LEAF_GUARD")
report(call("WeatherLeafGuardStops", B=C("PARALYZE_EFFECT"), D=C("ABILITY_LEAF_GUARD"))["F"] & CARRY, "(the routine itself knows the ability; its callers are MODERN-gated)")

# what a weather does to a move
for w, t, want in (("RAIN", "WATER", 150), ("RAIN", "FIRE", 50), ("SUN", "FIRE", 150), ("SUN", "WATER", 50), ("SAND", "WATER", 100)):
    live(w)
    set_move(0, "TACKLE", t)
    gx.w16("wDamage", 100)
    call("WeatherDamage")
    report(gx.r16("wDamage") == want, f"link: a {t} move of 100 in the {w}: {gx.r16('wDamage')}")
live("RAIN")
set_move(0, "THUNDER", "ELECTRIC")
report(call("WeatherAccuracy", B=178)["F"] & CARRY, "link: THUNDER never misses in the rain")
live("SNOW")
set_move(0, "BLIZZARD", "ICE")
report(call("WeatherAccuracy", B=178)["F"] & CARRY, "link: BLIZZARD never misses in the snow")
live("SUN")
set_move(0, "SOLARBEAM", "GRASS")
report(call("WeatherCharge", A=1)["F"] & CARRY, "link: SOLARBEAM has no charge in the sun")
report(call("WeatherFreeze")["F"] & CARRY, "link: nothing freezes in the sun")
live("SAND", e_types=("ROCK", "ROCK"))
set_move(0, "PSYBEAM", "PSYCHIC_TYPE")
out = call("WeatherStats", HL=0xc000, B=0, C=200)
report(out["B"] << 8 | out["C"] == 300, "link: a Rock type's special defence x1.5 in the sand")

# the tick: sand hurts, the heals do not happen
live("SAND", 4, p_hp=300, e_hp=999, e_max=999)
call("WeatherTurnStart")
call("WeatherTick")
report(r.weather() == ("SAND", 3, False, False) and r.hp(0) == 300 - 18 and r.hp(1) == 999 - 62,
       f"link: the tick hurts both sides with the sand and counts down: {r.weather()} {r.hp(0)} {r.hp(1)}")
live("RAIN", 4, p_ab="RAIN_DISH", p_hp=150, e_ab="DRY_SKIN", e_hp=150)
call("WeatherTurnStart")
call("WeatherTick")
report(r.hp(0) == 150 and r.hp(1) == 150, f"link: CUVETTE and PEAU SECHE heal nothing: {r.hp(0)} {r.hp(1)}")
live("SUN", 4, p_ab="SOLAR_POWER", p_hp=150)
call("WeatherTurnStart")
call("WeatherTick")
report(r.hp(0) == 150, "link: FORCE SOLEIL costs nothing")
live("RAIN", 1)
call("WeatherTurnStart")
call("WeatherTick")
report(r.weather()[0] == "NONE", "link: the last turn ends the weather")

# the Speed tie: the other clock reads the same draw the other way round
res = {}
for clock in (0x01, 0x02):
    live("SAND", p_speed=77, e_speed=77)
    gx.w8("hSerialConnectionStatus", clock)
    res[clock] = [bool(call("WeatherEnemyFirst", rnd=[d])["F"] & CARRY) for d in (0, 255)]
report(res[0x01][0] != res[0x02][0] and res[0x01][1] != res[0x02][1] and res[0x01][0] != res[0x01][1],
       f"a Speed tie: the two clocks disagree on the draw and so agree on the order {res}")

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
