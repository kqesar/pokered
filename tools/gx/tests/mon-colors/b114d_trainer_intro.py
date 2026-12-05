"""11.4 (c) fix: the battle intro's pictures and their colours (docs/mon-colors.md, "Trainers and the player").

Since 11.3 every intro drew the trainer and the player's back picture in grey: DeterminePaletteID received the species 0 and
converted it with IndexToPokedex, which read PokedexOrder[255] (past its table). Now the species word 0 is tested before any
conversion and goes to the class palette (TrainerPalettes[wTrainerClass]), the player's back picture to PAL_HERO; the RED and
YELLOW sprite styles keep what 10.0 showed by luck (PAL_VERMILION, recorded in trainer_intro_10_0.json by GX_RECORD_10_0=<file>
on the 10.0 debug ROM, GX_ROM_DIR).
Pixels: the colours of the trainer's picture and of the player's back picture at "veut se battre!", every trainer class, GBC
sprite style; the RED / YELLOW styles x 4 classes against the 10.0 recording; the link opponent, the class guard, the species
words by direct calls; the picture that scrolls back in after a win. Contact sheet:
~/Images/pokemon-gx-tests/mon-colors/trainer_intro.png"""
import io
import json
import os
import re
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, OUT_DIR, REPO
from battle16_tools import Battle16
from PIL import Image, ImageDraw

RECORD = os.environ.get("GX_RECORD_10_0")
gx = GX("b114d_trainer_intro")
gx.boot_debug()
gx.encounters = False
C = gx.const
B = Battle16(gx)
ok = True
JSON = pathlib.Path(__file__).with_name("trainer_intro_10_0.json")


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


# ---- the source's tables
def rgb(v):
    return tuple(c * 8 for c in v)  # PyBoy shows a 5-bit channel as c << 3


sgb = {m[1]: [int(x) for x in m[0].replace(" ", "").split(",")]
       for m in re.findall(r"RGB ([\d, ]+);\s*(PAL_\w+)", (REPO / "data/sgb/sgb_palettes.asm").read_text() + (REPO / "data/sgb/johto_trainer_palettes.asm").read_text())}
classic = (REPO / "data/sgb/sgb_palettes_classic.asm").read_text()
red_tab, yellow_tab = classic.split("SuperPalettesYellow:")
classic_tabs = {n: {m[1]: [int(x) for x in m[0].replace(" ", "").split(",")] for m in re.findall(r"RGB ([\d, ]+);\s*(PAL_\w+)", t)}
                for n, t in (("RED", red_tab), ("YELLOW", yellow_tab))}
trainer_pals = re.findall(r"db (PAL_\w+)", (REPO / "data/pokemon/palettes.asm").read_text().split("TrainerPalettes:")[1]
                          .split("assert_table_length")[0] + (REPO / "data/trainers/johto_palettes.inc").read_text())  # + the Johto rows (14t)
classes = [(m.group(1), int(m.group(2), 16)) for m in re.finditer(r"trainer_const (\w+)\s*; \$([0-9A-F]+)",
                                                                  (REPO / "constants/trainer_constants.asm").read_text() + (REPO / "constants/johto_trainer_classes.asm").read_text())]
check("one palette per class in TrainerPalettes", len(trainer_pals) == len(classes) == C("NUM_TRAINERS") + 1, (len(trainer_pals), len(classes)))


def colours(pal, table=None):
    v = (table or sgb)[pal] if pal in (table or sgb) else sgb[pal]
    return [rgb(v[3 * k:3 * k + 3]) for k in range(4)]


# ---- the intro, as pixels
TRAINER_BOX, BACK_BOX = (96, 0, 152, 56), (8, 40, 64, 96)


def crop_colours(img, box):
    return sorted({img.getpixel((x, y)) for x in range(box[0], box[2]) for y in range(box[1], box[3])})


def options(sprite=0, palette=0):
    gx.w8("wOptions2", (gx.r8("wOptions2") & ~0x0F) | sprite | palette)


