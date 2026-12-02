"""B8.7: the hatching scene on the Gen 3 style night screen (engine/pokemon/hatch.asm + engine/gfx/night_screen.asm, docs/evolution.md,
docs/breeding.md "Hatching"), played for real and recorded frame by frame, for a normal egg and a shiny one:
  - the egg wobbles and cracks as before (OAM 0-3 cracks) on the night blue: slot 0 = the egg's palette with colour 0 night blue, the text
    box (tile map rows 12-17) on slot 1 = the night palette, white text on blue;
  - from the 2nd crack on, sparkles gather into the egg: OAM 12-23, tiles 5 / 6 (after the 4 of the shell), object palette 1, one pair more
    every 8 frames, never below the text box, shrinking towards the egg; the cracks (OAM 0-3) are untouched;
  - the flash: every colour white (the text box included), the hatchling's picture under it, fading in from white to its real colours (shiny
    ones for a shiny egg: exactly what the whole-screen command and ApplyHatchShinyColors give) while the sparkles burst out and the 8
    pieces of shell (OAM 0-7, object palette 0) fly off; then nothing is left in OAM, and the text "Bravo!" is in the real colours;
  - the overworld's sprite tiles are back at the end, and the BG map $9800 (tile ids, attributes) and BG tiles are the map's, as when
    the scene started (the evolution scene borrows $9800, B8 final review RB2: the hatching scene must leave it alone too).
Writes the contact sheet b87c_hatch_sheet.png (x3, nearest) to ~/Images/pokemon-gx-tests/evolution/."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from PIL import Image, ImageDraw
from harness import GX
import breeding_tools as B
import hatch_tools as HT

gx = GX("b87c_hatch_screen", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


ROM = gx.rom_path.read_bytes()
BG, OBJ, MAP = C("W2_BgPaletteData"), C("W2_SprPaletteData"), C("W2_TilesetPaletteMap")


def words(base, n=4):
    raw = gx.pb.memory[2, base:base + 2 * n]
    return [raw[2 * i] | raw[2 * i + 1] << 8 for i in range(n)]


def rom_words(label, n=4):
    bank, addr = gx.sym[label]
    off = bank * 0x4000 + (addr & 0x3FFF if bank else addr)
    return [ROM[off + 2 * i] | ROM[off + 2 * i + 1] << 8 for i in range(n)]


def rgb(w):
    return ((w & 31) << 3, (w >> 5 & 31) << 3, (w >> 10 & 31) << 3)


NIGHT, WHITE, SPARKLE = (rom_words(x) for x in ("NightPalette", "NightWhitePalette", "NightSparklePalette"))
NIGHT_RGB = {rgb(w) for w in NIGHT}
CX, CY = 86, 82                                     # HATCH_CENTER_X / Y
BOTTOM = 104                                        # NIGHT_BOTTOM
sparkle_off = gx.sym["ShinySparkleGFX"][0] * 0x4000 + (gx.sym["ShinySparkleGFX"][1] & 0x3FFF)
SPARKLE_GFX = bytes(ROM[sparkle_off:sparkle_off + 48])
SHINY_DVS = (0xEA, 0xAA)


def reference(species, slot=None, shiny=False):
    """Slot 0 colours the game gives `species` (or EGG) on the whole screen, shiny ones for party mon `slot`."""
    gx.w8("wWholeScreenPaletteMonSpecies", C(species))
    gx.call("RunPaletteCommand", regs={"B": C("SET_PAL_POKEMON_WHOLE_SCREEN"), "C": 0})
    if shiny:
        gx.w8("wCurPartySpecies", C(species))
        gx.w8("wWhichPokemon", slot)
        gx.call("ApplyHatchShinyColors")
    pal = words(BG)
    gx.call("RunDefaultPaletteCommand")
    return pal


def radius(e):
    return (((e[1] - CX) * 2 / 3) ** 2 + (e[0] - CY) ** 2) ** 0.5


class Rec:
    def __init__(self, f):
        self.f = f
        self.bg, self.t1, self.obj0, self.obj1 = words(BG), words(BG + 8), words(OBJ), words(OBJ + 8)
        raw = gx.pb.memory[gx.addr("wShadowOAM"):gx.addr("wShadowOAM") + 160]
        self.oam = [tuple(raw[4 * i:4 * i + 4]) for i in range(40)]
        self.map_top = gx.pb.memory[2, MAP + 2 * 20]            # a tile of the picture area
        self.map_box = gx.pb.memory[2, MAP + 13 * 20 + 3]       # a tile of the text box
        self.tiles = bytes(gx.pb.memory[0x8000:0x8070])
        self.img = gx.pb.screen.image.convert("RGB").copy()
        self.text = gx.screen_text(1, 14, 18) + gx.screen_text(1, 16, 18)


def vis(e):
    return 0 < e[0] < 160                         # (160: hidden, as HideSprites does)


def sparkles(r):
    return [e for e in r.oam[12:24] if vis(e)]


def cracks(r):
    return sum(1 for e in r.oam[:4] if e[0] == 85 and e[2] in (0, 1))


def trend(recs, sign, a=0, b=None):
    """Share of the 8-frame windows (restarts left out) in which a sparkle's radius moved the right way."""
    good = tot = 0
    for k in range(12):
        s = [radius(r.oam[12 + k]) if vis(r.oam[12 + k]) else None for r in recs[a:b]]
        for p, q in zip(s, s[8:]):
            if p is not None and q is not None and abs(q - p) < 15:
                tot += 1
                good += sign * (q - p) > 2
    return good / max(1, tot)


