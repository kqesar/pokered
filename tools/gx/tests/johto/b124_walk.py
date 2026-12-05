"""Lot 12.4: the 224 converted maps in the game (docs/johto-converter.md "Tests").

  1. The scripted walk of 10.5b on every map: warp in, read the tile the engine tests for every cell, and compare the game's own
     verdict (is it in the tileset's passable list) with Crystal's class of the same quadrant. No cell may differ.
  2. A random walk on a sample of maps: no crash (the game stays ready), every map change lands inside the new map on a cell that
     is not void (a wall or other class no warp arrives on), and the region stays 1 except through a gateway.
Env: GX_WALK_MAPS=n limits the number of maps of each part (a quick run); GX_WALK_SEED. Needs ~/wd/pokecrystal."""
import os
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX  # noqa: E402

CRYSTAL = pathlib.Path(os.environ.get("CRYSTAL_DIR", "~/wd/pokecrystal")).expanduser()
if not (CRYSTAL / "maps/NewBarkTown.blk").exists():
    print(f"SKIP: no pokecrystal clone at {CRYSTAL}")
    sys.exit(0)
from t1_tools import Reference  # noqa: E402
from crystal_import.collision import Permissions  # noqa: E402
from crystal_import.r1 import R1  # noqa: E402
from crystal_import.t1 import normal_class  # noqa: E402

LIMIT = int(os.environ.get("GX_WALK_MAPS", "0")) or None
SEED = int(os.environ.get("GX_WALK_SEED", "124"))
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


r1 = R1(CRYSTAL, "~/wd/pokecrystal-mobile-fra", pathlib.Path(__file__).resolve().parents[4])
ref = Reference()
crystal = ref.crystal
perms = Permissions(crystal)
gx = GX("b124_walk", feature="converter")
gx.boot_debug()
gx.set_rtc(1, 12, 0)
gx.tick(30)
gx.encounters = False
C = gx.const
BIT_WARP = C("BIT_WARP_FROM_CUR_SCRIPT")
_map_tiles = gx.map_tiles
gx.map_tiles = lambda: {c: t & 0x7F for c, t in _map_tiles().items()}
NUM = C("NUM_R1_MAPS")
IDS = {n: C(r1.const[n]) for n in r1.names}
NAME_OF = {v: k for k, v in IDS.items()}


def enter_region():
    gx.w8("hWarpDestinationMap", C("GATEWAY"))
    gx.w8("wDestinationWarpID", C("GATEWAY_TO_ROUTE_26"))
    gx.set_bit("wStatusFlags3", BIT_WARP)
    gx.wait_until(lambda: gx.r8("wCurRegion") == 1 and gx.cur_map() == IDS["Route26"], 900)
    gx.wait_ready(extra=40)
    gx.tick(60)


def recover():
    """A battle (a trainer saw the player) or a locked script ends the walk of this map: power-cycle and come back."""
    global gx
    gx.reboot(save=False)
    gx.boot_debug()
    gx.set_rtc(1, 12, 0)
    gx.tick(30)
    gx.encounters = False
    enter_region()


def warp(m, warp_id=0):
    if gx.in_battle() or gx.r8("wCurRegion") != 1:  # a script's battle or a blackout of the map left behind: start again
        recover()
    gx.settle(stable=10, max_frames=600)  # a scene or a text box of the map left behind would take the warp for its own
    if not gx.ready():  # a long scene (Elm's lab on arrival): power-cycle
        recover()
    gx.w8("hWarpDestinationMap", m)
    gx.w8("wDestinationWarpID", warp_id)
    gx.set_bit("wStatusFlags3", BIT_WARP)
    gx.wait_until(lambda: not gx.r8("wStatusFlags3") & 1 << BIT_WARP, 900)
    gx.wait_until(lambda: gx.cur_map() == m, 900)
    gx.wait_ready(extra=20)
    gx.tick(30)


def settle(n=40):
    """Close any box, let a scene or a walk finish."""
    for _ in range(n):
        gx.tick(4)
        if gx.ready():
            return True
        gx.press("b", hold=2, after=2)
    return gx.ready()


enter_region()
check("the gateway to Route 26 sets region 1", gx.r8("wCurRegion") == 1 and gx.cur_map() == IDS["Route26"], gx.cur_map())

# ---------------------------------------------------------------- 1. every cell of every map
names = r1.names[:LIMIT] if LIMIT else r1.names
if os.environ.get("GX_WALK_ONLY"):
    names = [n for n in r1.names if n in os.environ["GX_WALK_ONLY"].split(",")]
bad_maps, cells, void_header = [], 0, []
for n in names:
    warp(IDS[n])
    if gx.cur_map() != IDS[n]:  # the map before left a battle, a blackout or a scene: once more from a clean state
        recover()
        warp(IDS[n])
    if gx.cur_map() != IDS[n]:
        bad_maps.append((n, "did not load", gx.cur_map()))
        continue
    cm = crystal.map(n)
    if (gx.r8("wCurMapWidth"), gx.r8("wCurMapHeight")) != (cm.width, cm.height):
        bad_maps.append((n, "size", (gx.r8("wCurMapWidth"), gx.r8("wCurMapHeight"))))
        continue
    try:
        tiles = gx.map_tiles()
    except Exception as e:
        bad_maps.append((n, "tileset not loaded", gx.r8("wTilesetBank"), gx.r8("wCurMapTileset"), str(e)[:30]))
        continue
    passable = gx._passable_tiles()
    cls = ref.cell_class(n)
    # the cells a script's `changeblock` rewrites at load or later (a door that opens, a boulder hole) are the scripted layer: the .blk
    # is the state before it (10.5b left the bed and the poster of the player's room out the same way)
    scripted = {(2 * bx + dx, 2 * by + dy) for bx, by, _ in cm.changeblocks for dx in (0, 1) for dy in (0, 1)}
    diff = [c for c, v in cls.items() if c not in scripted and (tiles[c] in passable) != perms.passable(normal_class(crystal, v))]
    cells += len(cls)
    if diff:
        bad_maps.append((n, "cells differ", diff[:3]))
