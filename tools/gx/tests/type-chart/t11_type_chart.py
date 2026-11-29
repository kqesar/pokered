"""11: Gen 6+ type chart. Each case starts a wild battle against a level 100
defender, gives the player's mon the attacking move and reads the effectiveness
the battle engine applied (wDamageMultipliers when DisplayEffectiveness runs)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

CASES = [  # move, defender, expected multiplier (x10), Gen 1 value
    ("SHADOW_BALL", "KADABRA", 20, 0),       # Ghost -> Psychic
    ("MOONBLAST", "ARBOK", 5, 20),           # Fairy -> Poison
    ("MOONBLAST", "CHARMANDER", 5, 10),      # Fairy -> Fire
    ("FLASH_CANNON", "STARMIE", 5, 10),      # Steel -> Water (/Psychic)
    ("WING_ATTACK", "STEELIX", 5, 10),       # Flying -> Steel (/Ground)
    ("ICE_BEAM", "CHARMANDER", 5, 10),       # Ice -> Fire
    ("X_SCISSOR", "ARBOK", 5, 20),           # Bug -> Poison
    ("SLUDGE", "BUTTERFREE", 10, 20),        # Poison -> Bug (/Flying)
    ("DARK_PULSE", "KADABRA", 20, None),     # Dark -> Psychic (unchanged)
]
seen = []
gx = GX("t11_type_chart", video=True)
gx.boot_debug()
gx.watch("DisplayBattleMenu", "HandleMenuInput")
gx.pb.hook_register(*gx.sym["DisplayEffectiveness"],
                    lambda _: seen.append(gx.r8("wDamageMultipliers") & 0x7F), None)
results = []
for move, mon, expected, gen1 in CASES:
    gx.caption = f"{move} vs {mon}"
    gx.set_bit("wStatusFlags4", gx.const("BIT_NO_BATTLES"), False)
    gx.w8("wPartyMon1Status", 0)
    gx.w8("wCurEnemyLevel", 100)
    gx.w8("wCurOpponent", gx.const(mon))
    if not gx.until_called("DisplayBattleMenu", max_frames=1200):
        gx.snap("fail"); gx.close()
        raise SystemExit(f"no battle for {move} vs {mon}: in_battle={gx.in_battle()} ready={gx.ready()}")
    gx.w8("wBattleMonStatus", 0)             # sleep / paralysis from the last case
    # the debug party's DVs are random: make the player faster than the level 100 foe (else its
    # attack is the first effectiveness seen) and unkillable, so every case reads the player's move
    gx.w16("wBattleMonSpeed", 999)
    gx.w16("wBattleMonHP", 999)
    gx.w16("wBattleMonMaxHP", 999)
    gx.w8("wBattleMonMoves", gx.const(move))
    gx.w8("wBattleMonPP", 10)
    gx.until_called("HandleMenuInput", None, max_frames=120)
    gx.tick(10)
    for attempt in range(6):                  # a miss or a lost turn (paralysis, flinch...) is RNG: try again
        del seen[:]
        n = gx.hits["DisplayBattleMenu"]
        gx.press("a", after=30)               # FIGHT
        gx.press("a", after=10)               # first move
        gx.until(lambda: seen or gx.r8("wMoveMissed"), max_frames=900)
        got = seen[0] if seen else (0 if gx.r8("wMoveMissed") else None)
        if got:
            break
        gx.until(lambda: gx.hits["DisplayBattleMenu"] > n, max_frames=1500)
        gx.until_called("HandleMenuInput", None, max_frames=120)
        gx.tick(10)
    gx.tick(60)
    gx.snap(f"{move.lower()}_vs_{mon.lower()}")
    results.append((move, mon, got, expected, gen1))
    print(f"{move:13s} vs {mon:11s} got {got}  expected {expected}  (Gen 1 chart: {gen1})"
          f"  {'OK' if got == expected else 'FAIL'}")
    gx.battle_menu()
    if not gx.run_away():
        gx.win_battle()
    gx.settle()
    gx.wait_ready(extra=30)
gx.close()
print("video:", gx.video_path)
print("all OK" if all(r[2] == r[3] for r in results) else "FAILURES")
