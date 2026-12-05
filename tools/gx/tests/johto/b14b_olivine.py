"""Lot 14b: the medicine errand and Jasmine, on the real converted maps, debug ROM (docs/johto-story.md).

  Pharmacy  Cianwood's pharmacist gives the SECRETPOTION only once Jasmine has told the player about Amphy (EVENT_JASMINE_EXPLAINED_AMPHYS_SICKNESS),
            once: the key item lands in the bag under its own name (the converter's placeholder was POTION)
  Gym       Jasmine is not in her gym while Amphy is sick (Crystal's flag); after the cure she is, the fight (one battle a session) gives the
            Mineral Badge (wJohtoBadges bit 4) and TM23
Yellow's Lighthouse scene and the cure itself are b14b_yellow."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b14b_session import StorySession, words  # noqa: E402

s = StorySession("b14b_olivine")
gx = s.gx
C = s.C
check = s.check

# ------------------------------------------------------------------ the pharmacy
s.warp("CIANWOOD_PHARMACY")
potions = s.bag("POTION")
pharmacist = next(n for n, xy, t in s.objects() if t == 0)
texts, prob = s.talk_to(pharmacist, key="b")  # B: a shop menu is left, never bought from
check("Pharmacy: before Jasmine's story the pharmacist only sells (no medicine given)", s.bag("SECRETPOTION") == 0 and not s.ev("EVENT_GOT_SECRETPOTION_FROM_PHARMACY"), (texts[:2], prob))
s.wait_free()
gx.set_event("EVENT_JASMINE_EXPLAINED_AMPHYS_SICKNESS")
texts, prob = s.talk_to(pharmacist, key="b")
t = words(texts)
check("Pharmacy: after it, he gives the POTIONSECRET (key item of its own), once", s.bag("SECRETPOTION") == 1 and s.ev("EVENT_GOT_SECRETPOTION_FROM_PHARMACY") and prob is None, t[:160])
check("Pharmacy: it was no POTION in disguise", s.bag("POTION") == potions, (potions, s.bag("POTION")))
s.talk_to(pharmacist, key="b")
check("Pharmacy: a second visit does not give another", s.bag("SECRETPOTION") == 1)

# ------------------------------------------------------------------ the gym
s.warp("OLIVINE_GYM", arrive=(5, 6))
check("Gym: Jasmine is away while Amphy is sick (her object hidden)", s.obj_hidden(1) and not s.ev("EVENT_JASMINE_RETURNED_TO_GYM"), s.obj_flags(1))
gx.set_event("EVENT_JASMINE_RETURNED_TO_GYM")
gx.set_event("EVENT_OLIVINE_GYM_JASMINE", False)  # what the Lighthouse cure does
s.warp("OLIVINE_PORT")
s.warp("OLIVINE_GYM", arrive=(5, 6))
check("Gym: after the cure she is in her gym again", not s.obj_hidden(1), s.obj_flags(1))
s.stand(5, 4, "up")
gx.press("a", hold=3, after=30)
intro = words(s.play(600, stop=gx.in_battle))
check("Gym: JASMINE's French intro, then the battle", gx.in_battle() and "JASMINE" in intro, intro[:100])
gx.win_battle()
gx.tick(60)
after = words(s.play(1200, stop=lambda: s.ev("EVENT_GOT_TM23_IRON_TAIL") and not s.active()))
s.wait_free()
check("Gym: beaten: the Mineral Badge (bit 4) and TM23", s.ev("EVENT_BEAT_JASMINE") and gx.r8("wJohtoBadges") & 0x10 and s.ev("EVENT_GOT_TM23_IRON_TAIL"), (gx.r8("wJohtoBadges"), after[:100]))
s.snap("jasmine_badge")
s.done()
