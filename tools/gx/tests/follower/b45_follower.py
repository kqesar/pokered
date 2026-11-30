"""B4.5: follower Pokémon (video). The lead party Pokémon walks one cell behind the
player: hidden on the player's cell at boot and after a door, then on the cell the
player just left, drawn in 4 OAM entries (VRAM bank 1 tiles, object palette 6 =
the species' colors), mirrored when it faces right, moving with the player's step
(2 px every other frame at 30 fps, 1 px per frame at 60). A in front of it: cry and
text. It stays behind the player into a connected map, hides on the bike, under a
text box, when the lead faints, with the option OFF; a new lead brings its icon and
colors, a shiny lead its shiny colors. (The views of the 4 directions: b68_back_view.py,
b68b_four_views.py.)"""
import re
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO

gx = GX("b45_follower", video=True)
gx.boot_debug()
gx.encounters = False
C = gx.const
gx.watch("HandleMenuInput", "PlayCry", "DisplayOptionMenu")
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def oam():
    base = gx.addr("wShadowOAM")
    return [tuple(gx.mem(base + 4 * i + k) for k in range(4)) for i in range(40)]


def follower_oam():
    return [e for e in oam() if e[3] & 0x0F == 0x08 | 6 and 0 < e[0] < 160]


def player_oam():
    return oam()[0]


def remove_npcs():
    """Empty the map's NPC slots (picture ID 0: no sprite, no collision). They wander at
    random and the RNG follows the ROM's timing, so any code change could put one in the
    way of a step this test counts on."""
    for i in range(15):
        gx.w8("wSprite01StateData1PictureID", 0, 16 * i)


def follower_cell():
    return gx.r8("wFollowerX"), gx.r8("wFollowerY")


def turn_in_place(direction, facing):
    """Gen 1 turns the player without a step when a new direction is held for one
    loop iteration only: short taps until the player faces `facing` in place."""
    start = gx.pos()
    for frames in (1, 2, 1, 2, 1, 2):
        gx.pb.button_press(direction)
        gx.tick(frames)
        gx.pb.button_release(direction)
        gx.tick(20)
        if gx.pos() != start:
            return False
        if gx.r8("wSpritePlayerStateData1FacingDirection") == C(facing):
            return True
    return False


# palettes: species -> PAL_* -> colors, and the shiny table
pal_names = re.findall(r"^\s*const (PAL_\w+)", (REPO / "constants/palette_constants.asm").read_text(), re.M)
sgb = {m[1]: [int(v) for v in m[0].replace(" ", "").split(",")]
       for m in re.findall(r"RGB ([\d, ]+) ; (PAL_\w+)", (REPO / "data/sgb/sgb_palettes.asm").read_text())}
# follower_palettes.asm: by internal species index, light / dark, then shiny light / dark (B6.9)
fcolors = [[int(v) for v in m.replace(" ", "").split(",")]
           for m in re.findall(r"RGB ([\d, ]+) ;", (REPO / "data/pokemon/follower_palettes.asm").read_text())]


def rgb(r, g, b):
    return r | g << 5 | b << 10


def palette6():
    base = 0xD040 + 6 * 8
    return [gx.pb.memory[2, base + 2 * i] | gx.pb.memory[2, base + 2 * i + 1] << 8 for i in range(4)]


def expected_palette(pal_id, species, shiny=False):
    """Colours 0 and 3 of the species' PAL_*, colours 1-2 of FollowerPalettes (B6.9)."""
    v = sgb[pal_names[pal_id]]
    f = fcolors[species - 1][6 if shiny else 0:12 if shiny else 6]
    return [rgb(*v[0:3]), rgb(*f[0:3]), rgb(*f[3:6]), rgb(*v[9:12])]


# ---------------------------------------------------------------- boot
gx.caption = "Boot: on the player"
gx.settle()
lead = gx.r8("wPartySpecies")
check("icon of the lead loaded", gx.r8("wFollowerTilesSpecies") == lead, gx.r8("wFollowerTilesSpecies"))
check("hidden on the player's cell", follower_cell() == gx.pos() and not follower_oam(), follower_cell())
check("object palette 6 = the species' colors", palette6() == expected_palette(gx.r8("wFollowerPalette"), lead),
      [hex(c) for c in palette6()])
gx.snap("1_boot")

# ---------------------------------------------------------------- walking
def open_spot(radius=2):
    """A cell with every cell within `radius` walkable (no wall, NPC or warp)."""
    grid = gx._walk_grid()
    warps = {(gx.r8("wWarpEntries", 4 * i + 1), gx.r8("wWarpEntries", 4 * i)) for i in range(gx.r8("wNumberOfWarps"))}
    for (x, y) in sorted(grid, key=lambda c: (abs(c[0] - gx.pos()[0]) + abs(c[1] - gx.pos()[1]))):
        cells = [(x + i, y + j) for i in range(-radius, radius + 1) for j in range(-radius, radius + 1)]
        if all(grid.get(c) and c not in warps for c in cells):
            return x, y
    return None


