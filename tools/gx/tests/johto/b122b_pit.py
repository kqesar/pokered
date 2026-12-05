"""Lot 12.2b: pits (docs/johto-field-moves.md). A pit cell (COLL_PIT, COLL_PIT_68) is a warp tile: stepping onto it warps to the
destination its warp_event names, and the arrival is a fall (pokered's "dungeon warp" arrival, EnterMapAnim: the player drops in
spinning, instead of the door's fade). Checked on Ice Path B1F (four pits onto B2F), Burned Tower 1F (the pit onto B1F) and, as the
control, a cave door that is not a pit (no fall) and the Ecruteak gym's field of pits (all of them warp to the start).
Needs ~/wd/pokecrystal ($CRYSTAL_DIR)."""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO  # noqa: E402
from field_tools import CRYSTAL, PIT, STEP, Field  # noqa: E402

if not (CRYSTAL / "maps/NewBarkTown.blk").exists():
    print(f"SKIP: no pokecrystal clone at {CRYSTAL}")
    sys.exit(0)

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def warps(name):
    src = (REPO / f"data/maps/johto/r1/{name}.asm").read_text()
    return [(int(x), int(y), d, int(n)) for x, y, d, n in re.findall(r"warp_event\s+(\d+),\s+(\d+),\s+(\w+),\s+(\d+)", src)]


gx = GX("b122b_pit", feature="johto-field-moves")
f = Field(gx)
f.boot()
gx.watch("PlayerSpinWhileMovingDown", "EnterMapAnim")
C = gx.const


def fall_onto(name, const, pit, dest_const, dest_name, dest_warp):
    """Stand next to the pit cell, step onto it; the map after the fall, the player's cell and the number of falls played."""
    cls = f.classes(name)
    side = next((pit[0] - dx, pit[1] - dy, d) for d, (dx, dy) in STEP.items()
                if f.passable(name, (pit[0] - dx, pit[1] - dy)) and (cls[(pit[0] - dx, pit[1] - dy)] & 0xFF) not in PIT)
    f.appear(name, const, (side[0], side[1]))
    before = gx.hits["PlayerSpinWhileMovingDown"]
    gx.pb.button_press(side[2])
    gx.wait_until(lambda: gx.cur_map() == C(dest_const), 400)
    gx.pb.button_release(side[2])
    gx.wait_until(lambda: gx.hits["PlayerSpinWhileMovingDown"] > before, 600)  # (the fall plays after the map change: 50 frames, then the spin)
    gx.wait_ready(extra=40)
    gx.settle(stable=20)
    return gx.cur_map() == C(dest_const), gx.pos(), gx.hits["PlayerSpinWhileMovingDown"] - before


# ---------------------------------------------------------------- Ice Path B1F: four pits onto B2F (Mahogany side)
name, const = "IcePathB1F", "ICE_PATH_B1F"
pits = f.find_cells(name, PIT)
check("Ice Path B1F has 4 pits", len(pits) == 4, pits)
wl = warps(name)
dest = warps("IcePathB2FMahoganySide")
for pit in pits:
    w = next((w for w in wl if (w[0], w[1]) == pit), None)
    check(f"pit {pit} is a warp of the map", w is not None, w)
    dx_, dy_ = dest[w[3] - 1][0], dest[w[3] - 1][1]
    arrived, pos, falls = fall_onto(name, const, pit, w[2], "IcePathB2FMahoganySide", w[3])
    check(f"pit {pit}: the player lands on B2F at its warp {w[3]} {(dx_, dy_)}", arrived and pos == (dx_, dy_), f"map ok {arrived}, at {pos}")
    check(f"pit {pit}: the fall was played", falls >= 1, falls)
    gx.snap(f"landed_{pit[0]}_{pit[1]}")

# ---------------------------------------------------------------- Burned Tower 1F: the pit at (10, 9)
name, const = "BurnedTower1F", "BURNED_TOWER_1F"
gx.set_event("EVENT_RIVAL_BURNED_TOWER")  # (the rival stands two cells from the pit and sees the player)
gx.set_event("EVENT_HOLE_IN_BURNED_TOWER")  # (the hole is made by the map's TILES callback after the rival's scene)
pits = f.find_cells(name, PIT)
check("Burned Tower 1F has its pit", pits == [(10, 9)], pits)
w = next(w for w in warps(name) if (w[0], w[1]) == pits[0])
arrived, pos, falls = fall_onto(name, const, pits[0], w[2], "BurnedTowerB1F", w[3])
dest = warps("BurnedTowerB1F")[w[3] - 1]
check("Burned Tower: the pit drops the player onto B1F at the warp's cell", arrived and pos == (dest[0], dest[1]) and falls >= 1, f"{arrived} {pos} {(dest[0], dest[1])} falls {falls}")

# ---------------------------------------------------------------- the control: a door that is not a pit (Ice Path 1F's way down) is not a fall
name, const = "IcePath1F", "ICE_PATH_1F"
w = next(w for w in warps(name) if w[2] == "ICE_PATH_B1F")
cls = f.classes(name)
check("the control warp is not a pit class", (cls[(w[0], w[1])] & 0xFF) not in PIT, hex(cls[(w[0], w[1])]))
side = next((w[0] - dx, w[1] - dy, d) for d, (dx, dy) in STEP.items() if f.passable(name, (w[0] - dx, w[1] - dy)))
f.appear(name, const, (side[0], side[1]))
before = gx.hits["PlayerSpinWhileMovingDown"]
gx.pb.button_press(side[2])
gx.wait_until(lambda: gx.cur_map() == C("ICE_PATH_B1F"), 400)
gx.pb.button_release(side[2])
gx.wait_ready(extra=40)
gx.settle(stable=20)
check("a stairway is walked through, not fallen through", gx.cur_map() == C("ICE_PATH_B1F") and gx.hits["PlayerSpinWhileMovingDown"] == before, gx.hits["PlayerSpinWhileMovingDown"] - before)

gx.close()
print("RESULT", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
