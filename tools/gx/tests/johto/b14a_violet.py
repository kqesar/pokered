"""Lot 14a, Violet City: the Sprout Tower and Falkner for a Kanto champion (docs/johto-story-a.md), the debug ROM.

  sprout    Silver's scene on the 3rd floor: his lines speak of his father (the Giovanni arc), the scene is over once, the rival is hidden
  falkner   the Violet gym: the fight, the Zephyr badge (bit 0 of wJohtoBadges, the Johto byte; the Kanto byte is untouched), the badge text
  continue  START > SAVE in the gym, CONTINUE: the badge and the event are kept, the scene does not replay"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b14a_session import Story  # noqa: E402

s = Story("b14a_violet")
gx, C = s.gx, s.C
check = s.check

# the state after the lab, Mr. Pokemon and Elm's thanks: the starter and the egg are done
gx.w8("wPartyCount", 3)
for e in ("EVENT_GOT_A_POKEMON_FROM_ELM", "EVENT_GOT_CYNDAQUIL_FROM_ELM", "EVENT_GOT_MYSTERY_EGG_FROM_MR_POKEMON",
          "EVENT_GAVE_MYSTERY_EGG_TO_ELM", "EVENT_NEW_BARK_ARRIVAL_GREETED"):
    gx.set_event(e)
check("Johto badges start empty, the Kanto ones are all there", gx.r8("wJohtoBadges") == 0 and gx.r8("wObtainedBadges") == 0xFF)

# ------------------------------------------------------------------ the Sprout Tower
s.warp("SPROUT_TOWER_3F", arrive=(11, 10))
check("the 3rd floor, the rival is there", gx.cur_map() == C("SPROUT_TOWER_3F") and not gx.event("EVENT_RIVAL_SPROUT_TOWER"))
gx.step("up")
gx.wait_until(s.active, 200)
check("the step onto (11, 9) starts Silver's scene", s.active(), gx.pos())
s.seen.clear()
s.talk_through(120)
check("the Elder's lecture, then Silver: 'Mon père pensait comme moi'", s.said("ANCIEN") and s.said("Mon père pensait"), s.seen[-6:])
check("... he lost to the champion: 'perdu contre toi'", s.said("perdu contre toi"), s.seen[-6:])
check("Silver left (his event is set), the scene is over", gx.event("EVENT_RIVAL_SPROUT_TOWER") and not s.active() and gx.ready())
gx.step("down")
gx.step("up")
gx.tick(60)
check("the scene does not replay on (11, 9)", not s.active())

# ------------------------------------------------------------------ Falkner
s.warp("VIOLET_GYM", arrive=(5, 3))
check("Violet gym", gx.cur_map() == C("VIOLET_GYM"))
s.seen.clear()
check("under Falkner", s.stand(5, 2, "up"))
gx.press("a", hold=3, after=40)
check("he talks and fights, the battle is won", s.fight(), s.seen[-4:])
check("the Zephyr badge: bit 0 of the Johto byte", gx.r8("wJohtoBadges") == 1, gx.r8("wJohtoBadges"))
check("... the Kanto byte is untouched", gx.r8("wObtainedBadges") == 0xFF)
check("EVENT_BEAT_FALKNER", gx.event("EVENT_BEAT_FALKNER"))
check("the badge text of the gym (official French)", s.said("BADGE"), s.seen[-6:])
s.finish()
check("Falkner's TM is the real MUD-SLAP (Lot 15d: CT69, a bit of the TM case, not a Potion): the leader's reward through the VM",
      gx.has_machine("TM_MUD_SLAP") and gx.machine_bits() == {gx.machine_number("TM_MUD_SLAP")} and gx.bag_index("POTION") is None and s.said("CT69"), (gx.machine_bits(), s.seen[-6:]))

# ------------------------------------------------------------------ CONTINUE
ok = s.save_and_continue("b14a_violet")
gx = s.gx
check("continue: back in the Violet gym with region 1", ok and gx.cur_map() == C("VIOLET_GYM") and gx.r8("wCurRegion") == 1, (ok, gx.cur_map()))
check("continue: the Zephyr badge and the event are kept", gx.r8("wJohtoBadges") == 1 and gx.event("EVENT_BEAT_FALKNER"), gx.r8("wJohtoBadges"))
check("continue: the Kanto badges are kept", gx.r8("wObtainedBadges") == 0xFF)
gx.walk_to(5, 2)
gx.step("up")
gx.press("a", hold=3, after=40)
gx.tick(60)
text = " ".join(gx.screen_text(0, r, 20) for r in (14, 15, 16, 17))
check("continue: Falkner knows he lost (the after-battle talk)", not gx.in_battle(), text[:80])
gx.close()
print("PASS" if s.ok else "FAIL")
raise SystemExit(0 if s.ok else 1)
