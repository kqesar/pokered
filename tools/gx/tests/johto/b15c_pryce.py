"""Lot 15c: Mahogany's gym, Pryce and the Glacier Badge (docs/johto-story-c.md), debug ROM, real converted maps.

  Gate      before the HQ is cleared a fisher stands before the gym door and tells why (Crystal's event); after it he is gone and the door is a door
  Pryce     the fight (class J_PRYCE), the Glacier Badge is BIT 6 of wJohtoBadges (the Kanto byte is untouched), his TM (Icy Wind: a stand-in Potion
            like every Johto TM, docs/johto-items.md), the skiers' events
  Takeover  the badge counts (VAR_BADGES is the Johto count): the 6th starts the Rockets' hold of Goldenrod, the 7th the Radio Tower's
            (Crystal's rule: RadioTowerRocketsScript sets the flag, hides the Goldenrod civilians, clears the Tower's takeover event)
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b15c_session import StorySession, fight_win, walk_safe, words  # noqa: E402

s = StorySession("b15c_pryce")
gx = s.gx
C = s.C
check = s.check

# ------------------------------------------------------------------ the gate of the gym
s.warp("MAHOGANY_TOWN", arrive=(6, 16))
check("Mahogany: before the HQ the fisher stands before the gym (object 3, visible)", not s.obj_hidden(3) and s.sprite_xy(3) == (6, 14), (s.obj_flags(3), s.sprite_xy(3)))
texts, prob = s.talk_to(3)
check("... he says why (the Rockets' business)", len(texts) >= 1, texts[:1])
walk = walk_safe(s, "MahoganyTown", 6, 13)
check("... and the gym door cannot be reached past him", gx.cur_map() == C("MAHOGANY_TOWN"), (walk, hex(gx.cur_map())))
gx.set_event("EVENT_MAHOGANY_TOWN_POKEFAN_M_BLOCKS_GYM")  # what the HQ's last scene sets
s.warp("MAHOGANY_TOWN", arrive=(6, 16))
check("Mahogany: after the HQ he is gone", s.obj_hidden(3), s.obj_flags(3))
walk = walk_safe(s, "MahoganyTown", 6, 13)
gx.wait_ready(extra=40)
check("... and the door leads into the gym", gx.cur_map() == C("MAHOGANY_GYM"), hex(gx.cur_map()))

# ------------------------------------------------------------------ Pryce: the badge, bit 6
kanto = gx.r8("wObtainedBadges")
gx.w8("wJohtoBadges", 0x3F)  # six Johto badges: Pryce's is the 7th
s.warp("MAHOGANY_GYM", arrive=(5, 6))
s.stand(5, 4, "up")
gx.press("a", hold=3, after=30)
intro = words(s.play(900, stop=gx.in_battle))
check("Pryce: the fight starts after his French lines (class J_PRYCE)", gx.in_battle() and gx.r8("wTrainerClass") == C("J_PRYCE"), (intro[:80], gx.r8("wTrainerClass")))
fight_win(s)
after = s.play(1800)
s.wait_free()
t = words(after)
check("Pryce: beaten: the Glacier Badge is bit 6 of wJohtoBadges, the six before it are kept", gx.r8("wJohtoBadges") == 0x7F and s.ev("EVENT_BEAT_PRYCE"), hex(gx.r8("wJohtoBadges")))
check("Pryce: the Kanto badges are untouched", gx.r8("wObtainedBadges") == kanto, (kanto, gx.r8("wObtainedBadges")))
check("Pryce: his TM is given once and the skiers and boarders are marked beaten", s.ev("EVENT_GOT_TM16_ICY_WIND") and s.ev("EVENT_BEAT_SKIER_ROXANNE"), t[-80:])
check("The 7th badge starts the Radio Tower's takeover (Crystal's RadioTowerRocketsScript): the Tower's event is cleared, Goldenrod's civilians and the stairs' guard are set",
      not s.ev("EVENT_RADIO_TOWER_ROCKET_TAKEOVER") and s.ev("EVENT_GOLDENROD_CITY_CIVILIANS") and s.ev("EVENT_RADIO_TOWER_BLACKBELT_BLOCKS_STAIRS")
      and not s.ev("EVENT_USED_THE_CARD_KEY_IN_THE_RADIO_TOWER"), [(e, s.ev(e)) for e in ("EVENT_RADIO_TOWER_ROCKET_TAKEOVER", "EVENT_GOLDENROD_CITY_CIVILIANS", "EVENT_RADIO_TOWER_BLACKBELT_BLOCKS_STAIRS")])
check("... the broadcast calls Giovanni (the text the player hears right after the badge), then Pryce's speech goes on", "GIOVANNI" in t and "TOUR RADIO" in t and "tourbillons" in t, t[:300])
s.snap("pryce_badge")

# ------------------------------------------------------------------ the 6th badge: the Rockets of Goldenrod
s2 = StorySession("b15c_pryce6")
g2 = s2.gx
g2.set_event("EVENT_MAHOGANY_TOWN_POKEFAN_M_BLOCKS_GYM")
g2.set_event("EVENT_GOLDENROD_CITY_ROCKET_TAKEOVER")  # hidden = no takeover yet
g2.w8("wJohtoBadges", 0x1F)  # five badges (bits 0-4)
s2.warp("MAHOGANY_GYM", arrive=(5, 6))
s2.stand(5, 4, "up")
g2.press("a", hold=3, after=30)
s2.play(900, stop=g2.in_battle)
fight_win(s2)
s2.play(1800)
s2.wait_free()
s2.check("The 6th badge (bit 6 with five before): the Rockets take Goldenrod's streets (their event is cleared), the Tower is still free",
         g2.r8("wJohtoBadges") == 0x5F and not s2.ev("EVENT_GOLDENROD_CITY_ROCKET_TAKEOVER") and s2.ev("EVENT_RADIO_TOWER_ROCKET_TAKEOVER") and not s2.ev("EVENT_GOLDENROD_CITY_CIVILIANS"), (hex(g2.r8("wJohtoBadges")), s2.ev("EVENT_GOLDENROD_CITY_ROCKET_TAKEOVER"), s2.ev("EVENT_RADIO_TOWER_ROCKET_TAKEOVER")))
s.ok &= s2.ok
s2.gx.close()
s.done()
