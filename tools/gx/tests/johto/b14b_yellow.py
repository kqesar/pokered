"""Lot 14b: Yellow's two Johto scenes on the real converted maps (docs/johto-story.md), debug ROM.

  Burned Tower  the beasts flee (Crystal's ReleaseTheBeasts), then Yellow arrives by the stairs, says what the beasts felt, leaves; Eusine
                still shows up after her; she is hidden at every other load (the OBJECTS callback), the scene runs once.
  Lighthouse    Yellow stands by the sick Ampharos from the first visit and asks for the medicine, in three states (first talk, again,
                medicine in the bag); the cure scene: Jasmine thanks, Yellow says goodbye and leaves, Jasmine leaves; after that she is
                gone for good, and still gone after a save and a CONTINUE.
No battle in either scene. Her texts carry no feminine agreement (docs/yellow.md: the boy-looking child)."""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b14b_session import StorySession, words  # noqa: E402

s = StorySession("b14b_yellow")
gx = s.gx
C = s.C
check = s.check

# ------------------------------------------------------------------ the Burned Tower
s.warp("BURNED_TOWER_B1F", arrive=(10, 7))
YB = "EVENT_BURNED_TOWER_B1F_YELLOW"
check("Burned Tower B1F: Yellow is hidden when the map loads (callback), the scene not seen", s.ev(YB) and not s.ev("EVENT_BURNED_TOWER_YELLOW_SEEN"))
check("Burned Tower B1F: her object (9) is hidden", s.obj_hidden(10), hex(gx.r8("wSpriteStateData2", 10 * 16 + 0xA)))
check("Burned Tower B1F: the beasts have not been released", not s.ev("EVENT_RELEASED_THE_BEASTS"))
gx.step("up")  # (10, 6): the coord event
at_stairs, arrived = False, False
boxes = []
for _ in range(700):
    gx.tick(8)
    if not s.ev(YB) and not at_stairs:
        at_stairs = True
        check("Burned Tower B1F: the scene shows her (flag clear) inside Crystal's script, before it sets its own events", not s.ev("EVENT_RELEASED_THE_BEASTS"))
    b = s.boxes()
    if b and (not boxes or boxes[-1] != b):
        boxes.append(b)
        if not arrived:
            arrived = True
            check("Burned Tower B1F: she stands below the player, facing him, when she speaks", s.sprite_xy(10) == (10, 7), s.sprite_xy(10))
            s.snap("burned_tower_yellow")
    if s.active():
        gx.press("a", hold=3, after=6)
    if s.ev("EVENT_BURNED_TOWER_YELLOW_SEEN") and not s.active():
        break
text = words(boxes)
check("Burned Tower B1F: she speaks of the beasts' fear, CHUCHU and the one that looked at the player",
      all(w in text for w in ("Ils sont partis", "peur", "CHUCHU", "Il t'a regardé")), text[:160])
free = s.wait_free()
check("Burned Tower B1F: no battle, the scene ended and the player is free", not gx.in_battle() and free, (gx.in_battle(), free, s.active(), gx.ready()))
check("Burned Tower B1F: she is gone again (flag set) and the scene is over", s.ev(YB) and s.ev("EVENT_BURNED_TOWER_YELLOW_SEEN"))
check("Burned Tower B1F: Crystal's events of the scene are all there (released, Eusine gone from 1F, Morty at the gym)",
      s.ev("EVENT_RELEASED_THE_BEASTS") and s.ev("EVENT_BURNED_TOWER_1F_EUSINE") and s.ev("EVENT_BURNED_TOWER_MORTY"), "")
eusine = s.talk_through(10, 11, "down")
check("Burned Tower B1F: Eusine talks after her, as in Crystal", any("EUSINE" in b or "SUICUNE" in b for b in eusine), words(eusine)[:100])
# CONTINUE inside the Burned Tower after the scene: she stays hidden, nothing replays, the scene byte is kept
ok = s.reload("b14b_yellow_bt")
gx = s.gx
check("CONTINUE: the game loads inside the Burned Tower, the scene done and Yellow hidden (flags saved, callback agrees)",
      ok and gx.cur_map() == C("BURNED_TOWER_B1F") and s.ev(YB) and s.ev("EVENT_BURNED_TOWER_YELLOW_SEEN") and s.obj_hidden(10) and not s.active(), (ok, gx.cur_map()))
# the player's own warp-in later does not replay anything: reload the map, she stays hidden
s.warp("BURNED_TOWER_1F")
s.warp("BURNED_TOWER_B1F", arrive=(10, 7))
check("Burned Tower B1F: on a later visit she is hidden and the scene does not replay", s.ev(YB) and s.obj_hidden(10) and not s.active())

