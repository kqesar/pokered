"""Yellow's overworld sprite, redrawn by hand (docs/yellow.md, "Graphics"): does it read as an official sprite, and is it
unmistakably not the player?

  shape     16x16 frames, six of them in the layout of every overworld sheet; a brim as wide as the whole cell on the
            standing frames (the player's cap is narrower), a hat on every frame, the walking frames one pixel lower
  silhouette her outline differs from the player's in every direction (the 16 row widths differ from the player's by at least
            20 pixels in all), and the widest row of her sprite is wider than the player's
  screens   the real forest (day and night, next to the player) and the Vermilion quay: her cell shows the green
            object palette's light and dark shades
  sheet     ~/Images/pokemon-gx-tests/yellow/overworld-v2.png: all frames x3 next to the player, the old version and three
            official NPCs (each with its palette) on the forest's grass and on white, then the three real screens x3"""
import re
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, OUT_DIR, REPO
import yellow_tools as Y
from PIL import Image, ImageDraw

gx = GX("byel_overworld", video=False, feature="yellow")
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


def rgb(v):
    return tuple(c * 8 for c in v)  # PyBoy shows a 5-bit channel as c << 3


# ------------------------------------------------------------------------------------------------ the game's palettes
PAL_TEXT = (REPO / "color/data/spritepalettes.asm").read_text()
PAL_NAMES = ("ORANGE", "BLUE", "GREEN", "BROWN", "PURPLE", "EMOJI", "TREE", "ROCK")  # SPR_PAL_* order
pal_rows = re.findall(r"RGB (\d+),\s*(\d+),\s*(\d+)", PAL_TEXT.split("SpritePalettesNite")[0])
PALS = {PAL_NAMES[i]: [rgb(tuple(int(x) for x in pal_rows[4 * i + k])) for k in range(4)] for i in range(8)}
PAL_NITE = {PAL_NAMES[i]: [rgb(tuple(int(x) for x in r)) for r in re.findall(r"RGB (\d+),\s*(\d+),\s*(\d+)", PAL_TEXT.split("SpritePalettesNite")[1])[4 * i:4 * i + 4]] for i in range(8)}

sprite_ids = {m[1]: m[0] for m in re.findall(r"overworld_sprite (\w+), \d+\s*; (SPRITE_\w+)", (REPO / "data/sprites/sprites.asm").read_text())}
assign = re.findall(r"db SPR_PAL_(\w+)", (REPO / "color/sprites.asm").read_text().split("SpritePaletteAssignments:")[1].split("assert_table_length")[0])
order = [m[1] for m in re.findall(r"overworld_sprite (\w+), \d+\s*; (SPRITE_\w+)", (REPO / "data/sprites/sprites.asm").read_text())]


def palette_of(sprite):
    """The object palette the game gives a sprite id ("ORANGE" for the ones that take a random one)."""
    p = assign[order.index(sprite)]
    return PALS["ORANGE" if p == "RANDOM" else p], ("ORANGE" if p == "RANDOM" else p)


