"""B4.4: 60 fps overworld. Options page 4 (OVERWORLD FPS 30 / 60, one row, BACK to
page 1). Then the same runs in both modes, compared frame by frame: frames per
step (walking, running with B, bike, bike with B), scroll per frame (2 px every
other frame at 30 fps, every frame at 60), sprite updates and map scripts per
second (same in both modes, walking and standing), a ledge jump (same arc, same
landing frame), the Pewter City escort (simulated joypad with pauses: same
duration) and a door."""
import re
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO

gx = GX("b44_overworld_60fps")
gx.boot_debug()
gx.encounters = False
C = gx.const
gx.watch("UpdateSprites", "RunMapScript", "HandleMenuInput", "DisplayOptionMenu")
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def set_fps(sixty):
    gx.w8("wOptions3", 1 if sixty else 0)


def hold(buttons, frames, probe=None):
    """Hold buttons for `frames` frames; probe() is recorded after each frame."""
    for b in buttons:
        gx.pb.button_press(b)
    out = []
    for _ in range(frames):
        gx.tick(1)
        if probe:
            out.append(probe())
    for b in buttons:
        gx.pb.button_release(b)
    return out


def scx():
    return gx.mem(0xFF43)


# ---------------------------------------------------------------- options page 4
gx.caption = "Options page 4"
assert gx.options_page(3), "no page 4"
gx.tick(10)
rows = [gx.screen_text(0, r) for r in range(18)]
check("page 4: OVERWORLD FPS row", rows[1].startswith("│FPS EXPLORATION") and rows[3][1:13] == " 30       60"
      or rows[3][2:13] == "30       60", [rows[1], rows[3]])
check("page 4: FOLLOWER POKéMON second, the third box cleared",
      rows[6].startswith("│POKéMON SUIVEUR") and all(r.strip() == "" for r in rows[10:16]), rows[6:16])
check("page 4: CANCEL and BACK", rows[16][2:8] == "RETOUR" and rows[16][12:18] == "PAGE 1", rows[16])
check("30 fps by default (older saves: 0)", gx.r8("wOptions3") == 0)
gx.snap("1_options_page4")
gx.press("right", after=10)
check("right: 60", gx.r8("wOptions3") & 1 and gx.r8("wTopMenuItemX") == 10, gx.r8("wOptions3"))
gx.snap("2_options_60")
gx.press("left", after=10)
check("left: 30 again", gx.r8("wOptions3") & 1 == 0, gx.r8("wOptions3"))
gx.press("right", after=10)
gx.press("down", after=10)
gx.press("down", after=10)
check("down twice: bottom row", gx.r8("wTopMenuItemY") == 16, gx.r8("wTopMenuItemY"))
gx.press("down", after=10)
check("down again: back to the first row", gx.r8("wTopMenuItemY") == 3, gx.r8("wTopMenuItemY"))
gx.press("up", after=10)
check("up: bottom row", gx.r8("wTopMenuItemY") == 16, gx.r8("wTopMenuItemY"))
gx.press("right", after=10)                         # BACK
gx.press("a", after=30)
check("BACK: page 1", gx.r8("wOptionsPage") == 0 and gx.screen_text(1, 1, 10) == "VIT. TEXTE", gx.screen_text(1, 1, 10))
gx.press("b", after=30)
gx.settle()
check("option kept: 60", gx.r8("wOptions3") & 1)

# ---------------------------------------------------------------- corridor
grid = gx._walk_grid()
best = (0, None)
for (x, y) in grid:
    n = 0
    while grid.get((x + n, y)):
        n += 1
    if n > best[0]:
        best = (n, (x, y))
length, (cx, cy) = best
print("corridor", (cx, cy), "length", length)
need_tiles = 10
assert length >= need_tiles, f"no straight corridor of {need_tiles} tiles"


def run(sixty, buttons, frames_per_step):
    """From the west end, run east, then back: step gaps, scroll, sprite updates."""
    set_fps(sixty)
    gx.walk_to(cx, cy)
    gx.settle(stable=20)
    frames = frames_per_step * (need_tiles - 2)
    us = gx.hits["UpdateSprites"]
    trace = hold(["right"] + buttons, frames, lambda: (gx.r8("wXCoord"), scx()))
    sprites = gx.hits["UpdateSprites"] - us
    gx.settle(stable=20)
    xs = [t[0] for t in trace]
    changes = [i for i in range(1, len(xs)) if xs[i] != xs[i - 1]]
    gaps = [b - a for a, b in zip(changes, changes[1:])]
    moves = [((trace[i][1] - trace[i - 1][1] + 128) % 256) - 128 for i in range(1, len(trace))]
    window = moves[changes[0]:changes[-1]] if len(changes) > 1 else []
    return gaps, window, sprites


