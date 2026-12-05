"""Lot 14t: the battle pictures and palettes of the Johto trainer classes, as the game draws them (docs/johto-trainers.md).

For each of the Johto classes the intro of a real battle is run (debug ROM) and the trainer's box of the screen is compared pixel for
pixel with what the sources say it must be: Crystal's picture (the png the class's table row points to, found through the picture label) painted
with the colours of the class's palette (`TrainerPalettes`, then `sgb_palettes.asm`); the name on the text box is the class's French name.
The pictures live in three sections ("Trainer Pics", "Johto Trainer Pics 1" and "2": the pointer says which), so the three paths of
`_LoadTrainerPic` are all exercised. Then the contact sheet, x3 nearest: every Johto class's real screen crop with its class and palette.

Output: ~/Images/pokemon-gx-tests/johto-trainers/contact_sheet_x3.png (LOOK at it)."""
import re
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO
from PIL import Image, ImageDraw

gx = GX("b14t_pics", video=False, feature="johto-trainers")
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


def src(path):
    return (REPO / path).read_text()


def rgb(v):
    return tuple(c * 8 for c in v)  # PyBoy shows a 5-bit channel as c << 3


# ---- the tables of the sources
classes = re.findall(r"trainer_const (J_\w+)", src("constants/johto_trainer_classes.asm"))
names = re.findall(r'li "([^"]+)"', src("data/trainers/johto_names.inc"))
pic_rows, pic_flag = [], []
for label, flag in re.findall(r"pic_money (\w+)( [|-] TRAINER_PIC_JOHTO_[12])?", src("data/trainers/johto_pic_money.inc")):
    pic_rows.append(label)
    pic_flag.append({"": "Trainer Pics", " | TRAINER_PIC_JOHTO_1": "Johto Trainer Pics 1", " - TRAINER_PIC_JOHTO_2": "Johto Trainer Pics 2"}[flag])
pals_of = re.findall(r"db (PAL_\w+)", src("data/trainers/johto_palettes.inc"))
assert len(classes) == len(names) == len(pic_rows) == len(pals_of)
check("the sources list the same number of classes in every table", len(classes) == 53, len(classes))
sgb = {}
for m in re.finditer(r"RGB ([\d, ]+);\s*(PAL_\w+)", src("data/sgb/sgb_palettes.asm") + src("data/sgb/johto_trainer_palettes.asm")):
    sgb[m.group(2)] = [int(x) for x in m.group(1).replace(" ", "").split(",")]
png_of = {}
for text in (src("gfx/pics.asm").split("TrainerPics::")[1].split("ENDC")[0], src("gfx/johto_trainer_pics.asm")):
    for label, path in re.findall(r'^(\w+)::\s+INCBIN "([^"]+)\.pic"', text, re.M):
        png_of[label] = REPO / (path + ".png")
SHADE = {255: 0, 170: 1, 85: 2, 0: 3}


def expected(label, pal):
    colours = [rgb(sgb[pal][3 * k:3 * k + 3]) for k in range(4)]
    g = Image.open(png_of[label]).convert("L")
    out = Image.new("RGB", g.size)
    out.putdata([colours[SHADE[v]] for v in g.getdata()])
    return out


def locate(frame, want):
    """The (x, y) of `want` in the frame, exact, searching the trainer's box (the picture sits at about x 96, y 0)."""
    fw = frame.load()
    ww = want.load()
    for y0 in range(0, 9):
        for x0 in range(88, 105):
            if all(fw[x0 + x, y0 + y] == ww[x, y] for y in range(0, 56, 3) for x in range(0, 56, 3)):
                if all(fw[x0 + x, y0 + y] == ww[x, y] for y in range(56) for x in range(56)):
                    return x0, y0
    return None


crops = []
bad = []
sections = {"Trainer Pics": 0, "Johto Trainer Pics 1": 0, "Johto Trainer Pics 2": 0}
for cls, name, label, pal in zip(classes, names, pic_rows, pals_of):
    gx.reboot(save=False)
    gx.boot_debug()
    gx.encounters = False
    gx.set_opponent_trainer(cls)
    gx.w8("wTrainerNo", 1)
    gx.wait_until(gx.in_battle, 900)
    gx.wait_until(lambda: "veut" in gx.screen_text(1, 14, 18) or "veut" in gx.screen_text(1, 16, 18), 900)
    gx.tick(30)
    frame = gx._frame_image().convert("RGB")
    got_name = gx.screen_text(1, 14, 18).split(" veut")[0].strip()
    want = expected(label, pal)
    at = locate(frame, want)
    sections[pic_flag[len(crops)]] += 1
    if at is None:
        bad.append((cls, "picture"))
    if got_name != name and got_name.replace("\x5c", "é") != name:  # the screen text is the tile text
        bad.append((cls, "name", got_name, name))
    crops.append((cls, pal, frame.crop((88, 0, 160, 64)) if at is None else frame.crop((at[0] - 8, 0, at[0] + 64, 64)), at))
check("all the classes: the picture on screen is Crystal's, in the colours of the class's palette, and the name is right", not bad, bad[:6])
check("the three paths of _LoadTrainerPic are exercised", all(v > 0 for v in sections.values()), sections)

# ---- the contact sheet
S = 3
COLS = 8
cw, ch = 72 * S, 64 * S + 28
rows = (len(crops) + COLS - 1) // COLS
sheet = Image.new("RGB", (COLS * cw + 10, rows * ch + 10), (255, 255, 255))
d = ImageDraw.Draw(sheet)
for i, (cls, pal, im, at) in enumerate(crops):
    x, y = 5 + (i % COLS) * cw, 5 + (i // COLS) * ch
    sheet.paste(im.resize((72 * S, 64 * S), Image.NEAREST), (x, y))
    d.text((x + 2, y + 64 * S + 2), cls[2:], fill=(0, 0, 0))
    d.text((x + 2, y + 64 * S + 13), pal[4:] + ("" if at else "  NOT FOUND"), fill=(90, 90, 90))
out = gx.out_dir
out.mkdir(parents=True, exist_ok=True)
sheet.save(out / "contact_sheet_x3.png")
print(f"contact sheet: {out / 'contact_sheet_x3.png'} ({len(crops)} classes)")
gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
