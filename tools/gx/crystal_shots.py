"""Captures real Crystal's screen at map spots in the morning, day and night (10.6b contact sheet, optional).

usage: crystal_shots.py out_dir name:group:num:x:y ...     -> out_dir/<name>_{morn,day,nite}.png (160x144)
$CRYSTAL_DIR: a throw-away BUILT copy of ~/wd/pokecrystal (`make crystal` there, never in the clone), default /var/tmp/gx/crystal.
Boots the ROM as a new game, teleports like tests/johto/b105a_crystal_capture.py, sets the MBC3 clock (Crystal's time of day is the
cartridge's plus the offset the new game left: measured first) and lets the palette fade finish."""
import sys, pathlib, warnings
warnings.filterwarnings("ignore")
from pyboy import PyBoy
from PIL import Image

import os
ROMDIR = pathlib.Path(os.environ.get("CRYSTAL_DIR", "/var/tmp/gx/crystal"))
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
sym = {}
for line in (ROMDIR / "pokecrystal.sym").read_text().splitlines():
    p = line.split()
    if len(p) == 2 and ":" in p[0]:
        b, a = p[0].split(":")
        sym[p[1]] = int(a, 16)
pb = PyBoy(str(ROMDIR / "pokecrystal.gbc"), window="null", sound_emulated=False)
pb.set_emulation_speed(0)
A = sym.__getitem__
r = lambda n: pb.memory[A(n)]
w = lambda n, v: pb.memory.__setitem__(A(n), v)


def rtc_write(day, hours, minutes):
    mem = pb.memory
    mem[0x0000] = 0x0A
    for reg, val in zip((0x0C, 0x08, 0x09, 0x0A, 0x0B, 0x0C), (0x40, 0, minutes, hours, day, 0)):
        mem[0x4000] = reg
        mem[0xA000] = val
    mem[0x0000] = 0


def text_free():
    lcdc = pb.memory[0xFF40]
    base = 0x9C00 if lcdc & 0x08 else 0x9800
    scy, scx = pb.memory[0xFF42], pb.memory[0xFF43]
    return not any(0x79 <= pb.memory[0, base + (((scy >> 3) + ty) & 31) * 32 + (((scx >> 3) + tx) & 31)] <= 0x7F
                   for ty in range(12, 18) for tx in range(20))


for f in range(60 * 60 * 3):
    if f % 12 == 0:
        pb.button("a", 3)
    pb.tick()
    if f > 1200 and f % 60 == 0 and r("wMapGroup") == 24 and r("wMapNumber") in (6, 7) and r("wMapStatus") == 2 and r("wScriptRunning") == 0:
        break
print("booted", r("wMapGroup"), r("wMapNumber"))


def warp(group, num, x, y):
    w("wDefaultSpawnpoint", 0xFF)
    w("wMapGroup", group)
    w("wMapNumber", num)
    w("wXCoord", x)
    w("wYCoord", y)
    pb.memory[A("hMapEntryMethod")] = 0xF1
    w("wMapStatus", 1)
    for _ in range(240):
        pb.tick()
    for f in range(6000):
        if f % 10 == 0:
            pb.button("b" if (f // 10) % 7 == 0 else "a", 3)
        pb.tick()
        if f > 300 and f % 30 == 0 and r("wScriptRunning") == 0 and r("wMapStatus") == 2 and pb.memory[0xFF4A] >= 0x90 and text_free():
            break
    for _ in range(60):
        pb.tick()


rtc_write(0, 12, 30)
for _ in range(120):
    pb.tick()
OFF = (r("hHours") - 12) % 24
print("clock offset", OFF)
for spec in sys.argv[2:]:
    parts = spec.split(":")
    name, group, num, x, y = parts[0], *map(int, parts[1:5])
    hours = [7, 12, 22]
    for h in hours:
        rtc_write(0, (h - OFF) % 24, 30)
        warp(group, num, x, y)
        for _ in range(300):
            pb.tick()
        img = pb.screen.image.convert("RGB").copy()
        label = {7: "morn", 12: "day", 22: "nite"}.get(h, str(h))
        img.save(out / f"{name}_{label}.png")
        print(name, label, "tod", r("wTimeOfDay"), "pal", r("wTimeOfDayPal") & 3)
pb.stop(save=False)