for label, buttons, fps in (("walk", [], 16), ("run (B)", ["b"], 8)):
    gx.caption = f"{label}: 30 vs 60"
    g30, w30, s30 = run(False, buttons, fps)
    g60, w60, s60 = run(True, buttons, fps)
    px = 16 // fps                                  # px per frame at 60
    check(f"{label}: {fps} frames per step in both modes", set(g30) == {fps} and set(g60) == {fps}, f"{g30} / {g60}")
    check(f"{label}: 30 fps scrolls {2 * px} px every other frame",
          w30 and set(w30[0::2] + w30[1::2]) <= {0, 2 * px} and sum(w30) == 16 * len(g30), w30[:8])
    check(f"{label}: 60 fps scrolls {px} px every frame", w60 and set(w60) == {px}, w60[:8])
    check(f"{label}: same sprite updates", abs(s30 - s60) <= 1, f"{s30} / {s60}")

gx.caption = "Bike: 30 vs 60"
gx.press("select", after=60)                        # BicycleShortcut: on the bike
gx.settle()
check("on the bike", gx.r8("wWalkBikeSurfState") == 1, gx.r8("wWalkBikeSurfState"))
for label, buttons, fps in (("bike", [], 8), ("bike + B", ["b"], 4)):
    g30, w30, s30 = run(False, buttons, fps)
    g60, w60, s60 = run(True, buttons, fps)
    check(f"{label}: {fps} frames per step in both modes", set(g30) == {fps} and set(g60) == {fps}, f"{g30} / {g60}")
    check(f"{label}: 60 fps scrolls {16 // fps} px every frame", w60 and set(w60) == {16 // fps}, w60[:8])
    check(f"{label}: same sprite updates", abs(s30 - s60) <= 1, f"{s30} / {s60}")
gx.press("select", after=60)                        # off the bike
gx.settle()

# ---------------------------------------------------------------- standing
gx.caption = "Standing"
for sixty in (False, True):
    set_fps(sixty)
    gx.settle(stable=20)
    rm, us = gx.hits["RunMapScript"], gx.hits["UpdateSprites"]
    gx.tick(240)
    print(f"standing {60 if sixty else 30}: map scripts {gx.hits['RunMapScript'] - rm}, sprites {gx.hits['UpdateSprites'] - us}")
    check(f"standing {60 if sixty else 30} fps: map scripts every other frame", gx.hits["RunMapScript"] - rm == 120,
          gx.hits["RunMapScript"] - rm)

# ---------------------------------------------------------------- ledge
gx.caption = "Ledge"
ledges = re.findall(r"db SPRITE_FACING_DOWN,\s*\$(\w+),\s*\$(\w+)", (REPO / "data/tilesets/ledge_tiles.asm").read_text())
ledges = {(int(a, 16), int(b, 16)) for a, b in ledges}


def find_ledge():
    tiles, grid = gx.map_tiles(), gx._walk_grid()
    return sorted((cx_, cy_) for (cx_, cy_), t in tiles.items()
                  if (t, tiles.get((cx_, cy_ + 1))) in ledges and grid.get((cx_, cy_)) and grid.get((cx_, cy_ + 2)))


gx.fly_to("VIRIDIAN_CITY")                          # Route 1 from Viridian's south exit
# (not from Pallet Town: its north grass starts Prof. Oak's event)
bottom = 2 * gx.r8("wCurMapHeight") - 1
grid = gx._walk_grid()
exits = sorted(x for (x, y), free in grid.items() if y == bottom and free)
gx.walk_to(exits[len(exits) // 2], bottom)
for _ in range(4):
    if gx.cur_map() == C("ROUTE_1"):
        break
    gx.step("down")
gx.wait_ready(extra=30)
spots = find_ledge() if gx.cur_map() == C("ROUTE_1") else []
print("ledge spots", spots[:5])
check("a ledge on Route 1", spots, gx.cur_map())


def jump(sixty, spot):
    set_fps(sixty)
    gx.walk_to(*spot)
    gx.settle(stable=20)
    start = gx.pos()
    trace = hold(["down"], 6, lambda: gx.r8("wSpritePlayerStateData1YPixels"))
    flags = lambda: gx.r8("wMovementFlags") >> C("BIT_LEDGE_OR_FISHING") & 1
    n = len(trace)
    while (flags() or n < 8) and n < 200:
        gx.tick(1)
        n += 1
        trace.append(gx.r8("wSpritePlayerStateData1YPixels"))
    return start, gx.pos(), n, trace


if spots:
    s30, e30, n30, t30 = jump(False, spots[0])
    below = [c for c in find_ledge() if c[1] > e30[1]]  # (a ledge cannot be climbed back)
    s60, e60, n60, t60 = jump(True, below[0])
    check("ledge: 2 tiles down in both modes", e30 == (s30[0], s30[1] + 2) and e60 == (s60[0], s60[1] + 2),
          f"{s30}->{e30} / {s60}->{e60}")
    check("ledge: same duration", abs(n30 - n60) <= 2, f"{n30} / {n60} frames")

    def arc(t):                                     # from the first raised frame to landing
        first = next(i for i, v in enumerate(t) if v != 0x3C)
        last = max(i for i, v in enumerate(t) if v != 0x3C)
        return t[first:last + 1]
    check("ledge: the same arc, frame by frame (each height for 2 frames)", arc(t30) == arc(t60)
          and min(t30) == 0x30 and t30[-1] == t60[-1] == 0x3C, [hex(v) for v in arc(t60)])
    gx.snap("3_after_ledge")

# ---------------------------------------------------------------- Pewter escort
gx.caption = "Pewter escort"


def escort(sixty):
    set_fps(sixty)
    gx.set_event("EVENT_BEAT_BROCK", False)
    gx.fly_to("PEWTER_CITY")
    gx.walk_to(34, 17)
    gx.settle(stable=20)
    gx.pb.button_press("right")
    gx.tick(4)
    gx.pb.button_release("right")
    frames, path = 0, []
    while frames < 3000:
        gx.tick(1)
        frames += 1
        if gx.pb.memory[0xFF4A] < 0x90 and frames % 8 == 0:  # a text box: A
            gx.press("a", after=0)
        if not path or path[-1] != gx.pos():
            path.append(gx.pos())
        if frames > 120 and gx.r8("wJoyIgnore") == 0 and gx.r8("wSimulatedJoypadStatesIndex") == 0 \
                and gx.r8("wWalkCounter") == 0 and gx.pb.memory[0xFF4A] >= 0x90:
            break
    gx.set_event("EVENT_BEAT_BROCK", True)
    return frames, path


f30, p30 = escort(False)
f60, p60 = escort(True)
print("escort 30", f30, p30[-3:], "60", f60, p60[-3:])
check("escort: same path", p30 == p60 and len(p30) > 10, f"{len(p30)} / {len(p60)} cells, end {p30[-1]} / {p60[-1]}")
check("escort: same duration (pauses kept)", abs(f30 - f60) <= len(p30) + 8, f"{f30} / {f60} frames")
gx.snap("4_after_escort")

# ---------------------------------------------------------------- spinner
gx.caption = "Viridian Gym spinner"
gx.set_event("EVENT_VIRIDIAN_GYM_OPEN", True)
for i in range(8):                                  # no trainer stops the player
    gx.set_event(f"EVENT_BEAT_VIRIDIAN_GYM_TRAINER_{i}", True)


def spin(sixty):
    set_fps(sixty)
    gx.fly_to("VIRIDIAN_CITY")
    x, y = gx.warp_door(0, "VIRIDIAN_GYM", 1)       # the Pokémon Center door leads to the gym
    gx.walk_to(x, y)                                # (its own door is closed by a city script)
    gx.wait_ready(extra=30)
    assert gx.cur_map() == C("VIRIDIAN_GYM"), gx.cur_map()
    gx.walk_to(19, 12)
    gx.settle(stable=20)
    start = gx.pos()
    gx.pb.button_press("up")
    gx.tick(4)
    gx.pb.button_release("up")
    frames = 4
    spinning = lambda: gx.r8("wMovementFlags") >> C("BIT_SPINNING") & 1
    while frames < 30 or (spinning() or gx.r8("wJoyIgnore")) and frames < 1500:
        gx.tick(1)
        frames += 1
    return start, gx.pos(), frames


if True:
    s30, e30, n30 = spin(False)
    s60, e60, n60 = spin(True)
    check("spinner: same start, same stop", s30 == s60 == (19, 12) and e30 == e60 and e30 != s30, f"{s30}->{e30} / {s60}->{e60}")
    check("spinner: same duration", abs(n30 - n60) <= 4, f"{n30} / {n60} frames")
    gx.snap("5_after_spinner")

# ---------------------------------------------------------------- door
gx.caption = "Door at 60 fps"
set_fps(True)
gx.fly_to("PALLET_TOWN")
m = gx.cur_map()
gx.walk_to(5, 5)                                    # Red's house door (warp at 5, 5)
gx.settle()
check("door: entered the house", gx.cur_map() != m, gx.cur_map())
gx.snap("6_house")
set_fps(False)

gx.close()
print("ALL OK" if ok else "FAILURES")
