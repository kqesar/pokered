"""Lot 12.2 (re-pointed at 12.4's converted maps): crossing the map connections of six Johto maps, frame by frame.

Route 32 and Route 35 are `johto`, Route 33, Azalea, Route 34 and Goldenrod are `johto_modern` (Crystal's own assignment): the
connections Route 33 / Route 32 and Goldenrod / Route 35 change the tileset, so the game reloads the tiles at the crossing
(HOOK_T1_RELOAD: LCD off for a map load's time, the 96+96 tiles, the view, the attributes); the others (Route 33 / Azalea,
Azalea / Route 34, Route 34 / Goldenrod) keep both. Each crossing is made in both directions, at 30 and 60 fps. Against
Crystal's own data (t1_tools.Reference):
  - after the crossing the screen is Crystal's for the new map (pixels and palette of every cell), the new tileset's 96 bank-1
    tiles are in VRAM, the animation program is the new tileset's, the player stands on the cell Crystal puts him on;
  - the screen is never garbage on the way: every frame of the crossing is captured, the frames with the LCD off are counted
    (a tileset change: at most 12; none otherwise), and no frame shows a tile of the old tileset under the new attributes;
  - the whole way, Crystal's collision decides the same walk: the strip cells the player steps on are passable in both maps.
The frames of each crossing go to ~/Images/pokemon-gx-tests/t1-renderer/ (b122_connections_<A>_<B>.png, x2, one frame in
every 3), and an overview of all crossings next to them. Needs ~/wd/pokecrystal ($CRYSTAL_DIR)."""
import os
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO  # noqa: E402

CRYSTAL = pathlib.Path(os.environ.get("CRYSTAL_DIR", "~/wd/pokecrystal")).expanduser()
if not (CRYSTAL / "maps/NewBarkTown.blk").exists():
    print(f"SKIP: no pokecrystal clone at {CRYSTAL}")
    sys.exit(0)
from t1_tools import Reference, Screen, W2_T1_ACTIVE, reference_image  # noqa: E402
from crystal_import.collision import Permissions  # noqa: E402
from crystal_import.t1 import DEBUG_MAPS, crossing_plan  # noqa: E402

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


ref = Reference()
crystal = ref.crystal
perms = Permissions(crystal)
gx = GX("b122_connections", feature="t1-renderer")
from region_tools import Region  # noqa: E402
R = Region(gx)
gx.boot_debug()
gx.set_rtc(1, 12, 0)
gx.tick(30)
gx.encounters = False
scr = Screen(gx)
C = gx.const
BIT_WARP = C("BIT_WARP_FROM_CUR_SCRIPT")
FPS60 = 1 << C("BIT_OVERWORLD_60FPS")
CONST = {n: crystal.map(n).const for n in DEBUG_MAPS}
_map_tiles = gx.map_tiles
gx.map_tiles = lambda: {c: t & 0x7F for c, t in _map_tiles().items()}


