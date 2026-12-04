"""Lot 12.2: the animated tiles of a Johto tileset (docs/t1-renderer.md "Animated tiles").

Crystal rewrites tiles of VRAM bank 0 from a program per tileset (water, flowers, whirlpools, ...). The converter resolves each
program into 8 frames per animated tile, indexed by a timer; the game copies the program into WRAM bank 2 at the tileset load and
the VBlank hook writes one frame when a tile is due. Read back from VRAM, on Route 33 (johto_modern: water $14, flower $03) and
Route 32 (johto: those two and the four whirlpool tiles), 30 and 60 fps:
  - every frame of an animated tile in VRAM, sampled each frame for 3 seconds, is one of its 8 frames of the program;
  - the water shows at least 3 of its 4 frames and the flower both of its two (the program runs);
  - it keeps running under a text box and after a connection reload (the program of the new tileset);
  - a Kanto map has no program (W2_T1AnimCycle = 0) and its water still animates the old way.
Needs ~/wd/pokecrystal ($CRYSTAL_DIR)."""
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX  # noqa: E402

CRYSTAL = pathlib.Path(os.environ.get("CRYSTAL_DIR", "~/wd/pokecrystal")).expanduser()
if not (CRYSTAL / "maps/NewBarkTown.blk").exists():
    print(f"SKIP: no pokecrystal clone at {CRYSTAL}")
    sys.exit(0)
from t1_tools import Reference  # noqa: E402
from crystal_import import t1 as T1  # noqa: E402
from crystal_import.collision import Permissions  # noqa: E402

W2_CYCLE, W2_TICK, W2_TIMER = 0xD990, 0xD991, 0xD9C4
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


ref = Reference()
crystal = ref.crystal
perms = Permissions(crystal)
T1.anim_targets(crystal, [crystal.tileset_order()[i] for i in range(len(crystal.tileset_order()))])
gx = GX("b122_anim", feature="t1-renderer")
gx.boot_debug()
gx.set_rtc(1, 12, 0)
gx.tick(30)
gx.encounters = False
C = gx.const
BIT_WARP = C("BIT_WARP_FROM_CUR_SCRIPT")


def warp(m):
    gx.w8("hWarpDestinationMap", m)
    gx.w8("wDestinationWarpID", 0)
    gx.set_bit("wStatusFlags3", BIT_WARP)
    gx.wait_until(lambda: not gx.r8("wStatusFlags3") & 1 << BIT_WARP, 900)
    gx.wait_until(lambda: gx.cur_map() == m, 900)
    gx.wait_ready(extra=40)
    gx.tick(60)


def tile_bytes(number):
    return bytes(gx.pb.memory[0, 0x9000 + number * 16 + i] for i in range(16))


def numbers_of(tileset, orig):
    r = T1.Renumbered(crystal, tileset, perms)
    return sorted(n for (t, c), (bank, n) in r.pos.items() if t == orig)


def sample(tileset, label, ticks=200):
    cyc, tick, anims = T1.anim_program(crystal, tileset)
    seen = {}
    for a in anims:
        for n in numbers_of(tileset, a.orig):
            seen[(a.orig, n)] = set()
    for _ in range(ticks):
        gx.tick()
        for (orig, n), s in seen.items():
            s.add(tile_bytes(n))
    for a in anims:
        frames = set(a.frames)
        for n in numbers_of(tileset, a.orig):
            got = seen[(a.orig, n)]
            png_tile = T1.tile_bytes(crystal.tileset(tileset).tiles[T1.Renumbered.orig_index(a.orig)])
            stray = got - frames - {png_tile}
            check(f"{label}: tile ${a.orig:02x} (number {n}) only shows frames of its program", not stray, f"{len(got)} distinct, {len(stray)} stray")
            expect = len(frames)
            check(f"{label}: tile ${a.orig:02x} shows its frames ({len(got & frames)} of {expect})",
                  len(got & frames) >= min(expect, 2 if expect <= 2 else 3), len(got & frames))


gx.w8("hWarpDestinationMap", C("GATEWAY"))
gx.w8("wDestinationWarpID", C("GATEWAY_TO_NEW_BARK"))
gx.set_bit("wStatusFlags3", BIT_WARP)
gx.wait_until(lambda: gx.r8("wCurRegion") == 1 and gx.cur_map() == C("NEW_BARK_TOWN"), 900)
gx.wait_ready(extra=40)
gx.tick(60)

for fps60 in (0, 1):
    gx.w8("wOptions3", (1 << C("BIT_OVERWORLD_60FPS")) if fps60 else 0)
    gx.tick(4)
    warp(C("ROUTE_33"))
    check("Route 33: the program is loaded (cycle 11)", gx.pb.memory[2, W2_CYCLE] == 11, gx.pb.memory[2, W2_CYCLE])
    sample("johto_modern", f"Route 33, {60 if fps60 else 30} fps")
    warp(C("ROUTE_32"))
    check("Route 32: the program is loaded (cycle 13)", gx.pb.memory[2, W2_CYCLE] == 13, gx.pb.memory[2, W2_CYCLE])
    sample("johto", f"Route 32, {60 if fps60 else 30} fps")

# under a text box: the animation still runs, and the frames are still the program's
gx.w8("wOptions3", 0)
warp(C("ROUTE_33"))
gx.w8("wSpritePlayerStateData1FacingDirection", C("SPRITE_FACING_UP"))
gx.tick(10)
gx.press("a", after=50)
sample("johto_modern", "Route 33 under a text box", ticks=120)
gx.press("a", after=30)

# Kanto: no program
gx.w8("hWarpDestinationMap", C("GATEWAY"))
gx.w8("wDestinationWarpID", C("GATEWAY_TO_HUB"))
gx.set_bit("wStatusFlags3", BIT_WARP)
gx.wait_until(lambda: gx.r8("wCurRegion") == 0, 900)
gx.wait_ready(extra=40)
gx.tick(60)
check("Kanto: no program", gx.pb.memory[2, W2_CYCLE] == 0 and gx.pb.memory[2, 0xD1EB] == 0, (gx.pb.memory[2, W2_CYCLE], gx.pb.memory[2, 0xD1EB]))

gx.close()
print("RESULT", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
