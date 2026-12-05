"""Lot 15c: the Team Rocket HQ under Mahogany's Souvenir Shop, played on the real converted maps (docs/johto-story-c.md), debug ROM.

  Mart       Peter uncovers the stairs behind the shelves (Crystal's scene, his lines now know the champion)
  B1F        Jessie, James and Meowth hold the foot of the stairs: the ambush by a step on row 16 or by talking, the JESSIE_JAMES party 6 (class,
             size, lead, levels), their lines, the blast-off, they are gone for good (event and objects), the way is free
  B2F        Peter heals the party (it was hurt), the executive Ariana's scene and fight, the Electrode generators (three wild Electrodes), Peter's
             Siphon (a STORY EVENT, nothing lands in the bag), the HQ is cleared: the events that free the gym, the lake and the gate
  B3F        Silver's scene (his father's name is not said), the passwords, the executive's fight at the office door
  After      Mahogany's gym is open (the fisher is gone), the souvenir shop is the owners' again
The lost fight against the pair is `b15c_hq_lost`."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b15c_session import StorySession, enemy_party, fight_win, party_hp, words  # noqa: E402

s = StorySession("b15c_hq")
gx = s.gx
C = s.C
check = s.check
gx.w16("wPartyMon1HP", 5)  # Peter's medicine of B2F is checked on a hurt Pokemon

# ------------------------------------------------------------------ the Mart: Peter uncovers the stairs
gx.set_event("EVENT_DECIDED_TO_HELP_LANCE")
gx.set_event("EVENT_MAHOGANY_MART_LANCE_AND_DRAGONITE", False)
s.set_scene("SCENE_SLOT_MAHOGANY_MART_1F", C("SCENE_MAHOGANYMART1F_LANCE_UNCOVERS_STAIRS"))
s.warp("MAHOGANY_MART_1F", arrive=(4, 7))
texts = s.play(2400)
t = words(texts)
check("Mart: Peter greets the champion by name and uncovers the stairs", s.ev("EVENT_UNCOVERED_STAIRCASE_IN_MAHOGANY_MART") and "PETER" in t and "escaliers" in t, t[:100])
s.snap("mart_stairs")

# ------------------------------------------------------------------ B1F: Jessie, James and Meowth at the stairs
s.warp("TEAM_ROCKET_BASE_B1F", arrive=(3, 16))
objs = s.objects()
check("B1F: the three stand before the stairs from the start (objects 7-9, all visible)", {7, 8, 9} <= {n for n, _, _ in objs}, objs)
check("B1F: Meowth is between them, on the stairs' column", s.sprite_xy(9) == (3, 15) and s.sprite_xy(7) == (2, 15) and s.sprite_xy(8) == (4, 15), [s.sprite_xy(n) for n in (7, 8, 9)])
bag0 = (s.bag("POTION"), s.bag("SUPER_POTION"))
gx.step("left")
gx.tick(30)
texts = s.play(1500, stop=gx.in_battle)
t = words(texts)
check("B1F: stepping on row 16 starts the ambush: their lines, then the fight", gx.in_battle() and "JESSIE" in t and "JAMES" in t and "MIAOUSS" in t, t[:80])
check("B1F: the fight is the JESSIE_JAMES class, party number 6", gx.r8("wTrainerClass") == C("JESSIE_JAMES") and gx.r8("wTrainerNo") == 6,
      (gx.r8("wTrainerClass"), gx.r8("wTrainerNo")))
gx.tick(120)
party = enemy_party(s)
check("B1F: party 6: Meowth, Wobbuffet, Arbok, Weezing, each with a held item, levels 22-23 (above the grunts of the floor, under the executives)",
      [(sp, lv) for sp, lv, _ in party] == [(C("MEOWTH"), 22), (C("WOBBUFFET"), 22), (C("ARBOK"), 23), (C("WEEZING"), 23)] and all(it for _, _, it in party), party)
fight_win(s)
after = s.play(1800)
t = words(after)
check("B1F: beaten: their after-text and blast-off, then the three are gone for good", s.ev("EVENT_TEAM_ROCKET_BASE_B1F_JESSIE_JAMES") and not {7, 8, 9} & {n for n, _, _ in s.objects()} and "lumière" in t, (t[-60:], s.objects()))
check("B1F: no item was given (the Potion count is as it was)", (s.bag("POTION"), s.bag("SUPER_POTION")) == bag0, (s.bag("POTION"), bag0))
s.snap("b1f_after")
s.wait_free()
# the same cells do not play it again
gx.step("right")
gx.tick(60)
check("B1F: stepping on row 16 again starts nothing", not s.active() and not gx.in_battle(), s.active())

# ------------------------------------------------------------------ B2F: Peter heals, the executive Ariana, the Electrodes, Siphon
hp = gx.r16("wPartyMon1HP")
s.warp("TEAM_ROCKET_BASE_B2F", arrive=(3, 14))
gx.walk_to(5, 14)
texts = s.play(1800)
check("B2F: Peter heals the party (the hurt Pokemon is full again)", s.ev("EVENT_LANCE_HEALED_YOU_IN_TEAM_ROCKET_BASE") and gx.r16("wPartyMon1HP") > hp, (hp, gx.r16("wPartyMon1HP")))
s.set_scene("SCENE_SLOT_TEAM_ROCKET_BASE_B2F", C("SCENE_TEAMROCKETBASEB2F_ROCKET_BOSS"))
s.warp("TEAM_ROCKET_BASE_B2F", arrive=(13, 11))
gx.step("right")
gx.tick(40)
texts = s.play(2400, stop=gx.in_battle)
check("B2F: the executive Ariana stops the player at the generators' door, then the fight", gx.in_battle(), words(texts)[:100])
fight_win(s)
texts = s.play(2400)
check("B2F: she is beaten and retreats, Peter takes the generators' side", s.ev("EVENT_BEAT_ROCKET_EXECUTIVEF_2") and s.ev("EVENT_TEAM_ROCKET_BASE_B2F_EXECUTIVE"), words(texts)[-80:])
potions = s.bag("POTION")
seen = []
for n, (cx, cy, face) in zip((5, 6), ((8, 5, "left"), (8, 7, "left"))):  # the first two Electrodes of the west generator room (wild, level 23)
    texts = s.talk_through(cx, cy, face, frames=900)
    gx.w8("wEnemyMonSpecies", 0)  # (the helper plays the wild fight through; the next fight_win waits for its own send-out)
    seen.append(words(texts))
    check(f"B2F: Electrode {n - 4} is a wild fight", "ELECTRODE sauvage" in seen[-1] and "K.O." in seen[-1], seen[-1][:60])
s.stand(8, 9, "left")
gx.press("a", hold=3, after=30)
last = words(s.play(2400, gap=5))
gx.w8("wEnemyMonSpecies", 0)
check("B2F: the third one brings Peter back: Siphon is a story event with its jingle, not an item (nothing in the bag)",
      s.ev("EVENT_GOT_HM06_WHIRLPOOL") and "SIPHON" in last and s.bag("POTION") == potions, (s.ev("EVENT_GOT_HM06_WHIRLPOOL"), "SIPHON" in last, s.bag("POTION"), potions, last[:300]))
check("B2F: the HQ is cleared: the events of the gym, the lake and the gate",
      s.ev("EVENT_CLEARED_ROCKET_HIDEOUT") and s.ev("EVENT_ROUTE_43_GATE_ROCKETS") and s.ev("EVENT_MAHOGANY_TOWN_POKEFAN_M_BLOCKS_GYM") and not s.ev("EVENT_LAKE_OF_RAGE_CIVILIANS"), "")
s.snap("b2f_cleared")

# ------------------------------------------------------------------ B3F: Silver, the passwords, the executive at the office door
s.wait_free()
s.set_scene("SCENE_SLOT_TEAM_ROCKET_BASE_B3F", C("SCENE_TEAMROCKETBASEB3F_RIVAL_ENCOUNTER"))
s.warp("TEAM_ROCKET_BASE_B3F", arrive=(7, 10))
gx.step("right")
gx.tick(40)
texts = s.play(1800)
t = words(texts)
check("B3F: Silver's scene (Peter's dragons, his pride), he shoves the player", "TEAM" in t and "crétin" in t and not gx.in_battle(), t[:100])
gx.set_event("EVENT_LEARNED_SLOWPOKETAIL")
gx.set_event("EVENT_LEARNED_RATICATE_TAIL")
s.set_scene("SCENE_SLOT_TEAM_ROCKET_BASE_B3F", C("SCENE_TEAMROCKETBASEB3F_ROCKET_BOSS"))
s.warp("TEAM_ROCKET_BASE_B3F", arrive=(10, 10))
texts = s.talk_through(10, 10, "up", frames=900)  # the office door: both passwords known, it opens
check("B3F: with both passwords the office door opens", s.ev("EVENT_OPENED_DOOR_TO_GIOVANNIS_OFFICE"), words(texts)[:100])
s.wait_free()
gx.walk_to(10, 8)
gx.tick(40)
texts = s.play(2400, stop=gx.in_battle)
check("B3F: stepping into the office, the executive meets the player (Giovanni's office is Team Rocket's executive's now)", gx.in_battle(), words(texts)[:100])
fight_win(s)
texts = s.play(2400)
check("B3F: beaten: the executive leaves", s.ev("EVENT_BEAT_ROCKET_EXECUTIVEM_4"), words(texts)[-60:])

# ------------------------------------------------------------------ after the HQ: the gym and the shop
s.wait_free()
s.warp("MAHOGANY_TOWN", arrive=(12, 10))
gx.tick(120)
check("Mahogany Town loads after the HQ", gx.cur_map() == C("MAHOGANY_TOWN"), hex(gx.cur_map()))
check("Mahogany: the fisher who blocked the gym is gone (the gym is open)", s.obj_hidden(3), (s.obj_flags(3), s.objects()))
s.done()
