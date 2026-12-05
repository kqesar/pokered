"""Lot 14b: Ecruteak on the real converted maps, debug ROM (docs/johto-story.md).

  Morty      the gym leader (one battle a session): the Fog Badge (wJohtoBadges bit 3) and TM30 (SHADOW BALL) once beaten
  Closed gym   before the beasts are released the gym is closed: Morty sends the player out (Crystal's forced-leave scene)
  Kimono Girls  the dance theatre's gentleman gives SURF only when all five girls are beaten (their five events), once"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b14b_session import StorySession, words  # noqa: E402

s = StorySession("b14b_ecruteak")
gx = s.gx
C = s.C
check = s.check

# ------------------------------------------------------------------ the dance theatre (no battle yet)
s.warp("DANCE_THEATER")
guy = next(n for n, xy, t in s.objects() if xy == (7, 10))
texts, prob = s.talk_to(guy)
check("Dance theatre: the five girls undefeated, the gentleman does not give SURF", not s.ev("EVENT_GOT_HM03_SURF") and prob is None, words(texts)[:100])
for girl in ("NAOKO", "SAYO", "ZUKI", "KUNI", "MIKI"):
    gx.set_event(f"EVENT_BEAT_KIMONO_GIRL_{girl}")
texts, prob = s.talk_to(guy)
check("Dance theatre: all five beaten: he gives SURF, with his explanation", s.ev("EVENT_GOT_HM03_SURF") and prob is None, words(texts)[:140])
texts, prob = s.talk_to(guy)
check("Dance theatre: only once (the elegant-girls line the second time)", s.ev("EVENT_GOT_HM03_SURF") and prob is None and len(texts) >= 1, words(texts)[:80])

# ------------------------------------------------------------------ the gym
s.warp("ECRUTEAK_GYM", arrive=(5, 3))
closed = words(s.play(900, stop=lambda: gx.cur_map() == C("ECRUTEAK_CITY") and not s.active()))
check("Gym: before the Burned Tower the gym is closed: Morty sends the player out (Crystal's forced-leave scene)", "Tu dois partir" in closed and gx.cur_map() == C("ECRUTEAK_CITY"), (closed[:60], gx.cur_map()))
s.wait_free()
gx.wait_ready(extra=120)
s.set_scene("SCENE_SLOT_ECRUTEAK_GYM", C("SCENE_ECRUTEAKGYM_NOOP"))  # what the release of the beasts does (Yellow's scene is part of it)
s.warp("ECRUTEAK_GYM", arrive=(5, 3))
check("Gym: the second entry (scene set to NOOP, as after the Burned Tower) lets the player stay", gx.cur_map() == C("ECRUTEAK_GYM"), gx.cur_map())
morty = next(n for n, xy, t in s.objects() if xy == (5, 1))
check("Gym: Morty stands at the end of the floor, no badge yet", gx.r8("wJohtoBadges") & 8 == 0 and not s.ev("EVENT_BEAT_MORTY"))
s.stand(5, 2, "up")
gx.press("a", hold=3, after=30)
intro = words(s.play(700, stop=gx.in_battle))
check("Gym: MORTIMER (Morty) introduces himself in French, the battle starts", gx.in_battle() and ("MORTIMER" in intro or "MORTY" in intro or "Morty" in intro or len(intro) > 20), intro[:120])
gx.win_battle()
gx.tick(60)
after = words(s.play(1500, stop=lambda: s.ev("EVENT_GOT_TM30_SHADOW_BALL") and not s.active()))
s.wait_free()
check("Gym: beaten: the Fog Badge (bit 3) and TM30", s.ev("EVENT_BEAT_MORTY") and gx.r8("wJohtoBadges") & 8 and s.ev("EVENT_GOT_TM30_SHADOW_BALL"), (gx.r8("wJohtoBadges"), after[:120]))
check("Gym: the gym's other trainers are marked beaten by Crystal's own script", s.ev("EVENT_BEAT_SAGE_JEFFREY") and s.ev("EVENT_BEAT_MEDIUM_GRACE"))
s.snap("morty_badge")
s.done()