def hatch(species, dvs, label):
    B.set_party_size(gx, 3)
    slot = HT.add_egg(gx, species, cycles=1, dvs=(0x88, 0x88))
    HT.set_dvs(gx, slot, dvs)
    W.hop()
    gx.w8("wHappinessStepCount", 0x7F)
    hatcher.scenes = gx.hits["HatchOne"]
    vs_before = bytes(gx.pb.memory[0x8000:0x8080])
    egg_ref = reference("EGG")
    recs, bg = [], []
    pre = bg_state()                    # the BG tiles before the text that comes with the scene

    def on_frame():
        if not bg and gx.hits["HatchOne"] > hatcher.scenes:
            bg.append(bg_state())       # the BG map as the scene finds it (the step that hatched the egg is over)
        recs.append(Rec(len(recs)))
    W.hop(settle=1)
    assert hatcher.run(["no"], on_frame=on_frame), f"{label}: the scene did not finish"
    gx.tick(30)
    recs = recs[next(i for i, r in enumerate(recs) if "bouger" in r.text):]      # (the scene: from its first text)
    return recs, slot, vs_before, egg_ref, bg[0][:2] + pre[2:]


ANIMATED = set(range(0x9030, 0x9040)) | set(range(0x9140, 0x9150))     # the water and flower tiles move on their own


def bg_state():
    """The BG map $9800 (tile ids, VRAM bank 0; attributes, bank 1) and the BG tile data $8800-$97FF but the animated tiles."""
    m = gx.pb.memory
    return (bytes(m[0, a] for a in range(0x9800, 0x9C00)), bytes(m[1, a] for a in range(0x9800, 0x9C00)),
            bytes(m[0, a] for a in range(0x8800, 0x9800) if a not in ANIMATED))


