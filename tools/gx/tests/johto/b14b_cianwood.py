"""Lot 14b: Cianwood's gym on the real converted map, debug ROM (docs/johto-story.md).

Chuck (one battle a session): his intro, the boulder he throws (a scripted object move, `earthquake`, the boulder gone), the battle, the
Storm Badge (wJohtoBadges bit 5) and TM01. The pharmacy is b14b_olivine."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b14b_session import StorySession, words  # noqa: E402

s = StorySession("b14b_cianwood")
gx = s.gx
C = s.C
check = s.check

s.warp("CIANWOOD_GYM", arrive=(4, 3))
chuck = next(n for n, xy, t in s.objects() if xy == (4, 1))
boulders = [n for n, xy, t in s.objects() if xy == (5, 1)]
check("Gym: Chuck and the boulder he will throw are on the floor, no badge yet", len(boulders) == 1 and gx.r8("wJohtoBadges") & 0x20 == 0)
s.stand(4, 2, "up")
gx.press("a", hold=3, after=30)
intro = words(s.play(900, stop=gx.in_battle))
check("Gym: Chuck's intro in French, the boulder thrown, then the battle", gx.in_battle() and len(intro) > 40, intro[:140])
check("Gym: the boulder is gone (disappear after his throw)", s.obj_hidden(boulders[0]))
gx.win_battle()
gx.tick(60)
after = words(s.play(1500, stop=lambda: s.ev("EVENT_GOT_TM01_DYNAMICPUNCH") and not s.active()))
s.wait_free()
check("Gym: beaten: the Storm Badge (bit 5) and TM01", s.ev("EVENT_BEAT_CHUCK") and gx.r8("wJohtoBadges") & 0x20 and s.ev("EVENT_GOT_TM01_DYNAMICPUNCH"), (gx.r8("wJohtoBadges"), after[:100]))
s.snap("chuck_badge")
s.done()
