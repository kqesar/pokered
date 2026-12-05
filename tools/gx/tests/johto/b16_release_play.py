"""Lot 16: a scripted slice of Johto played on the RELEASE ROM (pokered.gbc, no debug code at all).

  save      the debug ROM makes the save of a Kanto champion (League won, Giovanni gone, Prof. Oak's letter, a strong party) and SAVEs through the menu
  continue  the RELEASE ROM CONTINUEs it (the v6/v7 migration path of a file from the debug build is the same format) in Pallet Town
  door      the Route 22 hub: the east guard is gone (the letter), the east door is walked through for real: region 1, Route 26
  starter   New Bark Town, Elm's lab: the three balls, CYNDAQUIL at level 5 in the party, the events
  badge     Violet's gym: Falkner's fight is won, the Zephyr badge is bit 0 of the Johto byte, the Kanto byte untouched
  release   the ROM that ran all of it has none of the debug-only symbols
The story helpers are the debug tests' (b14a_newbark, b14a_violet): the same texts and the same checks, on the other ROM."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b14a_session import Story  # noqa: E402
from harness import GX  # noqa: E402
from region_tools import Region  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[4]
rel_sym = REPO / "pokered.sym"
if not (REPO / "pokered.gbc").exists() or not rel_sym.exists():
    print("SKIP: no release build (make pokered.gbc)")
    raise SystemExit(0)

s = Story("b16_release_play", via_hub=None, giovanni_left=True)  # the debug ROM: Kanto, League won, Giovanni gone, the letter given
gx = s.gx
s.check("save: the debug ROM has the hook tests", " GXHookTestSite0\n" in (REPO / "pokered_debug.sym").read_text())
gx.set_event("EVENT_MOM_JADIELLE_NEWS")
saved = gx.save_game()
sav, rtc = gx.work / "b16_release.sav", gx.work / "b16_release.rtc"
gx.stop_save(sav, rtc)
gx.close()
s.check("save: START > SAVE worked", saved)

g = GX("b16_release_play_rel", debug=False, sav=sav, rtc=rtc, feature="johto")
g.encounters = False
cont = g.continue_game(max_frames=3600)
g.settle(stable=20)
g.tick(60)
_map_tiles = g.map_tiles
g.map_tiles = lambda: {c: t & 0x7F for c, t in _map_tiles().items()}
s.gx = g
s.region = Region(g)
gx, C = g, g.const
s.check("continue: the release ROM runs the save in Pallet Town", cont and gx.cur_map() == C("PALLET_TOWN"), (cont, gx.cur_map()))
s.check("release: this is pokered.gbc", gx.rom_path.name == "pokered.gbc" and " GXHookTestSite0\n" not in rel_sym.read_text())
s.check("continue: the league, Giovanni's departure and the letter are in the save", gx.event("EVENT_BEAT_ELITE_FOUR") and gx.event("EVENT_GIOVANNI_LEFT_GYM")
        and gx.event("EVENT_GOT_CHEN_LETTER"))

# ---------------------------------------------------------------------------------------------- the east door
s.through_the_hub()  # a script warp to the hub, then the walk to the east door: region 1, Route 26 (it checks it)
s.check("door: Johto, Route 26", gx.r8("wCurRegion") == 1 and gx.cur_map() == C("ROUTE_26"), (gx.r8("wCurRegion"), gx.cur_map()))

# ---------------------------------------------------------------------------------------------- Elm's lab, the starter
gx.w8("wPartyCount", 3)  # (a champion's team has room for a fourth)
s.raw_warp(C("ELMS_LAB"), 0)
gx.tick(200)
s.seen.clear()
s.talk_through()
s.check("lab: Elm greets the champion of Kanto", s.said("CHAMPION de KANTO"), s.seen[-4:])
s.seen.clear()
s.check("lab: stands under the first ball", s.stand(6, 4, "up"))
gx.press("a", hold=3, after=40)
gx.tick(60)
for _ in range(8):
    gx.press("a", hold=3, after=30)
    if len(s.party()) > 3:
        break
gx.tick(60)
for _ in range(3):
    if s.on_screen("surnom"):
        gx.press("b", hold=3, after=40)
s.talk_through()
party = s.party()
s.check("starter: CYNDAQUIL is the fourth Pokemon", len(party) == 4 and party[3] == C("CYNDAQUIL"), party)
s.check("starter: its event", gx.event("EVENT_GOT_A_POKEMON_FROM_ELM") and gx.event("EVENT_GOT_CYNDAQUIL_FROM_ELM"))

# ---------------------------------------------------------------------------------------------- Violet: the badge
for e in ("EVENT_GOT_MYSTERY_EGG_FROM_MR_POKEMON", "EVENT_GAVE_MYSTERY_EGG_TO_ELM", "EVENT_NEW_BARK_ARRIVAL_GREETED"):
    gx.set_event(e)
s.check("badge: the Johto byte starts empty, the Kanto one is full", gx.r8("wJohtoBadges") == 0 and gx.r8("wObtainedBadges") == 0xFF)
s.warp("VIOLET_GYM", arrive=(5, 3))
s.seen.clear()
s.check("badge: under Falkner", s.stand(5, 2, "up"))
gx.press("a", hold=3, after=40)
s.check("badge: he talks and fights, the battle is won", s.fight(), s.seen[-4:])
s.check("badge: the Zephyr badge, bit 0 of the Johto byte", gx.r8("wJohtoBadges") == 1, gx.r8("wJohtoBadges"))
s.check("badge: the Kanto byte is untouched", gx.r8("wObtainedBadges") == 0xFF)
s.check("badge: EVENT_BEAT_FALKNER", gx.event("EVENT_BEAT_FALKNER"))
s.finish()
gx.close()
print("PASS" if s.ok else "FAIL")
raise SystemExit(0 if s.ok else 1)
