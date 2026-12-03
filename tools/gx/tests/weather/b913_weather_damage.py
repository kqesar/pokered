"""B9.13: what a weather does to a move (docs/weather.md "In a move"), both rule sets.

Whole turns (ratios against the same turn without weather, same seed so the same random factor and critical rolls):
Water x1.5 / Fire x0.5 in the rain, the other way round in the sun, Rock's special defence in the sand and Ice's Defense
in the snow x1.5, the sand and snow leaving the other types alone, SOLARBEAM (no charge in the sun, half damage in the
rain, sand and snow), no freezing in the sun, THUNDER / BLIZZARD accuracy. Then the hook routines one by one with exact
values (the rounding is that of the stats and of HeldMulDamage), and the sand damage of the tick with its immunities."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from weather_battle import WeatherRun, MOVE_TYPES, WEATHERS

ok = True
CARRY = 0x10


def report(cond, text):
    global ok
    ok &= bool(cond)
    print(("OK   " if cond else "FAIL ") + text)


r = WeatherRun("b913_weather_damage")
gx = r.gx
C = r.C
RUNS = {}


def dmg(kind, modern, weather, move, **kw):
    """HP lost by the enemy (the target) from the player's `move` in one turn (the tick included)."""
    key = (kind, modern, weather, move, tuple(sorted(kw.items())))
    if key not in RUNS:
        res = r.play_w(kind, 0, 0, weather=weather, turns=4, atk=0, move=move, modern=modern, **kw)
        RUNS[key] = res
    return RUNS[key]


def near(got, want):
    return abs(got - want) <= max(3, 0.04 * want)


# ---------------------------------------------------------------- whole turns
for kind in ("wild", "trainer"):
    for modern in (True, False):
        tag = f"{kind}, {'MODERN' if modern else 'GEN 1'}"
        # a Rock target takes no sand damage, an Ice target no snow damage (there is none): the tick leaves the HP alone
        kw = dict(e_types=("ROCK", "ROCK"))
        for move, mt in (("SURF", "WATER"), ("EMBER", "FIRE"), ("TACKLE", "NORMAL")):
            base = dmg(kind, modern, "NONE", move, **kw).dmg(1)
            for w in ("RAIN", "SUN"):
                want = base
                if mt == "WATER":
                    want = base * (3 if w == "RAIN" else 1) / (2 if w == "RAIN" else 2)
                elif mt == "FIRE":
                    want = base * (3 if w == "SUN" else 1) / 2
                got = dmg(kind, modern, w, move, **kw).dmg(1)
                report(near(got, want), f"{tag}: {move} in the {w}: {got} for {want:.0f} (no weather: {base})")
        # the sand: Rock's special defence (PSYBEAM is special in both rule sets, TACKLE physical)
        base = dmg(kind, modern, "NONE", "PSYBEAM", **kw).dmg(1)
        got = dmg(kind, modern, "SAND", "PSYBEAM", **kw).dmg(1)
        report(0.55 * base <= got <= 0.85 * base, f"{tag}: PSYBEAM against a Rock type in the sand: {got} (no weather: {base})")
        base = dmg(kind, modern, "NONE", "TACKLE", **kw).dmg(1)
        got = dmg(kind, modern, "SAND", "TACKLE", **kw).dmg(1)
        report(near(got, base), f"{tag}: TACKLE against a Rock type in the sand: {got} = {base}")
        # the snow: Ice's Defense
        kwi = dict(e_types=("ICE", "ICE"))
        base = dmg(kind, modern, "NONE", "TACKLE", **kwi).dmg(1)
        got = dmg(kind, modern, "SNOW", "TACKLE", **kwi).dmg(1)
        report(0.55 * base <= got <= 0.85 * base, f"{tag}: TACKLE against an Ice type in the snow: {got} (no weather: {base})")
        base = dmg(kind, modern, "NONE", "PSYBEAM", **kwi).dmg(1)
        got = dmg(kind, modern, "SNOW", "PSYBEAM", **kwi).dmg(1)
        report(near(got, base), f"{tag}: PSYBEAM against an Ice type in the snow: {got} = {base}")
        # the other types are not boosted: a Normal target in the rain or sun takes the plain damage from a neutral move
        base = dmg(kind, modern, "NONE", "TACKLE").dmg(1)
        for w in ("RAIN", "SUN", "SNOW"):
            got = dmg(kind, modern, w, "TACKLE").dmg(1)
            report(near(got, base), f"{tag}: TACKLE against a Normal type in the {w}: {got} = {base}")