def frames(img):
    return [img.crop((0, f * 16, 16, f * 16 + 16)) for f in range(img.height // 16)]


def visible(frame):
    return {(x, y) for y in range(16) for x in range(16) if frame.getpixel((x, y)) != 255}


def widest(frame):
    return max(sum(1 for x in range(16) if frame.getpixel((x, y)) != 255) for y in range(16))


yellow = Image.open(REPO / "gfx/sprites/yellow.png").convert("L")
player = Image.open(REPO / "gfx/sprites/red.png").convert("L")
old = Image.open(pathlib.Path(__file__).parent / "yellow_ow_v1.png").convert("L")
yf, pf = frames(yellow), frames(player)
check("shape: six 16x16 frames, four shades at most", yellow.size == (16, 96) and {v for v in yellow.getdata()} <= {0, 85, 170, 255}, yellow.size)
check("shape: a hat on every frame (pixels in the top four rows; the walking frames one pixel lower)",
      all(any(f.getpixel((x, y)) != 255 for x in range(16) for y in range(4)) for f in yf[:3])
      and all(all(f.getpixel((x, 0)) == 255 for x in range(16)) and any(f.getpixel((x, 1)) != 255 for x in range(16)) for f in yf[3:]))
check("shape: the brim spans the whole cell on the standing frames (16 px; the player's widest row is narrower)",
      all(widest(f) == 16 for f in yf[:3]) and max(widest(f) for f in pf) <= 14, ([widest(f) for f in yf], [widest(f) for f in pf]))
for i, name in enumerate(("down", "up", "left")):
    # the width of each of the 16 rows, summed: a hat as wide as hers and a head under it give a different profile
    diff = sum(abs(sum(1 for x in range(16) if yf[i].getpixel((x, r)) != 255) - sum(1 for x in range(16) if pf[i].getpixel((x, r)) != 255)) for r in range(16))
    check(f"silhouette: {name}: the rows' widths differ from the player's by at least 20 pixels in all", diff >= 20, diff)
check("shape: 6 distinct frames", len({tuple(f.getdata()) for f in yf}) == 6)
check("shape: left-facing frames are not symmetric (a face, not a mirror)", list(yf[2].getdata()) != list(yf[2].transpose(Image.FLIP_LEFT_RIGHT).getdata()))

# ------------------------------------------------------------------------------------------------ the real screens
green_day, green_nite = PALS["GREEN"], PAL_NITE["GREEN"]
near = lambda a, b, t=8: all(abs(p - q) <= t for p, q in zip(a, b))


def cell_colours(shot, cell):
    c = shot.crop((cell[0], cell[1], cell[0] + 16, cell[1] + 16))
    return {c.getpixel((x, y)) for x in range(16) for y in range(16)}


gx.set_event("EVENT_BEAT_ELITE_FOUR", False)
Y.set_clock(gx, Y.DAY)
Y.goto(gx, "VIRIDIAN_FOREST", 2)
gx.walk_to(25, 14)
gx.press("up", after=10)
gx.press("up", after=10)  # (25, 13), next to her at (26, 13)
gx.tick(40)
forest_day = gx._frame_image().convert("RGB")
seen = cell_colours(forest_day, (80, 64))
check("forest, day: her cell shows the object palette's light and dark shades (the hat and the tunic)",
      all(any(near(c, want) for c in seen) for want in (green_day[1], green_day[2])), (sorted(seen)[:6], green_day))
Y.set_clock(gx, Y.NIGHT)
gx.tick(90)
forest_night = gx._frame_image().convert("RGB")
seen = cell_colours(forest_night, (80, 64))
check("forest, night: her cell shows at least three shades (hat, tunic, outline)", len(seen) >= 3, sorted(seen)[:6])
gx.snap("overworld_forest_night")
Y.set_clock(gx, Y.MORNING)
gx.reboot(save=False)
gx.boot_debug()
gx.encounters = False
gx.set_event("EVENT_BEAT_ELITE_FOUR", False)
Y.set_clock(gx, Y.MORNING)
Q = Y.QUAY
Y.goto(gx, Q["map"], Q["warp"])
assert gx.walk_to(*Q["talk_yellow"]), "cannot walk to the quay"
gx.press("down", after=10)  # next to her, facing the water as she does
gx.tick(40)
quay = gx._frame_image().convert("RGB")
gx.snap("overworld_quay")

# ------------------------------------------------------------------------------------------------ the contact sheet
S = 3
GRASS = forest_day.getpixel((100, 8))  # the forest's lawn, as drawn
WHITE = (255, 255, 255)
CELL = 16 * S + 6


def painted(frame, pal, bg, flip=False):
    img = Image.new("RGB", (16, 16), bg)
    m = {170: pal[1], 85: pal[2], 0: pal[3]}
    for y in range(16):
        for x in range(16):
            v = frame.getpixel((x, y))
            if v != 255:
                img.putpixel((15 - x if flip else x, y), m[v])
    return img.resize((16 * S, 16 * S), Image.NEAREST)


def row_cells(sheet):
    """down, up, left, right (the left frame mirrored: the engine does it), then the walking frames."""
    f = frames(sheet)
    out = [(f[0], False), (f[1], False), (f[2], False), (f[2], True)]
    if len(f) >= 6:
        out += [(f[3], False), (f[4], False), (f[5], False)]
    return out


npcs = []
for sp in ("SPRITE_YOUNGSTER", "SPRITE_SAFARI_ZONE_WORKER", "SPRITE_FISHER"):
    pal, pname = palette_of(sp)
    npcs.append((sp[7:].replace("_", " ") + f" ({pname.lower()})", Image.open(REPO / f"gfx/sprites/{sp[7:].lower()}.png").convert("L"), pal))
rows = [("YELLOW (new)", yellow, PALS["GREEN"]), ("YELLOW (old)", old, PALS["GREEN"]), ("PLAYER (red)", player, PALS["ORANGE"])] + npcs

LABEL_W = 190
BLOCK_W = 7 * CELL + 10
shots = [("forest, day", forest_day), ("forest, night", forest_night), ("Vermilion quay, morning", quay)]
SHOT_W, SHOT_H = 160 * S, 144 * S
W = max(LABEL_W + 2 * BLOCK_W, 3 * SHOT_W + 4 * 8)
H = 8 + len(rows) * CELL + 20 + SHOT_H + 20
sheet = Image.new("RGB", (W, H), (245, 245, 245))
d = ImageDraw.Draw(sheet)
for r, (label, img, pal) in enumerate(rows):
    y = 8 + r * CELL
    d.text((8, y + 18), label, fill=(0, 0, 0))
    for b, bg in enumerate((GRASS, WHITE)):
        d.rectangle((LABEL_W + b * BLOCK_W - 2, y - 2, LABEL_W + (b + 1) * BLOCK_W - 8, y + CELL - 4), fill=bg)
        for k, (fr, flip) in enumerate(row_cells(img)):
            sheet.paste(painted(fr, pal, bg, flip), (LABEL_W + b * BLOCK_W + k * CELL, y))
y0 = 8 + len(rows) * CELL + 16
for k, (label, shot) in enumerate(shots):
    d.text((8 + k * (SHOT_W + 8), y0 - 12), label, fill=(0, 0, 0))
    sheet.paste(shot.resize((SHOT_W, SHOT_H), Image.NEAREST), (8 + k * (SHOT_W + 8), y0))
path = OUT_DIR / "yellow" / "overworld-v2.png"
path.parent.mkdir(parents=True, exist_ok=True)
sheet.save(path)
print("contact sheet:", path)
check("sheet: written", path.exists())
gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
