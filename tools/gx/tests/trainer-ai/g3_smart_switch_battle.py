"""G3 in a real battle (video): Bruno's rematch leads with Hitmontop (Fighting)
against the player's Mewtwo (Psychic). The smart AI should withdraw it for a mon
that resists Psychic, and send out a good matchup when one of its mons faints."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

gx = GX("g3_smart_switch", video=True)
gx.boot_debug()
gx.encounters = False
gx.watch("SwitchEnemyMon", "EnemySendOutFirstMon")
x, y = gx.warp_door(0, "BRUNOS_ROOM", 1)  # Red's house door -> Bruno's room
gx.walk_to(x, y)
gx.wait_ready(extra=30)
gx.settle()
gx.walk_to(5, 3)
gx.press("up")
gx.caption = "Bruno rematch: smart switching"
assert gx.a_until(gx.in_battle, 40, gap=20), "no battle"
gx.wait_until(lambda: gx.r8("wEnemyMonSpecies") != 0, 900)
assert gx.battle_menu()
print("Bruno's party:", gx.enemy_party())
lead = gx.species.get(gx.r8("wEnemyMonSpecies"))
print("lead:", lead)
gx.w8("wBattleMonMoves", gx.const("GROWL"))      # don't KO anything
for turn in range(1, 9):
    before = gx.hits["SwitchEnemyMon"]
    gx.battle_turn()
    now = gx.species.get(gx.r8("wEnemyMonSpecies"))
    if gx.hits["SwitchEnemyMon"] > before:
        print(f"turn {turn}: Bruno withdrew {lead} and sent out {now}")
        gx.snap("01_switched")
        break
else:
    print("no switch in 8 turns")
# KO the active mon: which replacement comes next?
gx.caption = "Replacement choice"
active = gx.species.get(gx.r8("wEnemyMonSpecies"))
gx.w8("wBattleMonMoves", gx.const("PSYCHIC_M"))
gx.w16("wEnemyMonHP", 1)
sends = gx.hits["EnemySendOutFirstMon"]
gx.battle_turn()
gx.until(lambda: gx.hits["EnemySendOutFirstMon"] > sends or not gx.in_battle(), max_frames=1200)
gx.battle_menu()
print(f"{active} fainted, Bruno sent out {gx.species.get(gx.r8('wEnemyMonSpecies'))}")
gx.snap("02_replacement")
gx.hold_still(1)
gx.close()
print("video:", gx.video_path)