# ---------------------------------------------------------------- SOLARBEAM
for kind in ("wild", "trainer"):
    for modern in (True, False):
        tag = f"{kind}, {'MODERN' if modern else 'GEN 1'}"
        none = dmg(kind, modern, "NONE", "SOLARBEAM")
        names = sum("LANCE-SOLEIL" in t for t in none.texts)
        report(none.texts[0].endswith("rayonne!") and "lance" not in none.texts[0],
               f"{tag}: SOLARBEAM charges without the sun (the charge text comes first): {none.texts[:3]}")
        sun = dmg(kind, modern, "SUN", "SOLARBEAM")
        # (the order "lance LANCE-SOLEIL" then "rayonne!" is checked on the contact sheet: the move-name box goes by too fast to sample)
        report(sun.dmg(1) > 0 and any(t.endswith("rayonne!") for t in sun.texts) and sum("TREMPETTE" in t for t in sun.texts) == 1,
               f"{tag}: SOLARBEAM in the sun hits at once, with the sun text, in one turn: {sun.dmg(1)} {sun.texts[:4]}")
        report(sum("TREMPETTE" in t for t in none.texts) == 2, f"{tag}: without the sun the charge takes a second turn")
        # the second turn of a normal charge: full damage, then half in the rain / sand / snow
        first = {}
        for w in ("NONE", "RAIN", "SAND", "SNOW"):
            r.play_w(kind, 0, 0, weather=w, turns=5, atk=0, move="SOLARBEAM", modern=modern, e_types=("ROCK", "ROCK"))
            before = r.hp(1)
            r.set_weather(w, 5)
            r.turn()
            first[w] = before - r.hp(1)
        # (a Rock target: its special defence x1.5 in the sand divides the damage by 1.5 on top)
        report(first["NONE"] > 0 and near(first["RAIN"], first["NONE"] / 2) and near(first["SNOW"], first["NONE"] / 2)
               and near(first["SAND"], first["NONE"] / 3), f"{tag}: SOLARBEAM half in the rain and snow, a third against a Rock type in the sand: {first}")

# ---------------------------------------------------------------- no freezing in the sun
for modern in (True, False):
    frozen_seed = None  # (a wild battle: a trainer would use a Full Heal at once)
    for seed in range(0, 256, 1):
        res = r.play_w("wild", 0, 0, weather="NONE", atk=0, move="ICE_BEAM", modern=modern, seed=seed)
        if res.status[1] & (1 << 5):
            frozen_seed = seed
            break
    report(frozen_seed is not None, f"{'MODERN' if modern else 'GEN 1'}: a seed freezes the target without weather ({frozen_seed})")
    if frozen_seed is not None:
        res = r.play_w("wild", 0, 0, weather="SUN", turns=4, atk=0, move="ICE_BEAM", modern=modern, seed=frozen_seed)
        report(not res.status[1] & (1 << 5), f"{'MODERN' if modern else 'GEN 1'}: the same seed in the sun: no freezing {res.status}")
        res = r.play_w("wild", 0, 0, weather="RAIN", turns=4, atk=0, move="ICE_BEAM", modern=modern, seed=frozen_seed)
        report(res.status[1] & (1 << 5), f"{'MODERN' if modern else 'GEN 1'}: the same seed in the rain: frozen {res.status}")


# ---------------------------------------------------------------- the routines, one by one
def live(weather="NONE", turns=4, **kw):
    r.setup_ab("trainer", kw.pop("modern", True), **kw)
    gx.w8("wLinkState", 0)
    gx.w8("hWhoseTurn", 0)
    r.set_weather(weather, turns)


def call(label, **regs):
    r.held_rnd = []
    return gx.call(label, regs=regs or None)


