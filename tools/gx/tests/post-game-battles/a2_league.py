"""A2: Elite Four / Champion teams, first run vs rematch, through the real rooms.
usage: a2_league.py [rematch|first] [stop_after_n_battles] (default: rematch)"""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

rematch = len(sys.argv) < 2 or sys.argv[1] == "rematch"
stop_after = int(sys.argv[2]) if len(sys.argv) > 2 else 99
name = "a2_league_" + ("rematch" if rematch else "first_run")
gx = GX(name, video=True)
gx.boot_debug()
gx.set_event("EVENT_BEAT_ELITE_FOUR", rematch)
gx.caption = "Hall of Fame done: " + ("yes" if rematch else "no")
gx.fly_to("INDIGO_PLATEAU")
gx.enter("up")
gx.walk_to(8, 0)
results = []


def battle(label, talk_from=None, trigger=None):
    gx.settle()
    if talk_from:
        gx.walk_to(*talk_from)
        gx.press("up")
    if trigger:
        gx.walk_to(*trigger)
    gx.caption = label
    if not gx.a_until(gx.in_battle, 60, gap=20):
        gx.snap("fail")
        gx.close()
        raise SystemExit(f"{label}: no battle at {gx.pos()} map {gx.cur_map()}")
    gx.wait_until(lambda: gx.r8("wEnemyPartyCount") > 0, 300)
    team = gx.enemy_party()
    print(f"{label}: party #{gx.r8('wTrainerNo')} {team}")
    gx.caption = f"{label} party #{gx.r8('wTrainerNo')}"
    gx.tick(240)
    gx.press("a")
    gx.wait_until(lambda: gx.r8("wEnemyMonSpecies") != 0, 300)
    gx.tick(100)
    gx.snap(label.lower())
    gx.win_battle()
    results.append((label, team))
    if len(results) >= stop_after:
        gx.close()
        raise SystemExit


battle("Lorelei", talk_from=(5, 3))
gx.walk_to(4, 0)
battle("Bruno", talk_from=(5, 3))
gx.walk_to(4, 0)
battle("Agatha", talk_from=(5, 3))
gx.walk_to(4, 0)
battle("Lance", trigger=(6, 2))    # Lance engages when the player reaches (6, 2)
gx.walk_to(5, 0)
battle("Champion")                 # the room script walks the player to the rival
gx.hold_still(1)
gx.close()
print("video:", gx.video_path)
