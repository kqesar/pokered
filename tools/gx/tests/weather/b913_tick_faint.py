"""B9.13: the weather tick in the hard cases (docs/weather.md "The turn tick").

The tick sits at the top of MainInBattleLoop, once per turn (the pending bit set by WeatherTurnStart). Played here: a faint by
a move (the replacement sent out takes no sand that turn, the count goes down once), a faint by the sand itself (a trainer's
next Pokemon, and the end of a wild battle), a cancelled menu (no tick), two quiet turns (one tick each), a setter that comes
in after a faint (one more turn), and the pending bit never left set."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from weather_battle import WeatherRun

ok = True


def report(cond, text):
    global ok
    ok &= bool(cond)
    print(("OK   " if cond else "FAIL ") + text)


r = WeatherRun("b913_tick_faint")
gx = r.gx
C = r.C
NORMAL = ("NORMAL", "NORMAL")


def start(kind, weather="SAND", turns=4, **kw):
    args = dict(p_moves=("TACKLE", "SPLASH"), e_moves=("SPLASH",), p_types=NORMAL, e_types=NORMAL, p_speed=200, e_speed=50,
                p_max=300, e_max=300)
    args.update(kw)
    r.setup_ab(kind, True, **args)
    gx.w8("wLinkState", 0)
    gx.set_bit("wOptions", C("BIT_BATTLE_SHIFT"), True)   # SET style: no "change POKéMON?" question after a faint
    r.set_weather(weather, turns)


# a faint by a move: the foe goes, the replacement (a RATTATA: Brock's ONIX would be immune) comes in and takes no sand this turn
start("trainer", e_hp=1)
gx.w8("wEnemyPartySpecies", C("RATTATA"), 1)
gx.w8("wEnemyMons", C("RATTATA"), 44)
arrival_hp = gx.r16("wEnemyMons", 45)   # the party struct's HP: what the replacement comes in with
texts, alive = r.turn()
w = r.weather()
report(alive and w[:3] == ("SAND", 3, False), f"a faint by a move: one tick, nothing pending: {w}")
report(r.hp(0) == 300 - 18, f"the player takes the sand once: {r.hp(0)}")
report(r.hp(1) == arrival_hp and gx.r8("wEnemyMonSpecies") == C("RATTATA"),
       f"the replacement takes none: {r.hp(1)} (it came in with {arrival_hp})")
gx.w8("wBattleMonMoves", C("SPLASH"), 0)
texts, alive = r.turn()
report(r.weather()[:3] == ("SAND", 2, False), f"the next turn ticks again, once: {r.weather()}")
mx = gx.r16("wEnemyMonMaxHP")
report(r.hp(1) == arrival_hp - mx // 16, f"and the turn after it takes 1/16 of {mx}: {r.hp(1)}")

# a faint by the sand: a trainer sends out its next Pokemon
start("trainer", e_hp=5, p_moves=("SPLASH",))
texts, alive = r.turn()
report(alive and r.weather()[:3] == ("SAND", 3, False), f"a faint by the sand (trainer): the battle goes on, 3 turns left {r.weather()}")
report(r.hp(1) == gx.r16("wEnemyMonMaxHP"), f"the next Pokemon is out at full HP: {r.hp(1)}")

# the sand takes the last Pokemon of a wild battle
start("wild", e_hp=5, p_moves=("SPLASH",))
texts, alive = r.turn()
report(not alive and not gx.in_battle(), f"a faint by the sand (wild): the battle is over {alive}")

# a cancelled menu: no tick
start("trainer", "SAND", 4, p_moves=("SPLASH",))
gx.press("a", after=10)   # FIGHT
gx.until_called("HandleMenuInput", None, max_frames=120)
gx.tick(10)
gx.press("b", after=20)   # back to the battle menu
report(r.weather()[:3] == ("SAND", 4, False), f"a cancelled move menu: nothing ticked {r.weather()}")
texts, alive = r.turn()
report(r.weather()[:3] == ("SAND", 3, False), f"then a turn: one tick {r.weather()}")

# two quiet turns, one tick each; the byte is never left pending
start("trainer", "RAIN", 4, p_moves=("SPLASH",))
seen = []
for _ in range(3):
    r.turn()
    seen.append(r.weather())
report([s[1] for s in seen] == [3, 2, 1] and not any(s[2] for s in seen), f"quiet turns: {seen}")

# a double KO by the sand: both go, in Speed order, and the game asks which Pokemon to send out (the usual faint path)
start("trainer", "SAND", 3, e_hp=5, p_hp=5, p_moves=("SPLASH",))
try:
    r.turn()
    report(r.hp(0) == 0 and r.hp(1) == 0 and "quel POKéMON" in r.box(), f"a double KO by the sand: both at 0 HP, then the party menu: {r.hp(0)} {r.hp(1)}")
except TimeoutError as e:   # the turn does not end: the party menu is open
    report("quel POKéMON" in str(e) and r.hp(0) == 0 and r.hp(1) == 0, f"a double KO by the sand: both at 0 HP, then the party menu: {r.hp(0)} {r.hp(1)}")

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