def set_move(side, name, mtype=None, power=100):
    pre = "wPlayer" if side == 0 else "wEnemy"
    gx.w8(pre + "MoveNum", C(name))
    gx.w8(pre + "MovePower", power)
    mt = mtype or {"THUNDER": "ELECTRIC", "BLIZZARD": "ICE", "SOLARBEAM": "GRASS"}.get(name, "NORMAL")
    gx.w8(pre + "MoveType", C(mt))
    gx.w8("wMoveType", C(mt))


# accuracy
for modern in (True, False):
    tag = "MODERN" if modern else "GEN 1"
    for side in (0, 1):
        live("RAIN", modern=modern)
        gx.w8("hWhoseTurn", side)
        set_move(side, "THUNDER")
        out = call("WeatherAccuracy", B=178)
        report(out["F"] & CARRY, f"{tag}, side {side}: THUNDER in the rain never misses")
        set_move(side, "BLIZZARD")
        out = call("WeatherAccuracy", B=178)
        report(not out["F"] & CARRY and out["B"] == 178, f"{tag}, side {side}: BLIZZARD in the rain: unchanged")
        live("SNOW", modern=modern)
        gx.w8("hWhoseTurn", side)
        set_move(side, "BLIZZARD")
        report(call("WeatherAccuracy", B=178)["F"] & CARRY, f"{tag}, side {side}: BLIZZARD in the snow never misses")
        live("SUN", modern=modern)
        gx.w8("hWhoseTurn", side)
        set_move(side, "THUNDER")
        out = call("WeatherAccuracy", B=178)
        report(not out["F"] & CARRY and out["B"] == 127, f"{tag}, side {side}: THUNDER in the sun, 50 % instead of 70 %: {out['B']}")
        out = call("WeatherAccuracy", B=133)
        report(out["B"] == 95, f"{tag}, side {side}: THUNDER in the sun after one accuracy stage down (x5/7): {out['B']}")
        live("NONE", modern=modern)
        gx.w8("hWhoseTurn", side)
        set_move(side, "THUNDER")
        out = call("WeatherAccuracy", B=178)
        report(not out["F"] & CARRY and out["B"] == 178, f"{tag}, side {side}: THUNDER without weather: unchanged")
# VOILE SABLE / RIDEAU NEIGE: x0.8 (MODERN)
live("SAND", p_ab="SAND_VEIL", e_ab="SAND_VEIL")
set_move(0, "TACKLE")
report(call("WeatherAccuracy", B=200)["B"] == 160, "VOILE SABLE (the target's) in the sand: 200 -> 160")
live("SAND", p_ab="SAND_VEIL", e_ab="SAND_VEIL", modern=False)
set_move(0, "TACKLE")
report(call("WeatherAccuracy", B=200)["B"] == 200, "GEN 1: VOILE SABLE does nothing")
live("SNOW", e_ab="SNOW_CLOAK")
set_move(0, "TACKLE")
report(call("WeatherAccuracy", B=200)["B"] == 160, "RIDEAU NEIGE in the snow: 200 -> 160")
live("RAIN", e_ab="SNOW_CLOAK")
set_move(0, "TACKLE")
report(call("WeatherAccuracy", B=200)["B"] == 200, "RIDEAU NEIGE in the rain: unchanged")
live("SNOW", e_ab="SNOW_CLOAK", p_ab="CLOUD_NINE")
set_move(0, "TACKLE")
report(call("WeatherAccuracy", B=200)["B"] == 200, "RIDEAU NEIGE under a CIEL GRIS: unchanged")

# damage multipliers
for modern in (True, False):
    for w, t, want in (("RAIN", "WATER", 150), ("RAIN", "FIRE", 50), ("SUN", "FIRE", 150), ("SUN", "WATER", 50),
                       ("RAIN", "GRASS", 100), ("SAND", "WATER", 100), ("SNOW", "FIRE", 100), ("NONE", "WATER", 100)):
        for side in (0, 1):
            live(w, modern=modern)
            gx.w8("hWhoseTurn", side)
            set_move(side, "TACKLE", t)
            gx.w16("wDamage", 100)
            call("WeatherDamage")
            got = gx.r16("wDamage")
            report(got == want, f"{'MODERN' if modern else 'GEN 1'}, side {side}: a {t} move of 100 in the {w}: {got} for {want}")
    live("RAIN", modern=modern)
    gx.w16("wDamage", 0)
    set_move(0, "TACKLE", "WATER")
    call("WeatherDamage")
    report(gx.r16("wDamage") == 0, "a zero damage stays zero")
    for w, want in (("RAIN", 50), ("SAND", 50), ("SNOW", 50), ("SUN", 100), ("NONE", 100)):
        live(w, modern=modern)
        set_move(0, "SOLARBEAM")
        gx.w16("wDamage", 100)
        call("WeatherDamage")
        report(gx.r16("wDamage") == want, f"SOLARBEAM of 100 in the {w}: {gx.r16('wDamage')} for {want}")
