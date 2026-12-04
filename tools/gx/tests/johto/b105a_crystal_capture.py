"""Lot 10.5a (optional, needs a built pokecrystal): the reference renderer against REAL Crystal.

Builds nothing: point $CRYSTAL_ROM_DIR at a directory with `pokecrystal.gbc` and `pokecrystal.sym` made from a copy of
~/wd/pokecrystal (`make crystal` in a copy under /var/tmp, never in the clone; the build must match roms.sha1). The test
boots the ROM in PyBoy, mashes through the intro, then teleports to known spots, reads the BG layer back from VRAM (tile
map, attributes, tile data, palette RAM) and compares it with crystal_import.render.crystal_grid /
reference_palettes, window found by search, nothing assumed about the scroll:
  - pixel colour indexes and palette numbers of every cell equal, except cells showing the animated tiles $03 / $14
  - no flip bit and no priority bit anywhere (the converter ignores both)
  - palette RAM equals the environment rows of bg_tiles.pal (and the roof pair), for the time of day shown
It guards the converter's inputs, which the in-game test shares with it (build_buffer, baked_tiles). Run it again when
a map or tileset is added (12.4). Skips without $CRYSTAL_ROM_DIR."""
import os
import pathlib
import sys
import tempfile
import warnings

import numpy as np

warnings.filterwarnings("ignore")
REPO = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "tools/gx"))
from crystal_import.crystal import Crystal, PALETTE_NAMES  # noqa: E402
from crystal_import.jobs import JOBS  # noqa: E402
from crystal_import.render import crystal_grid, reference_palettes  # noqa: E402

ROM_DIR = os.environ.get("CRYSTAL_ROM_DIR")
CRYSTAL = pathlib.Path(os.environ.get("CRYSTAL_DIR", "~/wd/pokecrystal")).expanduser()
if not ROM_DIR or not (pathlib.Path(ROM_DIR) / "pokecrystal.gbc").exists() or not CRYSTAL.exists():
    print("SKIP: set CRYSTAL_ROM_DIR to a directory with a built pokecrystal.gbc + .sym")
    sys.exit(0)
from pyboy import PyBoy  # noqa: E402

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


work = pathlib.Path(tempfile.mkdtemp(prefix="b105a_cap_", dir=os.environ.get("GX_WORKDIR")))
rom = work / "pokecrystal.gbc"
rom.write_bytes((pathlib.Path(ROM_DIR) / "pokecrystal.gbc").read_bytes())
sym = {}
for line in (pathlib.Path(ROM_DIR) / "pokecrystal.sym").read_text().splitlines():
    p = line.split()
    if len(p) == 2 and ":" in p[0]:
        b, a = p[0].split(":")
        sym[p[1]] = int(a, 16)
pb = PyBoy(str(rom), window="null", sound_emulated=False)
pb.set_emulation_speed(0)
A = sym.__getitem__


def r(n):
    return pb.memory[A(n)]


def w(n, v):
    pb.memory[A(n)] = v


def decode(raw):
    out = []
    for y in range(8):
        lo, hi = raw[2 * y], raw[2 * y + 1]
        out += [((lo >> (7 - x)) & 1) | (((hi >> (7 - x)) & 1) << 1) for x in range(8)]
    return np.array(out, dtype=np.uint8).reshape(8, 8)


# boot to the player's room, as a new game
for f in range(60 * 60 * 3):
    if f % 12 == 0:
        pb.button("a", 3)
    pb.tick()
    if f > 1200 and f % 60 == 0 and r("wMapGroup") == 24 and r("wMapNumber") in (6, 7) and r("wMapStatus") == 2 \
            and r("wScriptRunning") == 0:
        break
check("booted into the new game", r("wMapGroup") == 24)