start = io.BytesIO()
gx.pb.save_state(start)
SPRITE = {"GBC": 0, "RED": C("SPRITE_STYLE_RED"), "YELLOW": C("SPRITE_STYLE_YELLOW")}
PALETTE = {"GBC": 0, "RED": C("PALETTE_STYLE_RED"), "YELLOW": C("PALETTE_STYLE_YELLOW")}


def intro(cls, sprite="GBC", palette="GBC", no=1):
    """Start a trainer battle of `cls` from the saved overworld; the screen (160x144) at the first text and the party count."""
    start.seek(0)
    gx.pb.load_state(start)
    gx.hits = {k: 0 for k in gx.hits}
    options(SPRITE[sprite], PALETTE[palette])
    gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
    gx.w8("wTrainerNo", no)
    gx.set_opponent_trainer(cls)
    for f in range(3000):
        if gx.on_screen("veut"):
            gx.tick(10)
            return gx.pb.screen.image.convert("RGB").copy()
        gx.tick()
    return None


# the RED and YELLOW sprite styles: what 10.0 showed (PAL_VERMILION for the trainer and the back picture), pixel for pixel
SAMPLE = ("YOUNGSTER", "BROCK", "RIVAL1", "GIOVANNI")
combos = (("RED", "GBC"), ("YELLOW", "GBC"), ("RED", "RED"), ("YELLOW", "YELLOW"))
now, classic_shots = {}, {}
for sprite, palette in combos:
    for name in SAMPLE:
        img = intro(name, sprite, palette)
        now[f"{sprite}/{palette}/{name}"] = [crop_colours(img, TRAINER_BOX), crop_colours(img, BACK_BOX)]
        classic_shots[f"{sprite}-{palette[0]} {name}"] = img
if RECORD:
    pathlib.Path(RECORD).write_text(json.dumps(now))
    print("recorded", RECORD)
    gx.close()
    sys.exit(0)
shots = {}
old = json.loads(JSON.read_text())
diff = [k for k in old if [[list(c) for c in v] for v in now[k]] != old[k]]
check("RED / YELLOW sprite styles (x palette styles): the trainer's and the back picture's colours are 10.0's", not diff, diff[:3])
for sprite, palette in combos:
    pal = colours("PAL_VERMILION", classic_tabs[palette] if palette != "GBC" else None)
    t = now[f"{sprite}/{palette}/YOUNGSTER"]
    check(f"{sprite}/{palette}: PAL_VERMILION's colours", set(t[0]) <= set(pal) and set(t[1]) <= set(pal) and len(set(t[0])) >= 3)


# every class, GBC style: the trainer's picture is drawn with its class palette, the back picture with PAL_HERO
bad_trainer, bad_back, flat = [], [], []
for name, cid in classes[1:]:
    img = intro(name)
    if img is None:
        bad_trainer.append((name, "no intro"))
        continue
    shots[name] = img
    t, b = crop_colours(img, TRAINER_BOX), crop_colours(img, BACK_BOX)
    pal = colours(trainer_pals[cid])
    if not set(t) <= set(pal) or len(set(t) & {pal[1], pal[2]}) < 2:
        bad_trainer.append((name, trainer_pals[cid], t))
    if not set(b) <= set(colours("PAL_HERO")) or len(set(b) & {colours("PAL_HERO")[1], colours("PAL_HERO")[2]}) < 2:
        bad_back.append((name, b))
    if len(t) < 3:
        flat.append(name)
check(f"GBC style, all {len(classes) - 1} classes: the trainer's picture has exactly its class palette's colours (two middle ones at least)",
      not bad_trainer, bad_trainer[:3])
check("GBC style, all classes: the player's back picture has the hero palette", not bad_back, bad_back[:2])
check("GBC style: every picture has at least 3 colours (not flat)", not flat, flat)
# one palette per class, not one for all: the classes of the same trainer type stay apart from the others
check("the classes do not all share one palette", len({trainer_pals[c] for _, c in classes[1:]}) >= 40,
      len({trainer_pals[c] for _, c in classes[1:]}))
