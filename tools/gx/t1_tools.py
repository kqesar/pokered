"""Test helpers of Lot 12.2 (docs/t1-renderer.md): Crystal's own rendering of a map as the reference, and the screen read
back from VRAM (tile number, VRAM bank, palette number, decoded pixels) as the game left it.

The reference is built from pokecrystal's data, not from the converter's outputs: its metatiles, its 192-tile png, its
palette map and its collision classes, the neighbours' strips placed by the rule both engines share (crystal_import.overworld),
the roof of the map group over tiles $0a-$12. The game's renumbering changes every tile number, so the comparison is on what
a tile *is*: its 8x8 pixels (palette indexes) and its palette number, per cell.
"""
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from crystal_import.crystal import PALETTE_NAMES, ROOF_TILE, Crystal  # noqa: E402
from crystal_import.overworld import build_buffer  # noqa: E402
from crystal_import import t1 as T1  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[2]
W2_T1_ATTR_MAP = 0xD083
W2_T1_ACTIVE = 0xD1EB


class Reference:
    def __init__(self, crystal=None):
        self.crystal = crystal or Crystal("~/wd/pokecrystal", block0_wall=True)
        self._cache = {}

    def anim_ids(self, tileset):
        prog = T1.anim_program(self.crystal, tileset)
        return {a.orig for a in prog[2]} if prog else set()

    def grid(self, map_name):
        """(pixels (rows*32, cols*32), palette numbers (rows*4, cols*4), animated mask (rows*4, cols*4)) of the whole
        block buffer (the map with its 3-block padding), in the current tileset."""
        if map_name in self._cache:
            return self._cache[map_name]
        c = self.crystal
        m = c.map(map_name)
        ts = c.tileset(m.tileset)
        tiles = list(ts.tiles)
        roof = c.roof_of(map_name)
        if roof:
            for i, t in enumerate(c.roof_tiles(roof)):
                tiles[ROOF_TILE + i] = t
        neighbours = [(d, t) for d, t, _ in m.connections]  # (12.4: every map is converted, so every neighbour is in the game)
        buf, _, _ = build_buffer(c, map_name, neighbours)
        anim = self.anim_ids(m.tileset)
        rows, cols = len(buf), len(buf[0])
        pix = np.zeros((rows * 32, cols * 32), dtype=np.uint8)
        pal = np.zeros((rows * 4, cols * 4), dtype=np.uint8)
        animated = np.zeros((rows * 4, cols * 4), dtype=bool)
        for by in range(rows):
            for bx in range(cols):
                for cell, tid in enumerate(ts.metatiles[buf[by][bx]]):
                    ty, tx = by * 4 + cell // 4, bx * 4 + cell % 4
                    i = tid if tid < 0x60 else tid - 0x80 + 0x60
                    px = tiles[i] if i < len(tiles) else tuple([0] * 64)
                    pix[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8] = np.array(px, dtype=np.uint8).reshape(8, 8)
                    pal[ty, tx] = PALETTE_NAMES.index(ts.palmap[i][1]) if i < len(ts.palmap) else 0
                    animated[ty, tx] = tid in anim
        self._cache[map_name] = (pix, pal, animated)
        return self._cache[map_name]

    def cell_class(self, map_name):
        """Crystal's collision class of every cell of the map: {(x, y): COLL_* value} (cells outside: the border)."""
        c = self.crystal
        m = c.map(map_name)
        ts = c.tileset(m.tileset)
        out = {}
        for y in range(2 * m.height):
            for x in range(2 * m.width):
                b = m.block(x // 2, y // 2)
                out[(x, y)] = ts.coll[b][(y % 2) * 2 + (x % 2)]
        return out


class Screen:
    """The BG map and VRAM of a running game."""

    def __init__(self, gx):
        self.gx = gx

    def decode(self, bank, tid):
        base = 0x9000 + tid * 16 if tid < 0x80 else 0x8800 + (tid - 0x80) * 16
        mem = self.gx.pb.memory
        raw = [mem[bank, base + i] for i in range(16)]
        out = []
        for y in range(8):
            lo, hi = raw[y * 2], raw[y * 2 + 1]
            out += [((lo >> (7 - x)) & 1) | (((hi >> (7 - x)) & 1) << 1) for x in range(8)]
        return np.array(out, dtype=np.uint8).reshape(8, 8)

    def bg_base(self):
        return 0x9C00 if self.gx.pb.memory[0xFF40] & 0x08 else 0x9800

    def read_bg(self, base=None, scroll=True):
        """(pixels 144x160, palette 18x20, bank 18x20, tile 18x20) of the 20x18 cells shown from the BG map at `base`."""
        gx = self.gx
        base = base or self.bg_base()
        mem = gx.pb.memory
        sx = mem[0xFF43] // 8 if scroll else 0
        sy = mem[0xFF42] // 8 if scroll else 0
        pix = np.zeros((144, 160), dtype=np.uint8)
        pal = np.zeros((18, 20), dtype=np.uint8)
        bank = np.zeros((18, 20), dtype=np.uint8)
        tile = np.zeros((18, 20), dtype=np.uint16)
        for ty in range(18):
            for tx in range(20):
                a = base + ((sy + ty) % 32) * 32 + (sx + tx) % 32
                tid, attr = mem[0, a], mem[1, a]
                pal[ty, tx], bank[ty, tx], tile[ty, tx] = attr & 7, (attr >> 3) & 1, tid
                pix[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8] = self.decode((attr >> 3) & 1, tid)
        return pix, pal, bank, tile

    def view_origin(self):
        """Top-left tile of the screen in the block buffer (LoadCurrentMapView's rule)."""
        gx = self.gx
        ptr = gx.r8("wCurrentTileBlockMapViewPointer") | gx.r8("wCurrentTileBlockMapViewPointer", 1) << 8
        idx = ptr - gx.addr("wOverworldMap")
        stride = gx.r8("wCurMapWidth") + 6
        return (idx % stride) * 4 + 2 * gx.r8("wXBlockCoord"), (idx // stride) * 4 + 2 * gx.r8("wYBlockCoord")

    def diff(self, ref, map_name, rows=range(18), base=None, scroll=True):
        """(differing pixels, differing palette cells, cells in VRAM bank 1, bad cells) against the reference."""
        rpix_all, rpal_all, ranim = ref.grid(map_name)
        tx0, ty0 = self.view_origin()
        pix, pal, bank, tile = self.read_bg(base, scroll)
        dpx = dpal = 0
        bad = []
        for ty in rows:
            for tx in range(20):
                if ranim[ty0 + ty, tx0 + tx]:
                    if pal[ty, tx] != rpal_all[ty0 + ty, tx0 + tx]:
                        dpal += 1
                        bad.append((tx, ty))
                    continue
                a = pix[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
                b = rpix_all[(ty0 + ty) * 8:(ty0 + ty) * 8 + 8, (tx0 + tx) * 8:(tx0 + tx) * 8 + 8]
                n = int((a != b).sum())
                p = int(pal[ty, tx] != rpal_all[ty0 + ty, tx0 + tx])
                dpx += n
                dpal += p
                if n or p:
                    bad.append((tx, ty))
        return dpx, dpal, int(bank.sum()), bad


def reference_image(ref, map_name, origin, scale=1):
    """Crystal's colours (its environment's day rows, the roof pair of the map group) on the reference window at `origin`."""
    from PIL import Image
    c = ref.crystal
    m = c.map(map_name)
    rows = c.bg_palettes(m.environment, "day")
    pal = [list(rows[n]) for n in PALETTE_NAMES]
    roof = c.roof_of(map_name)
    if roof:
        day, _ = c.roof_colors(f"group {m.group}")
        pal[6] = [pal[6][0], day[0], day[1], pal[6][3]]
    pix, pals, _ = ref.grid(map_name)
    tx, ty = origin
    win = pix[ty * 8:ty * 8 + 144, tx * 8:tx * 8 + 160]
    wp = pals[ty:ty + 18, tx:tx + 20]
    lut = np.array([[[min(255, v * 8 + v // 4) for v in col] for col in p] for p in pal], dtype=np.uint8)
    out = lut[np.repeat(np.repeat(wp, 8, axis=0), 8, axis=1), win]
    if scale != 1:
        out = np.repeat(np.repeat(out, scale, axis=0), scale, axis=1)
    return Image.fromarray(out)
