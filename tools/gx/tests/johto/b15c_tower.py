"""Lot 15c: the Goldenrod Radio Tower takeover, from the 7th badge to the Clear Bell (docs/johto-story-c.md), debug ROM, real converted maps.

  Start      Pryce's badge (the 7th Johto badge) runs the Radio Tower's Rocket script (the std script that was parked): Goldenrod's civilians go, the
             Rockets show in the Tower, the Tower's shutter is closed again
  Keys       the fake Director (an executive in disguise) gives the Basement Key as a STORY EVENT (no id for the item: the stand-in Potion would have
             opened the Underground's door from the first visit), the door reads the event; the real Director in the Warehouse gives the Card Key as an
             event too (the Kanto champion's Silph card in the bag must not open the Tower's shutter)
  5F         the corridor to the boss: Jessie, James and Meowth (party 7 of the class, six Pokemon, the Johto saga's), then the executive's fight,
             Giovanni, Silver, the chained fights (b15c_giovanni), the Director and the Clear Bell
  After      Goldenrod's Rockets and the Tower's are gone, the civilians back, Mahogany's shop is its owners' again, Team Rocket is disbanded
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b15c_session import StorySession, enemy_party, fight_win, words  # noqa: E402

s = StorySession("b15c_tower")
gx = s.gx
C = s.C
check = s.check

# ------------------------------------------------------------------ the 7th badge starts it (the real script, from Pryce)
gx.set_event("EVENT_MAHOGANY_TOWN_POKEFAN_M_BLOCKS_GYM")
gx.w8("wJohtoBadges", 0x3F)
s.warp("MAHOGANY_GYM", arrive=(5, 6))
s.stand(5, 4, "up")
gx.press("a", hold=3, after=30)
s.play(900, stop=gx.in_battle)
fight_win(s)
s.play(1800)
s.wait_free()
check("The 7th badge: the Tower's takeover begins", not s.ev("EVENT_RADIO_TOWER_ROCKET_TAKEOVER") and s.ev("EVENT_GOLDENROD_CITY_CIVILIANS"), "")
s.snap("tower_start")

# ------------------------------------------------------------------ the Tower is held: Rockets on the floors
for floor, minimum in (("RADIO_TOWER_1F", 1), ("RADIO_TOWER_2F", 3), ("RADIO_TOWER_3F", 3), ("RADIO_TOWER_4F", 3)):
    s.warp(floor, arrive=None)
    gx.tick(60)
    trainers = [o for o in s.objects() if o[2] == 2]
    check(f"{floor}: the Rockets are there (trainers on the floor)", len(trainers) >= minimum, (len(trainers), s.objects()))

# ------------------------------------------------------------------ 5F west: the fake Director, the Basement Key
s.warp("RADIO_TOWER_5F", arrive=(0, 2))
bag0 = (s.bag("POTION"), s.bag("SUPER_POTION"), s.bag("CARD_KEY"))
gx.step("down")
gx.tick(40)
texts = s.play(1800, stop=gx.in_battle)
check("5F: the Director is an impostor (a battle)", gx.in_battle() and "imposteur" in words(texts), words(texts)[:80])
check("... an executive of class J_EXECUTIVEM, six Pokemon (Koffing, one Weezing)", gx.r8("wTrainerClass") == C("J_EXECUTIVEM") and len(enemy_party(s)) == 6, (gx.r8("wTrainerClass"), enemy_party(s)))
fight_win(s)
texts = s.play(1800)
t = words(texts)
check("5F: beaten, he gives the real BASEMENT_KEY (Lot 15d), with its French name", s.bag("BASEMENT_KEY") == 1 and "CLE SOUS-SOL" in t, t[-120:])
check("... no stand-in Potion and no second card", (s.bag("POTION"), s.bag("SUPER_POTION"), s.bag("CARD_KEY")) == bag0, (bag0, s.bag("POTION")))

# ------------------------------------------------------------------ the Underground's door reads the event
gx.w8("wNumBagItems", 0)       # the key leaves the bag
gx.w8("wBagItems", 0xFF, 0)
s.warp("GOLDENROD_UNDERGROUND", arrive=(18, 7))
check("Underground: without the key the door is locked (a Potion in the bag does not open it)", s.bag("BASEMENT_KEY") == 0, s.bag("BASEMENT_KEY"))
gx.give_item("POTION")
texts = s.talk_through(18, 7, "up", frames=600)
check("Underground: locked: its line, the door stays shut", not s.ev("EVENT_USED_BASEMENT_KEY") and len(texts) >= 1, words(texts)[:80])
s.wait_free()
gx.give_item("BASEMENT_KEY")
texts = s.talk_through(18, 7, "up", frames=600)
check("Underground: with the real key the door opens, once", s.ev("EVENT_USED_BASEMENT_KEY"), words(texts)[:100])
s.wait_free()

# ------------------------------------------------------------------ the Warehouse: the real Director, the Card Key as an event
gx.give_item("CARD_KEY")  # the Kanto champion's Silph card
cards = s.bag("CARD_KEY")
s.warp("GOLDENROD_UNDERGROUND_WAREHOUSE", arrive=(12, 9))
director = [o for o in s.objects() if o[0] == 4]
check("Warehouse: the real Director is there while the Rockets hold the Tower", bool(director), s.objects())
texts, prob = s.talk_to(4, frames=1500)
t = words(texts)
check("Warehouse: he gives the Card Key as an event; the Silph card in the bag is not touched (one, not two)", s.ev("EVENT_RECEIVED_CARD_KEY") and "CARTE MAGN." in t and s.bag("CARD_KEY") == cards, (t[:200], cards, s.bag("CARD_KEY")))

# ------------------------------------------------------------------ 3F: the Card Key slot reads the event
gx.set_event("EVENT_RECEIVED_CARD_KEY", False)
gx.set_event("EVENT_USED_THE_CARD_KEY_IN_THE_RADIO_TOWER", False)
s.warp("RADIO_TOWER_3F", arrive=(14, 3))
texts = s.talk_through(14, 3, "up", frames=500)
check("3F: with a Silph card in the bag but no Card Key from the Director, the slot does nothing", not s.ev("EVENT_USED_THE_CARD_KEY_IN_THE_RADIO_TOWER"), words(texts)[:80])
s.wait_free()
gx.set_event("EVENT_RECEIVED_CARD_KEY")
texts = s.talk_through(14, 3, "up", frames=500)
check("3F: with the Director's Card Key the shutter opens", s.ev("EVENT_USED_THE_CARD_KEY_IN_THE_RADIO_TOWER"), words(texts)[:100])
s.wait_free()

# ------------------------------------------------------------------ 5F east: the pair in the corridor
s.set_scene("SCENE_SLOT_RADIO_TOWER_5F", C("SCENE_RADIOTOWER5F_ROCKET_BOSS"))
gx.set_event("EVENT_BEAT_ROCKET_EXECUTIVEF_1")
s.warp("RADIO_TOWER_5F", arrive=(12, 1), warp_id=1)
objs = s.objects()
check("5F: Jessie, James and Meowth bar the corridor (objects 6-8)", {6, 7, 8} <= {n for n, _, _ in objs} and s.sprite_xy(6) == (14, 2), objs)
gx.step("right")
gx.tick(30)
texts = s.play(2400, stop=gx.in_battle)
t = words(texts)
check("5F: the ambush: their lines (the Tower is theirs, a returned boss ends their promotion)", gx.in_battle() and "TOUR RADIO" in t and "promotion" in t, t[:80])
check("... class JESSIE_JAMES, party 7: six Pokemon, Meowth first, levels 36-38 (above the executive's 35)",
      gx.r8("wTrainerClass") == C("JESSIE_JAMES") and gx.r8("wTrainerNo") == 7 and [sp for sp, _, _ in enemy_party(s)][0] == C("MEOWTH")
      and len(enemy_party(s)) == 6 and [lv for _, lv, _ in enemy_party(s)] == [36, 37, 37, 37, 38, 38], (gx.r8("wTrainerClass"), gx.r8("wTrainerNo"), enemy_party(s)))
gx.tick(100)
check("... Lickitung, Victreebel and Wobbuffet with Arbok and Weezing: the Johto saga's pair",
      sorted(sp for sp, _, _ in enemy_party(s)) == sorted(C(x) for x in ("MEOWTH", "LICKITUNG", "VICTREEBEL", "WOBBUFFET", "ARBOK", "WEEZING")), enemy_party(s))
fight_win(s)
texts = s.play(1800)
check("5F: beaten: they are blasted off for good, the corridor is free", s.ev("EVENT_RADIO_TOWER_5F_JESSIE_JAMES") and not {6, 7, 8} & {n for n, _, _ in s.objects()} and "lumière" in words(texts), s.objects())
s.snap("tower_5f_after_pair")
s.wait_free()
s.done()