named = {"YOUNGSTER": "PAL_YOUNGSTER", "BROCK": "PAL_BROCK", "GIOVANNI": "PAL_GIOVANNI", "RIVAL1": "PAL_GARY1",
         "RIVAL2": "PAL_GARY2", "RIVAL3": "PAL_GARY3", "LANCE": "PAL_LANCE", "JESSIE_JAMES": "PAL_ROCKET"}
check("gym leaders, the Rival, Giovanni, Lance, Jessie and James: their own palettes", all(trainer_pals[dict(classes)[k]] == v for k, v in named.items()))

# ---- the routines by direct calls
options(0, 0)
gx.w8("wLinkState", 0)


def det(fn, lo, hi=0, cls=None, link=False, sprite="GBC"):
    options(SPRITE[sprite], 0)
    gx.w8("wLinkState", C("LINK_STATE_BATTLING") if link else 0)
    gx.w8("wTrainerClass", C(cls) if isinstance(cls, str) else (cls or 0))
    gx.w8("wCurSpeciesHi", hi)
    r = gx.call(fn, regs={"A": lo})["A"]
    left = (gx.r8("wCurSpeciesHi"), gx.r8("wPokedexNumHi"))
    gx.w8("wLinkState", 0)
    return r, left


PAL = {n: i for i, n in enumerate(re.findall(r"^\s*const (PAL_\w+)", (REPO / "constants/palette_constants.asm").read_text(), re.M))}
HERO, MON, VERM, EGG = (C(n) for n in ("PAL_HERO", "PAL_MON", "PAL_VERMILION", "PAL_EGG"))
for fn in ("DeterminePaletteID", "DetermineBackSpritePaletteID"):
    tr = lambda cls: (C(trainer_pals[C(cls)]) if fn == "DeterminePaletteID" else HERO)
    r, left = det(fn, 0, 0, "BROCK")
    check(f"{fn}(0, 0) = {'BROCK' if fn == 'DeterminePaletteID' else 'the hero'}'s palette, both bytes consumed", r == tr("BROCK") and left == (0, 0), (r, left))
    r, left = det(fn, 0, 0, "BROCK", sprite="RED")
    check(f"{fn}(0, 0) in the RED sprite style = PAL_VERMILION (10.0)", r == VERM and left == (0, 0), (r, left))
    r, _ = det(fn, 0, 0, "BROCK", link=True)
    check(f"{fn}(0, 0) in a link battle: PAL_HERO", r == HERO, r)
    r, left = det(fn, 0, 1, "BROCK")
    check(f"{fn}(0, 1) (a Johto species with a low byte 0) is a species: PAL_MON, not a trainer", r == MON and left == (0, 0), (r, left))
    for lo in (0xC5, 0xC8, 0xFE, 0xFF):  # EGG and ids past PokedexOrder: no table is read
        r, left = det(fn, lo, 0, "BROCK")
        check(f"{fn}({lo:#x}, 0): {'PAL_EGG' if lo == 0xC5 else 'PAL_MON'}, nothing read past the tables",
              r == (EGG if lo == 0xC5 else MON) and left == (0, 0), (r, left))
    r, left = det(fn, C("PIKACHU"), 0, "BROCK")
    check(f"{fn}(PIKACHU): PAL_MON in the GBC style", r == MON and left == (0, 0), (r, left))
    r, left = det(fn, C("PIKACHU"), 0, "BROCK", sprite="RED")
    check(f"{fn}(PIKACHU): a classic palette in the RED style", r not in (MON, VERM, HERO) and left == (0, 0), (r, left))
for cls in (C("NUM_TRAINERS") + 1, 0x80, 0xFF):
    r, _ = det("DeterminePaletteID", 0, 0, cls)
    check(f"DeterminePaletteID(0, 0), wTrainerClass = {cls:#x} (past TrainerPalettes): PAL_HERO, no read past the table", r == HERO, r)
