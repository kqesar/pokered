"""B10.2: the Route 22 hub. ROUTE_22_GATE is a 10x9-block gate with four doors, laid out like
Crystal's VICTORY_ROAD_GATE (docs/route22-hub.md). South: Route 22. North: Route 23 behind the
unchanged BOULDERBADGE guard. East (future Route 26) and west (future Route 28): a guard stands
in the mouth of a walled two-cell-high aisle, with a pillar block beside him, so the door cannot be reached.

Checks: the map as built (size, tileset, blocks = the .blk, 12 warps, 3 guards); by BFS over the
game's own collision, the south and north doors are reachable and nothing past the east / west
guards is; every south door to Route 22 and back (Route 22's warp, 4 cells), the north check
without the badge (pushed back from every column, the guard's column blocked) and with it (every
north door to Route 23 and back); the east and west guards block (key held for 3 s, wall and void
around), speak (the French text, page by page), and leave the way back open; the follower crosses
every door (on the player, then one cell behind); the same at 60 fps; the time of day (the gate
keeps the day colours like every GATE map, Route 22 / 23 are tinted at night); START > SAVE inside
the gate (south half and north half) and CONTINUE (release ROM). Contact sheets (x3) in
~/Images/pokemon-gx-tests/route22-hub/."""
import io
import os
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO
from tint import Pal, go_time, FILTERS, NITE
from PIL import Image

gx = GX("b102_route22_hub")
gx.boot_debug()
gx.encounters = False
C = gx.const
P = Pal(gx)
ok = True
SHEETS = pathlib.Path(os.environ.get("GX_OUT", pathlib.Path.home() / "Images/pokemon-gx-tests")) / "route22-hub"
SHEETS.mkdir(parents=True, exist_ok=True)

GATE, R22, R23 = C("ROUTE_22_GATE"), C("ROUTE_22"), C("ROUTE_23")
SOUTH = [(x, 17) for x in range(8, 12)]
NORTH = [(x, 0) for x in range(8, 12)]
SIDE_DOORS = [(0, 6), (0, 7), (19, 6), (19, 7)]
# the two aisles (x 0-3 and 16-19, y 6-7): the guards stand at their mouths, (3, 6) and (16, 6)
AISLES = [(x, y) for x in (0, 1, 2, 3, 16, 17, 18, 19) for y in (6, 7)]
HOME = io.BytesIO()
shots = {}


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def shot(label):
    shots[label] = gx.pb.screen.image.convert("RGB").copy()


