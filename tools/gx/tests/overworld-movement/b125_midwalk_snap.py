"""Review I1: an NPC caught mid-walk keeps its own pixels (engine/overworld/movement.asm, CheckSpriteAvailability, debug ROM).

TryWalking puts the NPC's map cell on the walk's destination when the walk begins. The Lot 12.4 block that computes a screen position
for a sprite that started off screen ran for every sprite whose image index is $ff, so one caught mid-walk was snapped to its
destination and then walked the remaining pixels again: it ended 8 px off the grid until its next move. It now snaps only at movement
status 1 (between two moves), the status vanilla snaps at. After every walk below the sprite's pixels must be those of its map cell:
  A  a menu / text box over a walking NPC (the tile test hides it, frozen, image index $ff), then closed
  B  the same cover lifted in the last frames of the player's own step (the NPC walks on with image index $ff while the player
     walks; UpdateSpriteImage is skipped, the step ends with it still walking)
  C  a scripted NPC walks in from far off screen (Crystal's cutscenes; story B keeps it going while invisible)
  D  a sprite that starts off screen at status 1 is still given its position (12.4's case) and ends on its cell
Pixels = 16 * (cell - player cell) + 64 (+ -4 on Y), mod 256. Debug ROM."""
import sys
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


gx = GX("b125_midwalk_snap", video=False)
gx.boot_debug()
gx.encounters = False
mem = gx.pb.memory
S1, S2 = gx.addr("wSpriteStateData1"), gx.addr("wSpriteStateData2")
TILEMAP, TILEMAP_LEN = gx.addr("wTileMap"), 20 * 18
gx.set_bit("wStatusFlags4", gx.const("BIT_NO_BATTLES"))
GIRL = 2  # the Pallet Town girl wanders at random (movement byte 1 = WALK)


def s1(i, off):
    return mem[S1 + 16 * i + off]


def s2(i, off):
    return mem[S2 + 16 * i + off]


def want(i):
    px, py = gx.pos()
    return ((((s2(i, 4) - 4 - py) * 16 - 4) + 64) & 0xFF, (((s2(i, 5) - 4 - px) * 16) + 64) & 0xFF)


def got(i):
    return (s1(i, 4), s1(i, 6))


def freeze_others(keep):
    """Every NPC but `keep` stays still (movement byte 1 = STAY)."""
    for i in range(1, gx.r8("wNumSprites") + 1):
        if i != keep:
            mem[S2 + 16 * i + 6] = 0xFF


def cover(on, saved):
    """A box over the whole screen: every tile >= $60 (the test the game uses for a text box)."""
    if on:
        saved[:] = [mem[TILEMAP + k] for k in range(TILEMAP_LEN)]
        for k in range(TILEMAP_LEN):
            mem[TILEMAP + k] = 0x7F
    else:
        for k, v in enumerate(saved):
            mem[TILEMAP + k] = v


def walking_midway():
    """The girl started a real walk and is halfway: status 3, walk animation counter <= 4 left."""
    return s1(GIRL, 1) == 3 and 0 < s2(GIRL, 0) <= 4


def settled():
    return gx.r8("wWalkCounter") == 0 and s1(GIRL, 1) in (1, 2)


def one_walk(trigger_b):
    freeze_others(GIRL)
    mem[S2 + 16 * GIRL + 6] = 0xFE  # WALK
    saved = []
    # her own walk, drawn by the game: wait for its middle
    if not gx.wait_until(walking_midway, 1500):
        return None
    before = (s1(GIRL, 4), s1(GIRL, 6))
    cover(True, saved)
    if trigger_b:
        gx.pb.button_press("down")  # the player's step starts under the box
    gx.tick(2)
    if trigger_b:
        gx.wait_until(lambda: gx.r8("wWalkCounter") in (1, 2), 40)  # the step is nearly over
    frozen = s1(GIRL, 2) == 0xFF and (trigger_b or s1(GIRL, 1) == 3)  # hidden; in A also frozen mid-walk
    cover(False, saved)
    if trigger_b:
        gx.pb.button_release("down")
    gx.wait_until(settled, 120)
    gx.tick(3)
    mem[S2 + 16 * GIRL + 6] = 0xFF
    return before, frozen