r, _ = det("DeterminePaletteID", C("MON_GHOST"), 0, "YOUNGSTER")
check("the ghost (no Pokédex number) keeps taking the class palette", r == C("PAL_YOUNGSTER"), r)
r, _ = det("DetermineBackSpritePaletteID", C("MON_GHOST"), 0, "YOUNGSTER", sprite="RED")
check("the back picture of an id with no Pokédex number keeps PAL_HERO in every style", r == HERO, r)

# ---- the picture that scrolls back in after a win keeps its colours (_ScrollTrainerPicAfterBattle clears the word too)
start.seek(0)
gx.pb.load_state(start)
options(0, 0)
scroll = {"hit": False, "hi": None, "pal": []}
b, a = gx.sym["_ScrollTrainerPicAfterBattle"]
gx.pb.hook_register(b, a, lambda _: scroll.update(hit=True), None)
b, a = gx.sym["DeterminePaletteID"]  # (the word it receives for the picture that scrolls back in)
gx.pb.hook_register(b, a, lambda _: scroll["pal"].append((gx.pb.register_file.A, gx.r8("wCurSpeciesHi"))) if scroll["hit"] else None, None)
parties = (REPO / "data/trainers/parties.asm").read_text()
n_y = len(re.findall(r"^\s+(?:party_flat|trainer_party)\b", parties.split("YoungsterData:")[1].split("IF DEF(_DEBUG)")[0], re.M))
B.make_party((C("PIKACHU"), 70))
B.start_trainer("YOUNGSTER", n_y + 1)  # the debug party: its last member is a species of 256 and above
check("the debug YOUNGSTER party ends with a species of 256 and above", "TEST_MON" in (REPO / "data/trainers/debug_parties.asm").read_text())
gx.ko_enemy_party()
gx.w16("wEnemyMonHP", 1)
B.fire_move()
shot, t0 = None, None
for f in range(6000):
    if scroll["hit"] and t0 is None:
        t0 = f
    if t0 is not None and f - t0 == 40:  # the picture is in, the text that follows still waits for A
        shot = gx.pb.screen.image.convert("RGB").copy()
        break
    if t0 is None and f % 30 == 29:
        gx.press("a", after=0)
    gx.tick()
check("after the win the trainer's picture scrolls back in", shot is not None)
if shot is not None:
    pal = colours("PAL_YOUNGSTER")
    t = crop_colours(shot, TRAINER_BOX)
    check("the scrolling picture keeps the class palette (the last enemy was a species of 256 and above)",
          set(t) <= set(pal) and len(set(t) & {pal[1], pal[2]}) == 2, t)
    check("the palette routine gets the species word 0 for the picture that scrolls back in", scroll["pal"] and all(p == (0, 0) for p in scroll["pal"]),
          scroll["pal"])
    shots["scroll after win"] = shot

# ---- the contact sheet: every class (GBC), then the classic styles
out = OUT_DIR / "mon-colors"
out.mkdir(parents=True, exist_ok=True)
shots.update(classic_shots)
cells = [(k, v) for k, v in shots.items()]
cols, w, h = 8, 56 * 2 * 2 + 12, 56 * 2 + 14
sheet = Image.new("RGB", (cols * w, ((len(cells) + cols - 1) // cols) * h), (40, 40, 40))
d = ImageDraw.Draw(sheet)
for i, (k, img) in enumerate(cells):
    x, y = i % cols * w, i // cols * h
    sheet.paste(img.crop(TRAINER_BOX).resize((112, 112), Image.NEAREST), (x + 2, y + 12))
    sheet.paste(img.crop(BACK_BOX).resize((112, 112), Image.NEAREST), (x + 118, y + 12))
    d.text((x + 2, y + 1), k[:28], fill=(255, 255, 255))
sheet.save(out / "trainer_intro.png")
print("sheet", out / "trainer_intro.png")

gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