remove_npcs()
spot = open_spot(1)
print("open spot", spot)
gx.walk_to(*spot)
gx.settle()
gx.caption = "Walking: one cell behind"
cells, facing = [], None
for d in ("right", "down", "left", "left"):
    before, fbefore = gx.pos(), follower_cell()
    gx.step(d)
    gx.tick(8)
    cells.append((before, follower_cell()))
    if follower_cell()[0] != fbefore[0]:
        facing = "right" if follower_cell()[0] > fbefore[0] else "left"
check("on the cell the player just left", all(b == f for b, f in cells), cells)
f = follower_oam()
p = player_oam()
check("4 OAM entries, VRAM bank 1, palette 6", len(f) == 4, f)
check("its last step was left: the side tiles (16-23), not the back view (8-15)", all(16 <= e[2] < 24 for e in f) and not gx.r8("wFollowerFlags") >> C("BIT_FOLLOWER_UP") & 1,
      [e[2] for e in f])
check("drawn one cell to the right of the player (it walked left)",
      f and min(e[1] for e in f) == p[1] + 16 and min(e[0] for e in f) == p[0], (f[:1], p))
check(f"facing its last horizontal step ({facing}): mirrored only to the right",
      f and all(bool(e[3] & 0x20) == (facing == "right") for e in f), [hex(e[3]) for e in f])
gx.snap("2_behind")

gx.caption = "Facing its last horizontal step"
for path in (("right", "right"), ("left", "left")):  # (the first step of a turn swaps places)
    gx.walk_to(*spot)
    for d in path:
        fbefore = follower_cell()
        gx.step(d)
        gx.tick(8)
    went = "right" if follower_cell()[0] > fbefore[0] else "left"
    f = follower_oam()
    check(f"after walking {path[-1]}: it faces {went}, mirrored = {went == 'right'}",
          went == path[-1] and f and all(bool(e[3] & 0x20) == (went == "right") for e in f), [hex(e[3]) for e in f])
    gx.snap(f"3_facing_{went}")


def step_trace(direction, frames=20):
    """Follower OAM x / y (top left entry) relative to the player during a step."""
    out = []
    gx.pb.button_press(direction)
    for _ in range(frames):
        gx.tick(1)
        f, p = follower_oam(), player_oam()
        out.append((min(e[1] for e in f) - p[1], min(e[0] for e in f) - p[0]) if f else None)
    gx.pb.button_release(direction)
    gx.settle(stable=10)
    return out


for sixty in (False, True):
    gx.w8("wOptions3", 1 if sixty else 0)
    gx.walk_to(spot[0] + 1, spot[1] - 1)
    gx.step("left")                                 # it is on the right
    gx.settle(stable=10)
    trace = step_trace("down", 20)                  # it walks left, the player down
    xs = [t[0] for t in trace if t]
    ys = [t[1] for t in trace if t]
    dx = [b - a for a, b in zip(xs, xs[1:]) if b != a]
    print("60" if sixty else "30", list(zip(xs, ys)))
    check(f"{60 if sixty else 30} fps: from the right of the player to above it", xs[-1] == 0 and ys[-1] == -16,
          (xs[-1], ys[-1]))
    check(f"{60 if sixty else 30} fps: {'1 px every frame' if sixty else '2 px every other frame'}",
          set(dx) == ({-1} if sixty else {-2}), dx)
gx.w8("wOptions3", 0)

# ---------------------------------------------------------------- talking
gx.caption = "A in front of it: cry and text"
gx.walk_to(spot[0] + 1, spot[1])
gx.step("left")                                    # it is on the right
gx.settle()
cries = gx.hits["PlayCry"]
gx.w8("wPartyMon1Happiness", 220)                 # its remark depends on the happiness (B5.11): the 200-249 tier
turned = turn_in_place("right", "SPRITE_FACING_RIGHT")
check("turned towards it without moving (short tap)", turned and follower_cell() == (gx.pos()[0] + 1, gx.pos()[1]),
      (gx.pos(), follower_cell()))
gx.press("a")
gx.until(lambda: "ravi de" in gx.screen_text(1, 16, 18), None, max_frames=300)
gx.tick(10)
nick = gx.screen_text(1, 14, 18).rstrip()
check("its cry", gx.hits["PlayCry"] > cries)
check("text: <nickname> est / ravi de marcher / avec toi!", nick.endswith(" est") and gx.screen_text(1, 16, 15) == "ravi de marcher",
      [nick, gx.screen_text(1, 16, 18)])
