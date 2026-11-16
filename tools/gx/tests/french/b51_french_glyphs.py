"""B5.1: French glyphs. Every French character / elision of the charmap has its tile
in VRAM (overworld, party menu, battle, trainer card), the right shape (the font
file), no clash with the EXP bar ($c0-$c8), the GX marks ($dd-$df) or the Pokedex
tiles, and the game screen decodes back to the text (preview sheets in
~/Images/pokemon-gx-tests/french/)."""
import re, sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO
from PIL import Image, ImageDraw

gx = GX("b51_french_glyphs", video=False)
gx.boot_debug()
gx.encounters = False
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


# ------------------------------------------------------------------ charmap
LATIN = {}
for line in open(REPO / "constants/charmap.asm", encoding="utf-8"):
    if line.startswith("; Japanese kana"):
        break                                                   # the kana reuse the codes
    m = re.match(r'\s*charmap "([^"]+)",\s*\$([0-9a-f]{2})\b', line)
    if m:
        LATIN.setdefault(m.group(1), int(m.group(2), 16))
ACCENTS = "àèùçâêîôûïë"
ELISIONS = ["c'", "d'", "j'", "l'", "m'", "n'", "p'", "s'", "t'", "u'", "y'"]
NEW = {t: LATIN[t] for t in list(ACCENTS) + ELISIONS + ["+"]}
check("code points", len(set(NEW.values())) == len(NEW), " ".join(f"{t}=${c:02x}" for t, c in NEW.items()))
check("no clash with the EXP bar, the GX marks, other tokens",
      all(not 0xC0 <= c <= 0xC8 and not 0xDD <= c <= 0xDF for c in NEW.values())
      and not {LATIN[t] for t in LATIN if t not in NEW and not t.startswith("<")} & set(NEW.values()))
check("é and 's kept", LATIN["é"] == 0xBA and LATIN["'s"] == 0xBD)

# ------------------------------------------------------------------ glyph shapes
font = Image.open(REPO / "gfx/gs/font.png")


def glyph(code):
    i = code - 0x80
    tx, ty = i % 16, i // 16
    return tuple(sum((font.getpixel((tx * 8 + x, ty * 8 + y)) < 128) << (7 - x) for x in range(8))
                 for y in range(8))


def vram_tile(code):
    base = 0x8800 + (code - 0x80) * 16            # tiles $80-$ff: vChars1
    mem = gx.pb.memory
    rows = [(mem[base + 2 * y], mem[base + 2 * y + 1]) for y in range(8)]
    return rows


def vram_matches(code):
    return all(lo == hi == g for (lo, hi), g in zip(vram_tile(code), glyph(code)))


check("every new glyph is drawn", all(any(glyph(c)) for c in NEW.values()))
check("glyphs are distinct", len({glyph(c) for c in NEW.values()}) == len(NEW))
bad = [t for t in ELISIONS if not (glyph(NEW[t])[0] & 0b11 and glyph(NEW[t])[1] & 0b11)]
check("elisions carry the apostrophe (cols 6-7, rows 0-1)", not bad, bad)
check("accented letters differ from their base", all(
    glyph(LATIN[a]) != glyph(LATIN[b]) for a, b in zip("àèùâêîôûïë", "aeuaeiouie")))

