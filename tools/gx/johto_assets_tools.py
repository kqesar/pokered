"""Helpers of the Lot 13b tests (tools/gx/tests/johto/b13b_*.py): the Johto species' pictures, icons and views read from the staging PNGs
(not through the build's rgbgfx / pkmncompress), the expected renders of a picture, the manifest."""
import json

import numpy as np
from PIL import Image

from harness import REPO

GFX = REPO / "gfx/pokemon/johto_staging"
MANIFEST = json.loads((REPO / "data/pokemon/johto_staging/manifest.json").read_text())["species"]
SHADE_INDEX = {255: 0, 170: 1, 85: 2, 0: 3}   # the four grey shades of GX's PNGs -> 2bpp colour numbers


def camel(const):
    return "".join(w.capitalize() for w in const.split("_"))


def shades(path):
    """The picture as a numpy array of colour numbers 0-3 (height, width); asserts the four GX greys only."""
    a = np.array(Image.open(path).convert("L"))
    bad = set(np.unique(a)) - set(SHADE_INDEX)
    assert not bad, (path, bad)
    out = np.zeros(a.shape, dtype=np.uint8)
    for g, i in SHADE_INDEX.items():
        out[a == g] = i
    return out


def to_2bpp(path):
    """rgbgfx's output for a PNG of the GX greys: tiles in reading order, 16 bytes each (2 bytes a row, low plane first)."""
    idx = shades(path)
    h, w = idx.shape
    out = bytearray()
    for ty in range(h // 8):
        for tx in range(w // 8):
            for y in range(8):
                row = idx[ty * 8 + y, tx * 8:tx * 8 + 8]
                lo = sum(int(v & 1) << (7 - i) for i, v in enumerate(row))
                hi = sum(int(v >> 1) << (7 - i) for i, v in enumerate(row))
                out += bytes((lo, hi))
    return bytes(out)


def dims_byte(path):
    """The first byte of a .pic: width in tiles << 4 | height in tiles."""
    w, h = Image.open(path).size
    return (w // 8) << 4 | h // 8


def rgb(c15):
    """A 15-bit colour as PyBoy shows it (each 5-bit channel x 8)."""
    return ((c15 & 31) * 8, (c15 >> 5 & 31) * 8, (c15 >> 10 & 31) * 8)


def pack15(c):
    return c[0] | c[1] << 5 | c[2] << 10


def render(idx, palette15):
    """A picture of colour numbers 0-3 with a palette of four 15-bit colours -> (h, w, 3) uint8."""
    pal = np.array([rgb(c) for c in palette15], dtype=np.uint8)
    return pal[idx]


def find(screen, picture, region=None):
    """The (x, y) at which `picture` (h, w, 3) appears exactly in `screen` (PIL image), within region (x0, y0, x1, y1); None if nowhere."""
    s = np.array(screen.convert("RGB"))
    x0, y0, x1, y1 = region or (0, 0, s.shape[1], s.shape[0])
    h, w = picture.shape[:2]
    first = picture[0, :, :]
    for y in range(y0, y1 - h + 1):
        for x in range(x0, x1 - w + 1):
            if (s[y, x] == picture[0, 0]).all() and (s[y, x:x + w] == first).all() and (s[y:y + h, x:x + w] == picture).all():
                return x, y
    return None


def species_pair(rec, shiny=False):
    return rec["colors"][1 if shiny else 0]


def follower_pair(rec, shiny=False):
    return rec["follower_pal"][2:4] if shiny else rec["follower_pal"][0:2]