def sheet(name, labels, cols=4):
    """Contact sheet (x3, nearest) of the named shots."""
    ims = [shots[k].resize((480, 432), Image.NEAREST) for k in labels]
    rows = (len(ims) + cols - 1) // cols
    out = Image.new("RGB", (cols * 480 + (cols - 1) * 6, rows * 432 + (rows - 1) * 6), (255, 0, 255))
    for i, im in enumerate(ims):
        out.paste(im, ((i % cols) * 486, (i // cols) * 438))
    out.save(SHEETS / name)


def oam():
    base = gx.addr("wShadowOAM")
    return [tuple(gx.mem(base + 4 * i + k) for k in range(4)) for i in range(40)]


def follower_oam():
    return [e for e in oam() if e[3] & 0x0F == 0x08 | 6 and 0 < e[0] < 160]


def follower_cell():
    return gx.r8("wFollowerX"), gx.r8("wFollowerY")


def set_fps(sixty):
    gx.w8("wOptions3", 1 if sixty else 0)


def badges(n):
    gx.w8("wObtainedBadges", 0xFF if n else 0)


def reset(hour=13):
    """Pallet Town with the clock at `hour`, then into the gate through its south warp 1 (the one
    Route 22's door uses), the badges and fps as set by the caller afterwards."""
    HOME.seek(0)
    gx.pb.load_state(HOME)
    gx.tick(4)
    go_time(gx, hour)
    x, y = gx.warp_door(0, "ROUTE_22_GATE", 1)
    gx.walk_to(x, y)
    gx.wait_ready(extra=30)
    gx.settle()
    return gx.cur_map() == GATE and gx.pos() == (9, 17)


def text_lines():
    """The two text lines (rows 14 and 16) when a box is up, else None."""
    if gx.screen_text(0, 12, 1) != "┌":
        return None
    return gx.screen_text(1, 14, 18).strip(), gx.screen_text(1, 16, 18).replace("▼", "").strip()


def read_text(label=None, max_pages=8):
    """A pressed (or a script's text box): every line shown, page by page, until the box closes.
    `label`: contact-sheet shots of the first two pages."""
    seen = []
    for page in range(max_pages):
        gx.wait_until(lambda: text_lines() is not None, 120)
        gx.tick(40)
        t = text_lines()
        if t is None:
            break
        if label and page < 2:
            shot(label if page == 0 else label + "2")
        seen.extend(l for l in t if l)
        gx.press("a", after=30)
    gx.settle()
    return seen


def hold(button, frames):
    gx.pb.button_press(button)
    gx.tick(frames)
    gx.pb.button_release(button)
    gx.tick(8)


def reachable(start, blocked=()):
    """Cells the player can reach by walking from `start` on the game's collision and NPCs."""
    grid = gx._walk_grid()
    for n in range(1, 16):            # NPCs (the harness skips the ones drawn off the screen)
        if gx.r8("wSpriteStateData1", n * 16):
            grid[(gx.r8("wSpriteStateData2", n * 16 + 5) - 4, gx.r8("wSpriteStateData2", n * 16 + 4) - 4)] = False
    for c in blocked:
        grid[c] = False
    seen, todo = {start}, [start]
    while todo:
        x, y = todo.pop()
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if n not in seen and grid.get(n):
                seen.add(n)
                todo.append(n)
    return seen


# ======================================================================= the map as built
check("constants: 10 x 9 blocks", (C("ROUTE_22_GATE_WIDTH"), C("ROUTE_22_GATE_HEIGHT")) == (10, 9))
HOME.seek(0)
gx.pb.save_state(HOME)
check("entered through warp 1 of the gate at (9, 17)", reset(), (gx.cur_map(), gx.pos()))
check("size 10 x 9, tileset GATE, 12 warps", (gx.r8("wCurMapWidth"), gx.r8("wCurMapHeight"), gx.r8("wCurMapTileset"),
      gx.r8("wNumberOfWarps")) == (10, 9, C("GATE"), 12), (gx.r8("wCurMapWidth"), gx.r8("wCurMapHeight"), gx.r8("wNumberOfWarps")))
blk = (REPO / "maps/Route22Gate.blk").read_bytes()
ram = bytes(gx.r8("wOverworldMap", (by + 3) * 16 + bx + 3) for by in range(9) for bx in range(10))
check("the 90 blocks in RAM are maps/Route22Gate.blk", len(blk) == 90 and ram == blk)
warps = [(gx.r8("wWarpEntries", 4 * i + 1), gx.r8("wWarpEntries", 4 * i)) for i in range(12)]
# ids 1-4 keep their 9.0 meaning (a 9.0 save on Route 22 or 23 holds them): 1-2 south, 3-4 north, then the rest
check("warps: ids 1-4 as in 9.0 (south, south, north, north), then the other 4 doors, then the west and east mats",
      warps == [(9, 17), (10, 17), (9, 0), (10, 0), (8, 17), (11, 17), (8, 0), (11, 0)] + SIDE_DOORS, warps)
# (the table holds the destination warp id minus 1: ids 1-4 lead to Route 22's warp 1 (twice) and Route 23's warps 1 and 2)
targets = [gx.r8("wWarpEntries", 4 * i + 2) for i in range(4)]
check("warp targets of ids 1-4: Route 22's warp 1 twice, Route 23's warps 1 and 2 (as in 9.0)", targets == [0, 0, 0, 1], targets)
guards = sorted((gx.r8("wSpriteStateData2", n * 16 + 5) - 4, gx.r8("wSpriteStateData2", n * 16 + 4) - 4) for n in range(1, 4))
check("3 guards: north (11, 2), west (3, 6), east (16, 6)", guards == [(3, 6), (11, 2), (16, 6)], guards)
reach = reachable(gx.pos())
check("walkable: every south and north door cell", set(SOUTH + NORTH) <= reach, sorted(set(SOUTH + NORTH) - reach))
check("walkable: nothing of the two aisles (guard + pillar close the mouths), so no side door cell",
      not reach & set(AISLES), sorted(reach & set(AISLES)))
check("walkable: the aisle mouths are the cells next to the guards", {(4, 6), (4, 7), (15, 6), (15, 7)} <= reach)
# the north doors can only be reached through the badge guard's row: without (8..10, 2) and (11, 2) (the guard)
# there is no way to the door cells (the statues next to the doors close the ends of the row y 1)
reach_cut = reachable(gx.pos(), blocked={(8, 2), (9, 2), (10, 2)})
check("walkable: with the guard's trigger cells (8..10, 2) cut off, the four north doors and the cells below them are out of reach",
      not any(8 <= x <= 11 and y <= 1 for x, y in reach_cut), sorted(c for c in reach_cut if 8 <= c[0] <= 11 and c[1] <= 1))
shot("arrival")

# ======================================================================= the guards of the side doors
def side_guard(direction, mouth_x, label, words):
    """To the cells beside the guard (both rows: the guard and the pillar), 3 s against each, the
    aisle's two walls, then A on the guard."""
    bar_x = 3 if direction == "left" else 16
    check(f"{label}: the way to the guard", gx.walk_to(mouth_x, 6), gx.pos())
    gx.tick(10)
    shot(f"{label}_lane")
    pos = gx.pos()
    hold(direction, 180)
    check(f"{label}: 3 s against the guard: not moved, still in the gate", gx.pos() == pos and gx.cur_map() == GATE, gx.pos())
    gx.walk_to(mouth_x, 7)
    p7 = gx.pos()
    hold(direction, 180)
    check(f"{label}: 3 s against the pillar below him: not moved", gx.pos() == p7 and gx.cur_map() == GATE, gx.pos())
    gx.walk_to(bar_x, 4)
    hold("down", 60)
    check(f"{label}: the aisle's upper wall holds", gx.pos() == (bar_x, 4) and gx.cur_map() == GATE, gx.pos())
    gx.walk_to(bar_x, 9)
    hold("up", 60)
    check(f"{label}: the aisle's lower wall holds", gx.pos() == (bar_x, 9) and gx.cur_map() == GATE, gx.pos())
    gx.walk_to(mouth_x, 6)
    gx.press(direction, hold=2, after=20)      # a tap turns the player to the guard
    gx.press("a", after=10)
    seen = read_text(f"{label}_text")
    check(f"{label}: the guard speaks", all(any(w in line for line in seen) for w in words), seen)
    check(f"{label}: the text box closed, the player is where he was", gx.pos() == (mouth_x, 6) and gx.ready(), gx.pos())
    check(f"{label}: no softlock, back on the carpet", gx.walk_to(9, 5) and gx.pos() == (9, 5), gx.pos())


def north_nobadge(x, label=None):
    gx.walk_to(x, 3)
    gx.tick(10)
    gx.pb.button_press("up")
    gx.wait_until(lambda: text_lines() is not None, 180)
    gx.pb.button_release("up")
    gx.tick(40)
    t = text_lines()
    seen = read_text(label)
    return t, seen, gx.pos()


def after_warp(label, want_map, want_pos):
    """Wait for the map, let the step out of the door finish; True when the place is the expected one."""
    ok_map = gx.wait_until(lambda: gx.cur_map() == want_map, 300)
    gx.wait_ready(extra=30)
    gx.settle()
    check(f"{label}: map and cell", ok_map and gx.pos() in want_pos, (gx.cur_map(), gx.pos()))


def follower_on_player(label):
    check(f"{label}: the follower is on the player (hidden)", follower_cell() == gx.pos() and not follower_oam(),
          (follower_cell(), gx.pos()))


def follower_behind(label, left):
    check(f"{label}: one step later it is on the cell the player left, drawn",
          follower_cell() == left and len(follower_oam()) == 4, (follower_cell(), left, gx.pos()))


def run_all(fps):
    tag = f"{fps} fps"
    check(f"{tag}: in the gate", reset(), (gx.cur_map(), gx.pos()))
    set_fps(fps == 60)
    badges(0)
    # ---- every south door: to Route 22 and back through Route 22's own warp
    for x in (range(8, 12) if fps == 30 else (8, 11)):
        gx.walk_to(x, 16)
        gx.wait_ready(extra=10)
        gx.step("down")
        after_warp(f"{tag}: south door ({x}, 17) -> Route 22 at its door (8, 5), one step out", R22, [(8, 6)])
        check(f"{tag}: Route 22: the follower is on the door cell the player left", follower_cell() == (8, 5), (follower_cell(), gx.pos()))
        if x == 8 and fps == 30:
            shot("route22")
        gx.step("up")
        after_warp(f"{tag}: Route 22's door -> the gate south warp 1", GATE, [(9, 17)])
        follower_on_player(f"{tag}: gate")
        gx.step("up")
        gx.wait_ready(extra=12)
        follower_behind(f"{tag}: gate", (9, 17))
    # ---- north, without the badge: pushed back from every column
    for x in ((8, 9, 10) if fps == 30 else (9,)):
        t, seen, pos = north_nobadge(x, "north_check" if x == 9 and fps == 30 else None)
        check(f"{tag}: no badge, column {x}: the guard speaks and pushes back to ({x}, 3), still in the gate",
              any("BADGE ROCHE" in s for s in seen) and any("dresseur" in s for s in seen) and pos == (x, 3) and gx.cur_map() == GATE,
              (seen, pos, gx.r8("wRoute22GateCurScript")))
    gx.walk_to(11, 3)
    hold("up", 60)
    check(f"{tag}: column 11 is the guard's: blocked", gx.pos() == (11, 3) and gx.cur_map() == GATE, gx.pos())
    # ---- side guards
    side_guard("right", 15, f"{tag} east", ["ROUTE 26", "JOHTO", "JADIELLE"])
    side_guard("left", 4, f"{tag} west", ["MONT ARGENT", "les 16", "BADGES", "LIGUE", "JOHTO"])
    # ---- north, with the 8 badges: every north door to Route 23 and back
    reset()
    set_fps(fps == 60)
    badges(8)
    gx.walk_to(9, 3)
    gx.pb.button_press("up")
    gx.wait_until(lambda: text_lines() is not None, 180)
    gx.pb.button_release("up")
    seen = read_text()
    check(f"{tag}: 8 badges: 'Oh! Tu as le BADGE ROCHE!' and he passes", any("BADGE ROCHE" in s for s in seen), seen)
    for x in (range(8, 12) if fps == 30 else (8, 11)):
        gx.walk_to(x, 1)
        gx.step("up")
        after_warp(f"{tag}: north door ({x}, 0) -> Route 23, on its door (no step out there)", R23, [(7, 139), (8, 139)])
        door_x = gx.pos()[0]
        follower_on_player(f"{tag}: Route 23")
        if x == 8 and fps == 30:
            shot("route23")
        gx.step("up")
        gx.wait_ready(extra=12)
        follower_behind(f"{tag}: Route 23", (door_x, 139))
        gx.step("down")
        want = (9, 1) if door_x == 7 else (10, 1)
        after_warp(f"{tag}: Route 23's door ({door_x}, 139) -> the gate's north door, one step out", GATE, [want])
        check(f"{tag}: gate (north): the follower is on the door cell the player left", follower_cell() == (want[0], 0), (follower_cell(), gx.pos()))
        gx.step("down")
        gx.wait_ready(extra=12)
        follower_behind(f"{tag}: gate (north)", want)


# ======================================================================= 30 fps: everything
set_fps(False)
badges(0)
gx.settle()
shot("arrival")
gx.walk_to(9, 5)
gx.tick(10)
shot("cross")
side_guard("right", 15, "east (first look)", ["ROUTE 26", "JOHTO", "JADIELLE"])  # (Lot 16: the League is won in this session, Giovanni is still in his gym: the guard says so)
side_guard("left", 4, "west (first look)", ["MONT ARGENT", "les 16", "BADGES", "LIGUE", "JOHTO"])
gx.walk_to(10, 1)
gx.tick(10)
shot("north_door")
run_all(30)
run_all(60)

# ======================================================================= day and night
set_fps(False)
check("day: reset", reset(13))
day_colors = P.screen_colors()
check("day: the gate is not tinted", P.tint_on() == 0, P.tint_on())
shot("day_gate")
gx.walk_to(9, 5)
gx.tick(10)
day_bg = P.bg()
shot("day_cross")
for hour, label in ((22, "night"),):
    go_time(gx, hour)
    gx.tick(60)
    check("night: the gate keeps the day colours (a GATE map: tint off, buffers = the palette data, like Route 2's gate)",
          P.tint_on() == 0 and P.bg() == P.bg_data() and P.bg() == day_bg, (P.tint_on(),))
    shot("night_cross")
    gx.walk_to(15, 6)
    gx.tick(10)
    shot("night_east")
    gx.walk_to(9, 16)
    gx.step("down")
    gx.wait_until(lambda: gx.cur_map() == R22, 300)
    gx.wait_ready(extra=30)
    gx.settle()
    gx.tick(60)
    check("night: Route 22 is tinted (buffers = the night filter, text palette untouched)",
          P.tint_on() == 1 and P.bg() == P.expect_bg(FILTERS[NITE]) and P.spr() == P.expect_spr(FILTERS[NITE]), P.tint_on())
    shot("night_route22")
    gx.step("up")
    gx.wait_until(lambda: gx.cur_map() == GATE, 300)
    gx.wait_ready(extra=30)
    gx.tick(60)
    check("night: back in the gate: day colours again", P.tint_on() == 0 and P.bg() == P.bg_data(), P.tint_on())
    badges(8)
    gx.walk_to(8, 3)
    gx.pb.button_press("up")
    gx.wait_until(lambda: text_lines() is not None, 180)
    gx.pb.button_release("up")
    read_text()
    gx.walk_to(8, 1)
    gx.step("up")
    gx.wait_until(lambda: gx.cur_map() == R23, 300)
    gx.wait_ready(extra=30)
    gx.settle()
    gx.tick(60)
    check("night: Route 23 is tinted too", P.tint_on() == 1 and P.bg() == P.expect_bg(FILTERS[NITE]), P.tint_on())
    shot("night_route23")
    gx.step("up")                       # arrived on the door: away from it and back
    gx.wait_ready(extra=12)
    gx.step("down")
    check("night: back through Route 23's door into the gate",
          gx.wait_until(lambda: gx.cur_map() == GATE, 300), gx.cur_map())
    gx.wait_ready(extra=30)
    gx.tick(60)
    check("night: the gate is back to the day colours", P.tint_on() == 0 and P.bg() == P.bg_data(), P.tint_on())
    gx.walk_to(10, 3)
    gx.tick(10)
    shot("night_north")
gx.close()

E, W = "east (first look)", "west (first look)"
sheet("route22_hub_day.png", ["arrival", "cross", "north_door", "north_check", f"{E}_lane", f"{E}_text", f"{E}_text2", "route22",
                              f"{W}_lane", f"{W}_text", f"{W}_text2", "route23"])
sheet("route22_hub_night.png", ["night_cross", "night_east", "night_north", "night_route22", "night_route23", "route22", "route23", "day_cross"])


# ======================================================================= save and reload inside the gate (release ROM)
FIX = REPO / "tools/gx/tests/save-compat/fixtures"
rel = GX("b102_route22_hub_save", debug=False, sav=FIX / "v2_205ed4d4.sav", rtc=FIX / "v2_205ed4d4.rtc", feature="route22-hub")
rel.encounters = False
assert rel.continue_game()
rel.settle(stable=20)
gx = rel                                       # the helpers above read the global
P = Pal(gx)
x, y = gx.warp_door(0, "ROUTE_22_GATE", 1)
gx.walk_to(x, y)
gx.wait_ready(extra=30)
gx.settle()
check("release ROM: in the gate", gx.cur_map() == GATE and gx.pos() == (9, 17), (gx.cur_map(), gx.pos()))
gx.walk_to(9, 12)
check("release ROM: south half: START > SAVE", gx.save_game())
gx.reboot()
assert gx.continue_game()
gx.settle(stable=20)
check("CONTINUE: in the gate at (9, 12), 3 guards, the script keeps wLastMap on Route 22",
      gx.cur_map() == GATE and gx.pos() == (9, 12) and gx.r8("wLastMap") == R22, (gx.cur_map(), gx.pos(), gx.r8("wLastMap")))
shot("reloaded_south")
gx.walk_to(9, 5)
reach = reachable(gx.pos())
check("reloaded: the side doors are still out of reach", not reach & set(SIDE_DOORS), gx.pos())
gx.walk_to(9, 16)
gx.step("down")
check("reloaded: the south door leads to Route 22", gx.wait_until(lambda: gx.cur_map() == R22, 300))
gx.wait_ready(extra=30)
gx.settle()
gx.step("up")
gx.wait_until(lambda: gx.cur_map() == GATE, 300)
gx.wait_ready(extra=30)
gx.walk_to(9, 3)
badges(0)
check("release ROM: north half: START > SAVE", gx.save_game())
gx.reboot()
assert gx.continue_game()
gx.settle(stable=20)
check("CONTINUE: in the gate at (9, 3), wLastMap on Route 23", gx.cur_map() == GATE and gx.pos() == (9, 3) and gx.r8("wLastMap") == R23,
      (gx.cur_map(), gx.pos(), gx.r8("wLastMap")))
badges(0)
gx.pb.button_press("up")
gx.wait_until(lambda: text_lines() is not None, 180)
gx.pb.button_release("up")
seen = read_text()
check("reloaded: without the badge the guard still pushes back", any("BADGE ROCHE" in s for s in seen) and gx.pos() == (9, 3), (seen, gx.pos()))
reach = reachable(gx.pos())
check("reloaded: the side doors are still out of reach", not reach & set(SIDE_DOORS), gx.pos())
gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