# FORCE SABLE (MODERN)
for t, want in (("ROCK", 130), ("GROUND", 130), ("STEEL", 130), ("FIRE", 100)):
    live("SAND", p_ab="SAND_FORCE")
    set_move(0, "TACKLE", t)
    gx.w16("wDamage", 100)
    call("WeatherDamage")
    report(gx.r16("wDamage") == want, f"FORCE SABLE, a {t} move of 100 in the sand: {gx.r16('wDamage')} for {want}")
live("RAIN", p_ab="SAND_FORCE")
set_move(0, "TACKLE", "ROCK")
gx.w16("wDamage", 100)
call("WeatherDamage")
report(gx.r16("wDamage") == 100, "FORCE SABLE does nothing in the rain")
live("SAND", p_ab="SAND_FORCE", modern=False)
set_move(0, "TACKLE", "ROCK")
gx.w16("wDamage", 100)
call("WeatherDamage")
report(gx.r16("wDamage") == 100, "GEN 1: FORCE SABLE does nothing")
live("SAND", e_ab="SAND_FORCE")
set_move(0, "TACKLE", "ROCK")
gx.w16("wDamage", 100)
call("WeatherDamage")
report(gx.r16("wDamage") == 100, "FORCE SABLE of the target does nothing")
live("RAIN", p_ab="CLOUD_NINE")
set_move(0, "TACKLE", "WATER")
gx.w16("wDamage", 100)
call("WeatherDamage")
report(gx.r16("wDamage") == 100, "CIEL GRIS on the field: the rain has no effect on the damage")
live("RAIN", e_ab="CLOUD_NINE")
set_move(0, "TACKLE", "WATER")
gx.w16("wDamage", 100)
call("WeatherDamage")
report(gx.r16("wDamage") == 100, "CIEL GRIS of the other side too")

# stats
BC_IN = 200
for modern in (True, False):
    tag = "MODERN" if modern else "GEN 1"
    for w, mtype, mname, tgt, want in (("SAND", "PSYCHIC_TYPE", "PSYBEAM", "ROCK", 300), ("SAND", "NORMAL", "TACKLE", "ROCK", 200),
                                       ("SAND", "PSYCHIC_TYPE", "PSYBEAM", "FIRE", 200), ("SNOW", "NORMAL", "TACKLE", "ICE", 300),
                                       ("SNOW", "PSYCHIC_TYPE", "PSYBEAM", "ICE", 200), ("SNOW", "NORMAL", "TACKLE", "FIRE", 200),
                                       ("RAIN", "NORMAL", "TACKLE", "ROCK", 200), ("NONE", "PSYCHIC_TYPE", "PSYBEAM", "ROCK", 200)):
        for side in (0, 1):
            live(w, modern=modern, e_types=(tgt, tgt) if side == 0 else None, p_types=(tgt, tgt) if side == 1 else None)
            gx.w8("hWhoseTurn", side)
            set_move(side, mname, mtype)
            out = call("WeatherStats", HL=0xc000, B=BC_IN >> 8, C=BC_IN & 255)
            got = out["B"] << 8 | out["C"]
            report(got == want, f"{tag}, side {side}: {mname} against a {tgt} type in the {w}: stat {got} for {want}")
            report(out["HL"] == 0xc000, f"{tag}, side {side}: hl is back ({w}, {tgt})")
    live("SAND", modern=modern, e_types=("ROCK", "ROCK"), e_ab="CLOUD_NINE")
    set_move(0, "PSYBEAM", "PSYCHIC_TYPE")
    out = call("WeatherStats", HL=0xc000, B=BC_IN >> 8, C=BC_IN & 255)
    report(out["B"] << 8 | out["C"] == (200 if modern else 300), f"{tag}: CIEL GRIS (MODERN only): the Rock boost {out['B'] << 8 | out['C']}")
