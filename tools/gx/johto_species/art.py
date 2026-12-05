"""Pictures: front and back pics, party icons, follower views and their colours.

It reuses, without copying, the converters GX already has for Kanto: convert_sprites.py (pic strips and 4-colour
indexed images to GX's grey shades), convert_icons.py (Pokeemerald icons), follower_views.py and
gen_follower_palettes.py (the follower reduction and colours). The two follower modules read the repository's species
tables for their colours and icons, so the three functions that do are redirected to the staging species.
"""
from pathlib import Path

from PIL import Image

from . import gx as _gx  # noqa: F401  (puts tools/gx on sys.path)
import convert_icons as ci  # noqa: E402
import convert_sprites as cs  # noqa: E402
import follower_views as fv  # noqa: E402
import gen_follower_palettes as gp  # noqa: E402

SHADES = cs.SHADES                      # 255 white, 170 light, 85 dark, 0 black


def to_shades(img):
    """A grey (L) picture snapped to the four GX shades."""
    return img.convert("L").point(lambda v: min(SHADES, key=lambda s: abs(s - v)))


def pic_pair(rec, roots):
    """(front, back, colours) of a species: 4-shade 'L' images and ((light, dark), (shiny light, shiny dark)) in 0-31.
    The front is the first frame of the animation strip."""
    if rec["pic_kind"] == "pokecrystal":
        d = rec["pic_src"]
        front = cs.strip_first_frame(Image.open(d / "front.png"))
        back = Image.open(d / "back.png")
        f, rep = cs.gray_from_indexed4(front)
        b, _ = cs.gray_from_indexed4(back)
        return f.convert("L"), b.convert("L"), rec["pal"]
    const = rec["const"]
    folder = roots["polished"] / "gfx/pokemon" / {"DUDUNSPARCE": "dudunsparce_two_segment"}.get(const, const.lower())
    palette = roots["polished"] / "gfx/pokemon" / ("dudunsparce" if const == "DUDUNSPARCE" else const.lower())
    if folder.exists():
        front = to_shades(cs.strip_first_frame(Image.open(folder / "front.png")))
        back = to_shades(Image.open(folder / "back.png"))
        normal = cs.read_pc_pal(palette / "normal.pal")
        shiny = cs.read_pc_pal(palette / "shiny.pal")
        rec["pic_from"] = f"polishedcrystal gfx/pokemon/{folder.name}"
        return front, back, (normal, shiny)
    # Ursaluna: not in Polished Crystal, only in the pokecrystal16 expansion (indexed 4-colour pictures)
    d = roots["daniel"] / "gfx/pokemon" / const.lower()
    front = cs.strip_first_frame(Image.open(d / "front.png"))
    f, rep = cs.gray_from_indexed4(front)
    b, _ = cs.gray_from_indexed4(Image.open(d / "back.png"))
    normal = [cs.to5(rep.get(1, (200, 200, 200))), cs.to5(rep.get(2, (100, 100, 100)))]
    shiny = Crystal_rgb(d / "shiny.pal")
    rec["pic_from"] = f"pokecrystal16-danielolivaw gfx/pokemon/{const.lower()}"
    return f.convert("L"), b.convert("L"), (normal, shiny)


def Crystal_rgb(path):
    import re
    return [[int(v) for v in m] for m in re.findall(r"RGB\s+(\d+),\s*(\d+),\s*(\d+)", Path(path).read_text())][:2]


def icon_of(rec, roots, rhh):
    """The 16x32 4-shade icon: Polished Crystal's (already in GX's format), else the Pokeemerald-expansion one."""
    src = roots["polished"] / "gfx/icons" / f"{rec['const'].lower()}.png"
    if src.exists():
        img = Image.open(src).convert("L")
        rec["icon_from"] = f"polishedcrystal gfx/icons/{src.name}"
        return to_shades(img)
    rec["icon_from"] = f"pokeemerald-expansion graphics/pokemon/{rec['const'].lower()}/icon.png (reduced by convert_icons.gen3_icon)"
    return ci.gen3_icon(rhh / "graphics/pokemon" / rec["const"].lower() / "icon.png")


# ------------------------------------------------------------------ followers
# Hand fixes of the follower colours (gen_follower_palettes.OVERRIDES' format: a palette index of the source sheet's
# overworld_normal palette). Found on the review sheet: the automatic pick took an olive (Togepi), a peach (Houndoom,
# Houndour) or a teal (Raikou) that the Pokémon does not have.
STAGING_OVERRIDES = {
    "togepi": {"light": 6, "dark": 15},      # the cream shell and its red triangles
    "houndoom": {"light": 3, "dark": 7},     # the two greys of the body (not the peach of the snout)
    "houndour": {"light": 3, "dark": 7},
    "raikou": {"light": 13, "dark": 4},      # the yellow body and the purple stripes
}


class Followers:
    """Follower colours and views, computed from the pokeemerald-expansion overworld sheets."""

    def __init__(self, rhh, icon_dir):
        self.rhh, self.icon_dir = Path(rhh), Path(icon_dir)
        self.colors = {}
        gp.OVERRIDES.update(STAGING_OVERRIDES)
        fv.icon_frame = self.icon_frame
        fv.table_colors = lambda name: self.colors[name]

    def icon_frame(self, name):
        img = Image.open(self.icon_dir / f"{name}.png").convert("L")
        return [[img.getpixel((x, y)) for x in range(16)] for y in range(16)]

    def palette(self, name):
        """(light, dark, shiny light, shiny dark) in 0-31, by gen_follower_palettes' own method."""
        cols = gp.apply_overrides(self.rhh, name, gp.species_colors(self.rhh, name))
        vals = (gp.to5(cols["light"][0]), gp.to5(cols["dark"][0]), gp.to5(cols["light"][1]), gp.to5(cols["dark"][1]))
        self.colors[name] = {170: gp.from5(vals[0]), 85: gp.from5(vals[1]), 0: (0, 0, 0)}
        return vals

    def views(self, name):
        """{view: (frame 1, frame 2)}, 16x16 rows of shades."""
        return fv.auto_views(self.rhh, name)

    def write_png(self, name, grids, out):
        img = Image.new("L", (16, 96), 255)
        for k, v in enumerate(fv.VIEWS):
            for half, grid in enumerate(grids[v]):
                for y, row in enumerate(grid):
                    for x, c in enumerate(row):
                        img.putpixel((x, 32 * k + 16 * half + y), c)
        out.mkdir(parents=True, exist_ok=True)
        img.save(out / f"{name}.png")
