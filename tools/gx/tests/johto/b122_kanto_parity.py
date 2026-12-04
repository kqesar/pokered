"""Lot 12.2: Kanto is rendered exactly as before the T1 renderer.

The same scripted session (Pallet Town walking at 30 and 60 fps, a sign's text box, the START menu, Red's house and back, Route 1)
runs on this build and on the build of the commit before 12.2 ($GX_BASE_ROM_DIR: a checkout of 1187be86 built with `make
pokered_debug.gbc`; the test says so and skips without it). Every screen is compared pixel for pixel, and the VBlank budget
of this build must not be worse than the base by more than 40 T-cycles (8 M-cycles) a frame (the `ld a, [W2_T1Active]` test of each T1-aware part)."""
import json
import os
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO  # noqa: E402
from vblank_meter import VBlankMeter  # noqa: E402
from t1_tools import Screen  # noqa: E402

BASE = os.environ.get("GX_BASE_ROM_DIR", "/var/tmp/gx/122base")
if not (pathlib.Path(BASE) / "pokered_debug.gbc").exists():
    print(f"SKIP: no base build at {BASE} (GX_BASE_ROM_DIR)")
    sys.exit(0)

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def session(rom_dir, tag):
    rom = (pathlib.Path(rom_dir) / "pokered_debug.gbc").read_bytes()
    gx = GX(f"b122_kanto_{tag}", feature="t1-renderer", rom_dir=rom_dir)
    # `Random` adds rDIV, so any cycle-count difference between two builds moves the NPCs and the walks end elsewhere: pin it to a
    # seeded generator whose calls from VBlank and from the NPC walking code are no-ops (tests/README.md, "Kanto parity tests")
    rf, mem = gx.pb.register_file, gx.pb.memory
    timing_call = gx.timing_random_caller()
    hadd, hsub = gx.addr("hRandomAdd"), gx.addr("hRandomSub")
    rng = {"x": 0x2468ACE}

    def rnd_hook(_):
        sp = rf.SP
        ret = mem[sp] | mem[sp + 1] << 8
        rf.PC = ret
        rf.SP = sp + 2
        if timing_call(ret):
            return
        rng["x"] = (rng["x"] * 1103515245 + 12345) & 0x7FFFFFFF
        v = rng["x"] >> 13
        mem[hadd], mem[hsub], rf.A = v & 0xFF, (v >> 8) & 0xFF, v & 0xFF

    gx.pb.hook_register(0, gx.sym["Random"][1], rnd_hook, None)
    gx.boot_debug()
    gx.set_rtc(1, 12, 0)
    gx.tick(30)
    gx.encounters = False
    meter = VBlankMeter(gx, rom)
    shots, budget = [], {}

    scr = Screen(gx)

    def shot(label):
        base = scr.bg_base() if label not in ("sign", "start menu") else (gx.mem(gx.addr("hAutoBGTransferDest") + 1) << 8 or scr.bg_base())
        pix, pal, bank, tile = scr.read_bg(base, scroll=label not in ("sign", "start menu"))
        animated = np.isin(tile, (0x03, 0x14)) & (bank == 0)  # flower and water of the overworld tilesets
        shots.append((label, pix, pal, animated, (gx.pos(), gx.pb.memory[0xFF43], gx.pb.memory[0xFF42])))

    def settle():
        last, same = None, 0
        for _ in range(40):
            gx.tick()
            cur = (gx.pb.memory[0xFF43], gx.pb.memory[0xFF42], gx.pos(), gx.r8("wWalkCounter"))
            same = same + 1 if cur == last else 0
            last = cur
            if same >= 3:
                return

    def walk1(d):
        # one tile: GX.step holds the key until the position changes, which at 60 fps (16 frames a tile, the position changes at
        # the END of the tile) can start a second tile in the frame the first ends, in one build and not in the other. Release
        # when the walk has begun instead.
        nb = gx.const("BIT_NO_BATTLES")
        gx.set_bit("wStatusFlags4", nb)
        gx.pb.button_press(d)
        for _ in range(60):
            gx.tick()
            if gx.r8("wWalkCounter"):
                break
        gx.pb.button_release(d)
        settle()
        gx.set_bit("wStatusFlags4", nb, False)

    shot("pallet start")
    for fps60 in (0, 1):
        gx.w8("wOptions3", 1 if fps60 else 0)
        gx.tick(4)
        meter.start()
        for d in "down down right right up up left left".split():
            walk1(d)
            shot(f"pallet {d} {fps60}")
        meter.stop()
        budget[f"walk {fps60}"] = meter.summary()
    gx.w8("wOptions3", 0)
    gx.walk_to(7, 10)
    gx.w8("wSpritePlayerStateData1FacingDirection", gx.const("SPRITE_FACING_UP"))
    gx.tick(10)
    meter.start()
    gx.press("a", after=50)
    shot("sign")
    gx.tick(60)
    meter.stop()
    budget["text box"] = meter.summary()
    gx.press("a", after=30)
    gx.settle(stable=30)
    shot("after sign")
    gx.press("start", after=40)
    shot("start menu")
    gx.press("b", after=40)
    gx.settle(stable=30)
    gx.walk_to(5, 5)  # Red's house door
    gx.settle(stable=60)
    gx.tick(30)
    shot("red's house")
    gx.walk_to(3, 7)
    gx.walk_to(2, 7)
    gx.settle(stable=60)
    gx.tick(30)
    shot("outside again" if gx.cur_map() == 0 else "red's house exit")
    gx.close()
    return shots, budget


mine, bm = session(REPO, "mine")
base, bb = session(BASE, "base")
check("the same number of screens", len(mine) == len(base), (len(mine), len(base)))
skipped = []
for (label, pa, ca, aa, sa), (_, pb, cb, ab, sb) in zip(mine, base):
    if sa != sb:  # the two builds overshoot a held key differently by a frame: compare only screens of the same place
        skipped.append((label, sa, sb))
        continue
    cells = ~(aa | ab)
    npx = sum(int((pa[y * 8:y * 8 + 8, x * 8:x * 8 + 8] != pb[y * 8:y * 8 + 8, x * 8:x * 8 + 8]).any())
              for y in range(18) for x in range(20) if cells[y, x])
    npal = int(((ca != cb) & cells).sum())
    check(f"Kanto {label}: every BG cell the same as before 12.2", npx == 0 and npal == 0, f"{npx} cells differ in pixels, {npal} in palette (position, SCX, SCY: {sa} vs {sb})")
check("every screen was compared (the walks reach the same cells, the indoor ones included)", not skipped, skipped)
for k in bm:
    pm, pb_ = bm[k]["parts_max"], bb[k]["parts_max"]
    for part in pm:
        slack = 40  # 8 M-cycles: the `ld a, [W2_T1Active]` test of each T1-aware part
        check(f"Kanto VBlank {k}: {part} {pm[part]} vs {pb_.get(part)} before (T-cycles)", pm[part] <= pb_.get(part, 0) + slack)
    print("MEASURE", k, json.dumps({"mine": bm[k]["parts_max"], "base": bb[k]["parts_max"]}))
print("RESULT", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
