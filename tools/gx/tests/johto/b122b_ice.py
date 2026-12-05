"""Lot 12.2b: sliding on ice (docs/johto-field-moves.md). On the converted Ice Path (four floors), a step onto an
ice cell slides the player on in the direction of the step until the next cell is blocked or the cell he stands on is not ice
(Crystal's `CheckStandingOnIce`: the input is forced to the last direction). Every case compares the cells the player walked through
with Crystal's rule applied to Crystal's own collision classes of the map (`field_tools.Field.slide_end`):
  - slides that start from a normal cell next to ice, from an ice cell, ending at a wall, on a normal cell, at the edge of a hole;
  - the pad is released at once (the slide goes on without input) or another direction is held (the slide ignores it);
  - an object in the way (the Poke Ball of Ice Path 1F) stops the slide in front of it;
  - once stopped, a normal cell walks one step at a time again; a player who stands on ice and does not press stays there.
Needs ~/wd/pokecrystal ($CRYSTAL_DIR)."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX  # noqa: E402
from field_tools import CRYSTAL, ICE, STEP, Field  # noqa: E402

if not (CRYSTAL / "maps/NewBarkTown.blk").exists():
    print(f"SKIP: no pokecrystal clone at {CRYSTAL}")
    sys.exit(0)

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


gx = GX("b122b_ice", feature="johto-field-moves")
f = Field(gx)
f.boot()
MAPS = [("IcePath1F", "ICE_PATH_1F"), ("IcePathB1F", "ICE_PATH_B1F"), ("IcePathB2FMahoganySide", "ICE_PATH_B2F_MAHOGANY_SIDE"),
        ("IcePathB2FBlackthornSide", "ICE_PATH_B2F_BLACKTHORN_SIDE")]  # (Mahogany's gym is left out: its trainers see the player and start battles)


def cases(name, per_map=8):
    """Deterministic sample of (start, direction): a walkable cell next to an ice cell (a slide begins) in the direction of it, with the slide
    lengths spread from 1 to the longest. Cases that run into an object other than an item ball are left out (its event may hide it)."""
    cls = f.classes(name)
    balls, others = f.object_cells(name)
    out = []
    for cell in sorted(cls):
        for d, (dx, dy) in STEP.items():
            nxt = (cell[0] + dx, cell[1] + dy)
            if f.passable(name, cell) and cell not in balls | others and f.passable(name, nxt) and (cls.get(nxt, 0) & 0xFF) in ICE:
                raw = f.slide_end(name, cell, d, balls)
                last = raw[-1]
                if any(c in others for c in raw) or (last[0] + dx, last[1] + dy) in others:
                    continue
                out.append((len(raw), cell, d))
    out.sort()
    if len(out) <= per_map:
        return [(c, d) for _, c, d in out]
    step = (len(out) - 1) / (per_map - 1)
    return [(out[round(i * step)][1], out[round(i * step)][2]) for i in range(per_map)]


total = 0
for name, const in MAPS:
    cs = cases(name)
    longest = 0
    for cell, d in cs:
        f.appear(name, const, cell)
        blocked = f.object_cells(name)[0]
        exp = f.slide_end(name, cell, d, blocked)
        got = f.path_after(d)
        longest = max(longest, len(exp) - 1)
        total += 1
        check(f"{name} {cell} {d}", got == exp, f"slid {len(got) - 1} cells to {got[-1]}, Crystal's rule {len(exp) - 1} to {exp[-1]}" if got != exp else f"{len(exp) - 1} cells to {exp[-1]}")
    check(f"{name}: {len(cs)} cases, the longest slide {longest} cells", len(cs) >= 4 and longest >= 3, "")

# ---------------------------------------------------------------- the pad: released, or another direction held
name, const = "IcePathB2FMahoganySide", "ICE_PATH_B2F_MAHOGANY_SIDE"
cs = [c for c in cases(name, 12) if len(f.slide_end(name, c[0], c[1], f.object_cells(name)[0])) >= 4]
cell, d = cs[-1]
perp = "up" if d in ("left", "right") else "left"
f.appear(name, const, cell)
exp = f.slide_end(name, cell, d, f.object_cells(name)[0])
gx.pb.button_press(d)
gx.tick(8)
gx.pb.button_release(d)
gx.pb.button_press(perp)  # a different direction held through the whole slide
cells = [gx.pos()]
for _ in range(900):
    gx.tick()
    if gx.pos() != cells[-1]:
        cells.append(gx.pos())
    if len(cells) > 1 and gx.r8("wWalkCounter") == 0 and gx.pos() == exp[-1]:
        break
gx.pb.button_release(perp)
check(f"a direction held during the slide does not turn it ({cell} {d}, holding {perp})", cells[:len(exp)] == exp, f"{cells[:len(exp)]} vs {exp}")
end = gx.pos()
f.settle()
check("... and the slide ends where it ends", gx.pos() == exp[-1], f"{gx.pos()} vs {exp[-1]}")

# ---------------------------------------------------------------- a stopped player on ice does not slide by himself; one step onto normal ground walks one cell
f.appear(name, const, exp[-1])
f.settle()
check("standing on a cell the player did not slide to: he stays", gx.pos() == exp[-1])
if (f.classes(name)[exp[-1]] & 0xFF) in ICE:
    f.settle(stable=60)
    check("a player standing still on ice stays still", gx.pos() == exp[-1], gx.pos())

# ---------------------------------------------------------------- an object in the way: the Poke Ball of Ice Path B2F (Blackthorn side) (8, 16)
name, const = "IcePathB2FBlackthornSide", "ICE_PATH_B2F_BLACKTHORN_SIDE"
ball = (8, 16)
balls, _ = f.object_cells(name)
check("the Poke Ball is at the end of an ice row", ball in balls and (f.classes(name)[(7, 16)] & 0xFF) in ICE, balls)
f.appear(name, const, (1, 16))
exp = f.slide_end(name, (1, 16), "right", balls)
free = f.slide_end(name, (1, 16), "right")
got = f.path_after("right")
check("the slide stops in front of the ball (it would go on to the floor cell without it)", got == exp and exp[-1] == (7, 16) and free[-1] == (8, 16), f"{got[-1]}, free {free[-1]}")

# ---------------------------------------------------------------- normal ground next to ice: a tap is one step
name, const = "IcePath1F", "ICE_PATH_1F"
cls = f.classes(name)
tap = next(((c, d) for c in sorted(cls) for d, (dx, dy) in STEP.items()
            if f.passable(name, c) and (cls[c] & 0xFF) not in ICE and f.passable(name, (c[0] + dx, c[1] + dy)) and (cls[(c[0] + dx, c[1] + dy)] & 0xFF) not in ICE
            and (cls[(c[0] + 2 * dx, c[1] + 2 * dy)] & 0xFF if (c[0] + 2 * dx, c[1] + 2 * dy) in cls else 7) not in ICE), None)
if tap:
    c, d = tap
    f.appear(name, const, c)
    got = f.path_after(d)
    check(f"normal ground: a step is one cell ({c} {d})", len(got) == 2, got)

gx.snap("last")
gx.close()
print(f"{total} slides compared")
print("RESULT", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
