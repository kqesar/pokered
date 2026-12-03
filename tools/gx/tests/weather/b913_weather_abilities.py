"""B9.13: the 15 weather abilities (docs/weather.md "Abilities"), MODERN only.

The setters on entry (SECHERESSE, CRACHIN, SABLE VOLANT: five turns, +1 after a faint, a weather that is already on stays, the
faster side enters first at the battle start), the tick (sand damage and its immunities by type and by ability, CUVETTE, PEAU
SECHE, CORPS GEL, FORCE SOLEIL, HYDRATATION, the tick order by Speed with the doublers), the Speed doublers in the turn order,
FEUILLE GARDE, CIEL GRIS. Under the GEN 1 rules and in a link battle no ability does anything, while the sand still hurts."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from weather_battle import WeatherRun, WEATHERS

ok = True
CARRY = 0x10


def report(cond, text):
    global ok
    ok &= bool(cond)
    print(("OK   " if cond else "FAIL ") + text)


r = WeatherRun("b913_weather_abilities")
gx = r.gx
C = r.C
NORMAL = ("NORMAL", "NORMAL")


def live(weather="NONE", turns=4, modern=True, **kw):
    r.setup_ab("trainer", modern, **kw)
    gx.w8("wLinkState", 0)
    gx.w8("hWhoseTurn", 0)
    r.set_weather(weather, turns)


def call(label, rnd=(), **regs):
    r.held_rnd = list(rnd)
    return gx.call(label, regs=regs or None)


def tick(side, ab, weather, **kw):
    """HP change of the holder (positive = heals) over one turn of SPLASH against SPLASH, plus the result object."""
    kw = dict(kw)
    hp = kw.pop("hp", 150)
    modern = kw.pop("modern", True)
    pre = "p_" if side == 0 else "e_"
    kw[pre + "hp"] = hp
    res = r.play_w("trainer", side, ab, weather=weather, turns=4, atk=1 - side, move="SPLASH", modern=modern, **kw)
    return res.hp[side] - hp, res


# ---------------------------------------------------------------- the setters
SETTERS = (("DROUGHT", "SUN"), ("DRIZZLE", "RAIN"), ("SAND_STREAM", "SAND"))
for ab, w in SETTERS:
    for side in (0, 1):
        for start in ("NONE", "RAIN", "SAND", "SUN", "SNOW"):
            kw = dict(p_ab=ab) if side == 0 else dict(e_ab=ab)
            live(start, 2, **kw)
            gx.w8("wBattleGXFlags3", 0)
            gx.w8("wCurrentMenuItem", 1)  # (the enemy's entry needs a non-zero cursor: no shift-style switch pending)
            call("AbilityEntryPlayer" if side == 0 else "AbilityEntryEnemy")
            got = r.weather()
            want = (w, 5, False, False) if start != w else (w, 2, False, False)
            report(got == want, f"{ab} of side {side} enters on {start} (2 turns left): {got} for {want}")
        # it came in after a faint, during the turn: one turn more
        kw = dict(p_ab=ab) if side == 0 else dict(e_ab=ab)
        live("NONE", **kw)
        gx.w8("wBattleGXFlags3", 1 << side)
        gx.w8("wCurrentMenuItem", 1)
        call("AbilityEntryPlayer" if side == 0 else "AbilityEntryEnemy")
        report(r.weather() == (w, 6, False, False), f"{ab} of side {side} after a faint: six turns {r.weather()}")
    for label, kw in (("GEN 1", dict(modern=False)),):
        live("NONE", p_ab=ab, **kw)
        call("AbilityEntryPlayer")
        report(r.weather()[0] == "NONE", f"{ab}, {label}: no weather")
    live("NONE", p_ab=ab)
    gx.w8("wLinkState", C("LINK_STATE_BATTLING"))
    call("AbilityEntryPlayer")
    report(r.weather()[0] == "NONE", f"{ab}, link battle: no weather")

# both enter at the battle start: the faster acts first, so the slower setter's weather stays
for p_speed, e_speed, want in ((100, 60, "RAIN"), (60, 100, "SUN"), (100, 100, None)):
    outcomes = set()
    for rnd in (0, 255):
        live("NONE", p_ab="DROUGHT", e_ab="DRIZZLE", p_speed=p_speed, e_speed=e_speed)
        gx.w8("wBattleGXFlags", 1 << C("BIT_BATTLE_ENEMY_ENTRY"))
        call("AbilityEntryPlayer", rnd=[rnd])
        outcomes.add(r.weather()[0])
    report(outcomes == {want} if want else outcomes <= {"SUN", "RAIN"}, f"battle start, speeds {p_speed}/{e_speed}: {outcomes}")
live("NONE", p_ab="DROUGHT", e_ab="DRIZZLE", p_speed=60, e_speed=60)
for clock in (0x01, 0x02):
    seen = set()
    for rnd in (0, 255):
        live("NONE", p_ab="DROUGHT", e_ab="DRIZZLE", p_speed=60, e_speed=60)
        gx.w8("hSerialConnectionStatus", clock)
        gx.w8("wBattleGXFlags", 1 << C("BIT_BATTLE_ENEMY_ENTRY"))
        call("AbilityEntryPlayer", rnd=[rnd])
        seen.add((rnd, r.weather()[0]))
    report(len({w for _, w in seen}) == 2, f"a Speed tie goes by the draw ({seen})")
# the tie rule is mirrored on the two Game Boys of a cable battle
res = {}
for clock in (0x01, 0x02):
    live("NONE", p_ab="DROUGHT", e_ab="DRIZZLE", p_speed=60, e_speed=60)
    gx.w8("hSerialConnectionStatus", clock)
    gx.w8("wBattleGXFlags", 1 << C("BIT_BATTLE_ENEMY_ENTRY"))
    call("AbilityEntryPlayer", rnd=[0])
    res[clock] = r.weather()[0]
report(res[0x01] != res[0x02], f"a tie with the same draw is read the other way round by the other clock: {res}")

# CIEL GRIS: the weather is on, the effects are not
for side in (0, 1):
    kw = dict(p_ab="CLOUD_NINE") if side == 0 else dict(e_ab="CLOUD_NINE")
    live("RAIN", 3, **kw)
    gx.w8("wCurrentMenuItem", 1)
    call("AbilityEntryPlayer" if side == 0 else "AbilityEntryEnemy")
    report(r.weather() == ("RAIN", 3, False, False), f"CIEL GRIS of side {side} entering leaves the byte alone")

# ---------------------------------------------------------------- the tick
for side in (0, 1):
    tag = f"side {side}"
    for ab, w, want in (("RAIN_DISH", "RAIN", 18), ("RAIN_DISH", "SUN", 0), ("RAIN_DISH", "SAND", -18), ("DRY_SKIN", "RAIN", 37),
                        ("DRY_SKIN", "SUN", -37), ("DRY_SKIN", "SNOW", 0), ("ICE_BODY", "SNOW", 18), ("ICE_BODY", "RAIN", 0),
                        ("SOLAR_POWER", "SUN", -37), ("SOLAR_POWER", "RAIN", 0), (0, "RAIN", 0), (0, "SUN", 0), (0, "SNOW", 0),
                        (0, "SAND", -18)):
        got, res = tick(side, ab, w)
        report(got == want, f"{tag}: {ab or 'no ability'} in the {w}: {got:+d} for {want:+d}")
        # GEN 1 rules: the abilities do nothing, the sand still hurts
        if ab:
            got, res = tick(side, ab, w, modern=False)
            report(got == (-18 if w == "SAND" else 0), f"{tag}: GEN 1, {ab} in the {w}: {got:+d}")
    for ab in ("SAND_VEIL", "SAND_RUSH", "SAND_FORCE", "OVERCOAT", "MAGIC_GUARD"):
        got, res = tick(side, ab, "SAND")
        report(got == 0, f"{tag}: {ab} takes no sand damage: {got:+d}")
    for t in ("ROCK", "GROUND", "STEEL"):
        kw = {("p_types" if side == 0 else "e_types"): (t, t)}
        got, res = tick(side, 0, "SAND", **kw)
        report(got == 0, f"{tag}: a {t} type takes no sand damage")
        got, res = tick(side, 0, "SAND", modern=False, **kw)
        report(got == 0, f"{tag}: GEN 1: a {t} type takes no sand damage")
    for t in ("FIRE", "ICE", "FLYING"):
        kw = {("p_types" if side == 0 else "e_types"): (t, t)}
        got, res = tick(side, 0, "SAND", **kw)
        report(got == -18, f"{tag}: a {t} type takes the sand: {got:+d}")
    got, res = tick(side, 0, "SAND", hp=1)
    report(res.hp[side] == 0, f"{tag}: the sand takes the last HP")
    # CIEL GRIS of the other side: the weather does nothing
    kw = {("e_ab" if side == 0 else "p_ab"): "CLOUD_NINE"}
    got, res = tick(side, 0, "SAND", **kw)
    report(got == 0, f"{tag}: sand under the foe's CIEL GRIS: no damage")
    got, res = tick(side, "RAIN_DISH", "RAIN", **kw)
    report(got == 0, f"{tag}: CUVETTE under the foe's CIEL GRIS: no heal")
    # full HP: no heal, no text
    got, res = tick(side, "RAIN_DISH", "RAIN", hp=300)
    report(got == 0 and not res.said("PV"), f"{tag}: CUVETTE at full HP: nothing")
    # the other side is hurt too (999 HP: 62 lost)
    got, res = tick(side, 0, "SAND")
    report(res.hp[1 - side] == 999 - 62, f"{tag}: the foe takes the sand as well: {res.hp}")

# HYDRATATION cures the status in the rain, not elsewhere
for side in (0, 1):
    st = 1 << 3  # poison
    pre = "p_" if side == 0 else "e_"
    for w, cured in (("RAIN", True), ("SUN", False), ("NONE", False)):
        res = r.play_w("wild", side, "HYDRATION", weather=w, turns=4, atk=1 - side, move="SPLASH", **{pre + "status": st})
        report((res.status[side] == 0) == cured, f"side {side}: HYDRATATION in the {w}: status {res.status[side]} (cured {cured})")
    res = r.play_w("wild", side, "HYDRATION", weather="RAIN", turns=4, atk=1 - side, move="SPLASH", modern=False, **{pre + "status": st})
    report(res.status[side] == st, f"side {side}: GEN 1: HYDRATATION cures nothing")

# the tick: damage and heals use the max HP of each side (the other side's numbers do not leak)
res = r.play_w("trainer", 0, "SOLAR_POWER", weather="SUN", turns=4, atk=1, move="SPLASH", e_ab="SOLAR_POWER", p_max=160, e_max=800, e_hp=800, p_hp=160)
report(res.hp == (160 - 20, 800 - 100), f"each side loses 1/8 of its own max HP: {res.hp}")

# Speed order of the tick
for p_speed, e_speed, pab, eab, w, want_enemy_first in ((100, 60, 0, 0, "SAND", False), (60, 100, 0, 0, "SAND", True),
                                                       (60, 100, "SWIFT_SWIM", 0, "RAIN", False), (60, 100, "SWIFT_SWIM", 0, "SUN", True),
                                                       (60, 100, 0, "CHLOROPHYLL", "SUN", True), (60, 100, 0, "SAND_RUSH", "SAND", True),
                                                       (60, 100, "SAND_RUSH", 0, "SAND", False), (60, 100, "CHLOROPHYLL", 0, "SUN", False),
                                                       (100, 200, "SWIFT_SWIM", "SWIFT_SWIM", "RAIN", True)):
    live(w, 4, p_ab=pab, e_ab=eab, p_speed=p_speed, e_speed=e_speed)
    out = call("WeatherEnemyFirst")
    report(bool(out["F"] & CARRY) == want_enemy_first, f"tick order, speeds {p_speed}/{e_speed}, {pab}/{eab} in the {w}: enemy first {bool(out['F'] & CARRY)}")
live("SAND", 4, p_ab="SWIFT_SWIM", p_speed=60, e_speed=200)
out = call("WeatherEnemyFirst")
report(out["F"] & CARRY, "a doubler that is not in its weather doubles nothing")
live("RAIN", 4, p_ab="SWIFT_SWIM", p_speed=60, e_speed=100, modern=False)
report(call("WeatherEnemyFirst")["F"] & CARRY, "GEN 1: GLISSADE doubles nothing")
live("RAIN", 4, p_ab="SWIFT_SWIM", p_speed=60, e_speed=100, e_ab="CLOUD_NINE")
report(call("WeatherEnemyFirst")["F"] & CARRY, "CIEL GRIS: GLISSADE doubles nothing")
live("RAIN", 4, p_ab="SWIFT_SWIM", p_speed=0x0300, e_speed=0x0400)
report(not call("WeatherEnemyFirst")["F"] & CARRY, "a 16-bit Speed is doubled in full (768 -> 1536 against 1024)")

# the order of a turn: the doublers against the stat comparison of the Battle Core
for p_speed, e_speed, pab, w, modern, player_first in ((60, 100, 0, "SUN", True, False), (60, 100, "CHLOROPHYLL", "SUN", True, True),
                                                       (60, 100, "CHLOROPHYLL", "RAIN", True, False), (60, 100, "CHLOROPHYLL", "SUN", False, False),
                                                       (60, 100, "SWIFT_SWIM", "RAIN", True, True), (60, 100, "SAND_RUSH", "SAND", True, True),
                                                       (100, 60, 0, "SUN", True, True), (100, 60, "CHLOROPHYLL", "SUN", True, True)):
    res = r.play_w("trainer", 0, pab, weather=w, turns=4, atk=0, move="TACKLE", foe_move="TACKLE", modern=modern,
                   p_speed=p_speed, e_speed=e_speed, e_types=("ROCK", "ROCK") if w == "SAND" else NORMAL)
    first = next((t for t in res.texts if "lance" in t), "")
    report(first.startswith("MEWTWO") == player_first,
           f"turn order, {p_speed} vs {e_speed}, {pab or 'no ability'} in the {w}, {'MODERN' if modern else 'GEN 1'}: {first}")

# ---------------------------------------------------------------- FEUILLE GARDE
for mv in ("THUNDER_WAVE", "LOVELY_KISS", "TOXIC", "GLARE", "HYPNOSIS"):  # (wild battles: a trainer cures a status with an item at once)
    # a seed on which the move lands without weather (the accuracy roll is the core's)
    seed = next((sd for sd in range(40) if r.play_w("wild", 1, "LEAF_GUARD", weather="NONE", atk=0, move=mv, seed=sd).status[1]), None)
    report(seed is not None, f"{mv} lands on seed {seed} without weather")
    for w, held in (("SUN", True), ("NONE", False), ("RAIN", False)):
        res = r.play_w("wild", 1, "LEAF_GUARD", weather=w, turns=4, atk=0, move=mv, seed=seed or 0)
        report((res.status[1] == 0) == held, f"FEUILLE GARDE in the {w} against {mv}: status {res.status[1]} (stopped {held}) {res.texts[:4]}")
    res = r.play_w("wild", 1, "LEAF_GUARD", weather="SUN", turns=4, atk=0, move=mv, modern=False, seed=seed or 0)
    report(res.status[1] != 0, f"GEN 1: FEUILLE GARDE in the sun against {mv}: the status lands")
res = r.play_w("wild", 1, "LEAF_GUARD", weather="SUN", turns=4, atk=0, move="THUNDER_WAVE", foe_ab="CLOUD_NINE", seed=next(sd for sd in range(40) if r.play_w("wild", 1, "LEAF_GUARD", weather="NONE", atk=0, move="THUNDER_WAVE", seed=sd).status[1]))
report(res.status[1] != 0, "FEUILLE GARDE under a CIEL GRIS: the sun is off, the status lands")
# REPOS in the sun
for w, slept in (("SUN", False), ("NONE", True)):
    res = r.play_w("trainer", 0, "LEAF_GUARD", weather=w, turns=4, atk=0, move="REST", p_hp=100)
    report((res.status[0] & 7 != 0) == slept, f"REPOS with FEUILLE GARDE in the {w}: status {res.status[0]} (slept {slept}) {res.texts[:3]}")
# FEUILLE GARDE does not stop confusion or stat drops
res = r.play_w("wild", 1, "LEAF_GUARD", weather="SUN", turns=4, atk=0, move="GROWL")
report(res.mods[1][0] == 6, f"FEUILLE GARDE in the sun: GROWL still works: {res.mods[1]}")

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
