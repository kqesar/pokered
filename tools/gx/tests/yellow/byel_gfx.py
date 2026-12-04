"""Yellow's graphics in the game (docs/yellow.md): pixels, then a contact sheet to LOOK at.

  battle    the intro "JAUNE veut se battre!" draws her picture with the colours of PAL_STRAW_HAT and no other (the
            trainer's box of the screen), in the GBC style; the other classes are unaffected (BUG CATCHER's colours)
  overworld the sprite on the Viridian Forest map is the one of the sheet (the head and body pixels of the first frame
            appear on screen, with the green palette: object palette 2), standing and, with the player walking away, still
  sheet     ~/Images/pokemon-gx-tests/yellow/contact_sheet_x3.png: her picture next to the BUG CATCHER's, the FISHER's, the
            YOUNGSTER's and the LASS's (each with its own class palette), her six sprite frames next to the youngster's, the
            safari worker's and the fisher's, and the two real screens (the forest, the intro), x3 nearest"""
import re
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, OUT_DIR, REPO
import yellow_tools as Y
from PIL import Image, ImageDraw

gx = GX("byel_gfx", video=False, feature="yellow")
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


sgb = {m[1]: [int(x) for x in m[0].replace(" ", "").split(",")]
       for m in re.findall(r"RGB ([\d, ]+);\s*(PAL_\w+)", (REPO / "data/sgb/sgb_palettes.asm").read_text())}


def cols(pal):
    v = sgb[pal]
    return [rgb(v[3 * k:3 * k + 3]) for k in range(4)]


def shaded(path, pal):
    """A 4-shade PNG (255, 170, 85, 0) painted with the colours of a class palette."""
    g = Image.open(path).convert("L")
    m = {255: cols(pal)[0], 170: cols(pal)[1], 85: cols(pal)[2], 0: cols(pal)[3]}
    out = Image.new("RGB", g.size)
    out.putdata([m[v] for v in g.getdata()])
    return out


# ------------------------------------------------------------------------------------------------ the battle intro
TRAINER_BOX = (96, 0, 152, 56)


def intro(cls):
    Y.goto(gx, "VIRIDIAN_FOREST", 2)
    gx.set_opponent_trainer(cls)
    gx.w8("wTrainerNo", 1)
    gx.wait_until(gx.in_battle, 900)
    gx.wait_until(lambda: "veut" in gx.screen_text(1, 14, 18) or "veut" in gx.screen_text(1, 16, 18), 900)
    gx.tick(30)
    img = gx._frame_image().convert("RGB")
    colours = {img.getpixel((x, y)) for x in range(TRAINER_BOX[0], TRAINER_BOX[2]) for y in range(TRAINER_BOX[1], TRAINER_BOX[3])}
    gx.snap(f"intro_{cls.lower()}")
    return img, colours


img_y, col_y = intro("YELLOW")
expected = set(cols("PAL_STRAW_HAT"))
check("battle: the name on the box is JAUNE", "JAUNE" in gx.screen_text(1, 14, 18), gx.screen_text(1, 14, 18))
check("battle: her picture uses the colours of PAL_STRAW_HAT and no other", col_y <= expected and len(col_y) >= 3,
      (sorted(col_y), sorted(expected)))
gx.reboot(save=False)
gx.boot_debug()
gx.encounters = False
img_b, col_b = intro("BUG_CATCHER")
check("battle: the BUG CATCHER keeps his own colours (the table is per class)", col_b <= set(cols("PAL_BUGCATCHER")) and col_b != col_y, sorted(col_b))

# ------------------------------------------------------------------------------------------------ the sprite on the map
gx.reboot(save=False)
gx.boot_debug()
gx.encounters = False
gx.set_event("EVENT_BEAT_ELITE_FOUR", False)
Y.set_clock(gx, Y.DAY)
Y.goto(gx, "VIRIDIAN_FOREST", 2)
gx.walk_to(25, 14)
gx.press("up", after=10)
gx.press("up", after=10)  # (25, 13): the cell next to her; she is drawn at (26, 13), on the screen
gx.tick(30)
forest = gx._frame_image().convert("RGB")
gx.snap("forest_sprite")
sheet = Image.open(REPO / "gfx/sprites/yellow.png").convert("L")
GREEN_ROWS = re.findall(r"RGB (\d+,\s*\d+,\s*\d+)", (REPO / "color/data/spritepalettes.asm").read_text().split("; PAL_OW_GREEN")[1].split("; PAL_OW_BROWN")[0])
green = [rgb(tuple(int(x) for x in c.split(","))) for c in GREEN_ROWS]  # the day palette; the night one differs: the clock is at noon
# the sprite is the 16x16 cell right of the player (screen cell (9, 8) of the 10 x 9 grid: x 80-96... the player is at (64, 64))
cell = forest.crop((80, 64, 96, 80))
seen = {cell.getpixel((x, y)) for x in range(16) for y in range(16)}
near = lambda a, b: all(abs(p - q) <= 8 for p, q in zip(a, b))
check("map: the sprite's cell shows the green palette's light, its green and black",
      all(any(near(c, want) for c in seen) for want in (green[1], green[2], (0, 0, 0))), (sorted(seen)[:8], green))
