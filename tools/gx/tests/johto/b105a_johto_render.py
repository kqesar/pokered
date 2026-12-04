"""Lot 10.5a: the converted Johto maps rendered by the GAME against a Crystal reference, tile for tile.

No ROM change: the debug ROM boots into Pallet Town, then the test loads a converted subset the way 10.5b's region
code will: the .2bpp tiles into VRAM, the blockset and the (width + 6) x (height + 6) block buffer into WRAM, the
per-tile palette map into WRAM bank 2, and runs the game's own LoadCurrentMapView (blocks -> tile map) and
SetPal_Overworld (palettes). The screen's tile map, tile data and attributes are then read back from VRAM and compared
with a renderer that reads pokecrystal's own files (crystal_import.render.crystal_grid):
  - pixel indexes (the 2-bit colour numbers) equal on all 160x144 pixels of every view,
  - palette numbers equal on all 20x18 cells (palette mapping aside: the colours are GX's, not Crystal's).
Contact sheets (game | Crystal | difference) go to ~/Images/pokemon-gx-tests/johto/.

Needs the read-only clone ~/wd/pokecrystal ($CRYSTAL_DIR): without it the test says so and skips."""
import json
import os
import subprocess
import sys
import pathlib
import tempfile

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO  # noqa: E402
from crystal_import.crystal import Crystal, PALETTE_NAMES  # noqa: E402
from crystal_import.jobs import JOBS  # noqa: E402
from crystal_import.render import converted_buffer, crystal_grid, load_palmap, reference_palettes  # noqa: E402

CRYSTAL = pathlib.Path(os.environ.get("CRYSTAL_DIR", "~/wd/pokecrystal")).expanduser()
if not (CRYSTAL / "maps/NewBarkTown.blk").exists():
    print(f"SKIP: no pokecrystal clone at {CRYSTAL}")
    sys.exit(0)

ok = True


def w16le(name, val):
    """gx.w16 is big-endian (for the game's big-endian fields); Z80 pointers are little-endian."""
    a = gx.addr(name)
    gx.set_mem(a, val & 0xFF)
    gx.set_mem(a + 1, val >> 8)


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


crystal = Crystal(CRYSTAL)
manifest = json.loads((REPO / "maps/johto/manifest.json").read_text())
work = pathlib.Path(tempfile.mkdtemp(prefix="b105a_", dir=os.environ.get("GX_WORKDIR")))


def build_2bpp(name):
    """The Makefile rule of gfx/tilesets/%.2bpp: rgbgfx, then tools/gfx --trim-whitespace."""
    out = work / f"{name}.2bpp"
    subprocess.run(["rgbgfx", "--colors", "dmg", "-o", str(out), str(REPO / f"gfx/tilesets/johto/{name}.png")],
                   check=True)
    subprocess.run([str(REPO / "tools/gfx"), "--trim-whitespace", "-o", str(out), str(out)], check=True)
    return out.read_bytes()


def decode_tile(raw):
    px = []
    for y in range(8):
        lo, hi = raw[y * 2], raw[y * 2 + 1]
        px += [((lo >> (7 - x)) & 1) | (((hi >> (7 - x)) & 1) << 1) for x in range(8)]
    return px


gx = GX("b105a_johto_render", feature="johto")
gx.boot_debug()
gx.set_rtc(1, 12, 0)  # noon: no dusk tint on the sheet
gx.tick(30)
gx.encounters = False
C = gx.const

BLOCKSET_AT = gx.addr("wOverworldMap") + 700  # inside wOverworldMap (1300 bytes), clear of the block buffer


def load_subset(sub_name, map_name, palset_const):
    """Put the converted subset in the game's memory; returns the block buffer (rows of ids)."""
    sub = manifest["subsets"][sub_name]
    m = dict(sub["maps"][map_name], name=f"{map_name}.blk")
    buf = converted_buffer(m, REPO / "maps/johto")
    w, h = m["width"], m["height"]
    pb = gx.pb
    gx.w8("hTileAnimations", 0)
    gx.w8("wCurMapTileset", C(palset_const))
    gx.w8("wCurMapWidth", w)
    gx.w8("wCurMapHeight", h)
    gx.w8("wTilesetBank", 1)
    w16le("wTilesetBlocksPtr", BLOCKSET_AT)
    bst = (REPO / f"gfx/tilesets/johto/{sub_name}.bst").read_bytes()
    for i, v in enumerate(bst):
        gx.set_mem(BLOCKSET_AT + i, v)
    for y, row in enumerate(buf):
        for x, v in enumerate(row):
            gx.set_mem(gx.addr("wOverworldMap") + y * (w + 6) + x, v)
    raw = build_2bpp(sub_name)
    for i, v in enumerate(raw):
        pb.memory[0, 0x9000 + i] = v
    # palettes of the tileset (GX's own colours), then the converted per-tile palette map
    gx.call("SetPal_Overworld")
    pal = load_palmap(REPO / f"gfx/tilesets/johto/{sub_name}_palmap.asm")
    for i, v in enumerate(pal):
        pb.memory[2, 0xD200 + i] = v
    for i in range(len(pal), 0x100):
        pb.memory[2, 0xD200 + i] = 7
    return buf, raw


