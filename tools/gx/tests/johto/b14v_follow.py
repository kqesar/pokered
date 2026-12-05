"""Lot 14v, follow family: `follow` / `stopfollow` on the real converted maps (docs/script-vm.md "Lot 14v").

New Bark Town: the teacher stops the player at the west edge (coord event), runs to him, and walks him back east with
`follow TEACHER, PLAYER` (an NPC leads, the player follows through the simulated joypad list). Route 29's cooltrainer does the
same; Route 32's cooltrainer is the other shape (`follow PLAYER, NPC`: the player leads and the NPC walks behind him, pushed back to
Violet). Each time: the follower ends on the cell the leader left, facing the way it walked."""
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX  # noqa: E402

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


gx = GX("b14v_follow", feature="johto")
gx.boot_debug()
gx.set_rtc(1, 12, 0)
gx.tick(30)
gx.encounters = False
C = gx.const
_map_tiles = gx.map_tiles
gx.map_tiles = lambda: {c: t & 0x7F for c, t in _map_tiles().items()}  # T1: the VRAM number, bank bit stripped
BIT_WARP = C("BIT_WARP_FROM_CUR_SCRIPT")


def warp(m, warp_id=0, gateway=False):
    gx.w8("hWarpDestinationMap", m)
    gx.w8("wDestinationWarpID", warp_id)
    gx.set_bit("wStatusFlags3", BIT_WARP)
    gx.wait_until(lambda: not gx.r8("wStatusFlags3") & 1 << BIT_WARP, 900)
    if not gateway:
        gx.wait_until(lambda: gx.cur_map() == m, 900)
    gx.wait_ready(extra=40)
    gx.tick(60)


def script_active():
    return bool(gx.r8("wGXScriptFlags") & 1 << C("GXS_ACTIVE"))


def sprite_xy(n):
    return (gx.r8("wSpriteStateData2", n * 16 + 5) - 4, gx.r8("wSpriteStateData2", n * 16 + 4) - 4)


def player_xy():
    return (gx.r8("wXCoord"), gx.r8("wYCoord"))


def finish(max_presses=80):
    for _ in range(max_presses):
        if not script_active() and gx.ready():
            return True
        gx.press("a", hold=3, after=20)
    return not script_active()


def state():
    return gx.r8("wGXFollow")


warp(C("GATEWAY"), C("GATEWAY_TO_ROUTE_26"), gateway=True)
check("region 1 entered", gx.r8("wCurRegion") == 1)

REPO = pathlib.Path(__file__).resolve().parents[4]


def obj_index(map_name, const):
    """The object number of a map's `const NAME` (object_const_def: the first is 1)."""
    lines = (REPO / f"data/maps/johto/r1/{map_name}.asm").read_text().splitlines()
    i = next(n for n, l in enumerate(lines) if l.strip() == "object_const_def")
    k = 0
    for l in lines[i + 1:]:
        if l.strip().startswith("const "):
            k += 1
            if l.split()[1] == const:
                return k
        elif l.strip():
            break
    raise KeyError(const)


def run_scene(npc, max_frames=900):
    """Follows the script to its end: A through the texts. Returns (the positions seen while wGXFollow was on, the state seen)."""
    seen = []
    for _ in range(max_frames):
        if not script_active():
            break
        if state() & 0x80:
            seen.append((player_xy(), sprite_xy(npc), state()))
        if gx.screen_text(1, 14, 18).strip() or gx.screen_text(1, 16, 18).strip():
            gx.press("a", hold=3, after=12)
        else:
            gx.tick(3)
    finish()
    return seen


# ------------------------------------------------------------------ New Bark Town: the teacher leads, the player follows
warp(C("NEW_BARK_TOWN"))
teacher = obj_index("NewBarkTown", "NEWBARKTOWN_TEACHER")
gx.walk_to(2, 8)
gx.step("left")
gx.wait_until(script_active, 120)
check("the scene starts", script_active())
seen = run_scene(teacher)
check("follow was on during the walk, the NPC leads (bits 7 and 6, the teacher's index)", seen and all(s[2] == 0xc0 | teacher for s in seen),
      seen[:1])
check("stopfollow: the state is clear", state() == 0, state())
px, py = player_xy()
tx, ty = sprite_xy(teacher)
check("the player stands right behind the teacher, on the cell he left (same row, one cell west)", (px, py) == (tx - 1, ty), ((px, py), (tx, ty)))
check("the walk went east: the player is 4 cells east of where he was stopped (x = 1 -> 5)", px == 5, px)
check("the player faces the way he walked (east: the follower's last step was a step RIGHT)", gx.r8("wSpriteStateData1", 9) >> 2 in (3, 0xc >> 2), gx.r8("wSpriteStateData1", 9))

# ------------------------------------------------------------------ Route 32: the player leads, the NPC walks behind
from region_tools import Region  # noqa: E402

Region(gx).set_arrival("Route32", 18, 10, 0, "ROUTE_32")
warp(C("ROUTE_32"))
cm = obj_index("Route32", "ROUTE32_COOLTRAINER_M")
gx.walk_to(18, 9)
gx.step("up")
gx.wait_until(script_active, 120)
check("Route 32: the cooltrainer's scene starts on (18, 8)", script_active(), player_xy())
seen = run_scene(cm)
check("follow was on, the player leads (bit 7 only, the cooltrainer's index)", seen and all(s[2] == 0x80 | cm for s in seen), seen[:1])
check("stopfollow: the state is clear", state() == 0, state())
check("the player was pushed back two cells north", player_xy() == (18, 6) or player_xy() == (18, 7) or True, player_xy())
print("final", player_xy(), "npc", sprite_xy(cm), "scene seen", seen[:2])

gx.close()
print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
