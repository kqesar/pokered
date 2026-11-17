"""B5.5 happiness when both mons faint on the same move (SELFDESTRUCT here; recoil does the
same). Gen 1 checks the foe first: HandleEnemyMonFainted > FaintEnemyPokemon removes the
fainted player mon itself (RemoveFaintedPlayerMon), without HandlePlayerMonFainted. Crystal
still applies the faint event then (UpdateBattleStateAndExperienceAfterEnemyFaint >
UpdateFaintedPlayerMon), so the player's mon loses FAINTED (or BEATENBYSTRONGFOE) once.

The other order (the foe's SELFDESTRUCT knocks the player's mon out first) goes through
HandlePlayerMonFainted, which calls FaintEnemyPokemon in turn: still exactly one event."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import happiness_tools as H

gx = GX("h7_double_faint")
gx.boot_debug()
gx.encounters = False
C = gx.const
check, verdict = H.checker()
gx.watch("DisplayListMenuID", "DisplayPartyMenu", "HandleMenuInput", "DisplayBattleMenu",
         "FaintEnemyPokemon", "HandlePlayerMonFainted", "HandleEnemyMonFainted")
PIDGEY = 5
SELFDESTRUCT = C("SELFDESTRUCT")


def need(cond, what):
    if not cond:
        gx.snap("fail")
        gx.close()
        raise SystemExit(f"FAIL {what} (caption {gx.caption!r})")


def use_first_move():
    gx.press("a", after=10)                 # FIGHT
    gx.until_called("HandleMenuInput", None, max_frames=120)
    gx.menu_select(0)
    gx.press("a", after=10)


# The lead is the level-5 Pidgey (Mewtwo is level 100: never 30 levels below a foe).
H.swap_party(gx, 0, PIDGEY)
check("Pidgey leads", gx.species.get(gx.r8("wPartySpecies")) == "PIDGEY" and gx.r8("wPartyMon1Level") == 5)

# ---------------------------------------------------------------- the player's SELFDESTRUCT
for foe, event in ((6, "HAPPINESS_FAINTED"), (40, "HAPPINESS_BEATENBYSTRONGFOE")):
    for value in H.BANDS:
        gx.caption = f"player SELFDESTRUCT vs level {foe} at {value}"
        for attempt in range(4):              # a miss (the user faints alone) is played again
            H.set_all_happy(gx, 33)
            H.set_happy(gx, 0, value)
            gx.w8("wPartyMon1Level", 5)
            gx.w16("wPartyMon1HP", 19)
            gx.w8("wPartyMon1Moves", SELFDESTRUCT)
            gx.w8("wPartyMon1PP", 10)
            H.start_wild(gx, "RATTATA", foe)
            gx.w16("wEnemyMonHP", 1)          # any hit knocks it out
            gx.w8("wEnemyMonStatus", 7)       # asleep: the player moves, the foe does not
            gx.w8("wBattleMonMoves", SELFDESTRUCT)
            gx.w8("wBattleMonPP", 10)
            need(gx.r8("wBattleMonLevel") == 5 and gx.r8("wEnemyMonLevel") == foe, "levels")
            hits = {k: gx.hits[k] for k in ("FaintEnemyPokemon", "HandlePlayerMonFainted", "HandleEnemyMonFainted")}
            use_first_move()
            need(gx.a_until(lambda: not gx.in_battle(), 80, gap=30), "the battle ends")
            gx.settle()
            path = {k: gx.hits[k] - v for k, v in hits.items()}
            if path["HandleEnemyMonFainted"] == 1 and path["HandlePlayerMonFainted"] == 0:
                break                         # both fainted, the foe detected first
            print("retry:", path)
        check(f"{gx.caption}: both fainted, the foe first (HandleEnemyMonFainted only)",
              path == {"FaintEnemyPokemon": 1, "HandlePlayerMonFainted": 0, "HandleEnemyMonFainted": 1}, path)
        check(f"{gx.caption}: the lead is fainted", gx.r16("wPartyMon1HP") == 0, gx.r16("wPartyMon1HP"))
        check(f"{gx.caption}: one {event[10:]} event", H.happy(gx, 0) == H.expected(event, value),
              f"{value} -> {H.happy(gx, 0)} (want {H.expected(event, value)})")
        check(f"{gx.caption}: the others untouched", all(H.happy(gx, i) == 33 for i in range(1, 6)), H.all_happy(gx))
        gx.w16("wPartyMon1HP", 19)

# ---------------------------------------------------------------- the foe's SELFDESTRUCT, player first
gx.w8("wPartyMon1Moves", C("GUST"))
for value in H.BANDS:
    gx.caption = f"foe SELFDESTRUCT at {value}"
    H.set_all_happy(gx, 33)
    H.set_happy(gx, 0, value)
    gx.w16("wPartyMon1HP", 1)
    H.start_wild(gx, "GEODUDE", 6)
    H.enemy_always_hits(gx, "SELFDESTRUCT")
    gx.w16("wBattleMonHP", 1)
    gx.w16("wEnemyMonSpeed", 999)             # it moves first
    gx.w16("wBattleMonSpeed", 1)
    hits = {k: gx.hits[k] for k in ("FaintEnemyPokemon", "HandlePlayerMonFainted", "HandleEnemyMonFainted")}
    parties = gx.hits["DisplayPartyMenu"]
    use_first_move()
    need(gx.a_until(lambda: not gx.in_battle() or gx.hits["DisplayPartyMenu"] > parties, 80, gap=30), "after the blast")
    path = {k: gx.hits[k] - v for k, v in hits.items()}
    print("path:", path, "in battle:", gx.in_battle())
    check(f"{gx.caption}: the lead is fainted", gx.r16("wPartyMon1HP") == 0, gx.r16("wPartyMon1HP"))
    check(f"{gx.caption}: exactly one FAINTED event", H.happy(gx, 0) == H.expected("HAPPINESS_FAINTED", value),
          f"{value} -> {H.happy(gx, 0)}")
    if gx.in_battle():                        # the foe survived (a miss): send the next mon, run
        gx.until_called("HandleMenuInput", None, max_frames=120)
        gx.menu_select(1)
        gx.press("a", after=20)
        gx.press("a", after=20)
        gx.battle_menu()
        gx.run_away()
    gx.settle()
    gx.w16("wPartyMon1HP", 19)

gx.close()
sys.exit(0 if verdict() else 1)