def roof_colors(job):
    day = crystal.roof_colors(job.roof_group)[0]
    return [(r | g << 5 | b << 10) for r, g, b in day]


def view_at(tx, ty, w, h, hide_sprites=True):
    """Draw the 20x18-tile view whose top-left tile is (tx, ty) of the block buffer."""
    bx, by = tx // 4, ty // 4
    gx.w8("wXBlockCoord", (tx % 4) // 2)
    gx.w8("wYBlockCoord", (ty % 4) // 2)
    w16le("wCurrentTileBlockMapViewPointer", gx.addr("wOverworldMap") + by * (w + 6) + bx)
    gx.call("LoadCurrentMapView")
    gx.w8("hAutoBGTransferEnabled", 1)  # the VBlank copies the tile map and its attributes in thirds
    gx.pb.memory[2, 0xD788] = 1  # W2_ForceBGPUpdate
    gx.tick(12)
    if hide_sprites:
        gx.pb.memory[0xFF40] = gx.pb.memory[0xFF40] & ~0x02  # LCDC: objects off


def read_screen(raw_tiles):
    """(pixels 144x160, palette numbers 18x20) from VRAM: tile map, tile data and attributes."""
    pb = gx.pb
    # the VBlank copy fills the BG map at hAutoBGTransferDest (the game flips LCDC bit 3 itself when it is done)
    map_base = gx.mem(gx.addr("hAutoBGTransferDest") + 1) << 8
    pb.memory[0xFF40] = (pb.memory[0xFF40] & ~0x08) | (0x08 if map_base == 0x9C00 else 0)
    pix = np.zeros((144, 160), dtype=np.uint8)
    pal = np.zeros((18, 20), dtype=np.uint8)
    for ty in range(18):
        for tx in range(20):
            tid = pb.memory[0, map_base + ty * 32 + tx]
            attr = pb.memory[1, map_base + ty * 32 + tx]
            pal[ty, tx] = attr & 7
            base = 0x9000 + tid * 16 if tid < 0x80 else 0x8800 + (tid - 0x80) * 16
            tile = decode_tile([pb.memory[0, base + i] for i in range(16)])
            pix[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8] = np.array(tile, dtype=np.uint8).reshape(8, 8)
    return pix, pal


def screen_image():
    return gx.pb.screen.image.convert("RGB")


def crystal_rgb(grid, job, map_name, tx, ty):
    """The Crystal reference of the same window, in Crystal's own day colours for the map's environment."""
    win = type(grid)(grid.pixels[ty * 8:ty * 8 + 144, tx * 8:tx * 8 + 160],
                     grid.pal[ty:ty + 18, tx:tx + 20])
    return win.rgb(reference_palettes(crystal, job, map_name))


def palette_ram():
    """W2_BgPaletteData: 8 palettes of 4 RGB555 colours, as 0-31 triples."""
    pals = []
    for p in range(8):
        cols = []
        for c in range(4):
            v = gx.pb.memory[2, 0xD000 + p * 8 + c * 2] | gx.pb.memory[2, 0xD000 + p * 8 + c * 2 + 1] << 8
            cols.append((v & 31, (v >> 5) & 31, (v >> 10) & 31))
        pals.append(cols)
    return pals


# Where GX's palette set and Crystal's environment rows differ, for the palettes the subset's tiles use: (palette,
# colour index). A palette-mapping decision for 10.6 (docs/crystal-import.md "Palette mapping"): colour 0 of the
# indoor GREEN and BROWN is a lighter white in GX, so Johto interiors look lighter than in Crystal.
EXPECTED_PALETTE_DIFFS = {
    "johto_newbark": [],
    "lab_elm": [("BROWN", 0)],
    "house_players_1f": [("BROWN", 0)],
    "room_players_2f": [("BROWN", 0)],
}
# All eight palettes, used or not: GREEN colour 0 differs too (no converted indoor tile uses GREEN today), and
# TEXT / slot 7 is GX's text box or the PC ball palette, never Crystal's.
EXPECTED_ALL_DIFFS = {
    "johto_newbark": [("TEXT", 0), ("TEXT", 1), ("TEXT", 2)],
    "lab_elm": [("BROWN", 0), ("GREEN", 0), ("TEXT", 0), ("TEXT", 1), ("TEXT", 2)],
    "house_players_1f": [("BROWN", 0), ("GREEN", 0), ("TEXT", 0), ("TEXT", 1), ("TEXT", 2)],
    "room_players_2f": [("BROWN", 0), ("GREEN", 0), ("TEXT", 0), ("TEXT", 1), ("TEXT", 2)],
}

jobs = {j.name: j for j in JOBS}
CASES = [  # (job, map, GX tileset to take the colours from, views (tile x, tile y) in the block buffer)
    # the map starts at tile (12, 12) of its buffer: views cover the strip, the whole town and the east border
    ("johto_newbark", "NewBarkTown", "OVERWORLD", [(0, 14), (12, 12), (32, 12), (12, 30), (32, 30), (44, 20)]),
    ("lab_elm", "ElmsLab", "LAB", [(12, 12), (12, 18)]),
    ("house_players_1f", "PlayersHouse1F", "HOUSE", [(10, 10)]),
    ("room_players_2f", "PlayersHouse2F", "REDS_HOUSE_2", [(10, 10)]),
]
rows = []
for sub_name, map_name, palset, views in CASES:
    job = jobs[sub_name]
    w, h = manifest["subsets"][sub_name]["maps"][map_name]["width"], manifest["subsets"][sub_name]["maps"][map_name]["height"]
    ref = crystal_grid(crystal, job, map_name)  # runtime layout: with the blocks the scripts write
    buf, raw = load_subset(sub_name, map_name, palset)
    if job.roof_group:  # the roof colours of the map group, as the future per-map roof palette will load them
        for i, v in enumerate(roof_colors(job)):
            gx.pb.memory[2, 0xD000 + 0x32 + 2 * i] = v & 0xFF
            gx.pb.memory[2, 0xD000 + 0x32 + 2 * i + 1] = v >> 8
    # palette RAM: the set the manifest names, against Crystal's rows for the map's environment
    ram, want = palette_ram(), reference_palettes(crystal, job, map_name)
    pal_nums = load_palmap(REPO / f"gfx/tilesets/johto/{sub_name}_palmap.asm")[:manifest["subsets"][sub_name]["tiles"]]
    diffs = sorted((PALETTE_NAMES[p], k) for p in set(pal_nums) for k in range(4) if ram[p][k] != want[p][k])
    all_diffs = sorted((PALETTE_NAMES[p], k) for p in range(8) for k in range(4) if ram[p][k] != want[p][k])
    print("     palette differences (used / all):", diffs, all_diffs)
    check(f"{map_name}: palette RAM ({palset}) vs Crystal {crystal.map(map_name).environment} rows: only the documented "
          f"differences", diffs == EXPECTED_PALETTE_DIFFS[sub_name], diffs)
    check(f"{map_name}: all 8 palettes, documented differences", all_diffs == sorted(EXPECTED_ALL_DIFFS[sub_name]), all_diffs)
    bad_px = bad_pal = cells = 0
    for tx, ty in views:
        tx = min(tx, (w + 6) * 4 - 20)
        ty = min(ty, (h + 6) * 4 - 18)
        view_at(tx, ty, w, h)
        pix, pal = read_screen(raw)
        gx.tick(3)  # a frame with the map just read on screen
        ref_pix = ref.pixels[ty * 8:ty * 8 + 144, tx * 8:tx * 8 + 160]
        ref_pal = ref.pal[ty:ty + 18, tx:tx + 20]
        dpx = int((pix != ref_pix).sum())
        dpal = int((pal != ref_pal).sum())
        bad_px += dpx
        bad_pal += dpal
        cells += 1
        game = screen_image()
        ref_img = crystal_rgb(ref, job, map_name, tx, ty)
        diff = Image.fromarray(np.where((pix != ref_pix)[..., None], np.array([255, 0, 0], np.uint8),
                                        np.array([32, 32, 32], np.uint8)).astype(np.uint8))
        rows.append((f"{map_name} ({tx},{ty})", game, ref_img, diff, dpx, dpal))
        print(f"     {map_name} view ({tx},{ty}): {dpx} differing pixels, {dpal} differing palette cells")
    check(f"{map_name}: game = Crystal, tile for tile ({cells} views)", bad_px == 0 and bad_pal == 0,
          f"{bad_px} pixels, {bad_pal} palette cells differ")

# contact sheet: one row per view, game | Crystal | difference, x2
S = 2
panels = 3 if any(r[4] for r in rows) else 2  # the difference panel only when something differs
sheet = Image.new("RGB", (panels * (160 * S + 8) + 4, len(rows) * (144 * S + 14) + 4), (24, 24, 32))
d = ImageDraw.Draw(sheet)
for i, (label, game, ref_img, diff, dpx, dpal) in enumerate(rows):
    y = 4 + i * (144 * S + 14)
    d.text((4, y), f"{label}   differing pixels {dpx}, palette cells {dpal}   [game (GX palettes) | Crystal (its own "
           f"colours)" + (" | diff]" if panels == 3 else "]"), fill=(240, 240, 240))
    for k, im in enumerate((game, ref_img, diff)[:panels]):
        sheet.paste(im.resize((160 * S, 144 * S), Image.NEAREST), (4 + k * (160 * S + 8), y + 12))
out = gx.out_dir / "b105a_johto_game_vs_crystal.png"
sheet.save(out)
print("sheet:", out)
gx.close()
print("RESULT", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
