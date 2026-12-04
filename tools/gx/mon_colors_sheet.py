#!/usr/bin/env python3
"""Contact sheets of the species colours, before and after Lot 11.3 (docs/mon-colors.md).

Reads the colour tables out of two built ROMs (never runs them): BEFORE has MonsterPalettes + SuperPalettes +
ShinyPalettes (PAL_* per species), AFTER has MonColors. The pictures are the gfx/pokemon pngs with the game's mapping of
their 4 greys (white, light, dark, black).

  GBC style:      one page per 48 species, each cell = [normal before | normal after] over [shiny before | shiny after];
                  a red frame marks a normal pair that changed.
  changed.png:    only the species whose normal pair changed, larger.
  RED / YELLOW:   the classic styles (sprite style RED or YELLOW, with the matching palette style): before and after
                  must be identical; one page each, and the script exits 1 if a single colour differs.

Usage: mon_colors_sheet.py BEFORE_DIR AFTER_DIR OUT_DIR   (each ROM dir holds pokered.gbc and pokered.sym)
"""
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
CELL = 56
FILES = {"MR_MIME": "mr.mime", "NIDORAN_F": "nidoranf", "NIDORAN_M": "nidoranm", "FARFETCHD": "farfetchd"}


class Rom:
    def __init__(self, d):
        self.data = (Path(d) / "pokered.gbc").read_bytes()
        self.sym = {}
        for line in open(Path(d) / "pokered.sym"):
            m = re.match(r"([0-9a-f]+):([0-9a-f]+) (\S+)$", line)
            if m:
                self.sym[m.group(3)] = (int(m.group(1), 16), int(m.group(2), 16))

    def at(self, label, n, off=0):
        bank, addr = self.sym[label]
        base = addr if bank == 0 else bank * 0x4000 + addr - 0x4000
        return self.data[base + off:base + off + n]

    def colors(self, label, index, size, first, count):
        raw = self.at(label, count * 2, index * size + first * 2)
        return [(raw[2 * i] | raw[2 * i + 1] << 8) for i in range(count)]


