"""B6.8: the follower's back view (video).

Going up, the follower is drawn with its back tiles (VRAM bank 1, tiles 8-15, 2 frames), never
mirrored; the front is tiles 0-7 and the side 16-23 (B6.8b: b68b_four_views.py checks the 4
directions). The direction is the follower's own last step (BIT_FOLLOWER_UP) and is kept while it
stands; after a map connection it comes from the player's last step.

Checks: the ROM table for the 193 species (front, back and side, byte for byte), the tiles in VRAM for
several species and the egg, the OAM tiles / attributes going up and in the other three directions,
the 2 frames alternating (while walking and standing, at 30 and 60 fps), the direction kept, tall
grass, and the connection with the follower on the player (so that only the connection code can
tell)."""
import os
import re
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO

SPECIES = ["PIKACHU", "BULBASAUR", "SNORLAX", "MEWTWO", "NIDORAN_F"]
GIF = os.environ.get("GX_VIDEO", "1") != "0"

gx = GX("b68_back_view", video=GIF)
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True
UP, RIGHT, SIDE = C("BIT_FOLLOWER_UP"), C("BIT_FOLLOWER_RIGHT"), C("BIT_FOLLOWER_SIDE")


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def oam():
    base = gx.addr("wShadowOAM")
    return [tuple(gx.mem(base + 4 * i + k) for k in range(4)) for i in range(40)]


def follower_oam():
    """Its entries in drawing order: top left, top right, bottom left, bottom right."""
    return sorted((e for e in oam() if e[3] & 0x0F == 0x08 | 6 and 0 < e[0] < 160), key=lambda e: (e[0], e[1]))


def tiles_of(entries):
    return [e[2] for e in entries]


def flag(bit):
    return gx.r8("wFollowerFlags") >> bit & 1


def vram(first_tile, n=8):
    return bytes(gx.pb.memory[1, 0x8000 + first_tile * 16 + i] for i in range(n * 16))


def remove_npcs():
    for i in range(15):
        gx.w8("wSprite01StateData1PictureID", 0, 16 * i)


def find_start(offsets):
    """A cell where every (dx, dy) of `offsets` is walkable and no warp (the path of a scripted walk)."""
    grid = gx._walk_grid()
    warps = {(gx.r8("wWarpEntries", 4 * i + 1), gx.r8("wWarpEntries", 4 * i)) for i in range(gx.r8("wNumberOfWarps"))}
    for (x, y) in sorted(grid, key=lambda c: (abs(c[0] - gx.pos()[0]) + abs(c[1] - gx.pos()[1]))):
        cells = [(x + i, y + j) for i, j in offsets]
        if all(grid.get(c) and c not in warps for c in cells):
            return x, y
    return None


# the path of the direction test, relative to its start: right, up, up, right, down, left, up, up
PATH = [(0, 0), (1, 0), (1, -1), (1, -2), (2, -2), (2, -1), (1, -1), (1, -2), (1, -3)]


def walk_up(x, y, steps=2):
    """To (x, y), then up `steps` times: the follower is right below the player when it stops."""
    gx.walk_to(x, y)
    gx.settle(stable=10)
    for _ in range(steps):
        gx.step("up")
    gx.tick(8)


def follower_cell():
    return gx.r8("wFollowerX"), gx.r8("wFollowerY")


def lead(species):
    gx.w8("wPartySpecies", C(species))
    gx.tick(4)


def views(name):
    """front, back, side: 128 bytes each, from the built file of the species."""
    data = (REPO / f"gfx/follower_views/{name.lower()}.2bpp").read_bytes()
    assert len(data) == 384
    return data[:128], data[128:256], data[256:]


# ---------------------------------------------------------------- the ROM table
gx.caption = "ROM table"
gx.settle()
rom = gx.rom_path.read_bytes()


def rom_at(bank, addr, n):
    off = addr if bank == 0 else bank * 0x4000 + addr - 0x4000
    return rom[off:off + n]


icon_files = dict(re.findall(r'(\w+)Icon: INCBIN "gfx/icons/mon/(\w+)\.2bpp"', (REPO / "gfx/mon_icons_gx.asm").read_text()))
# (11.4: without the debug ROM's test species rows)
order = [icon_files[m] for m in re.findall(r"dw (\w+)Icon", re.sub(r"IF DEF\(_DEBUG\).*?ENDC\n", "", (REPO / "data/pokemon/mon_icon_pointers.asm").read_text(), flags=re.S))]
tbank, taddr = gx.sym["FollowerViewPointers"]
bad = []
for dex, name in enumerate(order):
    bank, lo, hi = rom_at(tbank, taddr + 3 * dex, 3)
    want = (REPO / f"gfx/follower_views/{name}.2bpp").read_bytes()
    if rom_at(bank, lo | hi << 8, 384) != want or len(want) != 384:
        bad.append(name)
