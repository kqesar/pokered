"""G10: DV / EV panel on the status screen (video): SELECT on page 1 shows
the panel (B7.5: DVs and EVs; the nature and its colours are in b75_nature_screen.py), SELECT again
brings the boxes back unchanged, A goes on to page 2; from the START menu and from a battle."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

gx = GX("g10_dv_viewer", video=True)
gx.boot_debug()
C = gx.const
MENU, WAIT = "HandleMenuInput", "StatusScreenWaitForButton"
gx.watch(MENU, WAIT, "StatusScreen2")
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


# Mewtwo: Atk 9, Def 14, Spd 5, Spc 7 -> HP DV = 1 0 1 1 (lowest bits) = 11
gx.w8("wPartyMon1DVs", 0x9E)
gx.w8("wPartyMon1DVs", 0x57, 1)
EVS = (252, 0, 117, 17, 111, 3)  # total 500
gx.set_evs(0, EVS)
EXPECTED = [[n, str(dv), str(ev)] for n, dv, ev in zip(("PV", "FOR", "DEF", "VIT", "A.SP", "D.SP"),
                                                       (11, 9, 14, 5, 7, 7), EVS)]


def bottom():
    return [gx.screen_text(0, row) for row in range(8, 18)]


def panel_round_trip(label):
    assert gx.until_called(WAIT, None), "no status screen"
    gx.tick(60)
    boxes = bottom()
    gx.snap(f"{label}_1_boxes")
    gx.press("select", after=20)
    rows = [gx.screen_text(1, row, 18).rstrip() for row in range(9, 17)]
    print("\n".join(rows))
    gx.snap(f"{label}_2_panel")
    check(f"{label}: panel header", rows[0].split() == ["DV", "EV"], repr(rows[0]))
    check(f"{label}: DV and EV of the six stats", [r.split() for r in rows[1:7]] == EXPECTED, rows[1:7])
    check(f"{label}: EV total", rows[7].split() == ["TOTAL", str(sum(EVS))], rows[7])
    gx.tick(30)
    gx.press("select", after=20)
    gx.snap(f"{label}_3_boxes_again")
    check(f"{label}: boxes back unchanged", bottom() == boxes)
    gx.press("select", after=20)
    pages = gx.hits["StatusScreen2"]
    gx.press("a", after=60)                # from the panel, A goes on to page 2
    check(f"{label}: A on the panel opens page 2", gx.hits["StatusScreen2"] > pages)
    gx.snap(f"{label}_4_page2")


gx.caption = "START > POKeMON > STATS, SELECT"
gx.start_menu("POKéMON")                           # POKéMON
gx.until_called(MENU, None)
gx.tick(30)
gx.press("a")                              # Mewtwo
gx.until_called(MENU, None)
gx.press("a")                              # STATS
panel_round_trip("menu")
gx.press("b", after=30)
gx.settle()

gx.caption = "In battle: PKMN > STATS, SELECT"
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
gx.w8("wCurEnemyLevel", 20)
gx.w8("wCurOpponent", C("RATTATA"))
assert gx.battle_menu()
gx.press("right", after=10)                # PKMN
gx.press("a")
gx.until_called(MENU, None)
gx.tick(20)
gx.press("a")                              # Mewtwo
gx.until_called(MENU, None)
gx.press("down", after=10)                 # STATS
gx.press("a")
panel_round_trip("battle")
gx.press("b")                              # back to the party menu
gx.until_called(MENU, None)
gx.tick(20)
gx.press("b")                              # back to the battle
gx.until_called(MENU, None)
gx.tick(30)
gx.snap("battle_5_back")
check("battle screen back", gx.in_battle() and "ATTAQ" in gx.screen_text(0, 14, 20) + gx.screen_text(0, 16, 20),
      [gx.screen_text(0, r) for r in (14, 16)])
gx.run_away()
gx.settle()
gx.close()
print("video:", gx.video_path)
print("ALL OK" if ok else "FAILURES")