gx.snap("4_talk")
gx.a_until(lambda: "avec toi" in gx.screen_text(1, 16, 18), 5, gap=30)
gx.snap("5_talk2")
gx.press("a", after=30)
gx.settle()

# ---------------------------------------------------------------- text box over it
gx.caption = "Under the START menu: hidden"
gx.walk_to(spot[0] + 1, spot[1] + 1)
gx.step("left")                                    # it ends up on the right
gx.tick(8)
check("on the right of the player", follower_cell() == (gx.pos()[0] + 1, gx.pos()[1]), (gx.pos(), follower_cell()))
gx.press("start")
gx.until_called("HandleMenuInput", None)
gx.tick(10)
check("hidden under the START menu box", not follower_oam(), follower_oam())
gx.snap("6_start_menu")
gx.press("b", after=20)
gx.settle()
check("back after the menu", len(follower_oam()) == 4)

# ---------------------------------------------------------------- bike
gx.caption = "Bike: hidden"
gx.walk_to(spot[0] + 1, spot[1])
gx.press("select", after=60)
gx.settle()
gx.step("left")
gx.tick(8)
check("on the bike: hidden", gx.r8("wWalkBikeSurfState") == 1 and not follower_oam())
check("still tracked behind", follower_cell() == (gx.pos()[0] + 1, gx.pos()[1]), (gx.pos(), follower_cell()))
gx.snap("7_bike")
gx.press("select", after=60)
gx.settle()
check("off the bike: back", len(follower_oam()) == 4)

# ---------------------------------------------------------------- fainted, option
gx.caption = "Lead fainted / option OFF: hidden"
hp = gx.r16("wPartyMon1HP")
gx.w16("wPartyMon1HP", 0)
gx.tick(4)
check("lead fainted: hidden", not follower_oam())
gx.w16("wPartyMon1HP", hp)
gx.tick(4)
assert gx.options_page(3), "no page 4"
gx.tick(10)
rows = [gx.screen_text(0, r) for r in range(18)]
check("page 4: FOLLOWER POKéMON row", rows[6].startswith("│POKéMON SUIVEUR") and "OUI" in rows[8] and "NON" in rows[8],
      [rows[6], rows[8]])
check("page 4: third box cleared", all(r.strip() == "" for r in rows[10:16]), rows[10:16])
gx.snap("8_options")
gx.press("down", after=10)                          # FOLLOWER row
check("down: the FOLLOWER row", gx.r8("wTopMenuItemY") == 8)
gx.press("right", after=10)                         # OFF
check("OFF: bit set", gx.r8("wOptions3") & 2, gx.r8("wOptions3"))
gx.press("down", after=10)
check("down: bottom row (the third row is skipped)", gx.r8("wTopMenuItemY") == 16, gx.r8("wTopMenuItemY"))
gx.press("up", after=10)
check("up: back to the FOLLOWER row", gx.r8("wTopMenuItemY") == 8, gx.r8("wTopMenuItemY"))
gx.press("b", after=30)
gx.settle()
check("option OFF: hidden", not follower_oam())
gx.set_bit("wOptions3", C("BIT_FOLLOWER_OFF"), False)
gx.tick(4)
check("option ON: back", len(follower_oam()) == 4)

# ---------------------------------------------------------------- new lead, shiny
gx.caption = "A new lead: its icon and colors"
gx.w8("wPartySpecies", C("PIKACHU"))
gx.step("left")
gx.tick(8)
check("new icon loaded", gx.r8("wFollowerTilesSpecies") == C("PIKACHU"))
check("its colors in palette 6", palette6() == expected_palette(gx.r8("wFollowerPalette"), C("PIKACHU")), [hex(c) for c in palette6()])
gx.snap("9_pikachu")
gx.caption = "A shiny lead: its shiny colors"
gx.w8("wPartyMon1DVs", 0xAA)
gx.w8("wPartyMon1DVs", 0xAA, 1)
gx.w8("wFollowerTilesSpecies", 0)                   # (as after a party change)
gx.step("left")
gx.tick(8)
pal = palette6()
check("shiny flag", gx.r8("wFollowerFlags") >> C("BIT_FOLLOWER_SHINY") & 1)
check("shiny colors", pal == expected_palette(gx.r8("wFollowerPalette"), C("PIKACHU"), True), [hex(c) for c in pal])
check("the shiny colors differ from the normal ones", pal[1:3] != expected_palette(gx.r8("wFollowerPalette"), C("PIKACHU"))[1:3])
gx.snap("10_shiny")

