"""Two independent renderers of a map's block buffer, to compare tile for tile.

  crystal_grid   straight from pokecrystal's data (its metatiles, 192-tile png, palette map, roof): the reference
  converted_grid straight from the committed outputs (png, .bst, .blk, edge files, palmap asm): what the game loads

Both return a Grid: `pixels` (rows*32, cols*32) palette indexes 0-3 and `pal` (rows*4, cols*4) palette numbers 0-7
in Crystal's order (GRAY RED GREEN WATER YELLOW BROWN ROOF TEXT, GX's order too). "Palette mapping aside" means
comparing these numbers, not the colours.
"""
import json
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image

from .crystal import BORDER, PALETTE_NAMES, png_tiles
from .overworld import build_buffer
from .subset import baked_tiles


@dataclass
class Grid:
    pixels: np.ndarray
    pal: np.ndarray

    def rgb(self, palettes, scale=1):
        """palettes: 8 lists of 4 (r, g, b) in 0-31 (RGB555 channels)."""
        lut = np.array([[[min(255, c * 8 + c // 4) for c in col] for col in pal] for pal in palettes], dtype=np.uint8)
        pal_px = np.repeat(np.repeat(self.pal, 8, axis=0), 8, axis=1)
        out = lut[pal_px, self.pixels]
        if scale != 1:
            out = np.repeat(np.repeat(out, scale, axis=0), scale, axis=1)
        return Image.fromarray(out)


def _draw(tiles_px, pal_of_tile, blocks, grid_ids):
    """tiles_px[i]: 64 indexes, pal_of_tile[i]: palette number, blocks[b]: 16 tile ids, grid_ids[y][x]: block ids."""
    rows, cols = len(grid_ids), len(grid_ids[0])
    pixels = np.zeros((rows * 32, cols * 32), dtype=np.uint8)
    pal = np.zeros((rows * 4, cols * 4), dtype=np.uint8)
    for by in range(rows):
        for bx in range(cols):
            for cell, tid in enumerate(blocks[grid_ids[by][bx]]):
                ty, tx = by * 4 + cell // 4, bx * 4 + cell % 4
                pixels[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8] = np.array(tiles_px[tid], dtype=np.uint8).reshape(8, 8)
                pal[ty, tx] = pal_of_tile[tid]
    return Grid(pixels, pal)


def crystal_grid(crystal, job, map_name, runtime=True):
    """The reference: Crystal's own data, with the neighbours the job lists. runtime=True applies the blocks the
    job's scripts write (decorations), as Crystal's live block map shows them."""
    ts = crystal.tileset(job.tileset)
    tiles = baked_tiles(crystal, job)
    neighbours = dict(job.maps)[map_name]
    buf, _, _ = build_buffer(crystal, map_name, neighbours)
    if runtime:
        for n, bx, by, block in job.scripted:
            if n == map_name:
                buf[by + BORDER][bx + BORDER] = block
    tiles_px = {i: tiles[i] for i in range(len(tiles))}
    pal_of = {i: PALETTE_NAMES.index(ts.palmap[i][1]) for i in range(len(tiles))}
    blocks = {b: tuple(ts.tile_index(t) for t in ts.metatiles[b]) for row in buf for b in row}
    return _draw(tiles_px, pal_of, blocks, buf)


def load_png_tiles(path):
    return png_tiles(Image.open(path).convert("L"))


def load_palmap(path):
    names = []
    for line in Path(path).read_text().splitlines():
        m = re.match(r"\s*tilepal 0, (.+)$", line)
        if m:
            names += [p.strip() for p in m.group(1).split(",")]
    return [PALETTE_NAMES.index(n) for n in names]


def reference_palettes(crystal, job, map_name, time="day"):
    """The 8 palettes (4 RGB 0-31 colours) Crystal shows for the map: its environment's rows, and for a map group with
    a roof the roof pair in colours 1-2 of ROOF (what LoadMapPals + LoadMapGroupRoofPalette write)."""
    rows = crystal.bg_palettes(crystal.map(map_name).environment, time)
    pl = [list(rows[n]) for n in PALETTE_NAMES]
    if job.roof_group:
        day, nite = crystal.roof_colors(job.roof_group)
        pair = {"morn": day, "day": day, "nite": nite, "dark": nite}[time]
        pl[6] = [pl[6][0], pair[0], pair[1], pl[6][3]]
    return pl


def converted_buffer(manifest_map, maps_dir, runtime=True):
    """Block-id buffer of a converted map, placed with the same rule pokered uses (3-block padding)."""
    maps_dir = Path(maps_dir)
    w, h = manifest_map["width"], manifest_map["height"]
    data = (maps_dir / manifest_map["name"]).read_bytes() if "name" in manifest_map else None
    buf = [[manifest_map["border_block"]] * (w + 2 * BORDER) for _ in range(h + 2 * BORDER)]
    for y in range(h):
        for x in range(w):
            buf[y + BORDER][x + BORDER] = data[y * w + x]
    for e in manifest_map["edges"]:
        raw = (maps_dir / e["file"]).read_bytes()
        rows, cols = e["rows"], e["columns"]
        grid = [list(raw[r * cols:(r + 1) * cols]) for r in range(rows)]
        offset = e.get("offset", 0)
        tgt = max(offset + BORDER, 0)
        if e["direction"] in ("west", "east"):
            for i in range(rows):
                for k in range(BORDER):
                    if tgt + i < h + 2 * BORDER:
                        dx = k if e["direction"] == "west" else w + BORDER + k
                        buf[tgt + i][dx] = grid[i][k]
        else:
            for k in range(rows):
                for i in range(cols):
                    if tgt + i < w + 2 * BORDER:
                        dy = k if e["direction"] == "north" else h + BORDER + k
                        buf[dy][tgt + i] = grid[k][i]
    if runtime:
        for sc in manifest_map.get("scripted", []):
            buf[sc["y"] + BORDER][sc["x"] + BORDER] = sc["block"]
    return buf


def converted_grid(out_dir, subset_name, map_name, runtime=True):
    out = Path(out_dir)
    manifest = json.loads((out / "maps/johto/manifest.json").read_text())
    sub = manifest["subsets"][subset_name]
    gfx = out / "gfx/tilesets/johto"
    tiles = load_png_tiles(gfx / f"{subset_name}.png")
    pal = load_palmap(gfx / f"{subset_name}_palmap.asm")
    bst = (gfx / f"{subset_name}.bst").read_bytes()
    blocks = {i: tuple(bst[i * 16:(i + 1) * 16]) for i in range(len(bst) // 16)}
    m = dict(sub["maps"][map_name], name=f"{map_name}.blk")
    buf = converted_buffer(m, out / "maps/johto", runtime)
    tiles_px = {i: tiles[i] for i in range(len(tiles))}
    pal_of = {i: (pal[i] if i < len(pal) else 0) for i in range(len(tiles))}
    return _draw(tiles_px, pal_of, blocks, buf)


def compare(a, b):
    """(differing pixels, differing palette cells) of two grids."""
    return int((a.pixels != b.pixels).sum()), int((a.pal != b.pal).sum())