# ------------------------------------------------------------------ the Lighthouse, first visit
s.warp("OLIVINE_LIGHTHOUSE_6F", arrive=(9, 12))
YL = "EVENT_OLIVINE_LIGHTHOUSE_6F_YELLOW"
check("Lighthouse 6F: Yellow is there (flag clear) beside Amphy, Jasmine in the room", not s.ev(YL) and not s.obj_hidden(4) and s.sprite_xy(4) == (10, 8),
      s.sprite_xy(4))
first = s.talk_through(10, 9, "up")
t1 = words(first)
check("Lighthouse 6F: first talk: she calms him, says the remedy is IRISIA's, to bring to JASMINE", all(w in t1 for w in ("respirer", "IRISIA", "JASMINE", "sa main")), t1[:200])
check("Lighthouse 6F: the first talk is remembered", s.ev("EVENT_OLIVINE_LIGHTHOUSE_YELLOW_MET"))
again = words(s.talk_through(10, 9, "up"))
check("Lighthouse 6F: second talk is the short reminder", "remède à JASMINE" in again and "respirer" not in again, again[:120])
jas = words(s.talk_through(8, 9, "up"))
check("Lighthouse 6F: Jasmine's Crystal lines are intact (the pharmacy of IRISIA)", "PHARMA" in jas and "IRISIA" in jas, jas[:100])
check("Lighthouse 6F: no SECRETPOTION yet, so Jasmine does not take it for given (it was POTION before 14b)", s.bag("SECRETPOTION") == 0)
gx.give_item("SQUIRTBOTTLE")
gx.give_item("POTION", 3)
jas2 = words(s.talk_through(8, 9, "up"))
check("Lighthouse 6F: three POTIONs do not cure Amphy (the potion is no longer the placeholder)", "Pitié" in jas2 or "médicaments" in jas2, jas2[:100])
gx.give_item("SECRETPOTION")
check("Lighthouse 6F: SECRETPOTION is a key item with its own name", s.bag("SECRETPOTION") == 1)
have = words(s.talk_through(10, 9, "up"))
check("Lighthouse 6F: with the medicine she tells the player to hurry to JASMINE", "C'est le remède" in have, have[:100])

# ------------------------------------------------------------------ the cure
s.stand(8, 9, "up")
gx.press("a", hold=3, after=30)
cure = []
left = None
for _ in range(400):
    gx.tick(10)
    b = s.boxes()
    if b and (not cure or cure[-1] != b):
        cure.append(b)
        if "Tu l'entends" in b and left is None:
            left = s.sprite_xy(4)
    if s.active():
        gx.press("a", hold=3, after=6)
    elif s.ev("EVENT_JASMINE_RETURNED_TO_GYM") and s.ev(YL):
        break
t = words(cure)
check("Lighthouse 6F: Jasmine takes the medicine, Amphy is cured, Jasmine thanks, THEN Yellow says goodbye",
      t.index("soulagée") < t.index("Tu l'entends") and "Phapha" in t, t[-200:])
check("Lighthouse 6F: she says goodbye next to Amphy and leaves with CHUCHU (flag set, object hidden)", left == (10, 8) and s.ev(YL), left)
check("Lighthouse 6F: Jasmine is on her way back to the gym", s.ev("EVENT_JASMINE_RETURNED_TO_GYM"))
check("Lighthouse 6F: SECRETPOTION was taken", s.bag("SECRETPOTION") == 0)
s.wait_free()
gx.tick(60)
check("Lighthouse 6F: nobody of the scene is left in the room but Amphy", s.obj_hidden(4) and s.obj_hidden(1), (s.obj_hidden(4), s.obj_hidden(1)))

# ------------------------------------------------------------------ CONTINUE: she stays gone
gx.walk_to(9, 13)
gx.settle()
ok = s.reload("b14b_yellow_cure")
check("CONTINUE: the game loads inside the Lighthouse", ok and gx.r8("wCurRegion") == 1 and gx.cur_map() == C("OLIVINE_LIGHTHOUSE_6F"), gx.cur_map())
gx = s.gx
check("CONTINUE: Yellow's flag is saved and her object is hidden", s.ev(YL) and s.obj_hidden(4))
check("CONTINUE: the callback keeps her away (the cure is saved), nothing runs", not s.active() and gx.ready())
for _ in range(2):
    s.warp("OLIVINE_LIGHTHOUSE_5F")
    s.warp("OLIVINE_LIGHTHOUSE_6F")
check("Lighthouse 6F: after two more entries she is still gone and the room is quiet", s.obj_hidden(4) and not s.active())

s.done()
