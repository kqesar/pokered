"""Lot 15d tests: Route 44 to the legendary beasts (docs/johto-story-d.md), on top of the 15c story session.

    s = StorySession("b15d_ice")
    after_tower(s)                    # the state of a player who has just freed the Radio Tower: seven Johto badges, the Clear Bell
    walk_fight(s, 56, 7)              # walk to a cell, winning the battles on the way (a trainer's sight, a wild battle)
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from b15c_session import StorySession, fight_win, fight_lose, walk_safe, words, enemy_party, party_hp  # noqa: F401,E402


def after_tower(s):
    """The debug session as a player who has beaten the Radio Tower: seven Johto badges (Glacier included), the Tower and the Rockets done,
    the Clear Bell, no Rocket takeover left."""
    gx = s.gx
    gx.w8("wJohtoBadges", 0x7F)
    for e in ("EVENT_CLEARED_RADIO_TOWER", "EVENT_CLEARED_ROCKET_HIDEOUT", "EVENT_GOT_CLEAR_BELL", "EVENT_RADIO_TOWER_GIOVANNI_ARC_DONE",
              "EVENT_MAHOGANY_TOWN_POKEFAN_M_BLOCKS_EAST"):  # (the 7th badge's takeover script hides the Rage Candy merchant of Mahogany's east exit ...
        gx.set_event(e)
    s.set_scene("SCENE_SLOT_MAHOGANY_TOWN", s.C("SCENE_MAHOGANYTOWN_NOOP"))  # ... and ends his scene)
    gx.give_item("CLEAR_BELL")


def walk_fight(s, x, y, max_rounds=12):
    """walk_to that wins every battle met on the way (a trainer who saw the player) and goes on. True once at (x, y) or on another map."""
    gx = s.gx
    start = gx.cur_map()
    for _ in range(max_rounds):
        ok = gx.walk_to(x, y)
        if gx.in_battle():
            fight_win(s)
            s.play(600)
            s.wait_free()
            continue
        if ok or gx.cur_map() != start:
            return True
        if s.active():
            s.play(600)
            s.wait_free()
            continue
        return False
    return False


# ---------------------------------------------------------------------------------------------------- boulders: a reference solver
STEPS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}


def boulder_solution(walkable, pits, boulders, i, start):
    """Crystal's rule for a Strength boulder, as a search over (the boulder's cell, the player's cell): the player walks on `walkable` cells that
    no other boulder holds, a push moves the boulder one cell when that cell is walkable, and a push onto a pit cell sends it through the floor.
    Returns the actions [(direction, "step" | "push" | "fall")] that put boulder i (a cell of `boulders`) into a pit, or None."""
    from collections import deque
    others = set(boulders) - {boulders[i]}
    free = set(walkable) - others
    st = (boulders[i], start)
    prev = {st: None}
    q = deque([st])
    while q:
        b, p = q.popleft()
        for d, (dx, dy) in STEPS.items():
            n = (p[0] + dx, p[1] + dy)
            if n == b:
                nb = (b[0] + dx, b[1] + dy)
                if nb in pits:
                    path = [(d, "fall")]
                    cur = (b, p)
                    while prev[cur]:
                        path.append(prev[cur][1])
                        cur = prev[cur][0]
                    return path[::-1]
                if nb in free and (nb, n) not in prev:
                    prev[(nb, n)] = ((b, p), (d, "push"))
                    q.append((nb, n))
            elif n in free and (b, n) not in prev:
                prev[(b, n)] = ((b, p), (d, "step"))
                q.append((b, n))
    return None


def play_pushes(s, actions):
    """Executes boulder_solution's actions in the game: a step is one tile, a push is held until the player moves (pokered wants two tries).
    False when a plain step did not move the player."""
    gx = s.gx
    for d, kind in actions:
        before = gx.pos()
        gx.step(d, timeout=40 if kind == "step" else 100)
        gx.wait_until(lambda: gx.r8("wWalkCounter") == 0 and gx.ready(), 120)
        if kind == "step" and gx.pos() == before:
            return False
    return True
