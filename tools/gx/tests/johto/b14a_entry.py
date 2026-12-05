"""Lot 14a, the entry: the Route 22 hub's east door opens after Giovanni's rematch and leads into Johto (docs/johto-story-a.md).

  closed    a Kanto champion who has not seen Giovanni leave: the east guard stands in the aisle, the step into his cell fails, he talks
  letter    Giovanni gone but no letter: the guard stays and sends the player to Prof. Oak (Lot 16, docs/johto-chen-letter.md)
  opens     EVENT_GOT_CHEN_LETTER set: the guard's toggle goes (he is hidden on the next frame), the aisle and the mat are free
  through   the mat is a gateway: region 1, Route 26, no stale Kanto state (wLastMap is not read there)
  continue  START > SAVE in the hub with the guard gone, CONTINUE: he is still gone (the toggle bit is saved)
  release   Lot 16: the release ROM has the guard's routine too"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b14a_session import Story  # noqa: E402

s = Story("b14a_entry", via_hub=None, giovanni_left=False)  # Kanto, the League beaten, Giovanni still in his gym
gx, C = s.gx, s.C
check = s.check
tog = C("TOGGLE_ROUTE_22_GATE_GUARD_EAST")
bit = lambda: bool(gx.r8("wToggleableObjectFlags", tog // 8) >> (tog % 8) & 1)  # noqa: E731
s.region.goto(C("ROUTE_22_GATE"), 0)
check("the guard is shown while Giovanni has not left", not bit())
gx.walk_to(15, 6)
gx.tick(20)
before = gx.pos()
gx.step("right")
check("closed: the step into the guard's cell (16, 6) fails", gx.pos() == before == (15, 6), (before, gx.pos()))
text = ""
gx.press("a", hold=3, after=30)
for _ in range(5):  # (the text has several pages)
    text += " " + " ".join(gx.screen_text(0, r, 20) for r in (14, 15, 16, 17))
    gx.press("a", hold=3, after=30)
check("closed: he talks (the League is won, Giovanni's gym comes first)", "JADIELLE" in text, text)
s.finish()

gx.set_event("EVENT_GIOVANNI_LEFT_GYM")
gx.tick(30)
check("letter: Giovanni gone, no letter: the guard is still shown", not bit())
text = ""
gx.press("a", hold=3, after=30)
for _ in range(5):
    text += " " + " ".join(gx.screen_text(0, r, 20) for r in (14, 15, 16, 17))
    gx.press("a", hold=3, after=30)
check("letter: he sends the player to Prof. Oak", "CHEN" in text, text)
s.finish()
gx.set_event("EVENT_GOT_CHEN_LETTER")
gx.tick(30)
check("opens: the toggle bit is set on the next frames (hidden)", bit())
check("opens: the aisle is free: (16, 6) is walkable now", gx.walk_to(16, 6) and gx.pos() == (16, 6), gx.pos())

# CONTINUE with the guard gone
ok = s.save_and_continue("b14a_entry")
gx = s.gx
check("continue: the game runs again in the hub", ok and gx.cur_map() == C("ROUTE_22_GATE") and gx.pos() == (16, 6), (ok, gx.cur_map(), gx.pos()))
tog_bit = bool(gx.r8("wToggleableObjectFlags", tog // 8) >> (tog % 8) & 1)
check("continue: the guard is still gone", tog_bit)
for _ in range(4):
    gx.step("right")
gx.wait_until(lambda: gx.r8("wCurRegion") == 1, 900)
gx.wait_ready(extra=40)
check("through: the mat is the gateway to Route 26 (region 1)", gx.r8("wCurRegion") == 1 and gx.cur_map() == C("ROUTE_26"), (gx.r8("wCurRegion"), gx.cur_map()))

# the release ROM has it too (Lot 16)
rel = pathlib.Path(__file__).resolve().parents[4] / "pokered.sym"
if rel.exists():
    text = rel.read_text()
    check("release: Route22GateEastGuardSteps is in the release ROM", "Route22GateEastGuardSteps" in text)
else:
    print("(no release build here: the release check is b124_converter's SHA-1)")
gx.close()
print("PASS" if s.ok else "FAIL")
raise SystemExit(0 if s.ok else 1)
