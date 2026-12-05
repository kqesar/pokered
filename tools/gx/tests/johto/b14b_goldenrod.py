"""Lot 14b: Goldenrod on the real converted maps, debug ROM (docs/johto-story.md).

  Whitney   the fight (one battle a session), Crystal's order: she cries when beaten, the badge comes only after the player walks off
            ((8, 5): Bridget's coord event scolds him, Whitney stops crying), then the Plain Badge (wJohtoBadges bit 2) and TM45
  Flower shop  the teacher gives the SQUIRTBOTTLE once Floria has sent the player and the badge is in: a key item of its own now
  Park gates   the Bug-Catching Contest is parked: both gates keep their ordinary officers and say one short line
All through the script VM with the official French text."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b14b_session import StorySession, words  # noqa: E402

s = StorySession("b14b_goldenrod")
gx = s.gx
C = s.C
check = s.check

# ------------------------------------------------------------------ Whitney
s.warp("GOLDENROD_GYM", arrive=(8, 5))
check("Whitney: not beaten, no badge", not s.ev("EVENT_BEAT_WHITNEY") and gx.r8("wJohtoBadges") == 0)
s.stand(8, 4, "up")
gx.press("a", hold=3, after=30)
intro = words(s.play(500, stop=gx.in_battle))
check("Whitney: BLANCHE introduces herself in French", "BLANCHE" in intro and "très forte" in intro, intro[:100])
check("Whitney: the battle starts (the leader's party)", gx.in_battle())
kanto = gx.r8("wObtainedBadges")
gx.win_battle()
gx.tick(60)
after = words(s.play(900, stop=lambda: s.ev("EVENT_MADE_WHITNEY_CRY") and not s.active() and gx.ready()))
check("Whitney: beaten, she cries (Crystal's order: the badge waits for the walk away)", s.ev("EVENT_BEAT_WHITNEY") and s.ev("EVENT_MADE_WHITNEY_CRY"), after[:80])
check("Whitney: no badge yet", gx.r8("wJohtoBadges") & 4 == 0)
s.wait_free()
gx.step("down")  # (8, 5): the coord event of the scene WHITNEY_STOPS_CRYING
gx.tick(20)
bridget = words(s.play(600))
check("Whitney: Bridget scolds the player (the coord event after the fight), Whitney stops crying", "pleure" in bridget.lower() or s.ev("EVENT_BEAT_LASS_BRIDGET"), bridget[:100])
check("Whitney: she has stopped crying (EVENT_MADE_WHITNEY_CRY cleared)", not s.ev("EVENT_MADE_WHITNEY_CRY"))
s.wait_free()
badge = words(s.talk_through(8, 4, "up", 900))
check("Whitney: the Plain Badge and TM45 (ATTRACT), then her closing words", gx.r8("wJohtoBadges") & 4 and s.ev("EVENT_GOT_TM45_ATTRACT") and "BADGE" in badge, badge[:120])
check("Whitney: the Johto badge byte holds only the Plain bit; Kanto's badges untouched", gx.r8("wJohtoBadges") == 4 and gx.r8("wObtainedBadges") == kanto, (gx.r8("wJohtoBadges"), gx.r8("wObtainedBadges"), kanto))
s.snap("whitney_badge")

# ------------------------------------------------------------------ the flower shop
s.warp("GOLDENROD_FLOWER_SHOP", arrive=(3, 6))
check("Flower shop: no SQUIRTBOTTLE yet", s.bag("SQUIRTBOTTLE") == 0)
gx.set_event("EVENT_MET_FLORIA")
gx.set_event("EVENT_TALKED_TO_FLORIA_AT_FLOWER_SHOP")
texts, prob = s.talk_to(1)
t = words(texts)
check("Flower shop: the teacher gives the SQUIRTBOTTLE (Floria sent the player, the badge is in)", s.bag("SQUIRTBOTTLE") == 1 and s.ev("EVENT_GOT_SQUIRTBOTTLE"), t[:120])
s.talk_to(1)
check("Flower shop: it is a key item: a second talk gives no second one", s.bag("SQUIRTBOTTLE") == 1, s.bag("SQUIRTBOTTLE"))

# ------------------------------------------------------------------ the park gates: the contest is parked behind one line
for gate, x, y in (("ROUTE_35_NATIONAL_PARK_GATE", None, None), ("ROUTE_36_NATIONAL_PARK_GATE", None, None)):
    for weekday in (2, 4):  # two different days of the week (Crystal's contest runs on three of them): the same officer, the same line
        gx.set_rtc(weekday, 12, 0)
        s.warp(gate, arrive=(3, 5))
        # the officers only: the youngster of the gate wanders (14w) and the walk to him may cross the door
        officers = [o for o in s.objects() if o[2] == 0 and gx.r8("wSpriteStateData1", o[0] * 16) == C("SPRITE_R1_OFFICER")]
        found = None
        tried = []
        for n, xy, ty_ in officers:
            texts, prob = s.talk_to(n)
            tried.append((n, xy, prob, words(texts)[:60]))
            if any("CONCOURS" in b for b in texts):
                found = (texts, prob)
                break
        check(f"{gate} (day {weekday}): an officer says the contest is suspended, then the way is free", found is not None and found[1] is None,
              tried)
s.done()
