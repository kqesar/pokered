"""Lot 15d tests: a route planner over the converted maps, from Crystal's OWN collision classes (not the game's tables), so a played route is an
independent check of the engine: the slide on ice, the surf, the warps between floors.

    r = Router(s)                                   # s: a StorySession
    plan = r.plan("IcePath1F", (4, 19), "IcePath1F", (36, 27))   # [(label, [direction, ...]), ...], leg by leg, ending on the goal warp
    r.follow(plan)                                  # plays it step by step, and says where a step ended elsewhere than the rule says

The rule of a step (docs/johto-field-moves.md, Crystal's CheckStandingOnIce, GetMovementPermissions): onto a land cell, onto a water cell when
surfing (starting to surf from the shore is allowed: the test sets the surf state), a ledge is a wall here; a warp cell ends the leg (the player
warps); on ice the player slides on in the same direction until the next cell is not walkable or he stands on ground.
"""
import pathlib
import re
import sys
from collections import deque

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from crystal_import.t1 import normal_class  # noqa: E402
from field_tools import ICE, STEP, Field  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[2]
R1 = REPO / "data/maps/johto/r1"

# Crystal's ledges (COLL_HOP_*): the player hops over the cell, in a direction it allows, and lands on the one beyond
HOPS = {0xA0: ("right",), 0xA1: ("left",), 0xA2: ("up",), 0xA3: ("down",), 0xA4: ("down", "right"), 0xA5: ("down", "left"),
        0xA6: ("up", "right"), 0xA7: ("up", "left")}


