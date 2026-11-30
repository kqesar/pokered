"""B6.8b: the follower has a view in each of the 4 directions (video: the clip b68b_walk.gif).

VRAM bank 1 tiles 0-7 = front (going down), 8-15 = back (up), 16-23 = side facing left, 2 frames each.
The follower's own last step decides: down = front, up = back, left = side, right = the side
mirrored (OAM X flip, only there). The direction is kept while it stands, after menus, a battle and a
warp (until its first step) and, after a map connection, comes from the player's last step. Tall grass
puts the bottom half behind it in every view.

Checks: the tiles in VRAM equal the built gfx/follower_views/<name>.2bpp for 9 species (the biggest
sprites included); the tiles, flags and mirroring after each kind of step; 70 frames standing in
each direction (both frames shown, nothing changes); frame 1 in the first half of a step and frame 2
in the second, in each direction at 30 and 60 fps; menus, battle and warp; the connections up, down,
left and right (the follower put on the player before, so that only the connection code can tell);
tall grass in each view; the party menu icons unchanged (VRAM bank 0 tiles = the icon files, and the
screen shows each icon's shades one to one)."""
import os
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from PIL import Image
from harness import GX, REPO

SPECIES = ["PIKACHU", "BULBASAUR", "CHARIZARD", "SNORLAX", "GYARADOS", "STEELIX", "KADABRA", "MEW", "ARON"]
GIF = os.environ.get("GX_VIDEO", "1") != "0"
CHARS = {c: 0x80 + i for i, c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ")}

gx = GX("b68b_four_views", video=GIF)
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True
UP, RIGHT, SIDE = C("BIT_FOLLOWER_UP"), C("BIT_FOLLOWER_RIGHT"), C("BIT_FOLLOWER_SIDE")
# first tile (top left on screen) of frame 1 per direction: front, back, side facing left, side mirrored
FIRST = {"down": 0, "up": 8, "left": 16, "right": 17}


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


def facing():
    """The direction the flags say."""
    if flag(UP):
        return "up"
    if flag(SIDE):
        return "right" if flag(RIGHT) else "left"
    return "down"


def drawn_as():
    """The direction the OAM entries show (None if hidden / not a whole view), and the frame (0, 1)."""
    f = follower_oam()
    if len(f) != 4:
        return None, None
    t = tiles_of(f)
    mirrored = [bool(e[3] & 0x20) for e in f]
    for d, first in FIRST.items():
        for frame in (0, 1):
            b = first + 4 * frame
            if t == [b, b ^ 1, b ^ 2, b ^ 3] and all(m == (d == "right") for m in mirrored):
                return d, frame
    return None, None


def vram(first_tile, n=8):
    return bytes(gx.pb.memory[1, 0x8000 + first_tile * 16 + i] for i in range(n * 16))


def views(name):
    data = (REPO / f"gfx/follower_views/{name.lower()}.2bpp").read_bytes()
    assert len(data) == 384
    return data


def remove_npcs():
    for i in range(15):
        gx.w8("wSprite01StateData1PictureID", 0, 16 * i)


def find_start(offsets):
    """A cell where every (dx, dy) of `offsets` is walkable and no warp."""
    grid = gx._walk_grid()
    warps = {(gx.r8("wWarpEntries", 4 * i + 1), gx.r8("wWarpEntries", 4 * i)) for i in range(gx.r8("wNumberOfWarps"))}
    for (x, y) in sorted(grid, key=lambda c: (abs(c[0] - gx.pos()[0]) + abs(c[1] - gx.pos()[1]))):
        cells = [(x + i, y + j) for i, j in offsets]
        if all(grid.get(c) and c not in warps for c in cells):
            return x, y
    return None


def lead(species):
    gx.w8("wPartySpecies", C(species))
    gx.tick(4)


def follower_cell():
    return gx.r8("wFollowerX"), gx.r8("wFollowerY")


def face(direction):
    """Stand, and set the follower's direction by hand (the flags are the state)."""
    gx.settle(stable=10)
    gx.set_bit("wFollowerFlags", UP, direction == "up")
    gx.set_bit("wFollowerFlags", SIDE, direction in ("left", "right"))
    gx.set_bit("wFollowerFlags", RIGHT, direction == "right")
    gx.tick(3)


def on_player():
    gx.w8("wFollowerY", gx.pos()[1])
    gx.w8("wFollowerX", gx.pos()[0])
    gx.w8("wFollowerSteps", 0)


# ---------------------------------------------------------------- the tiles in VRAM
gx.caption = "VRAM: front, back, side"
gx.fly_to("PALLET_TOWN")
gx.settle()
remove_npcs()
SQUARE = [(i, j) for i in range(4) for j in range(4)]            # the 4 x 4 square (Pallet Town has no bigger one)
LINE = 7
spot = find_start(SQUARE)
hline = find_start([(i, 0) for i in range(LINE)])
vline = find_start([(0, j) for j in range(LINE)])
print("spots", spot, hline, vline)
gx.walk_to(*spot)
gx.settle()
for name in SPECIES:
    lead(name)
    gx.walk_to(*spot)
    gx.step("right")
    gx.tick(8)
    want = views(name)
    check(f"{name}: VRAM bank 1 tiles 0-23 = gfx/follower_views/{name.lower()}.2bpp (front, back, side)",
          gx.r8("wFollowerTilesSpecies") == C(name) and vram(0, 24) == want, "")
    gx.walk_to(*spot)
lead("PIKACHU")
gx.walk_to(*spot)
gx.settle()

# ---------------------------------------------------------------- each kind of step
gx.caption = "The follower's own step decides"
# a walk in the 4 x 4 square: the follower takes each direction (the player turning with it behind
# makes it walk the step of the swap first, so its direction is read from its own cell, not the player's)
gx.walk_to(spot[0] + 1, spot[1] + 3)
gx.settle()
seen = set()
for k, d in enumerate(("right", "up", "up", "right", "down", "down", "left", "left", "up", "right", "right", "left", "down")):
    before = follower_cell()
    gx.step(d)
    gx.tick(8)
    after = follower_cell()
    dx, dy = after[0] - before[0], after[1] - before[1]
    own = "up" if dy < 0 else "down" if dy > 0 else "right" if dx > 0 else "left" if dx < 0 else None
    shown, _ = drawn_as()
    if own:
        seen.add(own)
        check(f"step {k} ({d}, the follower moved {(dx, dy)}): {own} view, flags {own}, mirrored only to the right",
              shown == own == facing(), (shown, facing(), tiles_of(follower_oam())))
    else:
        check(f"step {k} ({d}): the follower did not move, its direction is kept", shown == facing(), (shown, facing()))
check("the 4 directions came up", seen == {"up", "down", "left", "right"}, seen)
gx.snap("1_directions")

# ---------------------------------------------------------------- standing
gx.caption = "Standing: direction kept, 2 frames"
for d in ("down", "up", "left", "right"):
    face(d)
    frames = set()
    for _ in range(70):
        gx.tick(1)
        shown, frame = drawn_as()
        frames.add(frame)
        assert shown == d and facing() == d, (d, shown, facing(), tiles_of(follower_oam()))
    check(f"facing {d}, standing 70 frames: still {d}, both frames shown", frames == {0, 1}, frames)
    gx.snap(f"2_standing_{d}")

# ---------------------------------------------------------------- the 2 frames, 30 and 60 fps


def trace(direction, frames=14):
    """Per frame during a step: (first tile, mirrored) of the follower's entries."""
    out = []
    gx.pb.button_press(direction)
    for _ in range(frames):
        gx.tick(1)
        f = follower_oam()
        out.append((tiles_of(f)[0], bool(f[0][3] & 0x20)) if f and gx.r8("wWalkCounter") else None)
    gx.pb.button_release(direction)
    gx.settle(stable=10)
    return out


for sixty in (False, True):
    gx.w8("wOptions3", 1 if sixty else 0)
    for d in ("right", "left", "down", "up"):
        line = hline if d in ("left", "right") else vline
        far = {"right": (0, 0), "left": (LINE - 1, 0), "down": (0, 0), "up": (0, LINE - 1)}[d]
        gx.w8("wOptions3", 0)                          # (at 60 fps a step of the harness can walk 2 cells)
        gx.walk_to(line[0] + far[0], line[1] + far[1])
        gx.settle(stable=10)
        gx.w8("wOptions3", 1 if sixty else 0)
        gx.step(d)
        gx.step(d)                                     # the follower is behind, walking the same way
        gx.settle(stable=10)
        t = [x for x in trace(d) if x]
        tiles = [x[0] for x in t]
        base = FIRST[d]
        check(f"{60 if sixty else 30} fps, going {d}: only its tiles ({base} / {base + 4}), mirrored only to the right",
              t and all(x[0] in (base, base + 4) and x[1] == (d == "right") for x in t), tiles)
        changes = sum(1 for a, b in zip(tiles, tiles[1:]) if a != b)
        check(f"{60 if sixty else 30} fps, going {d}: frame 1 in the first half of the step, frame 2 in the second",
              tiles and tiles[0] == base and base + 4 in tiles and changes == 1, tiles)
gx.w8("wOptions3", 0)

# ---------------------------------------------------------------- menus, battle, warp
gx.caption = "Menus, battle, warp: direction kept"
gx.walk_to(*spot)
for d in ("left", "right", "up", "down"):
    face(d)
    gx.press("start")
    gx.until_called("HandleMenuInput", None)
    gx.tick(10)
    gx.press("b", after=20)
    gx.settle()
    check(f"{d}: the same view after the START menu", facing() == d and drawn_as()[0] == d, (facing(), drawn_as()))
face("left")
gx.start_menu("POKéMON")
assert gx.until(lambda: "Sélectionnez" in gx.screen_text(0, 14), None, max_frames=900), "no party menu"
gx.tick(20)
gx.press("b", after=30)
gx.press("b", after=30)
gx.settle()
check("left: after the party menu", facing() == "left" and drawn_as()[0] == "left", (facing(), drawn_as()))
face("right")
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
gx.w8("wCurEnemyLevel", 3)
gx.w8("wCurOpponent", C("RATTATA"))
assert gx.battle_menu(), "no battle"
gx.run_away()
gx.settle()
gx.tick(20)
check("right: after a battle, mirrored side view", facing() == "right" and drawn_as()[0] == "right", (facing(), drawn_as()))
face("up")
gx.fly_to("VIRIDIAN_CITY")                              # a warp: it is on the player, keeps its direction
gx.settle()
remove_npcs()
check("up: after a fly warp the direction is kept (hidden on the player)", facing() == "up" and not follower_oam()
      and follower_cell() == gx.pos(), (facing(), follower_cell(), gx.pos()))
gx.step("left")
gx.step("left")
gx.tick(8)
check("then its own steps decide: left, side view", facing() == "left" and drawn_as()[0] == "left", (facing(), drawn_as()))

# ---------------------------------------------------------------- connections, 4 ways
gx.caption = "Map connections"
gx.fly_to("VIRIDIAN_CITY")
gx.settle()
remove_npcs()


def connection(start_cell, direction, from_map, to_map, before):
    """On `start_cell`, the follower on the player with direction `before`, hold `direction` until the
    map changes: the flags the connection code gives."""
    gx.walk_to(*start_cell)
    gx.settle()
    for _ in range(2):
        on_player()
        face(before)
    gx.pb.button_press(direction)
    for _ in range(200):                               # (the step through the edge takes 16 frames)
        if gx.cur_map() != from_map:
            break
        gx.tick(1)
    gx.pb.button_release(direction)
    gx.tick(2)
    gx.settle(stable=10)
    return gx.cur_map() == C(to_map)


def edge_cell(direction):
    """A free cell on the edge of the current map the direction leads through, reachable from the
    player (the middle one)."""
    from collections import deque
    grid = gx._walk_grid()
    w, h = 2 * gx.r8("wCurMapWidth"), 2 * gx.r8("wCurMapHeight")
    seen, queue = {gx.pos()}, deque([gx.pos()])
    while queue:
        c = queue.popleft()
        for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            n = (c[0] + dx, c[1] + dy)
            if n not in seen and grid.get(n):
                seen.add(n)
                queue.append(n)
    cells = sorted(c for c in seen if {"up": c[1] == 0, "down": c[1] == h - 1, "left": c[0] == 0, "right": c[0] == w - 1}[direction])
    return cells[len(cells) // 2] if cells else None


# (direction, map it starts in, map it leads to, the follower's direction before, the one the connection must give)
CASES = [("down", "VIRIDIAN_CITY", "ROUTE_1", "right", "down"),
         ("right", "FUCHSIA_CITY", "ROUTE_15", "down", "right"),
         ("left", None, "FUCHSIA_CITY", "up", "left"),               # straight back: the player stands on Route 15's west edge
         ("up", "VIRIDIAN_CITY", "ROUTE_2", "left", "up")]
for direction, from_map, to_map, before, want in CASES:
    if from_map:
        gx.fly_to(from_map)
        gx.settle()
    remove_npcs()
    cell = edge_cell(direction)
    check(f"{direction}: a free edge cell to walk through", cell is not None, cell)
    if cell is None:
        continue
    from_map = gx.cur_map()
    changed = connection(cell, direction, from_map, to_map, before)
    check(f"connection {direction} (the follower was facing {before}): {want} view" + (", mirrored" if want == "right" else ""),
          changed and facing() == want and drawn_as()[0] == want, (gx.cur_map(), facing(), drawn_as(), follower_cell(), gx.pos()))
    gx.snap(f"3_connection_{direction}")

# ---------------------------------------------------------------- tall grass, every view
gx.caption = "Tall grass: the bottom half behind it, every view"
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
remove_npcs()
grass = gx.r8("wGrassTile")
tiles, grid = gx.map_tiles(), gx._walk_grid()
patch = sorted((c for c, t in tiles.items() if t == grass and grid.get(c) and grid.get((c[0], c[1] - 1))
                and grid.get((c[0], c[1] + 1))), key=lambda c: abs(c[0] - gx.pos()[0]) + abs(c[1] - gx.pos()[1]))
gx.walk_to(patch[0][0], patch[0][1] - 1)
gx.step("down")                                         # the follower ends in the cell above (not the grass): walk on
gx.step("down")
gx.tick(8)
check("the follower stands in the grass", tiles.get(follower_cell()) == grass, (follower_cell(), tiles.get(follower_cell())))
for d in ("down", "up", "left", "right"):
    face(d)
    f = follower_oam()
    check(f"in the grass, {d}: bottom entries behind it (OAM priority), top ones not",
          len(f) == 4 and drawn_as()[0] == d and all(e[3] & 0x80 for e in f[2:]) and not any(e[3] & 0x80 for e in f[:2]),
          (tiles_of(f), [hex(e[3]) for e in f]))
gx.snap("4_grass")

# ---------------------------------------------------------------- party menu icons unchanged
gx.caption = "Party menu icons unchanged"
gx.fly_to("PALLET_TOWN")
gx.settle()
party = ["PIKACHU", "BULBASAUR", "CHARIZARD", "SNORLAX", "GYARADOS", "ARON"]
gx.w8("wPartyCount", 6)
for i, sp in enumerate(party):
    gx.w8("wPartySpecies", C(sp), i)
    gx.w8("wPartyMon1Species", C(sp), i * 44)
    gx.w16("wPartyMon1HP", 300, i * 44)
    gx.w16("wPartyMon1MaxHP", 300, i * 44)
    for k, b in enumerate([CHARS[c] for c in sp] + [0x50]):
        gx.w8("wPartyMonNicks", b, i * 11 + k)
gx.w8("wPartySpecies", 0xFF, 6)
gx.start_menu("POKéMON")
assert gx.until(lambda: "Sélectionnez" in gx.screen_text(0, 14), None, max_frames=900), "no party menu"
gx.tick(30)
mem = gx.pb.memory
base = gx.addr("wShadowOAM")
for k in range(2):                                      # both animation frames
    shot = gx.pb.screen.image.convert("RGB")
    for slot, sp in enumerate(party):
        data = (REPO / f"gfx/icons/mon/{sp.lower()}.2bpp").read_bytes()
        f1 = bytes(mem[0x8000 + slot * 64 + i] for i in range(64))
        f2 = bytes(mem[0x8000 + 0x40 * 16 + slot * 64 + i] for i in range(64))
        if k == 0:
            check(f"{sp}: party icon tiles in VRAM bank 0 = gfx/icons/mon/{sp.lower()}.2bpp", f1 == data[:64] and f2 == data[64:128], "")
        entry = [gx.mem(base + 4 * (4 * slot) + j) for j in range(4)]
        frame = 1 if entry[2] >= 0x40 else 0
        png = Image.open(REPO / f"gfx/icons/mon/{sp.lower()}.png").convert("L")
        x0, y0 = entry[1] - 8, entry[0] - 16
        shades = {}
        consistent = True
        for y in range(16):
            for x in range(16):
                sh = png.getpixel((x, 16 * frame + y))
                if sh == 255:
                    continue
                shades.setdefault(sh, set()).add(shot.getpixel((x0 + x, y0 + y)))
        consistent = all(len(v) == 1 for v in shades.values()) and len({next(iter(v)) for v in shades.values()}) == len(shades)
        check(f"{sp} (frame {frame + 1}): the screen shows each icon shade as one colour, the shades apart ({len(shades)} shades)",
              consistent and len(shades) >= 2, {s: sorted(v)[:2] for s, v in shades.items()})
    for _ in range(240):                                # until the icons are on the other frame
        gx.tick(1)
        if (gx.mem(base + 2) >= 0x40) != bool(frame):
            break
    gx.tick(3)                                          # (the screen follows the OAM buffer by a frame)
gx.snap("5_party_menu")
gx.press("b", after=30)
gx.settle()

# ---------------------------------------------------------------- the walk, for the GIF
if GIF:
    gx.caption = ""
    gx.set_rtc(0, 12, 0)                                # daylight for the clip (the debug boot is at night)
    frames = []

    def shot():
        im = gx.pb.screen.image.convert("RGB").crop((16, 16, 16 + 112, 16 + 96)).resize((336, 288), Image.NEAREST)
        frames.append(im)

    gx.w8("wPartyCount", 1)
    for species in ("PIKACHU", "BULBASAUR", "CHARIZARD", "SNORLAX", "GYARADOS"):
        lead(species)
        gx.fly_to("PALLET_TOWN")
        gx.settle()
        remove_npcs()
        start = find_start(SQUARE)
        gx.walk_to(start[0], start[1] + 3)
        gx.settle()
        for d in ("right",) * 3 + ("up",) * 3 + ("left",) * 3 + ("down",) * 3 + ("right",) * 2:
            gx.pb.button_press(d)
            for _ in range(14):
                gx.tick(1)
                shot()
            gx.pb.button_release(d)
            for _ in range(6):
                gx.tick(1)
                shot()
    path = gx.out_dir / "b68b_walk.gif"
    frames[0].save(path, save_all=True, append_images=frames[2::2], duration=67, loop=0)
    print("gif:", path, len(frames[2::2]) + 1, "frames")

gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