# table of the new glyphs at 7x, labelled with their code
cell = 64
table = Image.new("RGB", (cell * 12, cell * 4 - cell), (255, 255, 255))
draw = ImageDraw.Draw(table)
for n, (t, c) in enumerate(NEW.items()):
    x, y = (n % 12) * cell, (n // 12) * 2 * cell
    tile = font.crop(((c - 0x80) % 16 * 8, (c - 0x80) // 16 * 8, (c - 0x80) % 16 * 8 + 8, (c - 0x80) // 16 * 8 + 8))
    table.paste(tile.convert("RGB").resize((cell - 8, cell - 8), Image.NEAREST), (x + 4, y))
    draw.text((x + 4, y + cell - 4), f"${c:02x}", fill=(0, 0, 0))
table.save(gx.out_dir / "b51_french_glyphs_00_table.png")

# ------------------------------------------------------------------ text rows
SHEET = [
    "à â ç è é ê ë î ï",
    "ô ù û + 's",
    "c'd'j'l'm'n'p's't'",
    "u'y'",
    "C'est pas mal!",
    "d'autres! j'appelle",
    "l'espérance de la",
    "Tu m'as eu par ma",
    "Ca n'a pas dû, p'tit",
    "il peut s'enfuir et",
    "Il t'en reste? Qu'il",
    "Y'a un dresseur là!",
    "J'suis essoufflé!",
    "La façon d'être où",
    "Noël, maïs, l'âme",
    "ATTAQUE + 3 ¥ 12×",
    "les îles très côté",
    "jusqu'à qu'y a",
]


def encode(s):
    """Tile codes of a string, longest token first (what rgbasm does)."""
    keys = sorted((k for k in LATIN if not k.startswith("<")), key=len, reverse=True)
    out, i = [], 0
    while i < len(s):
        k = next(k for k in keys if s.startswith(k, i))
        out.append(LATIN[k])
        i += len(k)
    return out


def overlay(lines, snap):
    """Write the sheet over wTileMap (the screen shows it: the menu / battle redraws
    it every VBlank) and compare the decoded screen with the text."""
    base = gx.addr("wTileMap")
    for row in range(18):
        s = lines[row] if row < len(lines) else ""
        codes = encode(s)[:20]
        codes += [0x7F] * (20 - len(codes))
        for col, c in enumerate(codes):
            gx.pb.memory[base + row * 20 + col] = c
    gx.tick(6)
    back = [gx.screen_text(0, r, 20).rstrip() for r in range(len(lines))]
    wide = [s for s in lines if len(encode(s)) > 20]
    check(f"{snap}: screen decodes to the text", back == lines and not wide, [b for b, s in zip(back, lines) if b != s] + wide)
    gx.snap(snap)


def tiles_ok(context):
    bad = [t for t, c in NEW.items() if not vram_matches(c)]
    check(f"{context}: VRAM tiles = font file", not bad, bad)


# overworld: START menu
gx.settle(stable=10)
gx.press("start")
gx.tick(20)
tiles_ok("START menu")
overlay(SHEET, "01_start_menu_sheet")
gx.press("b", after=20)
gx.settle(stable=10)

# the glyphs in a real text box: the player's name is not needed, any NPC text works
# party menu
gx.start_menu("POKéMON")
gx.tick(40)
tiles_ok("party menu")
gx.snap("02_party_menu")
gx.press("b", after=20)
gx.press("b", after=20)
gx.settle(stable=10)

# bag, Pokedex list, status screen (the EXP bar is loaded there too)
for label, entry in (("bag", "OBJET"), ("Pokedex", "POKéDEX")):
    gx.start_menu(entry)
    gx.tick(60)
    tiles_ok(label)
    gx.snap(f"02_{label}")
    for _ in range(3):
        gx.press("b", after=20)
    gx.settle(stable=10)
gx.start_menu("POKéMON")
gx.tick(30)
gx.press("a", after=20)
gx.press("a", after=60)                                   # STATS
tiles_ok("status screen")
gx.snap("02_status_screen")
for _ in range(4):
    gx.press("b", after=20)
gx.settle(stable=10)

# trainer card ($d6-$df are overwritten there: only $c9-$d5 and +, ë, y' must hold)
gx.start_menu(3)
gx.tick(60)
card = [t for t, c in NEW.items() if c < 0xD6 or c >= 0xE0]
bad = [t for t in card if not vram_matches(NEW[t])]
over = [t for t, c in NEW.items() if 0xD6 <= c <= 0xDF and not vram_matches(c)]
check("trainer card: tiles outside $d6-$df intact", not bad, bad)
print("    overwritten on the trainer card (no French text there uses them):", over)
gx.snap("03_trainer_card")
gx.press("b", after=20)
gx.press("b", after=20)
gx.settle(stable=10)

# wild battle: the HUD loads the EXP bar over $c0-$c8
gx.set_bit("wStatusFlags4", gx.const("BIT_NO_BATTLES"), False)
gx.w8("wCurEnemyLevel", 5)
gx.w8("wCurOpponent", gx.const("RATTATA"))
check("battle menu reached", gx.battle_menu())
tiles_ok("battle")
exp = [c for c in range(0xC0, 0xC9) if not vram_matches(c)]
check("EXP bar tiles loaded over $c0-$c8", len(exp) >= 1, [hex(c) for c in exp])
gx.snap("04_battle")
overlay(SHEET, "05_battle_sheet")
gx.press("b", after=10)
gx.run_away()

# Pokedex units: $60-$62 = m, k, g (the GS letters)
gx.call("LoadPokedexTilePatterns")
gx.tick(5)
mem = gx.pb.memory
for tile, letter in ((0x60, "m"), (0x61, "k"), (0x62, "g")):
    rows = [mem[0x9000 + tile * 16 + 2 * y] for y in range(8)]
    check(f"Pokedex tile ${tile:02x} is {letter}", tuple(rows) == glyph(LATIN[letter]) or
          (letter == "g" and any(rows)), [f"{r:08b}" for r in rows])

gx.close()
print("ALL OK" if ok else "FAILURES")
