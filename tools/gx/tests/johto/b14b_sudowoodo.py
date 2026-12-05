"""Lot 14b: Route 36's Sudowoodo on the real converted map, debug ROM (docs/johto-story.md).

Without the SQUIRTBOTTLE the tree only shakes (no text, no battle); a handful of POTIONs are not a bottle (the converter's placeholder was
POTION: the first check of this test would have passed with one). With the key item: the yes/no, the watering text, the wild SUDOWOODO
of level 20 (`loadwildmon` + `startbattle`), the event, the tree gone for good (also after a re-entry)."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b14b_session import StorySession, words  # noqa: E402

s = StorySession("b14b_sudowoodo")
gx = s.gx
C = s.C
check = s.check

s.warp("ROUTE_36", arrive=(33, 10))
tree = next(n for n, xy, t in s.objects() if xy == (35, 9))
gx.give_item("POTION", 5)
texts, prob = s.talk_to(tree)
check("Route 36: no SQUIRTBOTTLE (five POTIONs in the bag): the tree only shakes, nothing is said", texts == [] and prob is None and not gx.in_battle() and not s.ev("EVENT_FOUGHT_SUDOWOODO"),
      (texts, prob))
gx.give_item("SQUIRTBOTTLE")
s.stand(34, 9, "right")
gx.press("a", hold=3, after=30)
asked = words(s.play(500, stop=lambda: s.on_screen("OUI") or s.on_screen("NON")))
check("Route 36: with the bottle the player is asked whether to use it", "OUI" in s.screen() or "CARAPUCE" in asked or s.on_screen("OUI"), asked[:100])
battle_texts = words(s.play(900, stop=gx.in_battle))
check("Route 36: the tree attacks and a wild battle starts", gx.in_battle(), battle_texts[:120])
species = gx.r8("wEnemyMonSpecies") | gx.r8("wEnemyMonSpeciesHi") << 8
check("Route 36: wild SUDOWOODO ($1xx)", species == C("SUDOWOODO"), (hex(species), hex(C("SUDOWOODO"))))
check("Route 36: its level is 20", gx.r8("wEnemyMonLevel") == 20, gx.r8("wEnemyMonLevel"))
gx.win_battle()
gx.tick(60)
s.play(600, stop=lambda: s.ev("EVENT_FOUGHT_SUDOWOODO") and not s.active())
s.wait_free()
check("Route 36: the fight is remembered and the tree is gone", s.ev("EVENT_FOUGHT_SUDOWOODO") and s.obj_hidden(tree), s.obj_hidden(tree))
s.warp("ROUTE_36_NATIONAL_PARK_GATE", arrive=(3, 5))
s.warp("ROUTE_36", arrive=(33, 10))
check("Route 36: on the next entry the tree is still gone", s.obj_hidden(tree) and s.bag("SQUIRTBOTTLE") == 1)
s.done()
