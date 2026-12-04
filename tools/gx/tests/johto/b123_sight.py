"""B12.3 (trainer sight): a Johto trainer that faces the player within his sight range walks up to him and fights (Crystal's
CheckTrainerBattle, docs/johto-map-header-v2.md 7.2), debug ROM, on the debug map GxjTestA. A test of its own: it is the second battle
of one session that the harness cannot win (win_battle), so one battle a session.

  range     at distance 4 (range 3) nothing happens; at distance 3 the script starts: the surprise, the walk to the cell next to the
            player, the seen text, the battle with his class and party, the beaten flag
  beaten    a trainer whose flag is set does not see the player again"""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from gxvm_session import VMSession

s = VMSession("b123_sight")
gx = s.gx
C = s.C
G = ["EVENT_GXJ_%d" % i for i in range(16)]
A, B = "GXJ_TEST_A", "GXJ_TEST_B"


def ev(name):
    return gx.event(name)


s.enter_johto()
s.goto(B, 0)
s.goto(A, 0)
s.hold([6])
gx.step("up")  # off the exit mat
gx.walk_to(5, 5)
gx.step("up")
s.check("sight: the player stands on his row, 4 cells from him (the sight range is 3)", gx.pos() == (5, 4), gx.pos())
gx.tick(30)
s.check("sight: at distance 4 he does not see the player", not s.active() and not gx.in_battle())
gx.step("left")
s.check("sight: at distance 3 the script starts (the surprise)", gx.wait_until(lambda: s.active(), 120))
gx.wait_until(lambda: gx.on_screen("vu"), 600)
s.check("sight: he walked up to the cell next to the player and says his seen text", s.sprite_xy(4) == (3, 4) and gx.on_screen("vu"),
        s.sprite_xy(4))
gx.press("a", hold=3, after=6)
gx.wait_until(lambda: gx.in_battle(), 600)
s.check("sight: then the battle", gx.in_battle())
gx.win_battle()
s.finish_text()
s.check("sight: won: flag set, free", ev(G[2]) and gx.ready(), "g2 %s ready %s active %s inb %s screen %s" % (ev(G[2]), gx.ready(), s.active(), gx.in_battle(), [gx.screen_text(0, r, 20) for r in (9, 11, 13, 14, 15, 16, 17)]))
gx.step("right")
gx.step("left")
gx.tick(60)
s.check("sight: a beaten trainer does not see him again", not s.active() and gx.ready() and not gx.in_battle())

s.done()