class Router:
    def __init__(self, s):
        self.s = s
        self.gx = s.gx
        self.f = Field(s.gx)
        self.f.reg = s.region
        self._levels = {}
        self.allow_surf = True  # starting to surf from a shore (the test sets the surf state: the prompt belongs to the field-move tests)
        self.consts = {}
        for src in R1.glob("*.asm"):
            m = re.search(r"johto_map_header (\w+), (\w+),", src.read_text())
            if m:
                self.consts[m.group(1)] = m.group(2)
        self.labels = {v: k for k, v in self.consts.items()}

    # ------------------------------------------------------------------------------------------ the data of a map
    def level(self, label):
        if label in self._levels:
            return self._levels[label]
        text = (R1 / f"{label}.asm").read_text()
        warps = [(int(x), int(y), dest, int(w)) for x, y, dest, w in re.findall(r"warp_event\s+(\d+),\s+(\d+),\s+(\w+),\s+(-?\d+)", text)]
        balls, others = self.f.object_cells(label)
        cls = self.f.classes(label)
        lv = {"cls": cls, "warps": warps, "warp_cells": {(x, y): i for i, (x, y, _, _) in enumerate(warps)}, "objects": balls | others}
        self._levels[label] = lv
        return lv

    def kind(self, label, cell):
        v = self.level(label)["cls"].get(cell)
        if v is None:
            return "wall"
        n = normal_class(self.f.crystal, v)
        if self.f.crystal.coll_name(n).startswith("HOP_"):
            return "land"  # Crystal's rule (Lot 16): a hop cell is LAND, walked on from any side; the jump is taken from it (move)
        if self.f.perms.directional(n):
            return "wall"
        k, talk = self.f.perms.kind(n)
        return "wall" if talk else k

    # ------------------------------------------------------------------------------------------ one step
    def move(self, label, cell, d, surf, blocked=()):
        """-> ("wall",) | ("go", end cell, surfing) | ("warp", warp index, end cell, surfing). The end cell of a slide included."""
        lv = self.level(label)
        dx, dy = STEP[d]
        pos = cell
        surfing = surf
        first = True
        hop = lv["cls"].get(pos, 0) & 0xFF
        if not surfing and hop in HOPS and d in HOPS[hop]:  # standing on a ledge cell and pressing its direction: over the next cell, onto the one beyond
            land = (pos[0] + 2 * dx, pos[1] + 2 * dy)
            if self.kind(label, land) != "land" or land in lv["objects"] or land in blocked:
                return ("wall",)
            if (lv["cls"][land] & 0xFF) not in ICE:
                return ("go", land, False)
            pos = land  # landed on ice: Crystal's CheckStandingOnIce keeps him sliding in the same direction
            first = False
        while True:
            nxt = (pos[0] + dx, pos[1] + dy)
            k = self.kind(label, nxt)
            if nxt in lv["objects"] or nxt in blocked or k == "wall" or (k == "water" and not (surfing or first)):
                return ("go", pos, surfing) if not first else ("wall",)
            if k == "water" and first and not surfing:
                if not self.allow_surf:
                    return ("wall",)
                surfing = True  # the test starts the surf state at the shore
            elif k == "land" and surfing:
                surfing = False
            pos = nxt
            if pos in lv["warp_cells"]:
                return ("warp", lv["warp_cells"][pos], pos, surfing)
            first = False
            if (lv["cls"][pos] & 0xFF) not in ICE:
                return ("go", pos, surfing)

    # ------------------------------------------------------------------------------------------ the search
    def plan(self, label, cell, goal_label, goal, surf=False, blocked=None):
        """Shortest route from `cell` of `label` to `goal` (a cell: the goal is a WARP cell of the goal map: the leg ends by stepping onto it; or a
        plain cell: the leg ends standing on it). Returns [(label, [directions])] one leg per map (a leg ends in a warp), or None."""
        blocked = blocked or {}
        start = (label, cell, surf)
        prev = {start: None}
        q = deque([start])
        found = None
        while q:
            node = q.popleft()
            lab, c, sf = node
            if lab == goal_label and c == goal:
                found = node
                break
            for d in STEP:
                r = self.move(lab, c, d, sf, blocked.get(lab, ()))
                if r[0] == "wall":
                    continue
                if r[0] == "warp":
                    _, wi, end, sf2 = r
                    if lab == goal_label and end == goal:
                        n = (lab, end, sf2)
                    else:
                        _, _, dest, dwarp = self.level(lab)["warps"][wi]
                        dlab = self.labels[dest]
                        dx_, dy_, _, _ = self.level(dlab)["warps"][dwarp - 1] if dwarp > 0 else (None, None, None, None)
                        if dx_ is None:
                            continue
                        n = (dlab, (dx_, dy_), False)
                else:
                    n = (lab, r[1], r[2])
                if n not in prev:
                    prev[n] = (node, d)
                    q.append(n)
        if not found:
            return None
        moves = []
        cur = found
        while prev[cur]:
            cur, d = prev[cur][0], prev[cur][1]
            moves.append((cur, d))
        moves.reverse()
        legs = []
        for (lab, c, sf), d in moves:
            if not legs or legs[-1][0] != lab or legs[-1][2]:
                legs.append([lab, [], False])
            legs[-1][1].append(d)
            r = self.move(lab, c, d, sf)
            if r[0] == "warp" and not (lab == goal_label and r[2] == goal):
                legs[-1][2] = True  # this leg ended in a warp
        return [(lab, ds) for lab, ds, _ in legs]

    # ------------------------------------------------------------------------------------------ playing
    def hold_to_warp(self, d, from_map, frames=240):
        """A step onto a warp cell: the direction is held (a player does), because a cave door that is not a "door tile" of the tileset only
        warps while a direction is pressed (CheckWarpsNoCollision's last test). Returns True when the map changed."""
        gx = self.gx
        gx.pb.button_press(d)
        changed = False
        for _ in range(frames):
            gx.tick()
            if gx.cur_map() != from_map:
                changed = True
                break
        gx.pb.button_release(d)
        return changed

    def follow(self, plan, check=None):
        """Plays the legs; returns a list of problems (a step that did not end where Crystal's rule says, a map that is not the next one)."""
        gx, s = self.gx, self.s
        problems = []
        for lab, dirs in plan:
            want_map = self.f.gx.const(self.consts[lab])
            if gx.cur_map() != want_map:
                problems.append((lab, "not on this map", hex(gx.cur_map())))
                break
            c = gx.pos()
            surf = bool(gx.r8("wWalkBikeSurfState") == 2)
            for d in dirs:
                r = self.move(lab, c, d, surf)
                if r[0] == "wall":
                    problems.append((lab, c, d, "the planned step is a wall for the rule", surf))
                    return problems
                if r[0] == "go" and r[2] and not surf:
                    gx.w8("wWalkBikeSurfState", 2)
                    surf = True
                if r[0] == "warp":
                    ok = self.hold_to_warp(d, want_map)
                else:
                    ok = gx.step(d, timeout=240)
                gx.wait_until(lambda: gx.r8("wWalkCounter") == 0, 600)
                gx.settle(stable=10)
                if gx.cur_map() != want_map:
                    break
                if gx.in_battle() or s.active():
                    return ["interrupted"]
                got = gx.pos()
                exp = r[1] if r[0] == "go" else r[2]
                if got != exp:
                    problems.append((lab, c, d, "expected", exp, "got", got, ok))
                    return problems
                c = got
                surf = bool(gx.r8("wWalkBikeSurfState") == 2)
            gx.wait_ready(extra=40)
            gx.tick(60)
            s.wait_free()
        return problems

    def go(self, label, goal_label, goal, max_rounds=30, battles=None):
        """Plans from where the player stands and plays; a trainer who sees him (a script, then a battle) is dealt with by `battles(s)` (default:
        win it) and the route is planned again from the new cell. Returns the problems of the last round ([] = arrived)."""
        from b15c_session import fight_win
        gx, s = self.gx, self.s
        for _ in range(max_rounds):
            here = next(k for k, v in self.consts.items() if gx.const(v) == gx.cur_map())
            plan = self.plan(here, gx.pos(), goal_label, goal, surf=bool(gx.r8("wWalkBikeSurfState") == 2))
            if plan is None:
                return [("no route from", here, gx.pos())]
            pr = self.follow(plan)
            if pr == ["interrupted"]:
                if s.active() and not gx.in_battle():
                    s.play(900, stop=gx.in_battle)
                if gx.in_battle():
                    (battles or fight_win)(s)
                    s.play(900)
                s.wait_free()
                continue
            return pr
        return [("too many interruptions",)]