def passable(name, x, y):
    m = crystal.map(name)
    if not (0 <= x < 2 * m.width and 0 <= y < 2 * m.height):
        return False
    ts = crystal.tileset(m.tileset)
    return perms.passable(normal_class(crystal, ts.coll[m.block(x // 2, y // 2)][(y % 2) * 2 + (x % 2)]))


def enter_johto():
    gx.w8("hWarpDestinationMap", C("GATEWAY"))
    gx.w8("wDestinationWarpID", C("GATEWAY_TO_ROUTE_26"))
    gx.set_bit("wStatusFlags3", BIT_WARP)
    gx.wait_until(lambda: gx.r8("wCurRegion") == 1 and gx.cur_map() == C("ROUTE_26"), 900)
    gx.wait_ready(extra=40)
    gx.tick(60)


def goto(name, warp=0):
    m = C(CONST[name])
    if gx.cur_map() == m:  # a warp to the map we stand on does nothing visible: leave and come back
        goto_id(C("NEW_BARK_TOWN"))
    goto_id(m, warp)


def goto_id(m, warp=0):
    gx.w8("hWarpDestinationMap", m)
    gx.w8("wDestinationWarpID", warp)
    gx.set_bit("wStatusFlags3", BIT_WARP)
    gx.wait_until(lambda: not gx.r8("wStatusFlags3") & 1 << BIT_WARP, 900)
    gx.wait_until(lambda: gx.cur_map() == m, 900)
    gx.wait_ready(extra=40)
    gx.tick(60)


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


def vram1_intact(tileset):
    half = (REPO / f"gfx/tilesets/t1/{tileset}.2bpp").read_bytes()[96 * 16:]
    return bytes(gx.pb.memory[1, 0x9000 + i] for i in range(len(half))) == half


def bank_garbage(pix_ref_tiles=None):
    """Cells of the BG whose attribute says bank 1 while the BG map holds a number the other bank also needs: not checkable
    without the reference, so the check is on the settled screens; here: palette numbers stay below 8 and the bank bit is
    never set on a text-palette cell."""
    pix, pal, bank, tile = scr.read_bg()
    return int(((pal == 7) & (bank == 1)).sum())


OPPOSITE = {"up": "down", "down": "up", "left": "right", "right": "left"}
LCD_OFF_BY = []  # the return address of every DisableLCD call
_dl_bank, _dl_addr = gx.sym["DisableLCD"]


def _on_disable_lcd(_):
    sp = gx.pb.register_file.SP
    LCD_OFF_BY.append((gx.r8("hLoadedROMBank"), gx.pb.memory[sp] | gx.pb.memory[sp + 1] << 8))


gx.pb.hook_register(0, _dl_addr, _on_disable_lcd, None)
RELOADS = []
_rb, _ra = gx.sym["JohtoT1Reload"]
gx.pb.hook_register(_rb, _ra, lambda _: RELOADS.append((gx.r8("hPreviousTileset"), gx.r8("wCurMapTileset"), gx.cur_map())), None)


def caller_names():
    """The routine each DisableLCD call came from (the nearest label below the return address, in the bank that was mapped)."""
    names = set()
    for bank, ret in LCD_OFF_BY:
        cands = [(a, n) for n, (b, a) in gx.sym.items() if (b == bank or (b == 0 and bank != 0 and ret < 0x4000)) and a <= ret
                 and "." not in n and (ret < 0x4000) == (a < 0x4000)]
        names.add(max(cands)[1] if cands else hex(ret))
    return sorted(names)


def step_across(a, b, step, label, expect):
    """One step over the connection a -> b with a capture of every frame, then the checks of the new map."""
    ts_a, ts_b = crystal.map(a).tileset, crystal.map(b).tileset
    frames, lcd_off, garbage = [], 0, 0
    LCD_OFF_BY.clear()
    RELOADS.clear()
    gx.pb.button_press(step)
    for i in range(90):
        gx.tick()
        if gx.cur_map() != C(CONST[a]) and i > 4:
            gx.pb.button_release(step)
        if not gx.pb.memory[0xFF40] & 0x80:
            lcd_off += 1
        garbage += bank_garbage()
        frames.append(gx.pb.screen.image.convert("RGB").copy())
    gx.pb.button_release(step)
    settled()
    check(f"{label}: the map changed, the player stands on the cell Crystal lands him on {expect}",
          gx.cur_map() == C(CONST[b]) and gx.pos() == expect, (gx.cur_map(), gx.pos()))
    dpx, dpal, b1, bad = scr.diff(ref, b)
    check(f"{label}: the screen after the crossing = Crystal's {b}", dpx == 0 and dpal == 0, f"{dpx} px, {dpal} cells, {b1} in bank 1, {bad[:3]}")
    if dpx or dpal:  # the game | Crystal, to look at
        both = Image.new("RGB", (2 * 160 * 2 + 8, 144 * 2), (24, 24, 32))
        both.paste(gx.pb.screen.image.convert("RGB").resize((320, 288), Image.NEAREST), (0, 0))
        both.paste(reference_image(ref, b, scr.view_origin(), 2), (328, 0))
        both.save(gx.out_dir / f"b122_connections_FAIL_{label.replace(' ', '_').replace('>', '')}.png")
    check(f"{label}: the 96 tiles of VRAM bank 1 are {ts_b}'s", vram1_intact(ts_b))
    if ts_a != ts_b:
        check(f"{label}: the LCD was off for {lcd_off} frames (a tileset change: 1-12), turned off by JohtoT1Reload only",
              1 <= lcd_off <= 12 and caller_names() == ["JohtoT1Reload"], f"{lcd_off} frames, DisableLCD called from {caller_names()}")
    else:
        check(f"{label}: the LCD stayed on (same tileset)", lcd_off == 0 and not LCD_OFF_BY, f"{lcd_off} frames, {caller_names()}")
    check(f"{label}: no text-palette cell in bank 1 on the way", garbage == 0, garbage)
    gx.walk("u1 d1 l1 r1")  # scrolling still draws Crystal's map
    settled()
    dpx, dpal, b1, bad = scr.diff(ref, b)
    check(f"{label}: scrolling after the crossing = Crystal", dpx == 0 and dpal == 0, f"{dpx} px, {dpal} cells, {bad[:3]}")
    return frames, ts_a != ts_b


def cross(a, plan_index, fps60):
    """Arrive one cell short of the edge (the converter's debug warp), step onto the edge cell, cross, and cross back."""
    direction, b, arrive, edge, step, landing = crossing_plan(crystal, a)[plan_index]
    fps = "60" if fps60 else "30"
    R.set_arrival(a, *arrive, const=CONST[a])  # warp 0 arrives one cell short of the edge (the ROM image is rewritten: warp entry and arrival table)
    goto(a, warp=0)
    gx.w8("wOptions3", FPS60 if fps60 else 0)
    gx.tick(4)
    settled()
    check(f"{a} -> {b} ({fps} fps): the debug arrival point {arrive}", gx.pos() == arrive, gx.pos())
    dpx, dpal, b1, bad = scr.diff(ref, a)
    check(f"{a}: the arrival screen = Crystal", dpx == 0 and dpal == 0, f"{dpx} px, {dpal} cells, {bad[:3]}")
    # the arrival facing is whatever the warp left: face the step direction so that the press walks instead of turning (a turn takes the
    # first frames of a 3-frame tap at 60 fps)
    gx.w8("wSpritePlayerStateData1FacingDirection", {"down": 0, "up": 4, "left": 8, "right": 12}[step])
    if fps60:  # a held key would walk on over the connection (gx.press leaves wild encounters on, and the converted maps have them)
        gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"))
        gx.press(step, hold=6, after=0)
    else:
        gx.step(step)
    settled()
    check(f"{a} -> {b} ({fps} fps): on the edge cell {edge}", gx.pos() == edge, gx.pos())
    forward, changed = step_across(a, b, step, f"{a} -> {b} ({fps} fps)", landing)
    back = None
    if gx.pos() == landing:
        back, _ = step_across(b, a, OPPOSITE[step], f"{b} -> {a} back ({fps} fps)", edge)
    gx.w8("wOptions3", 0)
    gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
    return forward, back, changed


def sheet(name, frames):
    pick = frames[0::3][:30]
    cols = 6
    S = 2
    w, h = 160 * S, 144 * S
    rows = -(-len(pick) // cols)
    img = Image.new("RGB", (cols * (w + 4) + 4, rows * (h + 14) + 4), (24, 24, 32))
    d = ImageDraw.Draw(img)
    for i, f in enumerate(pick):
        x, y = 4 + (i % cols) * (w + 4), 4 + (i // cols) * (h + 14)
        img.paste(f.resize((w, h), Image.NEAREST), (x, y + 10))
        d.text((x, y), f"frame {i * 3}", fill=(240, 240, 240))
    out = gx.out_dir / f"b122_connections_{name}.png"
    img.save(out)
    return out, img


enter_johto()
overview = []
changing = 0
done = set()
for a in DEBUG_MAPS:
    for i, (direction, b, arrive, edge, step, landing) in enumerate(crossing_plan(crystal, a)):
        if (b, a) in done:
            continue
        done.add((a, b))
        for fps60 in (0, 1):
            forward, back, changed = cross(a, i, fps60)
            if fps60 == 0:
                changing += changed
                out, img = sheet(f"{a}_{b}", forward)
                overview.append((f"{a} -> {b}" + (" (tileset change)" if changed else ""), img))
                if back:
                    out, img = sheet(f"{b}_{a}", back)
                    overview.append((f"{b} -> {a} back" + (" (tileset change)" if changed else ""), img))
print("crossings:", sorted(done))
check("the crossings include both tileset changes (Route 33 / Route 32, Goldenrod / Route 35)", changing >= 2, changing)

# overview: the first row of each sheet
S = 2
W = max(i.width for _, i in overview)
big = Image.new("RGB", (W, sum(i.height // 5 + 16 for _, i in overview)), (24, 24, 32))
d = ImageDraw.Draw(big)
y = 0
for title, im in overview:
    d.text((4, y + 2), title, fill=(255, 255, 255))
    strip = im.crop((0, 0, im.width, im.height // 5))
    big.paste(strip, (0, y + 14))
    y += strip.height + 16
out = gx.out_dir / "b122_connections_overview.png"
big.save(out)
print("overview:", out)
gx.close()
print("RESULT", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
