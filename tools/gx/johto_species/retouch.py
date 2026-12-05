"""Lot 13b: the review pass of the follower views (python3 -m johto_species.retouch, from tools/gx/).

The import reduced the pokeemerald-expansion overworld sheets automatically. On the review sheet the front views read
worse than Polished Crystal's party icon (hand-drawn, facing front, 2 frames), exactly as for Kanto, where `RETOUCH_FRONT`
maps most species to the icon. So here every front view is the species' icon, and the few back / side views that the
reduction ruined are hand grids ('.' white = transparent, '-' light, '+' dark, '#' black; 16 rows = frame 1, frame 2 is
the one-pixel hop; 32 rows = both frames).

It rewrites the 16x96 PNGs of gfx/pokemon/johto_staging/follower_views from the icons and the grids below, so it is idempotent
and `python3 -m johto_species` runs it after the reduction. Needs no reference clone.
"""
from pathlib import Path

from PIL import Image

from . import gx as _gx  # noqa: F401  (puts tools/gx on sys.path)
import follower_views as fv  # noqa: E402

GFX = Path(__file__).resolve().parents[3] / "gfx/pokemon/johto_staging"
ICON = fv.ICON

# the species whose automatic front is kept (none: the icon is better for all 94)
KEEP_AUTO_FRONT = set()

# view -> {species key: ICON (the party icon itself) or a hand grid}
SIDE = {
    "azurill": ICON,    # the reduction left a 3-pixel dot for frame 2: the round body reads the same from every side
}
BACK = {
    "furret": """
        ................
        ...##......##...
        ..#--#....#--#..
        ..#--######--#..
        .#------------#.
        .#------------#.
        ..#----------#..
        ...#--------#...
        ...#++++++++#...
        ...#--------#...
        ...#--------#...
        ...#++++++++#...
        ....#------#....
        ....#--++--#....
        .....######.....
        ................
    """,   # the reduction drew a tower with two horns
}


def apply(keys=None):
    done = []
    for png in sorted((GFX / "follower_views").glob("*.png")):
        key = png.stem
        if keys and key not in keys:
            continue
        icon = Image.open(GFX / "icons" / f"{key}.png").convert("L")
        icon_frames = tuple([[icon.getpixel((x, 16 * k + y)) for x in range(16)] for y in range(16)] for k in (0, 1))
        img = Image.open(png).convert("L")

        def put(row0, frames):
            for half, grid in enumerate(frames):
                for y, row in enumerate(grid):
                    for x, c in enumerate(row):
                        img.putpixel((x, row0 + 16 * half + y), c)

        if key not in KEEP_AUTO_FRONT:
            put(0, icon_frames)
        for row0, table in ((32, BACK), (64, SIDE)):
            spec = table.get(key)
            if spec is not None:
                put(row0, icon_frames if spec == ICON else fv.grid_from_text(spec))
        img.save(png)
        done.append(key)
    return done


if __name__ == "__main__":
    print(len(apply()), "views rewritten")