check("193 entries: the front, back and side views of each species (3 x 128 bytes, byte for byte)", not bad and len(order) == 193, bad)
check("one file per species in gfx/follower_views", len(list((REPO / "gfx/follower_views").glob("*.png"))) == 193)

# ---------------------------------------------------------------- tiles in VRAM
gx.caption = "VRAM: icon, then back view"
gx.fly_to("PALLET_TOWN")
gx.settle()
remove_npcs()
spot = find_start(PATH)
print("open spot", spot)
gx.walk_to(*spot)
gx.settle()
for name in SPECIES:
    lead(name)
    gx.walk_to(*spot)
    gx.step("up")
    gx.tick(8)
    front, back, side = views(name)
    check(f"{name}: VRAM bank 1 tiles 0-7 = the front view, 8-15 = the back view, 16-23 = the side view",
          gx.r8("wFollowerTilesSpecies") == C(name) and vram(0) == front and vram(8) == back and vram(16) == side, "")
lead("EGG")
gx.walk_to(*spot)
gx.step("up")
gx.tick(8)
check("an egg as the lead: hidden (it never follows, nothing loaded)", not follower_oam() and gx.r8("wFollowerTilesSpecies") == C("EGG"),
      follower_oam())

# ---------------------------------------------------------------- directions
gx.caption = "Going up: the back"
lead("PIKACHU")
gx.walk_to(*spot)
gx.settle()
gx.step("right")                    # the follower faces right
gx.tick(8)
check("facing right before: the mirrored side view", flag(RIGHT) and flag(SIDE) and not flag(UP) and all(e[3] & 0x20 for e in follower_oam())
      and tiles_of(follower_oam())[0] in (17, 21), tiles_of(follower_oam()))
gx.step("up")
gx.step("up")
gx.tick(8)
f = follower_oam()
check("going up: BIT_FOLLOWER_UP set", flag(UP), gx.r8("wFollowerFlags"))
check("4 entries, back tiles unmirrored in order (8-11 or 12-15), VRAM bank 1, palette 6",
      len(f) == 4 and tiles_of(f) in ([8, 9, 10, 11], [12, 13, 14, 15]) and not any(e[3] & 0x20 for e in f), (tiles_of(f), [hex(e[3]) for e in f]))
gx.snap("1_up")

gx.caption = "Standing: direction kept, 2 frames"
bases = set()
for _ in range(70):
    gx.tick(1)
    f = follower_oam()
    bases.add(tiles_of(f)[0])
    assert flag(UP) and len(f) == 4 and tiles_of(f)[0] in (8, 12), (tiles_of(f), gx.r8("wFollowerFlags"))
check("standing for 70 frames: still the back, both frames shown (8 and 12)", bases == {8, 12}, bases)

gx.caption = "Other directions"
# (the follower's own step counts: the player turning right with it below makes it step up once more)
for k, d in enumerate(("right", "right", "down", "down", "left", "left")):
    before = follower_cell()
    gx.step(d)
    gx.tick(8)
    after = follower_cell()
    f = follower_oam()
    dx, dy = after[0] - before[0], after[1] - before[1]
    want = "up" if dy < 0 else "down" if dy > 0 else "right" if dx > 0 else "left"
    first = tiles_of(f)[0]
    mirrored = all(e[3] & 0x20 for e in f)
    check(f"after {d} (the follower moved {(dx, dy)}): {want}",
          len(f) == 4 and {"up": 8, "down": 0, "left": 16, "right": 17}[want] == first - (4 if first % 8 >= 4 else 0)
          and mirrored == (want == "right") and bool(flag(UP)) == (want == "up") and bool(flag(SIDE)) == (want in ("left", "right")),
          (tiles_of(f), flag(UP), flag(SIDE), flag(RIGHT)))
    gx.snap(f"2_{k}_{d}")
gx.step("up")
gx.step("up")
gx.tick(8)
check("up again: the back again", flag(UP) and tiles_of(follower_oam())[0] >= 8)


def trace(direction, frames=14):
    """Per frame during a step: (UP flag, first tile, mirrored), for the follower's entries."""
    out = []
    gx.pb.button_press(direction)
    for _ in range(frames):
        gx.tick(1)
        f = follower_oam()
        out.append((flag(UP), tiles_of(f)[0], bool(f[0][3] & 0x20)) if f and gx.r8("wWalkCounter") else None)
    gx.pb.button_release(direction)
    gx.settle(stable=10)
    return out