hatcher = HT.Hatch(gx)
W = HT.Walker(gx)
results = {}
for label, species, dvs in (("normal", "EEVEE", (0x88, 0x88)), ("shiny", "PIDGEY", SHINY_DVS)):
    recs, slot, vs_before, egg_ref, bg_before = hatch(species, dvs, label)
    is_shiny = dvs == SHINY_DVS
    baby_ref = reference(species, slot, is_shiny)
    wobble = []
    for r in recs:
        if "bouger" not in r.text or r.bg[1:] != egg_ref[1:]:
            break
        wobble.append(r)
    night_egg = [r for r in wobble if r.bg[0] == NIGHT[0]]
    check(f"{label}: the egg's wobble is on the night blue: slot 0 colour 0 = night blue, colours 1-3 = the egg's", len(wobble) > 250 and len(night_egg) == len(wobble)
          and all(r.bg[1:] == egg_ref[1:] for r in wobble), (len(wobble), len(night_egg), [hex(w) for w in wobble[0].bg]))
    check(f"{label}: the text box is on slot 1 = the night palette (map rows 12-17 -> 1, the picture rows -> 0)", all(
        r.t1 == NIGHT and r.map_box == 1 and r.map_top == 0 for r in wobble), (wobble[0].t1, wobble[0].map_box, wobble[0].map_top))
    mid = wobble[len(wobble) // 2]
    colours = {c for _, c in mid.img.getcolors(1 << 16)}
    egg_rgb = {rgb(w) for w in egg_ref} | {rgb(w) for w in mid.obj0} | {rgb(w) for w in SPARKLE[1:]}
    check(f"{label}: the screen is the night blue with the egg, the text box in night colours", mid.img.getpixel((2, 2)) == rgb(NIGHT[0])
          and not (colours - NIGHT_RGB - egg_rgb), sorted(colours - NIGHT_RGB - egg_rgb)[:4])
    check(f"{label}: object palette 1 = the sparkle colours, palette 0 = the shell's", all(r.obj1 == SPARKLE for r in wobble), wobble[0].obj1)

    # the sparkles gather from the 2nd crack on
    first_sp = next(i for i, r in enumerate(recs) if sparkles(r))
    check(f"{label}: no sparkle before the 2nd crack, the first pair as it appears", cracks(recs[first_sp]) == 2 and not any(sparkles(r) for r in recs[:first_sp])
          and 1 <= len(sparkles(recs[first_sp])) <= 2, (cracks(recs[first_sp]), first_sp))
    gather = [r for r in recs[first_sp:] if r.bg != WHITE and "bouger" in r.text]
    counts = [len(sparkles(r)) for r in gather]
    check(f"{label}: a pair more every 8 frames, 12 sparkles at most (those below the text box are hidden, so the count dips by a few)",
          max(counts[:8]) <= 2 and max(counts[8:16]) <= 4 and max(counts[16:24]) <= 6 and max(counts) <= 12 and max(counts[-16:]) >= 10, (max(counts[:8]), max(counts[8:16]), max(counts[16:24]), max(counts)))
    check(f"{label}: tiles 5 / 6, object palette 1, OAM 12-23 only (0-3 are the cracks, 4-11 and 24-39 empty)", all(
        e[2] in (5, 6) and e[3] == 1 for r in gather for e in sparkles(r)) and not any(vis(e) for r in gather for e in r.oam[4:12] + r.oam[24:]),
          {(e[2], e[3]) for r in gather for e in sparkles(r)})
    check(f"{label}: no sparkle over the text box (OAM y <= {BOTTOM})", all(e[0] <= BOTTOM or not vis(e) for r in recs for e in r.oam[12:24]), max(e[0] for r in recs for e in sparkles(r)))
    check(f"{label}: the sparkles gather (their radius shrinks over 8 frames)", trend(gather, -1) > 0.9, round(trend(gather, -1), 3))
    check(f"{label}: the cracks are never lost to the sparkles (4 in the last wobble frames)", cracks(gather[-1]) == 4 and cracks(gather[len(gather) // 2]) >= 2,
          (cracks(gather[-1]), cracks(gather[len(gather) // 2])))
    check(f"{label}: the sparkle tiles are in vSprites tiles 5-6 (after the shell's 4)", all(r.tiles[0x50:0x70] == SPARKLE_GFX[16:48] for r in gather), gather[0].tiles[0x50:0x58].hex())

    # the flash
    white = [r for r in recs if r.bg == WHITE]
    w0, w1 = recs.index(white[0]), recs.index(white[-1])
    check(f"{label}: a white flash (slot 0 white for a few frames), the text box with it (rows 12-17 -> 0)", 3 <= len(white) <= 20 and all(r.map_box == 0 for r in white),
          (len(white), white[0].map_box))
    fl = white[len(white) // 2]
    check(f"{label}: ... the screen is white but for the sparkles", sum(1 for p in fl.img.getdata() if p != (248, 248, 248)) < 160 * 144 * 0.05)
    after = recs[w1 + 1:]
    check(f"{label}: the sparkles burst out (radius grows over 8 frames)", trend(after[:60], 1) > 0.9, round(trend(after[:60], 1), 3))
    cols = []
    for r in after:
        if r.bg != baby_ref and (not cols or cols[-1] != r.bg):
            cols.append(r.bg)
    check(f"{label}: the hatchling fades in from white in 5 or more steps", len(cols) >= 5, len(cols))
    bravo = next(r for r in recs if "Bravo" in r.text)
    check(f"{label}: 'Bravo!' is in the hatchling's real colours{' (shiny)' if is_shiny else ''}: slot 0 = the whole-screen command{' + ApplyHatchShinyColors' if is_shiny else ''}",
          bravo.bg == baby_ref, (bravo.bg, baby_ref))
    if is_shiny:
        check("shiny: not the normal colours", baby_ref != reference(species))
    shards = [r for r in recs[w1:] if sum(1 for e in r.oam[:8] if vis(e) and e[2] in (2, 3)) >= 4]
    check(f"{label}: the 8 pieces of shell fly off, object palette 0 = the shell's, sparkles and shell together", len(shards) > 30 and any(len(sparkles(r)) > 0 for r in shards), len(shards))
    check(f"{label}: nothing left in OAM when 'Bravo!' shows", not any(vis(e) for e in bravo.oam), [e for e in bravo.oam if vis(e)][:3])
    check(f"{label}: the overworld's sprite tiles are back at the end", bytes(gx.pb.memory[0x8000:0x8080]) == vs_before,
          [i for i in range(128) if gx.pb.memory[0x8000 + i] != vs_before[i]][:6])
    bg_after = bg_state()
    check(f"{label}: back on the map, the BG map $9800 (tile ids, attributes) is the one the scene found, the BG tiles the map's",
          bg_after == bg_before, [sum(x != y for x, y in zip(p, q)) for p, q in zip(bg_before, bg_after)])
    results[label] = (recs, w0, w1, bravo)

# ---------------------------------------------------------------- the contact sheet
recs, w0, w1, bravo = results["normal"]
first_sp = next(i for i, r in enumerate(recs) if sparkles(r))
b = recs.index(bravo)
shiny_recs, sw0, sw1, sbravo = results["shiny"]
picks = [(recs, 10, "egg, night"), (recs, first_sp - 4, "2nd crack"), (recs, first_sp + 30, "gathering"), (recs, w0 - 40, "gathering"),
         (recs, w0 - 3, "flash begins"), (recs, w0 + 3, "white flash"), (recs, w1 + 3, "baby under it"), (recs, w1 + 10, "fading in"),
         (recs, w1 + 20, "shell and sparkles"), (recs, w1 + 36, "shell flies"), (recs, w1 + 60, "burst"), (recs, b, "Bravo!"),
         (shiny_recs, sw0 - 3, "shiny: flash"), (shiny_recs, sw1 + 10, "shiny: fading in"), (shiny_recs, shiny_recs.index(sbravo), "shiny: Bravo!")]
scale, cols = 3, 5
w, h = 160 * scale, 144 * scale
rows = (len(picks) + cols - 1) // cols
sheet = Image.new("RGB", (cols * (w + 6) + 6, rows * (h + 6) + 6), (36, 36, 44))
d = ImageDraw.Draw(sheet)
for k, (rs, f, caption) in enumerate(picks):
    im = rs[max(0, min(f, len(rs) - 1))].img.resize((w, h), Image.NEAREST)
    x, y = 6 + (k % cols) * (w + 6), 6 + (k // cols) * (h + 6)
    sheet.paste(im, (x, y))
    d.rectangle((x, y, x + 8 * len(caption) + 6, y + 12), fill=(0, 0, 0))
    d.text((x + 3, y + 1), caption, fill=(255, 255, 0))
gx.out_dir.mkdir(parents=True, exist_ok=True)
sheet.save(gx.out_dir / "b87c_hatch_sheet.png")
print("sheet:", gx.out_dir / "b87c_hatch_sheet.png")

gx.close()
sys.exit(0 if ok else 1)
