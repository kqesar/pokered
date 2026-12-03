"""B9.13: the four weather moves (DANSE PLUIE, ZENITH, TEMPETESABLE, CHUTE NEIGE), docs/weather.md.

Each move, from each side, in a wild and a trainer battle, under both rule sets: the weather and its five turns (the cast
turn already ticks: four left), the "starts" and "continues" texts; the same weather again fails ("Mais échoue!") and keeps
its count; another weather replaces it with five turns; the duration is five ticks, the fifth one prints the "ends" text
and clears the byte; the turn's tick is pending only between the choice of the moves and the tick (never left set).
The byte is cleared at the start of a battle (wild and trainer states of the harness)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from weather_battle import WeatherRun, MOVES, START, CONTINUE, END, WEATHERS

ok = True


def report(cond, text):
    global ok
    ok &= bool(cond)
    print(("OK   " if cond else "FAIL ") + text)


r = WeatherRun("b913_weather_moves")
gx = r.gx
C = r.C

# ---------------------------------------------------------------- each move, each side, each rule set
for kind in ("wild", "trainer"):
    for modern in (True, False):
        for side in (0, 1):
            for w, move in MOVES.items():
                res = r.play(kind, 0, 0, atk=side, move=move, modern=modern)
                got = r.weather()
                tag = f"{kind}, {'MODERN' if modern else 'GEN 1'}, {'player' if side == 0 else 'enemy'} uses {move}"
                report(got == (w, 4, False, False), f"{tag}: {w} with 4 turns left after the first tick: {got}")
                report(res.said(START[w]) and res.said(CONTINUE[w]), f"{tag}: starts and continues texts: {res.texts}")
                report(not res.said("échoue"), f"{tag}: no failure text")

# ---------------------------------------------------------------- the same weather fails, another replaces it
for kind in ("wild", "trainer"):
    for side in (0, 1):
        for w, move in MOVES.items():
            res = r.play_w(kind, 0, 0, weather=w, turns=3, atk=side, move=move)
            report(res.said("Mais échoue!") and r.weather() == (w, 2, False, False),
                   f"{kind}, {move} while {w} is on: fails and the count goes on (2 left): {res.texts[:3]} {r.weather()}")
            report(not res.said(START[w]), f"{kind}, {move} again: no start text")
        res = r.play_w(kind, 0, 0, weather="SAND", turns=2, atk=side, move="RAIN_DANCE")
        report(r.weather() == ("RAIN", 4, False, False) and res.said(START["RAIN"]),
               f"{kind}: DANSE PLUIE replaces a sandstorm with two turns left: five turns again {r.weather()}")
        res = r.play_w(kind, 0, 0, weather="RAIN", turns=1, atk=side, move="SNOWSCAPE")
        report(r.weather() == ("SNOW", 4, False, False), f"{kind}: CHUTE NEIGE replaces a rain with one turn left {r.weather()}")

# ---------------------------------------------------------------- the duration: five ticks
for modern in (True, False):
    for w, move in MOVES.items():
        # the player uses the weather move every turn: it fails while the weather is on, and casts again once it has ended
        res = r.play("trainer", 0, 0, atk=0, move=move, modern=modern)
        seen = [(r.weather(), res.said(CONTINUE[w]), res.said(END[w]))]
        for _ in range(5):
            texts, alive = r.turn()
            texts = [t for t in texts]
            joined = " ".join(texts)
            seen.append((r.weather(), CONTINUE[w] in joined, END[w] in joined))
        turns = [s[0][1] for s in seen]
        names = [s[0][0] for s in seen]
        tag = f"{'MODERN' if modern else 'GEN 1'} {move}"
        report(turns == [4, 3, 2, 1, 0, 4] and names == [w, w, w, w, "NONE", w], f"{tag}: turns left per turn {turns} {names}")
        report([s[1] for s in seen] == [True, True, True, True, False, True], f"{tag}: 'continues' on the first four ticks, not the fifth, then the new cast {[s[1] for s in seen]}")
        report([s[2] for s in seen] == [False, False, False, False, True, False], f"{tag}: 'ends' on the fifth tick only (the sixth turn casts again) {[s[2] for s in seen]}")
        report(all(not s[0][2] for s in seen), f"{tag}: the pending bit is never left set")

# ---------------------------------------------------------------- the battle starts without weather
for kind in ("wild", "trainer"):
    r.setup_ab(kind, True)
    gx.w8("wBattleWeather", 0x2b)
    # a new battle: the byte is cleared by InitBattleVariables
    gx.call("InitBattleVariables")
    report(gx.r8("wBattleWeather") == 0, f"{kind}: InitBattleVariables clears wBattleWeather")

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
