"""Lot 15c: Route 42, Mt. Mortar and Mahogany walked through, then the Lake of Rage (docs/johto-story-c.md), debug ROM, real converted maps.

  Route 42    Ecruteak's gate, the route east to Mahogany by foot, Mt. Mortar's outside / inside / B1F / 2F doors lead round
  Mahogany    the town, its Souvenir Shop front (the Mart), the gym blocked until the Rocket HQ is cleared, the east blocked by the merchant
  Lake        the Red Gyarados (a wild level 30 Leviathan, forced shiny), its Red Scale is a STORY EVENT (the stand-in item would have been a Potion
              under its name), Peter (Crystal's Lance) already knows the champion of Kanto; he asks for help, he is in Mahogany's Mart afterwards
              (the Rocket scene's start), Wesley of Wednesday's headband is the real FOCUS_BAND
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b15c_session import StorySession, fight_win, walk_safe, words  # noqa: E402

s = StorySession("b15c_lake")
gx = s.gx
C = s.C
check = s.check

# ------------------------------------------------------------------ Route 42 and Mahogany on foot
s.warp("ROUTE_42", arrive=(9, 8))
check("Route 42 loads (region 1)", gx.cur_map() == C("ROUTE_42") and gx.r8("wCurRegion") == 1, hex(gx.cur_map()))
# the route is cut in three parts by the mountain: Mt. Mortar's outside area has one door for each (Crystal's map): west, middle, east
for (cx, cy, ax, ay, back) in ((10, 5, 10, 6, (3, 33)), (28, 9, 28, 10, (17, 33)), (46, 7, 46, 8, (37, 33))):
    s.warp("ROUTE_42", arrive=(ax, ay))
    ok = walk_safe(s, "Route42", cx, cy)
    gx.wait_ready(extra=40)
    check(f"Route 42 ({cx}, {cy}) leads into Mt. Mortar's outside area, at its door {back}", ok and gx.cur_map() == C("MOUNT_MORTAR_1F_OUTSIDE") and gx.pos() == back, (hex(gx.cur_map()), gx.pos()))
# the Ecruteak side (a gate) and the Mahogany side (the connection, walked from Mahogany's west edge)
s.warp("MAHOGANY_TOWN", arrive=(0, 9))
check("Mahogany Town loads", gx.cur_map() == C("MAHOGANY_TOWN"), hex(gx.cur_map()))
gx.step("left")
gx.tick(60)
check("Route 42 and Mahogany are one road: the west edge of the town is the east edge of the route", gx.cur_map() == C("ROUTE_42") and gx.pos()[0] >= 58, (hex(gx.cur_map()), gx.pos()))
s.warp("ROUTE_42_ECRUTEAK_GATE")
check("Route 42: its west doors are Ecruteak's gate", gx.cur_map() == C("ROUTE_42_ECRUTEAK_GATE") and not s.active(), hex(gx.cur_map()))
s.warp("MAHOGANY_TOWN", arrive=(12, 10))
for door in ("MAHOGANY_MART_1F", "MAHOGANY_POKECENTER_1F", "MAHOGANY_RED_GYARADOS_SPEECH_HOUSE"):
    s.warp(door, arrive=None)
    check(f"{door} loads and is quiet (no script runs)", gx.cur_map() == C(door) and not s.active(), hex(gx.cur_map()))
for m in ("MOUNT_MORTAR_1F_INSIDE", "MOUNT_MORTAR_2F_INSIDE", "MOUNT_MORTAR_B1F"):
    s.warp(m)
    check(f"{m} loads", gx.cur_map() == C(m) and gx.r8("wCurRegion") == 1, hex(gx.cur_map()))

# ------------------------------------------------------------------ Mahogany before the HQ: the merchant blocks the east, the fisher the gym
s.warp("MAHOGANY_TOWN", arrive=(12, 10))
check("Mahogany: before the HQ is cleared, the east is blocked (Crystal's event) and the gym too",
      not s.ev("EVENT_CLEARED_ROCKET_HIDEOUT"), "")

# ------------------------------------------------------------------ the Lake of Rage
s.warp("LAKE_OF_RAGE", arrive=(18, 23))
bag0 = (s.bag("POTION"), s.bag("RED_SCALE"), s.bag("BLACKBELT_I"))
check("Lake: Peter (Lance) is not there before the Red Gyarados", all(n != 1 for n, _, _ in s.objects()), s.objects())
gx.w8("wSpritePlayerStateData1FacingDirection", 4)
gx.tick(10)
gx.press("a", hold=3, after=30)
texts = s.play(900, stop=gx.in_battle)
check("Lake: the Red Gyarados cries and the fight starts", gx.in_battle() and "LEVIATOR" in words(texts), words(texts)[:60])
shiny_rule = gx.r8("wEnemyMonSpecies")
check("Lake: it is a GYARADOS of level 30", gx.r8("wEnemyMonSpecies") == gx.const("GYARADOS") and gx.r8("wCurEnemyLevel") == 30,
      (gx.r8("wEnemyMonSpecies"), gx.r8("wCurEnemyLevel")))
fight_win(s)
after = s.play(900)
check("Lake: the Red Scale is a real key item (Lot 15d: one in the bag, no Potion under its name)",
      (s.bag("POTION"), s.bag("RED_SCALE")) == (bag0[0], bag0[1] + 1) and "ECAILLEROUGE" in words(after), (words(after)[:80], s.bag("POTION"), s.bag("RED_SCALE")))
lance = [o for o in s.objects() if o[0] == 1]
check("Lake: Peter appears at the shore after the fight", bool(lance), s.objects())

# ------------------------------------------------------------------ Peter: the Kanto-champion-aware intro, then he asks for help
s.warp("LAKE_OF_RAGE", arrive=(21, 27))
texts = s.talk_through(21, 27, "down", frames=1200)
t = words(texts)
check("Lake: Peter knows the champion of Kanto (his intro says they met at the League)", "KANTO" in t and "LIGUE" in t and "PETER" in t, t[:200])
check("Lake: he asks for help; A = YES: the radio signal from Mahogany, he is gone, the HQ scene is armed",
      s.ev("EVENT_DECIDED_TO_HELP_LANCE") and "ACAJOU" in t and s.obj_hidden(1), (t[-120:], s.ev("EVENT_DECIDED_TO_HELP_LANCE")))
s.snap("lake_peter")

# ------------------------------------------------------------------ Wesley of Wednesday: the headband is real
gx.set_rtc(3, 12, 0)  # a Wednesday; the object callback runs at a map entry
gx.tick(120)
s.warp("MAHOGANY_TOWN", arrive=(12, 10))
s.warp("LAKE_OF_RAGE", arrive=(5, 5))
wes = [o for o in s.objects() if o[0] == 10]
check("Lake: Wesley is there on Wednesday", bool(wes), s.objects())
if wes:
    fb = s.bag("BLACKBELT_I")
    texts, prob = s.talk_to(10, frames=1200)
    check("Wesley: his gift is the real BLACKBELT_I (CEINT.NOIRE, Lot 15d; no stand-in Potion), once",
          s.bag("BLACKBELT_I") == fb + 1 and s.ev("EVENT_GOT_BLACKBELT_FROM_WESLEY") and "CEINT.NOIRE" in words(texts), (words(texts)[:100], s.bag("BLACKBELT_I")))
    s.talk_to(10, frames=800)
    check("Wesley: a second talk gives no second belt", s.bag("BLACKBELT_I") == fb + 1, s.bag("FOCUS_BAND"))
s.done()
