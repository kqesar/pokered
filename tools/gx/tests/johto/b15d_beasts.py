"""Lot 15d: Suicune, the Tin Tower and Ho-Oh (docs/johto-story-d.md "The beasts and the Tin Tower"), debug ROM, real converted maps.

  Sage       Ecruteak's Tin Tower guard: without the Clear Bell (the real item $A8) he refuses, with it he lets the player through (Crystal's events)
  Suicune    Tin Tower 1F's scene: Raikou and Entei stand there only if the player does not own them (`special MonCheck`: the Pokedex), the walk, the
             cries, Suicune's battle (level 40), Eusine and the sages arrive, the events of the whole Suicune chase are set (Cianwood, Route 42 and 36
             scenes are closed), the Elder gives the Rainbow Wing once (the real item since Lot 15d-bis, and Crystal's event; stairs open)
  Ho-Oh      the roof: Ho-Oh stands there only with the RAINBOW_WING in the bag (Crystal's own `checkitem`, no patch since the item is real),
             talk -> battle (level 60), once
One battle a session (the harness cannot win a second one): three sessions."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b15d_session import StorySession, after_tower, fight_win, words  # noqa: E402

# ------------------------------------------------------------------------------------------------ the guard, the bell, Suicune
s = StorySession("b15d_beasts")
gx = s.gx
C = s.C
after_tower(s)
SUICUNE, RAIKOU, ENTEI, HO_OH = C("SUICUNE", "RAIKOU", "ENTEI", "HO_OH")
bag0 = [gx.r8("wBagItems", i) for i in range(2)]
gx.w8("wBagItems", 0xFF, 0)  # an empty bag: no Clear Bell
s.warp("ECRUTEAK_TIN_TOWER_ENTRANCE", arrive=(4, 10))
s.check("the guard's map loads with the sages in place (Crystal's callback: the Tower is shut until the bell)", not s.obj_hidden(1) or not s.obj_hidden(2), "")
texts, prob = s.talk_to(1) if not s.obj_hidden(1) else s.talk_to(2)
s.check("without the Clear Bell the guard says what he needs and nothing changes", prob is None and not s.ev("EVENT_TEMPORARY_UNTIL_MAP_RELOAD_1"), texts[:1])
gx.w8("wBagItems", bag0[0], 0)
s.warp("ECRUTEAK_TIN_TOWER_ENTRANCE", arrive=(4, 10))
texts, prob = s.talk_to(1) if not s.obj_hidden(1) else s.talk_to(2)
s.check("with the Clear Bell the guard hears it ('Il y a un problème': the bell rings in the bag) and lets him pass (the Tower's event is set)",
        s.ev("EVENT_TEMPORARY_UNTIL_MAP_RELOAD_1") and prob is None, (texts[:2], prob))

# the Tower's scene: nobody owns the beasts yet, so Raikou and Entei stand there
s.warp("TIN_TOWER_1F", arrive=(10, 14))
s.check("Tin Tower 1F at the first visit: Suicune, Raikou and Entei are there (the objects, in that order)", not s.obj_hidden(1) and not s.obj_hidden(2) and not s.obj_hidden(3),
        [s.obj_hidden(n) for n in (1, 2, 3)])
t = words(s.play(2200, stop=gx.in_battle))
s.check("the scene: the beasts' cries and walk, then Suicune's battle (level 40)", gx.in_battle() and gx.r8("wEnemyMonSpecies") == (SUICUNE & 0xFF) and gx.r8("wEnemyMonSpeciesHi") == (SUICUNE >> 8)
        and gx.r8("wEnemyMonLevel") == 40, (gx.in_battle(), gx.r8("wEnemyMonSpecies"), gx.r8("wEnemyMonLevel")))
fight_win(s)
t2 = words(s.play(2500))
s.wait_free()
s.check("after the battle: Eusine and the three sages arrive, Eusine says what Suicune is to him", "SUICUNE" in t2 and s.ev("EVENT_FOUGHT_SUICUNE"), t2[:200])
s.check("the whole chase is closed: Route 42, Route 36 and Cianwood have seen their Suicune (Crystal's events)",
        s.ev("EVENT_SAW_SUICUNE_ON_ROUTE_42") and s.ev("EVENT_SAW_SUICUNE_ON_ROUTE_36") and s.ev("EVENT_SAW_SUICUNE_AT_CIANWOOD_CITY"), "")
s.snap("tin_tower_suicune")
ok_a = s.ok
gx.close()

# ------------------------------------------------------------------------------------------------ owning the beasts, the Wise Trio, the Rainbow Wing
from battle16_tools import Battle16  # noqa: E402
s = StorySession("b15d_beasts_owned")
gx = s.gx
C = s.C
after_tower(s)
B = Battle16(gx)
B.make_party((C("PIKACHU"), 50), (RAIKOU, 40), (ENTEI, 40))  # (owning them: AddPartyMon sets the Pokedex flags)
s.set_scene("SCENE_SLOT_TIN_TOWER_1F", C("SCENE_TINTOWER1F_NOOP"))  # (the scene of the first visit is the first session's: here only the objects are looked at)
s.warp("TIN_TOWER_1F", arrive=(10, 14))
s.check("with Raikou and Entei owned, only Suicune waits in the Tower (MonCheck says so for each)", not s.obj_hidden(1) and s.obj_hidden(2) and s.obj_hidden(3),
        [s.obj_hidden(n) for n in (1, 2, 3)])
s.gx.w8("wCurOpponent", 0)
# the Wise Trio: Elder and two sages (objects 8-10) come only with the Elite Four beaten AND all three beasts owned (BeastsCheck)
gx.set_event("EVENT_JOHTO_BEAT_ELITE_FOUR")
gx.set_event("EVENT_FOUGHT_SUICUNE")
s.warp("TIN_TOWER_1F", arrive=(10, 14))
s.check("Champion, two beasts of three owned: the sages of the first floor (objects 5-7) are there, the Elder (9) is not",
        not s.obj_hidden(5) and s.obj_hidden(9), [s.obj_hidden(n) for n in (5, 6, 7, 8, 9, 10)])
B.make_party((C("PIKACHU"), 50), (RAIKOU, 40), (ENTEI, 40), (SUICUNE, 40))
s.warp("TIN_TOWER_1F", arrive=(10, 14))
s.check("Champion and all three beasts owned (BeastsCheck): the first floor's sages are gone and the Wise Trio stands where the stairs were (objects 8-10)",
        s.obj_hidden(5) and s.obj_hidden(6) and s.obj_hidden(7) and not s.obj_hidden(9), [s.obj_hidden(n) for n in (5, 6, 7, 8, 9, 10)])
pot0 = s.bag("POTION")
ex, ey = s.sprite_xy(9)
stood = s.stand(ex, ey + 1, "up")
gx.press("a", hold=3, after=30)
texts = s.play(900)
s.wait_free()
prob = None if stood else "could not stand before him"
t3 = words(texts)
s.check("the Elder gives the Rainbow Wing (Crystal's event, and the real item in the bag)", s.ev("EVENT_GOT_RAINBOW_WING") and s.bag("RAINBOW_WING") == 1 and prob is None, (t3[:160], prob))
s.stand(ex, ey + 1, "up")
gx.press("a", hold=3, after=30)
texts = s.play(600)
s.wait_free()
s.check("asked again he gives nothing more", s.ev("EVENT_GOT_RAINBOW_WING") and s.bag("RAINBOW_WING") == 1, (s.bag("RAINBOW_WING"), pot0))
s.snap("tin_tower_wise_trio")
ok_b = s.ok
gx.close()

# ------------------------------------------------------------------------------------------------ Ho-Oh
s = StorySession("b15d_hooh")
gx = s.gx
C = s.C
after_tower(s)
gx.give_item("POTION", 3)  # (a Potion is not the wing)
s.warp("TIN_TOWER_ROOF", arrive=(9, 9))
s.check("the roof without the Rainbow Wing: Ho-Oh is not there, a Potion in the bag is not the wing", s.obj_hidden(1), s.obj_hidden(1))
gx.give_item("RAINBOW_WING")
s.warp("TIN_TOWER_ROOF", arrive=(9, 9))
s.check("with the wing (the real item) Ho-Oh stands on the roof", not s.obj_hidden(1), s.obj_hidden(1))
s.stand(9, 6, "up")
gx.press("a", hold=3, after=30)
texts = s.play(600, stop=gx.in_battle)
prob = "battle" if gx.in_battle() else None
s.check("talking to it: 'Shaoooh!' and the battle (level 60)", prob == "battle" and gx.in_battle() and gx.r8("wEnemyMonSpecies") == (HO_OH & 0xFF) and gx.r8("wEnemyMonLevel") == 60,
        (prob, gx.r8("wEnemyMonSpecies"), gx.r8("wEnemyMonLevel"), texts[:1]))
fight_win(s)
s.play(800)
s.wait_free()
s.check("beaten: it is gone and the event is kept", s.ev("EVENT_FOUGHT_HO_OH") and s.obj_hidden(1), "")
s.ok &= ok_a and ok_b
s.done()