# ---------------------------------------------------------------- door, connection
gx.caption = "Door: on the player, then behind"
gx.fly_to("VIRIDIAN_CITY")
gx.settle()
x, y = gx.warp_door(1, "VIRIDIAN_MART", 1)          # the mart door
gx.walk_to(x, y)
gx.wait_ready(extra=30)
check("inside: on the player", follower_cell() == gx.pos() and not follower_oam(), (gx.pos(), follower_cell()))
gx.settle()
gx.walk_to(gx.pos()[0], gx.pos()[1] - 1)
gx.tick(8)
check("after a step: behind", follower_cell() == (gx.pos()[0], gx.pos()[1] + 1) and len(follower_oam()) == 4,
      (gx.pos(), follower_cell()))
gx.snap("11_inside")
gx.caption = "Into a connected map: still behind"
gx.fly_to("VIRIDIAN_CITY")
gx.settle()
bottom = 2 * gx.r8("wCurMapHeight") - 1
grid = gx._walk_grid()
exits = sorted(x for (x, y), free in grid.items() if y == bottom and free)
gx.walk_to(exits[len(exits) // 2], bottom - 1)
gx.step("down")
gx.step("down")
gx.tick(8)
check("in Route 1", gx.cur_map() == C("ROUTE_1"), gx.cur_map())
check("one cell behind right away (still on the Viridian side: Y -1)",
      follower_cell() == (gx.pos()[0], (gx.pos()[1] - 1) & 0xFF) and len(follower_oam()) == 4, (gx.pos(), follower_cell()))
gx.snap("12_route1")

# ---------------------------------------------------------------- grass, ledge, battle
gx.caption = "Tall grass: bottom half behind it"
grass = gx.r8("wGrassTile")
tiles, grid = gx.map_tiles(), gx._walk_grid()
patch = sorted((c for c, t in tiles.items() if t == grass and grid.get(c) and tiles.get((c[0], c[1] + 1)) == grass
                and grid.get((c[0], c[1] + 1))), key=lambda c: abs(c[0] - gx.pos()[0]) + abs(c[1] - gx.pos()[1]))
gx.walk_to(*patch[0])
gx.step("down")
gx.tick(8)
f = sorted(follower_oam())
check("in the grass: bottom entries behind it (OAM priority), top ones not",
      len(f) == 4 and all(e[3] & 0x80 for e in f[2:]) and not any(e[3] & 0x80 for e in f[:2]), [hex(e[3]) for e in f])
gx.snap("13_grass")

gx.caption = "Ledge: it reappears behind after the next step"
ledges = {(int(a, 16), int(b, 16)) for a, b in
          re.findall(r"db SPRITE_FACING_DOWN,\s*\$(\w+),\s*\$(\w+)", (REPO / "data/tilesets/ledge_tiles.asm").read_text())}
tiles, grid = gx.map_tiles(), gx._walk_grid()
spots = sorted(c for c, t in tiles.items() if (t, tiles.get((c[0], c[1] + 1))) in ledges and grid.get(c) and grid.get((c[0], c[1] + 2)))
spot_l = next(c for c in spots if gx.walk_to(*c))
gx.settle()
start = gx.pos()
gx.pb.button_press("down")
gx.tick(6)
gx.pb.button_release("down")
hidden_jump = True
for _ in range(80):
    gx.tick(1)
    if gx.r8("wMovementFlags") >> C("BIT_LEDGE_OR_FISHING") & 1 and follower_oam():
        hidden_jump = False
gx.settle()
check("jumped 2 cells", gx.pos() == (start[0], start[1] + 2), (start, gx.pos()))
check("hidden during the jump, on the player after it", hidden_jump and follower_cell() == gx.pos() and not follower_oam(),
      (gx.pos(), follower_cell()))
gx.step("down")
gx.tick(8)
check("behind after the next step", follower_cell() == (gx.pos()[0], gx.pos()[1] - 1) and len(follower_oam()) == 4)
gx.snap("14_after_ledge")

gx.caption = "After a battle: still behind"
before = follower_cell()
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
gx.w8("wCurEnemyLevel", 3)
gx.w8("wCurOpponent", C("RATTATA"))
assert gx.battle_menu(), "no battle"
gx.run_away()
gx.settle()
gx.tick(20)
check("same cell, drawn, its colors back", follower_cell() == before and len(follower_oam()) == 4
      and palette6() == expected_palette(gx.r8("wFollowerPalette"), C("PIKACHU"), True), (before, follower_cell()))
gx.snap("15_after_battle")

gx.close()
print("video:", gx.video_path)
print("ALL OK" if ok else "FAILURES")