def grab():
    lcdc = pb.memory[0xFF40]
    base = 0x9C00 if lcdc & 0x08 else 0x9800
    scx, scy = pb.memory[0xFF43], pb.memory[0xFF42]
    pix = np.zeros((144, 160), np.uint8)
    pal = np.zeros((18, 20), np.uint8)
    attrs = np.zeros((18, 20), np.uint8)
    ids = np.zeros((18, 20), np.uint8)
    for ty in range(18):
        for tx in range(20):
            mx, my = ((scx >> 3) + tx) & 31, ((scy >> 3) + ty) & 31
            t, a = pb.memory[0, base + my * 32 + mx], pb.memory[1, base + my * 32 + mx]
            addr = (0x8000 + t * 16) if lcdc & 0x10 else (0x9000 + t * 16 if t < 0x80 else 0x8800 + (t - 0x80) * 16)
            pix[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8] = decode([pb.memory[(a >> 3) & 1, addr + i] for i in range(16)])
            pal[ty, tx], attrs[ty, tx], ids[ty, tx] = a & 7, a, t
    pals = []
    for p in range(8):
        cols = []
        for c in range(4):
            v = pb.memory[5, A("wBGPals2") + p * 8 + c * 2] | pb.memory[5, A("wBGPals2") + p * 8 + c * 2 + 1] << 8
            cols.append((v & 31, (v >> 5) & 31, (v >> 10) & 31))
        pals.append(cols)
    return pix, pal, attrs, ids, pals


def text_free():
    lcdc = pb.memory[0xFF40]
    base = 0x9C00 if lcdc & 0x08 else 0x9800
    scy, scx = pb.memory[0xFF42], pb.memory[0xFF43]
    return not any(0x79 <= pb.memory[0, base + (((scy >> 3) + ty) & 31) * 32 + (((scx >> 3) + tx) & 31)] <= 0x7F
                   for ty in range(12, 18) for tx in range(20))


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
        if f > 300 and f % 30 == 0 and r("wScriptRunning") == 0 and r("wMapStatus") == 2 \
                and pb.memory[0xFF4A] >= 0x90 and text_free():
            break
    for _ in range(60):
        pb.tick()


def best_window(ref, pix):
    H, W = ref.pixels.shape
    best = None
    for ty in range(H // 8 - 17):
        for tx in range(W // 8 - 19):
            d = int((ref.pixels[ty * 8:ty * 8 + 144, tx * 8:tx * 8 + 160] != pix).sum())
            if best is None or d < best[0]:
                best = (d, tx, ty)
    return best


crystal = Crystal(CRYSTAL)
jobs = {j.name: j for j in JOBS}
CASES = [  # job, map, map group, number, player spots
    ("johto_newbark", "NewBarkTown", 24, 4, [(17, 4), (17, 13), (1, 8), (9, 9)]),
    ("lab_elm", "ElmsLab", 24, 5, [(4, 6), (4, 9), (2, 4)]),
    ("house_players_1f", "PlayersHouse1F", 24, 6, [(5, 3)]),
    ("room_players_2f", "PlayersHouse2F", 24, 7, [(3, 3)]),
]
ANIMATED = (0x03, 0x14)
TIMES = ("morn", "day", "nite", "dark")
for job_name, map_name, group, num, spots in CASES:
    job = jobs[job_name]
    ref = crystal_grid(crystal, job, map_name)
    for x, y in spots:
        warp(group, num, x, y)
        pix, pal, attrs, ids, pals = grab()
        d, tx, ty = best_window(ref, pix)
        keep = ~np.isin(np.kron(ids, np.ones((8, 8), np.uint8)), ANIMATED)
        ref_win = ref.pixels[ty * 8:ty * 8 + 144, tx * 8:tx * 8 + 160]
        dpx = int(((ref_win != pix) & keep).sum())
        dpal = int((ref.pal[ty:ty + 18, tx:tx + 20] != pal).sum())
        check(f"{map_name} at ({x},{y}): real Crystal = reference render (window {tx},{ty}; animated tiles aside)",
              dpx == 0 and dpal == 0, f"{dpx} px, {dpal} palette cells")
        check(f"{map_name} at ({x},{y}): no flip and no priority bit", not (attrs & 0xE0).any(),
              int(((attrs & 0xE0) != 0).sum()))
        want = reference_palettes(crystal, job, map_name, TIMES[r("wTimeOfDayPal") & 3])
        used = sorted(set(int(v) for v in np.unique(pal)))
        bad = [(PALETTE_NAMES[p], k) for p in used for k in range(4) if pals[p][k] != want[p][k]]
        check(f"{map_name} at ({x},{y}): palette RAM = environment rows {TIMES[r('wTimeOfDayPal') & 3]} "
              f"(env {r('wEnvironment')})", not bad, bad)
pb.stop(save=False)
print("RESULT", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
