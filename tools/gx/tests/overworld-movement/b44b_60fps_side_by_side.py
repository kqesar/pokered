"""B4.4: 30 fps and 60 fps overworld side by side (video at 60 fps, no sound). Two
emulators get the same inputs on the same frames: OVERWORLD FPS 30 on the left,
60 on the right. Walking, running (B), bike, bike + B, along a Pallet Town
corridor. Both players must stand on the same cell after each run (same speed).
GX_VIDEO=0: the runs and checks without the video."""
import os
import shutil
import subprocess
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from PIL import Image
from harness import GX

left, right = GX("b44b_60fps_30"), GX("b44b_60fps_60")
pair = (left, right)
for gx, fps in ((left, 0), (right, 1)):
    gx.boot_debug()
    gx.encounters = False
    gx.w8("wOptions3", fps)
ok = True
video = os.environ.get("GX_VIDEO", "1") != "0"
out = left.out_dir / "b44b_60fps_side_by_side.mp4"
SCALE = 3
ff = None
if video:
    ff = subprocess.Popen(
        ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{330 * SCALE}x{160 * SCALE}", "-r", "60", "-i", "-", "-c:v", "libx264",
         "-pix_fmt", "yuv420p", "-crf", "18", str(left.work / "side.mp4")], stdin=subprocess.PIPE)


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def frame():
    img = Image.new("RGB", (330, 160), (16, 16, 24))
    img.paste(left._frame_image(), (0, 0))
    img.paste(right._frame_image(), (170, 0))
    ff.stdin.write(img.resize((330 * SCALE, 160 * SCALE), Image.NEAREST).tobytes())


def tick(n=1):
    for _ in range(n):
        for gx in pair:
            gx.pb.tick(1, True)
        if ff:
            frame()


def hold(buttons, frames):
    for gx in pair:
        for b in buttons:
            gx.pb.button_press(b)
    tick(frames)
    for gx in pair:
        for b in buttons:
            gx.pb.button_release(b)


def caption(text):
    left.caption = f"30 FPS  {text}"
    right.caption = f"60 FPS  {text}"


# a corridor both players can walk (same map, same start)
grid = left._walk_grid()
best = max(((n, c) for c in grid for n in [next(i for i in range(40) if not grid.get((c[0] + i, c[1])))]),
           key=lambda t: t[0])
length, (cx, cy) = best
for gx in pair:
    # walk_to steps one tile per button press: at 60 fps a press overshoots by a tile (docs/overworld-60fps), which once
    # walked the 60 fps player through the door of its house; both get to the start cell at 30 fps, then the option is set
    gx.w8("wOptions3", 0)
    gx.walk_to(cx, cy)
    gx.settle(stable=20)
for gx, fps in ((left, 0), (right, 1)):
    gx.w8("wOptions3", fps)
caption("Walk")
tick(30)
runs = (("Walk", [], "right", 16), ("Run (hold B)", ["b"], "left", 8))
bike_runs = (("Bike", [], "right", 8), ("Bike + B", ["b"], "left", 4))
steps = min(length - 2, 12)
for name, buttons, direction, fps in runs:
    caption(name)
    hold([direction] + buttons, fps * steps)
    tick(40)
    check(f"{name}: same cell", left.pos() == right.pos(), f"{left.pos()} / {right.pos()}")
caption("Bike")
hold(["select"], 4)
tick(60)
for name, buttons, direction, fps in bike_runs:
    caption(name)
    hold([direction] + buttons, fps * steps)
    tick(40)
    check(f"{name}: same cell", left.pos() == right.pos(), f"{left.pos()} / {right.pos()}")
hold(["select"], 4)
tick(60)

if ff:
    ff.stdin.close()
    ff.wait()
    shutil.move(left.work / "side.mp4", out)
    print("video:", out)
for gx in pair:
    gx.close()
print("ALL OK" if ok else "FAILURES")
