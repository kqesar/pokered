"""Lot 14v, world family: elevator, checkpoke, catchtutorial on the real converted maps (docs/script-vm.md "Lot 14v").

Goldenrod Dept. Store elevator: the floor menu of Kanto's elevators over Crystal's table (`elevator` + `elevfloor`), the warps of
the elevator lead to the chosen floor, B closes the menu and nothing changes.
Route 29: the dude's catching tutorial (`loadwildmon` + `catchtutorial`: the old man's battle)."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b14v_session import Session  # noqa: E402

s = Session("b14v_world")
gx = s.gx
C = s.C
check = s.check

# ------------------------------------------------------------------ the elevator
s.warp("GOLDENROD_DEPT_STORE_ELEVATOR")
s.stand(3, 1, "up")
s.press("a")
for _ in range(10):
    if s.on_screen("RDC") or not s.active():
        break
    gx.tick(10)
gx.tick(30)
check("the floor menu lists the floors of Goldenrod's Dept. Store", s.on_screen("1ER SS") and s.on_screen("RDC") and s.on_screen("1ER ETAGE"), s.screen())
s.snap("elevator_menu")
for _ in range(12):  # the cursor to 3F (the French floor name of Kanto's FloorNames: 2EME ETAGE)
    rows = [gx.screen_text(0, r, 20) for r in range(18)]
    cursor = next((r for r in rows if "▶" in r), "")
    if "2EME ETAGE" in cursor:
        break
    s.press("down")
check("the cursor reached 3F", "2EME ETAGE" in cursor, cursor)
s.press("a")
gx.tick(120)
s.finish()
gx.tick(60)
check("the script is over", not s.active())
# the exit warps of the elevator lead to 3F now
here = (gx.r8("wWarpEntries", 0 * 4 + 3), gx.r8("wWarpEntries", 1 * 4 + 3))
check("both exit warps of the elevator now name Goldenrod 3F", here == (C("GOLDENROD_DEPT_STORE_3F"),) * 2, here)
gx.walk_to(1, 3)
gx.press("down", hold=8, after=10)
gx.wait_until(lambda: gx.cur_map() == C("GOLDENROD_DEPT_STORE_3F"), 600)
gx.wait_ready(extra=40)
check("walking out of the elevator: Goldenrod Dept. Store 3F", gx.cur_map() == C("GOLDENROD_DEPT_STORE_3F"), gx.cur_map())

# ------------------------------------------------------------------ Route 29: the dude's catching tutorial
s.set_scene("SCENE_SLOT_ROUTE_29", C("SCENE_ROUTE29_CATCH_TUTORIAL"))
s.warp("ROUTE_29", arrive=(54, 8))
gx.w8("wBattleType", 0)
gx.watch("StartBattle", "InitBattleCommon")
gx.walk_to(54, 8)
gx.step("left")
gx.wait_until(s.active, 120)
check("the dude stops the player (scene on (53, 8))", s.active(), gx.pos())
types = set()
for _ in range(900):  # A through the dude's questions (the first answer is YES), then the battle
    if not s.active() and not gx.r8("wIsInBattle"):
        break
    types.add(gx.r8("wBattleType") if gx.r8("wIsInBattle") else 0)
    gx.press("a", hold=3, after=10)
check("the battle was the old man's tutorial (wBattleType 1)", 1 in types, types)
gx.tick(120)
check("the script ended and the player is free", not s.active() and gx.ready(), (s.active(), gx.ready()))
check("wBattleType is clear again", gx.r8("wBattleType") == 0, gx.r8("wBattleType"))
check("EVENT_LEARNED_TO_CATCH_POKEMON is set", gx.event("EVENT_LEARNED_TO_CATCH_POKEMON"), "")

s.done()
