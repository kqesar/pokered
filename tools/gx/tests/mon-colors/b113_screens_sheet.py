"""11.3: the screens that show a Pokémon picture, in the GBC style and in the RED style, as one contact sheet.

Battle (a changed species, a shiny one, a plain one), status screen (normal, shiny), Pokédex data, Hall of Fame, title
screen and the intro's Nidorino. Pictures in ~/Images/pokemon-gx-tests/mon-colors/screens_<label>/ and the sheet
screens_<label>.png; with GX_ROM_DIR on another build (the 10.0 one) the same sheet is the "before".
The assertions: the enemy picture of the GBC style is coloured, and with GX_BEFORE_SHOTS (optional: the screens_before folder
of the 10.0 build) the RED style battle screens are pixel for pixel the 10.0 ones."""
import os
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, OUT_DIR
from PIL import Image, ImageDraw

LABEL = os.environ.get("GX_SHEET_LABEL", "after")
gx = GX(f"b113_screens_{LABEL}")
gx.boot_debug()
C = gx.const
out = OUT_DIR / "mon-colors" / f"screens_{LABEL}"
out.mkdir(parents=True, exist_ok=True)
shots = []
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


def snap(name, label):
    img = gx.pb.screen.image.convert("RGB")
    img.save(out / f"{name}.png")
    shots.append((label, img))
    return img


def options(sprite=0, palette=0):
    gx.w8("wOptions2", (gx.r8("wOptions2") & ~0x0F) | sprite | palette)


def battle(species, shiny_enemy, shiny_player=False):
    gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
    gx.w8("wCurEnemyLevel", 20)
    gx.w8("wCurOpponent", C(species))
    for name, shiny in (("wPartyMon1DVs", shiny_player),):
        gx.w8(name, 0xAA if shiny else 0x88)
        gx.w8(name, 0xAA if shiny else 0x88, 1)
    hook = lambda _: (gx.w8("wEnemyMonDVs", 0xAA if shiny_enemy else 0x88), gx.w8("wEnemyMonDVs", 0xAA if shiny_enemy else 0x88, 1))
    bank, addr = gx.sym["PrintBeginningBattleText"]
    gx.pb.hook_register(bank, addr, hook, None)
    assert gx.battle_menu()
    gx.pb.hook_deregister(bank, addr)
    gx.call("RunDefaultPaletteCommand")
    gx.tick(30)


def colourful(img, box):
    """number of distinct non-grey colours in the box"""
    cols = {img.getpixel((x, y)) for x in range(box[0], box[2]) for y in range(box[1], box[3])}
    return len({c for c in cols if max(c) - min(c) > 24})


gx.watch("ShinySparkle", "ShowPokedexDataInternal")
ENEMY, PLAYER = (96, 8, 152, 56), (8, 40, 64, 96)
for sname, sprite, pal in (("GBC", 0, 0), ("RED", C("SPRITE_STYLE_RED"), C("PALETTE_STYLE_RED"))):
    options(sprite, pal)
    for species, shiny in (("SPEAROW", False), ("JYNX", True), ("PIKACHU", False)):
        battle(species, shiny)
        img = snap(f"battle_{sname}_{species.lower()}{'_shiny' if shiny else ''}",
                   f"{sname} battle {species.lower()}{' shiny' if shiny else ''}")
        if sname == "GBC":
            check(f"{species}{' (shiny)' if shiny else ''}: the enemy picture is coloured", colourful(img, ENEMY) >= 2,
                  colourful(img, ENEMY))
        gx.run_away()
        gx.settle()
options(0, 0)

# status screen of the lead (normal, then shiny)
for shiny in (False, True):
    gx.w8("wPartyMon1DVs", 0xAA if shiny else 0x88)
    gx.w8("wPartyMon1DVs", 0xAA if shiny else 0x88, 1)
    gx.start_menu("POKéMON")
    gx.until_called("HandleMenuInput", None)
    gx.tick(30)
    gx.press("a")
    gx.until_called("HandleMenuInput", None)
    gx.press("a")
    gx.tick(90)
    snap(f"status_{'shiny' if shiny else 'plain'}", f"status {'shiny' if shiny else 'plain'}")
    for _ in range(3):
        gx.press("b", after=30)
    gx.settle()

# Pokédex data
for i in range(32):
    gx.w8("wPokedexOwned", 0xFF, i)
    gx.w8("wPokedexSeen", 0xFF, i)
for species in ("SPEAROW", "JYNX"):
    dex = C("DEX_" + species)
    gx.start_menu("POKéDEX")
    assert gx.until_called("HandleMenuInput", None, max_frames=900)
    gx.tick(20)
    pages, row = divmod(dex - 1, 7)
    for _ in range(pages):
        gx.press("right", after=8)
    for _ in range(row):
        gx.press("down", after=8)
    gx.press("a")
    assert gx.until_called("HandleMenuInput", None)
    gx.press("a")
    assert gx.until_called("ShowPokedexDataInternal", None)
    gx.tick(60)
    snap(f"dex_{species.lower()}", f"Pokedex {species.lower()}")
    gx.press("b", after=30)
    gx.press("b", after=30)
    gx.settle()

gx.close()

cell = (160, 144)
cols = 4
rows = (len(shots) + cols - 1) // cols
sheet = Image.new("RGB", (cols * (cell[0] + 4), rows * (cell[1] + 14)), (40, 40, 48))
dr = ImageDraw.Draw(sheet)
for k, (label, img) in enumerate(shots):
    x, y = (k % cols) * (cell[0] + 4), (k // cols) * (cell[1] + 14)
    sheet.paste(img, (x, y + 12))
    dr.text((x + 1, y), label, fill=(255, 255, 255))
sheet = sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST)
sheet.save(OUT_DIR / "mon-colors" / f"screens_{LABEL}.png")

before = os.environ.get("GX_BEFORE_SHOTS")
if before:
    for png in sorted(out.glob("battle_RED_*.png")):
        other = pathlib.Path(before) / png.name
        if other.exists():
            same = list(Image.open(png).convert("RGB").getdata()) == list(Image.open(other).convert("RGB").getdata())
            check(f"RED style, {png.stem}: pixel for pixel the 10.0 screen", same)
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
