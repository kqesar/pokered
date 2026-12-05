"""Lot 12.2: collision on the T1 debug maps (docs/t1-renderer.md "Collision").

Crystal stores a class per 2x2 quadrant of a metatile, pokered asks about the bottom-left tile of the cell ahead. The converter
renumbers each tileset so that a probe tile's number says its class: passable classes are the numbers from `first` up to $5f, and
wTilesetCollisionPtr is the window JohtoPassableIdentity + first. On the six maps (every cell of each), against Crystal's own classes:
  - walkable in the game (the tile the engine tests, in the ROM's list) = walkable in Crystal (land, not a talk cell, not a hop
    or one-way cell): no cell differs;
  - JohtoT1TileClass (the band table, farcall) returns Crystal's COLL_* value for every probe tile of every cell;
  - the hop cells (Lot 16: Crystal's rule): a hop cell is LAND, walked on from any side; standing on it and pressing its direction the player
    jumps the wall cell beyond and lands two cells further (before Lot 16 the hop cell ahead was jumped at once and was a wall otherwise); HOP_LEFT likewise (Route 33); (the corner classes HOP_DOWN_LEFT and HOP_DOWN_RIGHT take two inputs: JohtoLedgeInputs, read by the same routine);
  - every tileset of the 32: each class its cells use has a band, passable classes are exactly the suffix (offline, converter).
Needs ~/wd/pokecrystal ($CRYSTAL_DIR)."""
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO  # noqa: E402

CRYSTAL = pathlib.Path(os.environ.get("CRYSTAL_DIR", "~/wd/pokecrystal")).expanduser()
if not (CRYSTAL / "maps/NewBarkTown.blk").exists():
    print(f"SKIP: no pokecrystal clone at {CRYSTAL}")
    sys.exit(0)
from t1_tools import Reference  # noqa: E402
from crystal_import.collision import Permissions  # noqa: E402
from crystal_import.t1 import DEBUG_MAPS, normal_class  # noqa: E402

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


ref = Reference()
crystal = ref.crystal
perms = Permissions(crystal)
gx = GX("b122_collision", feature="t1-renderer")
gx.boot_debug()
gx.set_rtc(1, 12, 0)
gx.tick(30)
gx.encounters = False
C = gx.const
BIT_WARP = C("BIT_WARP_FROM_CUR_SCRIPT")
_map_tiles = gx.map_tiles
gx.map_tiles = lambda: {c: t & 0x7F for c, t in _map_tiles().items()}
CONST = {n: crystal.map(n).const for n in DEBUG_MAPS}
COLL = {n: v for n, v in crystal._coll_values.items()}


def settled(max_ticks=60):
    last, same = None, 0
    for _ in range(max_ticks):
        gx.tick()
        cur = (gx.pb.memory[0xFF43], gx.pb.memory[0xFF42], gx.pos(), gx.r8("wWalkCounter"), gx.cur_map())
        same = same + 1 if cur == last else 0
        last = cur
        if same >= 3:
            return True
    return False


def warp(m, warp_id=0):
    gx.w8("hWarpDestinationMap", m)
    gx.w8("wDestinationWarpID", warp_id)
    gx.set_bit("wStatusFlags3", BIT_WARP)
    gx.wait_until(lambda: not gx.r8("wStatusFlags3") & 1 << BIT_WARP, 900)
    gx.wait_until(lambda: gx.cur_map() == m, 900)
    gx.wait_ready(extra=40)
    gx.tick(60)


def goto(name):
    m = C(CONST[name])
    if gx.cur_map() == m:
        warp(C("NEW_BARK_TOWN"))
    warp(m)


gx.w8("hWarpDestinationMap", C("GATEWAY"))
gx.w8("wDestinationWarpID", C("GATEWAY_TO_ROUTE_26"))
gx.set_bit("wStatusFlags3", BIT_WARP)
gx.wait_until(lambda: gx.r8("wCurRegion") == 1 and gx.cur_map() == C("ROUTE_26"), 900)
gx.wait_ready(extra=40)
gx.tick(60)

