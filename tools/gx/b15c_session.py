"""Lot 15c tests: Route 42 to the Radio Tower on the real converted maps (docs/johto-story-c.md), on top of the 14b story session.

    s = StorySession("b15c_hq")
    fight_win(s)                 # the first send-out, the enemy party fainted, A through the fight and its texts
    fight_lose(s)                # the whole party fainted at the first turn: the blackout
    s.gx.w8("wEnemyMonSpecies", 0)   # before a SECOND battle of the same session (the wait for the first send-out reads it)
"""
import pathlib
import re

from b14b_session import StorySession, words  # noqa: F401  (re-exported)


def wait_send_out(s):
    gx = s.gx
    gx.a_until(lambda: gx.r8("wEnemyMonSpecies") != 0, 40, gap=20)
    gx.tick(60)


def fight_win(s, then_texts=True):
    """The battle in progress is won: faint the enemy party at the first turn, A through the end. Returns the box texts of the way out."""
    gx = s.gx
    wait_send_out(s)
    gx.ko_enemy_party()
    gx.press("up", after=6)
    gx.press("left", after=6)
    ok = gx.a_until(lambda: not gx.in_battle(), 160, gap=20)
    gx.w8("wEnemyMonSpecies", 0)
    gx.tick(30)
    return ok


def fight_lose(s):
    """The whole party fainted at the first turn: the script is dropped and the game warps to the last heal point."""
    gx = s.gx
    wait_send_out(s)
    for i in range(gx.r8("wPartyCount")):
        gx.w16("wPartyMon1HP", 0, i * 44)
    gx.w16("wBattleMonHP", 0)
    here = (gx.cur_map(), gx.pos())
    ok = gx.until(lambda: not gx.in_battle() and (gx.cur_map(), gx.pos()) != here and gx.ready(), max_frames=4000)
    gx.settle()
    gx.w8("wEnemyMonSpecies", 0)
    return ok


def enemy_party(s):
    """[(species, level, held item)] of the enemy party of the battle in progress (the species is 16 bits since 11.x)."""
    gx = s.gx
    C = s.C
    base = gx.addr("wEnemyMon1")
    out = []
    for i in range(gx.r8("wEnemyPartyCount")):
        b = base + i * 44

        def f(name):
            return gx.mem(b + C(name))

        out.append((f("MON_SPECIES") | f("MON_SPECIES_HI") << 8, f("MON_LEVEL"), f("MON_ITEM")))
    return out


def party_hp(s):
    gx = s.gx
    return [gx.r16("wPartyMon1HP", i * 44) for i in range(gx.r8("wPartyCount"))]


_MAPS = pathlib.Path(__file__).resolve().parents[2] / "data/maps/johto/r1"


def warp_cells(map_label):
    """The (x, y) of the warp events of a converted map (data/maps/johto/r1/<Label>.asm)."""
    text = (_MAPS / f"{map_label}.asm").read_text()
    return {(int(x), int(y)) for x, y in re.findall(r"^\s*warp_event\s+(\d+),\s*(\d+),", text, re.M)}


def walk_safe(s, map_label, tx, ty, **kw):
    """walk_to that never steps on a warp cell of the map (the BFS of the harness treats them as floor) except the target itself."""
    gx = s.gx
    cells = warp_cells(map_label)
    orig = gx._walk_grid

    def grid():
        g = orig()
        for c in cells:
            if c in g and c != (tx, ty):
                g[c] = False
        return g

    gx._walk_grid = grid
    try:
        return gx.walk_to(tx, ty, **kw)
    finally:
        gx._walk_grid = orig