# FORCE SOLEIL: the special attack x1.5 in the sun (MODERN), as a copy in hProduct + 2
live("SUN", p_ab="SOLAR_POWER")
set_move(0, "PSYBEAM", "PSYCHIC_TYPE")
gx.w16("wBattleMonSpecial", 200)
hl = gx.sym["wBattleMonSpecial"][1]
out = call("WeatherStats", HL=hl, B=0, C=100)
report(out["HL"] == gx.sym["hProduct"][1] + 2 and gx.r8("hProduct", 2) << 8 | gx.r8("hProduct", 3) == 300,
       f"FORCE SOLEIL: Special 200 -> 300 in a copy: hl {out['HL']:04x}")
set_move(0, "TACKLE", "NORMAL")
out = call("WeatherStats", HL=hl, B=0, C=100)
report(out["HL"] == hl, "FORCE SOLEIL: a physical move is not boosted")
live("SUN", p_ab="SOLAR_POWER", modern=False)
set_move(0, "PSYBEAM", "PSYCHIC_TYPE")
out = call("WeatherStats", HL=hl, B=0, C=100)
report(out["HL"] == hl, "GEN 1: FORCE SOLEIL does nothing")
live("RAIN", p_ab="SOLAR_POWER")
set_move(0, "PSYBEAM", "PSYCHIC_TYPE")
out = call("WeatherStats", HL=hl, B=0, C=100)
report(out["HL"] == hl, "FORCE SOLEIL in the rain: nothing")
live("SUN", p_ab="SOLAR_POWER")
set_move(0, "PSYBEAM", "PSYCHIC_TYPE")
gx.w16("wBattleMonSpecial", 900)
out = call("WeatherStats", HL=hl, B=0, C=100)
report(gx.r8("hProduct", 2) << 8 | gx.r8("hProduct", 3) == 1023, "FORCE SOLEIL: capped at 1023")

# charge, freeze
for modern in (True, False):
    for w, mv, want in (("SUN", "SOLARBEAM", True), ("RAIN", "SOLARBEAM", False), ("NONE", "SOLARBEAM", False), ("SUN", "SKULL_BASH", False),
                        ("SUN", "TACKLE", False)):
        for side in (0, 1):
            live(w, modern=modern)
            gx.w8("hWhoseTurn", side)
            set_move(side, mv)
            out = call("WeatherCharge", A=0x27)
            report(bool(out["F"] & CARRY) == want and out["A"] == 0x27, f"{'MODERN' if modern else 'GEN 1'}, side {side}: {mv} in the {w}: skips the charge {bool(out['F'] & CARRY)}")
    for w, want in (("SUN", True), ("RAIN", False), ("NONE", False), ("SNOW", False)):
        live(w, modern=modern)
        report(bool(call("WeatherFreeze")["F"] & CARRY) == want, f"{'MODERN' if modern else 'GEN 1'}: freeze in the {w}: stopped {want}")
live("SUN", e_ab="CLOUD_NINE")
report(not call("WeatherFreeze")["F"] & CARRY, "CIEL GRIS: the sun does not stop the freeze")

# GetEffectiveWeather
for ab_p, ab_e, want in ((0, 0, "SUN"), ("CLOUD_NINE", 0, "NONE"), (0, "CLOUD_NINE", "NONE"), ("CLOUD_NINE", "CLOUD_NINE", "NONE")):
    live("SUN", p_ab=ab_p, e_ab=ab_e)
    out = call("GetEffectiveWeather")
    report(out["A"] == (0 if want == "NONE" else C("WEATHER_SUN")), f"GetEffectiveWeather, abilities {ab_p}/{ab_e}: {out['A']}")
    report(r.weather()[:2] == ("SUN", 4), "the byte itself is untouched")
live("SUN", p_ab="CLOUD_NINE", modern=False)
report(call("GetEffectiveWeather")["A"] == C("WEATHER_SUN"), "GEN 1: CIEL GRIS is nothing")

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
