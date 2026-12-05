"""The contact sheet: per species the front pic, the back pic, the party icon and the three follower views, in the
species' own colours (normal palette for the pics and the icon, follower palette for the views), labelled."""
from pathlib import Path

from PIL import Image, ImageDraw

from . import art

COLS = 5
CELL_W, CELL_H = 232, 148
BG = (232, 232, 224)


def tint(img, colors):
    """A 4-shade picture in colours: 255 transparent (background), 170 light, 85 dark, 0 black."""
    img = img.convert("L")
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    px = out.load()
    for y in range(img.height):
        for x in range(img.width):
            v = img.getpixel((x, y))
            if v != 255:
                px[x, y] = {170: colors[170], 85: colors[85], 0: (0, 0, 0)}[min((170, 85, 0), key=lambda s: abs(s - v))] + (255,)
    return out


def rgb8(c):
    return tuple(round(v * 255 / 31) for v in c)


def make_sheet(imp, gfx, path, only=None):
    species = [r for r in imp.species if not only or r["const"] in only]
    rows = -(-len(species) // COLS)
    sheet = Image.new("RGB", (COLS * CELL_W, rows * CELL_H), BG)
    d = ImageDraw.Draw(sheet)
    for n, r in enumerate(species):
        x0, y0 = (n % COLS) * CELL_W, (n // COLS) * CELL_H
        normal, _shiny = r["colors"]
        pal = {170: rgb8(normal[0]), 85: rgb8(normal[1])}
        key = r["key"]
        front = tint(Image.open(gfx / "gsfront" / f"{key}.png"), pal)
        front = front.resize((front.width * 2, front.height * 2), Image.NEAREST)
        sheet.paste(front, (x0 + 2, y0 + 2 + (112 - front.height)), front)
        back = tint(Image.open(gfx / "gsback" / f"{key}b.png"), pal)
        sheet.paste(back, (x0 + 120 + 48, y0 + 2), back)
        icon = Image.open(gfx / "icons" / f"{key}.png").convert("L").crop((0, 0, 16, 16))
        icon = tint(icon, pal).resize((48, 48), Image.NEAREST)
        sheet.paste(icon, (x0 + 120, y0 + 2), icon)
        fp = r["follower_pal"]
        fpal = {170: rgb8(fp[0]), 85: rgb8(fp[1])}
        views = Image.open(gfx / "follower_views" / f"{key}.png").convert("L")
        for k in range(3):
            v = tint(views.crop((0, 32 * k, 16, 32 * k + 16)), fpal).resize((32, 32), Image.NEAREST)
            sheet.paste(v, (x0 + 120 + 32 * k, y0 + 54), v)
        d.text((x0 + 4, y0 + 118), f"#{r['national']} {r['name_fr']} / {r['name_en']}", fill=(0, 0, 0))
        d.text((x0 + 4, y0 + 130), f"{r['const']}  {'/'.join(dict.fromkeys(r['types']))}", fill=(90, 90, 90))
        d.rectangle((x0, y0, x0 + CELL_W - 1, y0 + CELL_H - 1), outline=(190, 190, 180))
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)
    return path