for sixty in (False, True):
    gx.w8("wOptions3", 1 if sixty else 0)
    walk_up(spot[0] + 1, spot[1])                   # the follower is right below
    gx.settle(stable=10)
    t = [x for x in trace("up") if x]
    tiles = [x[1] for x in t]
    check(f"{60 if sixty else 30} fps: the follower walking up shows back tiles only, unmirrored",
          t and all(x[0] and x[1] in (8, 12) and not x[2] for x in t), tiles)
    changes = sum(1 for a, b in zip(tiles, tiles[1:]) if a != b)
    check(f"{60 if sixty else 30} fps: frame 1 (8) in the first half of the step, frame 2 (12) in the second",
          tiles[0] == 8 and 12 in tiles and changes == 1 and tiles.index(12) > 0, tiles)
gx.w8("wOptions3", 0)

# ---------------------------------------------------------------- connection, grass
gx.caption = "Into Route 1 and back"
gx.fly_to("VIRIDIAN_CITY")
gx.settle()
remove_npcs()
bottom = 2 * gx.r8("wCurMapHeight") - 1
grid = gx._walk_grid()
exits = sorted(x for (x, y), free in grid.items() if y == bottom and free)
gx.walk_to(exits[len(exits) // 2], bottom - 1)
gx.step("down")
gx.step("down")
gx.tick(8)
check("in Route 1 (walking down: front tiles)", gx.cur_map() == C("ROUTE_1") and not flag(UP) and not flag(SIDE) and tiles_of(follower_oam())[0] < 8,
      (gx.cur_map(), flag(UP)))
remove_npcs()

gx.caption = "Tall grass: the back behind it"
grass = gx.r8("wGrassTile")
tiles, grid = gx.map_tiles(), gx._walk_grid()
patch = sorted((c for c, t in tiles.items() if t == grass and grid.get(c) and grid.get((c[0], c[1] - 1))
                and grid.get((c[0], c[1] + 1))), key=lambda c: abs(c[0] - gx.pos()[0]) + abs(c[1] - gx.pos()[1]))
walk_up(patch[0][0], patch[0][1] + 1)               # the second step up: the follower ends in the grass cell
gx.tick(8)
f = follower_oam()
check("in the grass going up: back tiles, bottom entries behind it (OAM priority), top ones not",
      flag(UP) and len(f) == 4 and tiles_of(f)[0] >= 8 and all(e[3] & 0x80 for e in f[2:]) and not any(e[3] & 0x80 for e in f[:2]),
      (tiles_of(f), [hex(e[3]) for e in f]))
gx.snap("4_grass_up")

gx.caption = "Connection up, the follower on the player"
top = [x for (x, y), free in gx._walk_grid().items() if y == 0 and free]
gx.walk_to(sorted(top)[len(top) // 2], 0)
gx.settle()
for _ in range(2):                                  # the follower on the player, facing down
    gx.w8("wFollowerY", gx.pos()[1])
    gx.w8("wFollowerX", gx.pos()[0])
    gx.w8("wFollowerSteps", 0)
    gx.set_bit("wFollowerFlags", UP, False)
gx.pb.button_press("up")
while gx.cur_map() == C("ROUTE_1"):
    gx.tick(1)
gx.pb.button_release("up")
gx.tick(2)
gx.settle(stable=10)
check("the map changed to Viridian City, up: the connection code sets BIT_FOLLOWER_UP", gx.cur_map() == C("VIRIDIAN_CITY") and flag(UP),
      (gx.cur_map(), gx.r8("wFollowerFlags")))
f = follower_oam()
check("drawn from its back tiles, right behind the player", len(f) == 4 and tiles_of(f)[0] in (8, 12) and gx.r8("wFollowerX") == gx.pos()[0],
      (tiles_of(f), gx.pos(), gx.r8("wFollowerX"), gx.r8("wFollowerY")))
gx.snap("5_connection_up")

gx.caption = "Connection down: the back is dropped"
remove_npcs()
gx.walk_to(exits[len(exits) // 2], bottom)
gx.settle()
gx.w8("wFollowerY", gx.pos()[1])
gx.w8("wFollowerX", gx.pos()[0])
gx.w8("wFollowerSteps", 0)
gx.set_bit("wFollowerFlags", UP, True)
gx.pb.button_press("down")
while gx.cur_map() == C("VIRIDIAN_CITY"):
    gx.tick(1)
gx.pb.button_release("down")
gx.tick(2)
gx.settle(stable=10)
check("back in Route 1, going down: BIT_FOLLOWER_UP cleared, front tiles", gx.cur_map() == C("ROUTE_1") and not flag(UP) and not flag(SIDE)
      and tiles_of(follower_oam())[0] < 8, (gx.cur_map(), gx.r8("wFollowerFlags")))

gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
