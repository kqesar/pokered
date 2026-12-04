"""Helpers of the 11.4 (g) tests (tools/gx/tests/species16/b114g_*.py, see b114g_follower_icons.py): the colour tables read from
the source by species NAME (never from the ROM), the palette buffers of wram bank 2, the pictures and tiles the screens put in VRAM."""
import re

from harness import REPO

# the test species of the debug ROM and the Kanto species they are clones of (docs/species16.md)
CLONE = {"TEST_MON_1": "BULBASAUR", "TEST_MON_2": "CHARIZARD", "TEST_MON_3": "MEWTWO"}
DISPLAY = {"TEST_MON_1": "ESSAI1", "TEST_MON_2": "ESSAI2", "TEST_MON_3": "ESSAI3"}
SHINY_DVS = (0x2A, 0xAA)  # IsShinyDVs: Defense, Speed and Special 10, Attack 2


def pack15(r, g, b):
    return r | g << 5 | b << 10


def _rows(path, pat):
    out = {}
    for m in re.finditer(pat, (REPO / path).read_text(), re.M):
        out.setdefault(m.group(2), [int(v) for v in m.group(1).replace(" ", "").split(",")])
    return out


def _colors(v):
    return [pack15(*v[i:i + 3]) for i in (0, 3, 6, 9)]


def mon_colors():
    """species name -> [light, dark, shiny light, shiny dark] as 15-bit colours (data/pokemon/mon_colors.asm)."""
    return {n: _colors(v) for n, v in _rows("data/pokemon/mon_colors.asm", r"^\s*RGB ([\d, ]+); \$[0-9A-F]+ (\w+)").items()}


def follower_colors():
    """species name -> the same four colours of the follower and the party icons (data/pokemon/follower_palettes.asm)."""
    return {n: _colors(v) for n, v in _rows("data/pokemon/follower_palettes.asm", r"^\s*RGB ([\d, ]+); \$[0-9A-F]+ (\w+)").items()}


def sgb_palette(name):
    """The four colours of PAL_<name> (data/sgb/sgb_palettes.asm)."""
    m = re.search(r"RGB ([\d, ]+);\s*PAL_%s\b" % name, (REPO / "data/sgb/sgb_palettes.asm").read_text())
    return _colors([int(x) for x in m.group(1).replace(" ", "").split(",")])


def clone_of(name):
    return CLONE.get(name, name)


def w2(gx, addr, n):
    return bytes(gx.pb.memory[2, addr + i] for i in range(n))


def colors_at(gx, addr, slot):
    """The four 15-bit colours of palette `slot` of a wram bank 2 buffer."""
    b = w2(gx, addr + 8 * slot, 8)
    return [b[2 * i] | b[2 * i + 1] << 8 for i in range(4)]


def bg_palette(gx, slot):
    return colors_at(gx, gx.const("W2_BgPaletteData"), slot)


def obj_palette(gx, slot):
    return colors_at(gx, gx.const("W2_SprPaletteData"), slot)


def expect_mon_palette(species_name, shiny=False, base="MON", table="mon"):
    """[colour 0, 1, 2, 3] of a species picture: PAL_<base>'s colours 0 and 3, the species' pair on colours 1-2 (11.3). A test
    species reads its clone's row (the debug rows are clones). table = "mon" (MonColors) or "follower" (FollowerPalettes)."""
    rows = mon_colors() if table == "mon" else follower_colors()
    pair = rows[clone_of(species_name)]
    pair = pair[2:4] if shiny else pair[0:2]
    b = sgb_palette(base)
    return [b[0], pair[0], pair[1], b[3]]