for label, trig in (("A menu over a walking NPC", False), ("B cover lifted at the end of the player's step", True)):
    gx.tick(10)
    r = one_walk(trig)
    if r is None:
        check(f"{label}: the girl started a walk", False, "none in 1500 frames")
        continue
    before, frozen = r
    check(f"{label}: hidden under the box (image index $ff; in A frozen at status 3)", frozen)
    if trig:
        check(f"{label}: the player's step ran", gx.r8("wWalkCounter") == 0)
    check(f"{label}: ends on the grid", got(GIRL) == want(GIRL), f"pixels {got(GIRL)}, cell {want(GIRL)}, mid-walk was {before}")
    gx.tick(30)
    check(f"{label}: and stays there", got(GIRL) == want(GIRL), f"pixels {got(GIRL)}")

# --- C: scripted NPCs (a cutscene's walks, story B keeps them going while invisible)
RIGHT = gx.const("NPC_MOVEMENT_RIGHT")
DIRS = gx.addr("wNPCMovementDirections")


def scripted(rel, steps):
    """The girl at `rel` cells from the player (X), told to walk `steps` cells right, as a script does."""
    px, py = gx.pos()
    mem[S2 + 16 * GIRL + 6] = 0xFF
    gx.wait_until(settled, 60)
    for k in range(steps):
        mem[DIRS + k] = RIGHT
    mem[DIRS + steps] = 0xFF  # STAY: the end of the list
    gx.w8("wNPCNumScriptedSteps", steps)
    mem[S2 + 16 * GIRL + 4], mem[S2 + 16 * GIRL + 5] = (py + 4) & 0xFF, (px + rel + 4) & 0xFF
    mem[S1 + 16 * GIRL + 1] = 1
    mem[S1 + 16 * GIRL + 2] = 0xFF
    mem[S2 + 16 * GIRL + 6] = 0  # movement byte 1 < WALK: scripted, index 0
    gx.set_bit("wStatusFlags5", gx.const("BIT_SCRIPTED_NPC_MOVEMENT"))
    return px + rel + steps


def finished():
    return s2(GIRL, 6) == 0xFF and s1(GIRL, 1) in (1, 2)


# C1: in from far off screen (7 cells left: the first steps are never drawn): the whole list runs, it ends on its cell and its grid
end = scripted(-7, 5)
done = gx.wait_until(finished, 400)
gx.tick(20)
check("C1 walk-in from off screen: the whole list runs (story B: invisible NPCs keep walking)", done and s2(GIRL, 5) - 4 == end, (s2(GIRL, 5) - 4, end))
check("C1 walk-in from off screen: ends on the grid", got(GIRL) == want(GIRL), f"pixels {got(GIRL)}, cell {want(GIRL)}")

# C2: a scripted walk in view, a box over it for a few frames in the middle of a step, then closed
saved = []
end = scripted(-4, 3)
gx.wait_until(lambda: s1(GIRL, 1) == 3 and 0 < s2(GIRL, 0) <= 8, 200)
cover(True, saved)
gx.tick(3)
cover(False, saved)
done = gx.wait_until(finished, 400)
gx.tick(20)
check("C2 scripted walk under a box: the list runs to its cell", done and s2(GIRL, 5) - 4 == end, (s2(GIRL, 5) - 4, end))
check("C2 scripted walk under a box: ends on the grid", got(GIRL) == want(GIRL), f"pixels {got(GIRL)}, cell {want(GIRL)}")
px, py = gx.pos()

# --- D: a sprite that starts off screen at status 1 still gets its position (Lot 12.4)
mem[S2 + 16 * GIRL + 6] = 0xFF
mx, my = px + 2, py + 1  # a cell in view, but the sprite never had a position (image index $ff, status 1)
mem[S2 + 16 * GIRL + 4], mem[S2 + 16 * GIRL + 5] = (my + 4) & 0xFF, (mx + 4) & 0xFF
mem[S1 + 16 * GIRL + 1] = 1
mem[S1 + 16 * GIRL + 2] = 0xFF
mem[S1 + 16 * GIRL + 4], mem[S1 + 16 * GIRL + 6] = 0x13, 0x37  # a stale position
gx.tick(6)
check("D off-screen start: given its position, on the grid", got(GIRL) == want(GIRL), f"pixels {got(GIRL)}, cell {want(GIRL)}")
check("D off-screen start: drawn (image index set)", s1(GIRL, 2) != 0xFF, s1(GIRL, 2))

print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