# ---------------------------------------------------------------- every cell of the six maps
for name in DEBUG_MAPS:
    goto(name)
    tiles = gx.map_tiles()
    passable = gx._passable_tiles()
    cls = ref.cell_class(name)
    m = crystal.map(name)
    diff = [c for c, v in cls.items() if (tiles[c] in passable) != perms.passable(normal_class(crystal, v))]
    check(f"{name}: {len(cls)} cells, walkable in the game = walkable in Crystal", not diff, f"{len(diff)} differ {diff[:4]}")
    # the class of every probe tile, by the ROM routine (farcall'd through gx.call)
    by_tile = {}
    for c, v in cls.items():
        by_tile.setdefault(tiles[c], set()).add(normal_class(crystal, v))
    bad = []
    for t, classes in sorted(by_tile.items()):
        got = gx.call("JohtoT1TileClass", regs={"A": t})["A"]
        if {got} != classes:
            bad.append((t, got, classes))
    check(f"{name}: JohtoT1TileClass of the {len(by_tile)} probe tiles = Crystal's class", not bad, bad[:4])

# ---------------------------------------------------------------- hops on Route 33: HOP_DOWN (10..12, 12), HOP_LEFT (9, 10..11)
goto("Route33")
cls = ref.cell_class("Route33")
check("Route 33 has the hop cells the test uses", COLL["HOP_DOWN"] == cls[(10, 12)] and COLL["HOP_LEFT"] == cls[(9, 10)], "")
gx.walk_to(10, 11)
settled()
gx.step("down")
settled()
check("HOP_DOWN: a hop cell is walked on (Crystal's LAND ledge): a step down from (10, 11) stands on (10, 12)", gx.pos() == (10, 12), gx.pos())
gx.step("right")
gx.step("right")
settled()
check("HOP_DOWN: and along the row of hop cells (11, 12), (12, 12)", gx.pos() == (12, 12), gx.pos())
gx.step("left")
gx.step("left")
settled()
gx.pb.button_press("down")
for _ in range(80):
    gx.tick()
    if gx.pos()[1] >= 14 and gx.r8("wWalkCounter") == 0:
        break
gx.pb.button_release("down")
settled()
check("HOP_DOWN: standing on it and pressing down, the player jumps the cliff cell and lands two cells down (Crystal's .TryJump)", gx.pos() == (10, 14), gx.pos())
gx.step("up")
settled()
check("HOP_DOWN: the cliff cell (10, 13) below the ledge is a wall from below", gx.pos() == (10, 14), gx.pos())
# HOP_LEFT at (9, 10), (9, 11): from (10, 10) walking left onto it, then left again
goto("Route33")
gx.walk_to(10, 10)
settled()
gx.step("left")
settled()
check("HOP_LEFT: a step left from (10, 10) stands on (9, 10)", gx.pos() == (9, 10), gx.pos())
gx.pb.button_press("left")
for _ in range(80):
    gx.tick()
    if gx.pos()[0] <= 7 and gx.r8("wWalkCounter") == 0:
        break
gx.pb.button_release("left")
settled()
check("HOP_LEFT: standing on it and pressing left, the player jumps (8, 10) and lands two cells left", gx.pos() == (7, 10), gx.pos())
gx.step("right")
settled()
check("HOP_LEFT: the cell (8, 10) beside the ledge is a wall from the left", gx.pos() == (7, 10), gx.pos())
# ---------------------------------------------------------------- Kanto: the ledges of Route 22/ Pallet are unchanged (own tests); here only the tileset test
check("Kanto tilesets are below FIRST_JOHTO_TILESET", C("FIRST_JOHTO_TILESET") == C("NUM_TILESETS"), C("FIRST_JOHTO_TILESET"))

gx.close()
print("RESULT", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