n = [k for k in range(1, 16) if gx.r8("wSpriteStateData1", k * 16) == C("SPRITE_YELLOW")][0]
check("map: she is the object at the cell of the table, facing the lane", (gx.r8("wSpriteStateData2", n * 16 + 5) - 4, gx.r8("wSpriteStateData2", n * 16 + 4) - 4) == Y.FOREST["yellow"])
sprite_frames = [sheet.crop((0, f * 16, 16, f * 16 + 16)) for f in range(6)]
head = [sum(1 for x in range(16) for y in range(0, 4) if sprite_frames[f].getpixel((x, y)) != 255) for f in range(6)]
check("sprite: a hat on every frame (pixels in the top four rows), the walking frames one pixel lower",
      all(h > 0 for h in head[:3]) and all(sprite_frames[f + 3].getpixel((x, 0)) == 255 for f in range(3) for x in range(16)), head)
check("sprite: 6 distinct frames", len({tuple(f.getdata()) for f in sprite_frames}) == 6)

# ------------------------------------------------------------------------------------------------ the contact sheet
S = 3
others_pic = [("YELLOW", "gfx/trainers/yellow.png", "PAL_STRAW_HAT"), ("BUG CATCHER", "gfx/gstrainers/bugcatcher.png", "PAL_BUGCATCHER"),
              ("FISHER", "gfx/gstrainers/fisher.png", "PAL_FISHERMAN"), ("YOUNGSTER", "gfx/gstrainers/youngster.png", "PAL_YOUNGSTER"),
              ("LASS", "gfx/gstrainers/lass.png", "PAL_LASS")]
spr = [("YELLOW", "gfx/sprites/yellow.png", [(255, 255, 255)] + [rgb(tuple(int(x) for x in c.split(","))) for c in re.findall(r"RGB (\d+,\s*\d+,\s*\d+)", (REPO / "color/data/spritepalettes.asm").read_text().split("; PAL_OW_GREEN")[1].split("; PAL_OW_BROWN")[0])[1:3]] + [(0, 0, 0)]),
       ("YOUNGSTER", "gfx/sprites/youngster.png", None), ("SAFARI", "gfx/sprites/safari_zone_worker.png", None), ("FISHER", "gfx/sprites/fisher.png", None)]
BG = (200, 230, 255)
W = 56 * S * 5 + 4 * 10 + 20
sheet_img = Image.new("RGB", (W, 14 + 56 * S + 14 + 4 * (16 * S + 14) + 216 + 10), (255, 255, 255))
d = ImageDraw.Draw(sheet_img)
x = 10
for label, path, pal in others_pic:
    im = shaded(REPO / path, pal).resize((56 * S, 56 * S), Image.NEAREST)
    sheet_img.paste(im, (x, 14))
    d.text((x, 2), label, fill=(0, 0, 0))
    x += 56 * S + 10
y = 14 + 56 * S + 14
for label, path, pal in spr:
    g = Image.open(REPO / path).convert("L")
    pal = pal or [(255, 255, 255), (248, 152, 80), (248, 56, 8), (0, 0, 0)]
    # the sprite palettes of the game: transparent, light, colour 2, black; white is the transparent one
    m = {255: BG, 170: pal[1], 85: pal[2], 0: (0, 0, 0)}
    d.text((10, y - 11), label, fill=(0, 0, 0))
    for f in range(g.height // 16):
        cell = Image.new("RGB", (16, 16))
        cell.putdata([m[v] for v in g.crop((0, f * 16, 16, f * 16 + 16)).getdata()])
        sheet_img.paste(cell.resize((16 * S, 16 * S), Image.NEAREST), (10 + f * (16 * S + 4), y))
    y += 16 * S + 14
for k, shot in enumerate((forest, img_y)):  # the two real screens, x3 would not fit the sheet's width twice: x1.5
    sheet_img.paste(shot.resize((240, 216), Image.NEAREST), (10 + k * 250, y))
path = OUT_DIR / "yellow" / "contact_sheet_x3.png"
path.parent.mkdir(parents=True, exist_ok=True)
sheet_img.save(path)
print("contact sheet:", path)
check("sheet: written", path.exists())
gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