check(f"{len(names)} maps, {cells} cells: walkable in the game = walkable in Crystal", not bad_maps, bad_maps[:6])

# ---------------------------------------------------------------- 2. random walk
def script_active():
    return bool(gx.r8("wGXScriptFlags") & 1 << C("GXS_ACTIVE"))


def crashed():
    """The CPU runs in RAM or in video memory (a wild jump): 40 samples in a row."""
    for _ in range(40):
        gx.tick()
        pc = gx.pb.register_file.PC
        if not (0x8000 <= pc < 0xFF80):
            return False
    return True


def outside_span(mapname, pos, d):
    """The step leaves a walkable edge cell of `mapname` where no connection of that direction reaches."""
    m = crystal.map(mapname)
    x, y = pos
    edge = {"up": ("north", y == 0), "down": ("south", y == 2 * m.height - 1),
            "left": ("west", x == 0), "right": ("east", x == 2 * m.width - 1)}[d]
    if not edge[1]:
        return False
    for dd, nb, off in m.connections:
        if dd == edge[0]:
            o = crystal.map(nb)
            along = x if dd in ("north", "south") else y
            span = o.width if dd in ("north", "south") else o.height
            if 2 * off <= along < 2 * off + 2 * span:
                return False
    return True


rng = random.Random(SEED)
sample = list(names)
rng.shuffle(sample)
sample = sample[:LIMIT or 60]
problems, changes, locks, steps, artifacts = [], 0, [], 0, []
for n in sample:
    warp(IDS[n])
    cur = n
    for k in range(40):
        if not gx.ready():
            gx.settle(stable=10, max_frames=400)
        if not gx.ready():
            why = "battle" if gx.in_battle() else "script" if script_active() else "other"
            if crashed():
                problems.append((cur, "crash: the CPU runs outside the ROM", gx.pos()))
            elif why == "other":
                problems.append((cur, "the player is stuck and nothing runs", gx.pos()))
            locks.append((cur, why))
            recover()
            break
        d = rng.choice(("up", "down", "left", "right"))
        prev = (cur, gx.pos(), d)
        gx.step(d)
        steps += 1
        m = gx.cur_map()
        if m != IDS.get(cur):
            changes += 1
            gx.wait_until(lambda: not gx.r8("wStatusFlags3") & 1 << BIT_WARP, 900)
            gx.wait_ready(extra=20)
            for _ in range(8):  # a connection or a warp to LAST_MAP: the id and the cell settle a few frames later
                before = (gx.cur_map(), gx.pos())
                gx.tick(30)
                if (gx.cur_map(), gx.pos()) == before and gx.r8("wWalkCounter") == 0:
                    break
            m = gx.cur_map()
        if gx.r8("wCurRegion") != 1:
            gx.wait_until(lambda: gx.ready(), 1800)  # a blackout or a gateway: let it land
            gx.tick(30)
            m = gx.cur_map()
            if m == gx.r8("wLastBlackoutMap") and gx.r8("wCurRegion") == gx.r8("wLastBlackoutRegion"):
                locks.append((cur, "blackout"))  # a trainer won: the player is at the heal point
                recover()
                break
            if gx.r8("wCurRegion") == 0 and m == C("ROUTE_22_GATE") and cur in ("Route26", "Route28"):
                locks.append((cur, "gateway to the hub"))  # the door of Route 26 / 28: region 0, the Route 22 hub
                recover()
                break
            problems.append((cur, "left region 1 through a non-gateway", m, gx.r8("wCurRegion"), "heal", gx.r8("wLastBlackoutRegion"), gx.r8("wLastBlackoutMap"), "from", prev))
            break
        if m != IDS.get(cur):
            if m not in NAME_OF:
                problems.append((cur, f"warp to an id outside the region: {m}", gx.pos()))
                break
            cur = NAME_OF[m]
            x, y = gx.pos()
            cm = crystal.map(cur)
            if not (0 <= x < 2 * cm.width and 0 <= y < 2 * cm.height):
                if outside_span(*prev):
                    # Crystal's own edge: its TryMapConnection has no range check either, and its border block is a floor there
                    artifacts.append((cur, "from", prev))
                    break
                problems.append((cur, "arrival outside the map", (x, y), "from", prev))
                break
            c = ref.cell_class(cur).get((x, y))
            if c is None or crystal.coll_name(c) in ("WALL",):
                problems.append((cur, "arrival on a wall (void)", (x, y, c), "from", prev))
print(f"INFO {len(artifacts)} crossings from an edge cell no connection reaches (Crystal's own data): {artifacts[:3]}")
print(f"INFO {steps} steps, {changes} map changes, {len(locks)} locks recovered: {dict((w, sum(1 for _, v in locks if v == w)) for w in set(v for _, v in locks))}")
check(f"random walk on {len(sample)} maps, {changes} map changes: no void, no crash", not problems, problems[:6])

gx.close()
print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
