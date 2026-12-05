"""Lot 14a, New Bark Town and Elm's lab for a Kanto champion (docs/johto-story-a.md), the debug ROM.

  arrival   from the hub's east door (Route 26), then the shore of New Bark: the teacher greets the champion once, in French, with his
            name and Chen's message; no mother: the player's house is empty (its mother and neighbour start hidden, its scene is over)
  teacher   the west edge: she sends him to the lab (no "dangerous without a Pokemon")
  lab       Elm's greeting names the champion of Kanto; the three balls; the choice of CYNDAQUIL gives it (level 5) and sets
            EVENT_GOT_A_POKEMON_FROM_ELM; the directions have no phone number; the aide stops the player at the door and gives a Potion
  rival     Silver peeks at the window (his lines speak of his father) before he is hidden"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b14a_session import Story  # noqa: E402

s = Story("b14a_newbark")
gx, C = s.gx, s.C
check = s.check

# ------------------------------------------------------------------ the shore
s.region.set_arrival("NewBarkTown", 16, 7, 0, "NEW_BARK_TOWN")
s.raw_warp(C("NEW_BARK_TOWN"), 0)
check("New Bark Town, the cell next to the shore", gx.cur_map() == C("NEW_BARK_TOWN") and gx.pos() == (16, 7), gx.pos())
check("the player's house starts empty (mother and neighbour hidden)",
      all(gx.event(e) for e in ("EVENT_PLAYERS_HOUSE_MOM_1", "EVENT_PLAYERS_HOUSE_MOM_2", "EVENT_PLAYERS_HOUSE_1F_NEIGHBOR")))
gx.step("right")
gx.wait_until(s.active, 120)
check("stepping ashore starts the greeting", s.active(), gx.pos())
s.talk_through()
check("the teacher greets the champion by name (official tone, French)", s.said("KANTO par la mer") and s.said("CHAMPION de la"), s.seen)
check("... and says Chen warned Elm", s.said("CHEN a") and s.said("ORME de ta venue"), s.seen)
check("the greeting is once: the event is set, the script over, the pad free", gx.event("EVENT_NEW_BARK_ARRIVAL_GREETED") and not s.active() and gx.ready())
gx.step("left")
gx.step("right")
gx.tick(60)
check("stepping on the shore again does not replay it", not s.active())
s.snap("shore_greeting_done")

# ------------------------------------------------------------------ the empty house
s.raw_warp(C("PLAYERS_HOUSE_1F"), 0)
gx.tick(120)
check("the house: no mother scene runs (its scene is over)", not s.active() and gx.ready())
gx.walk_to(8, 4)
gx.walk_to(9, 4)
gx.tick(60)
check("... not even on the mother's cells", not s.active())

# ------------------------------------------------------------------ the teacher of the west edge
s.raw_warp(C("NEW_BARK_TOWN"), 0)
s.seen.clear()
gx.walk_to(2, 8)
gx.step("left")
gx.wait_until(s.active, 120)
check("the west edge: the teacher stops the player", s.active(), gx.pos())
s.talk_through()
check("... she sends him to the lab", s.said("PROF.ORME") and s.said("LABO"), s.seen)
check("... without the 'dangerous without a Pokemon' of Crystal", not s.said("dangereux"), s.seen)

# ------------------------------------------------------------------ Elm's lab
gx.w8("wPartyCount", 3)  # a champion's team has room for a fourth (a full one would send the gift to the PC, the same script)
s.raw_warp(C("ELMS_LAB"), 0)
gx.tick(200)
s.seen.clear()
s.talk_through()
check("Elm's greeting names the champion of Kanto", s.said("CHAMPION de KANTO") and s.said("CHEN"), s.seen)
check("... and asks the favour of Crystal (a Pokemon of his to train)", s.said("entraînes un de") or s.said("service"), s.seen)
check("the scene ends with the lab locked until a choice", s.said("Choisis"), s.seen[-3:])
# the lab door is locked: walking down fires LabTryToLeaveScript
s.seen.clear()
gx.walk_to(4, 7)
gx.step("down")
gx.step("down")
gx.wait_until(s.active, 120)
s.talk_through()
check("Elm stops him at the door ('Hep! Où vas-tu?')", s.said("Où vas-tu"), s.seen)

# the choice: Cyndaquil, the first ball
s.seen.clear()
check("stands under the first ball", s.stand(6, 4, "up"))
gx.press("a", hold=3, after=40)
gx.tick(60)
for _ in range(8):  # YES
    gx.press("a", hold=3, after=30)
    if len(s.party()) > 3:
        break
gx.tick(60)
for _ in range(3):  # the nickname question: NO
    if s.on_screen("surnom"):
        gx.press("b", hold=3, after=40)
s.talk_through()
party = s.party()
check("the party has a fourth Pokemon: CYNDAQUIL", len(party) == 4 and party[3] == C("CYNDAQUIL"), party)
check("... at level 5", gx.r8("wPartyMon1", 3 * C("PARTYMON_STRUCT_LENGTH") + C("MON_LEVEL")) == 5)
check("EVENT_GOT_A_POKEMON_FROM_ELM and the starter's own event", gx.event("EVENT_GOT_A_POKEMON_FROM_ELM") and gx.event("EVENT_GOT_CYNDAQUIL_FROM_ELM"))
check("the question of the ball and the directions of Crystal, without the phone number", s.said("GRIOTTE") and not s.said("tél"), s.seen)

# ------------------------------------------------------------------ the aide at the door, the potion
s.seen.clear()
n = gx.r8("wBagNumItems") if "wBagNumItems" in gx.sym else 0
gx.walk_to(4, 9)
gx.wait_until(s.active, 60)
s.talk_through()
check("the aide stops him at the door: the scene ran and ended", not s.active() and gx.ready() and s.bag("POTION") >= 1, s.seen)
check("... the Potion", s.bag("POTION") >= 1, s.bag("POTION"))

# ------------------------------------------------------------------ CONTINUE inside the lab
ok = s.save_and_continue("b14a_newbark")
gx = s.gx
check("continue: the lab, region 1, the starter in the party", ok and gx.cur_map() == C("ELMS_LAB") and gx.r8("wCurRegion") == 1 and s.party()[3:] == [C("CYNDAQUIL")],
      (ok, gx.cur_map(), s.party()))
check("continue: the events are kept", gx.event("EVENT_GOT_A_POKEMON_FROM_ELM") and gx.event("EVENT_NEW_BARK_ARRIVAL_GREETED"))
s.region.set_arrival("NewBarkTown", 2, 8, 0, "NEW_BARK_TOWN")
s.raw_warp(C("NEW_BARK_TOWN"), 0)
gx.step("left")
gx.tick(90)
check("... (stepping on (1, 8): no script)", not s.active() and gx.pos() == (1, 8), gx.pos())
gx.close()
print("PASS" if s.ok else "FAIL")
raise SystemExit(0 if s.ok else 1)