def rgb(c):
    return tuple((c >> s & 31) * 255 // 31 for s in (0, 5, 10))


def species():
    """(internal id, dex number, NAME) of every species, from the sources."""
    ids = [(m.group(1), int(m.group(2), 16))
           for m in re.finditer(r"const (\w+)\s*; \$([0-9A-F]+)", (ROOT / "constants/pokemon_constants.asm").read_text())]
    return [(i, n) for n, i in ids if i >= 1]


def picture(name):
    f = FILES.get(name, name.lower())
    for sub in ("gsfront",):
        p = ROOT / "gfx/pokemon" / sub / f"{f}.png"
        if p.exists():
            return Image.open(p).convert("L")
    return None


def classic_picture(name):
    p = ROOT / "gfx/pokemon/front" / f"{FILES.get(name, name.lower())}.png"
    return Image.open(p).convert("L") if p.exists() else picture(name)


def paint(grey, pair):
    shades = {255: (255, 255, 255), 170: rgb(pair[0]), 85: rgb(pair[1]), 0: (0, 0, 0)}
    out = Image.new("RGB", (CELL, CELL), (255, 255, 255))
    w, h = grey.size
    ox, oy = (CELL - w) // 2, CELL - h
    px = grey.load()
    o = out.load()
    for y in range(h):
        for x in range(w):
            o[ox + x, oy + y] = shades[min(shades, key=lambda s: abs(s - px[x, y]))]
    return out


def dex_of(rom):
    return list(rom.at("PokedexOrder", 196))


def before_pairs(rom, dex):
    """normal and shiny pair of a Pokédex number in the 10.0 tables."""
    pal = rom.at("MonsterPalettes", 1, dex)[0]
    normal = rom.colors("SuperPalettes", pal, 8, 1, 2)
    shiny = rom.colors("ShinyPalettes", dex - 1, 4, 0, 2)
    return normal, shiny


def after_pairs(rom, index):
    return rom.colors("MonColors", index - 1, 8, 0, 2), rom.colors("MonColors", index - 1, 8, 2, 2)


def sheet_gbc(before, after, out):
    d_before = dex_of(before)
    rows = []
    for idx, name in species():
        dex = d_before[idx - 1]
        if not dex:
            continue
        (nb, sb), (na, sa) = before_pairs(before, dex), after_pairs(after, idx)
        rows.append((idx, name, nb, sb, na, sa))
    changed = [r for r in rows if r[2] != r[4]]
    shiny_changed = [r for r in rows if r[3] != r[5]]
    print(f"{len(rows)} species, {len(changed)} normal pairs changed, {len(shiny_changed)} shiny pairs changed")
    per_page, cols = 48, 6
    for page in range((len(rows) + per_page - 1) // per_page):
        chunk = rows[page * per_page:(page + 1) * per_page]
        cw, ch = 2 * CELL + 8, 2 * CELL + 18
        img = Image.new("RGB", (cols * cw, ((len(chunk) + cols - 1) // cols) * ch), (40, 40, 48))
        dr = ImageDraw.Draw(img)
        for k, (idx, name, nb, sb, na, sa) in enumerate(chunk):
            x, y = (k % cols) * cw, (k // cols) * ch
            pic = picture(name)
            if pic is None:
                continue
            for j, pair in enumerate((nb, na, sb, sa)):
                img.paste(paint(pic, pair), (x + (j % 2) * CELL, y + 10 + (j // 2) * CELL))
            dr.text((x + 1, y), f"{idx:02X} {name[:14]}", fill=(255, 255, 255))
            if nb != na:
                dr.rectangle((x, y + 9, x + 2 * CELL, y + 10 + CELL), outline=(255, 60, 60))
        img.save(out / f"gbc_page{page + 1}.png")
    big = Image.new("RGB", (6 * 2 * (CELL * 2 + 6), ((len(changed) + 5) // 6) * (CELL * 2 + 14)), (40, 40, 48))
    dr = ImageDraw.Draw(big)
    for k, (idx, name, nb, sb, na, sa) in enumerate(changed):
        x, y = (k % 6) * 2 * (CELL * 2 + 6), (k // 6) * (CELL * 2 + 14)
        pic = picture(name)
        for j, pair in enumerate((nb, na)):
            big.paste(paint(pic, pair).resize((CELL * 2, CELL * 2), Image.NEAREST), (x + j * (CELL * 2 + 3), y + 12))
        dr.text((x + 1, y), f"{name}", fill=(255, 255, 255))
    big.save(out / "changed.png")
    return [r[1] for r in changed]


def sheet_classic(before, after, out):
    """RED and YELLOW: sprite style RED / YELLOW use MonsterPalettesGen1 with the matching classic table."""
    d = dex_of(after)
    diffs = []
    for style, table in (("red", "SuperPalettesRed"), ("yellow", "SuperPalettesYellow")):
        cols = 8
        rows = [(idx, name, dex) for idx, name in species() if (dex := d[idx - 1])]
        img = Image.new("RGB", (cols * (2 * CELL + 6), ((len(rows) + cols - 1) // cols) * (CELL + 12)), (40, 40, 48))
        dr = ImageDraw.Draw(img)
        for k, (idx, name, dex) in enumerate(rows):
            pals = []
            for rom in (before, after):
                pal = rom.at("MonsterPalettesGen1", 1, dex)[0]
                pals.append(rom.colors(table, pal, 8, 1, 2))
            if pals[0] != pals[1]:
                diffs.append((style, name))
            pic = classic_picture(name)
            x, y = (k % cols) * (2 * CELL + 6), (k // cols) * (CELL + 12)
            for j, pair in enumerate(pals):
                img.paste(paint(pic, pair), (x + j * CELL, y + 10))
            dr.text((x + 1, y), name[:14], fill=(255, 255, 255))
        img.save(out / f"{style}_before_after.png")
    return diffs


def main():
    before, after, out = Rom(sys.argv[1]), Rom(sys.argv[2]), Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    changed = sheet_gbc(before, after, out)
    print("changed:", ", ".join(changed))
    diffs = sheet_classic(before, after, out)
    print("RED / YELLOW differences:", diffs or "none")
    return 1 if diffs else 0


if __name__ == "__main__":
    sys.exit(main())
