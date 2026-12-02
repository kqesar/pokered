"""B8.7: complete evolutions of 17 varied Pokémon (all the ways: level, stone, happiness by day and night, an item, a shiny one, the 3 sprite
styles), recorded frame by frame, each checked on its own:
  - no frame shows a mix of the two silhouettes: during the night, every pixel of the picture area (but the sparkles) is the old
    silhouette or the new one, whole (the swap is one write to LCDC in the VBlank hook, not a redraw of the window a third a frame);
  - both pictures in VRAM are solid silhouettes (colour 0 or 3) and the screen is the night blue and white only (and the sparkles);
  - the sparkles are never below the text box (OAM y <= 104) and none is left at the end, OBP0 as before;
  - the final colours are exactly the whole-screen command's for the new species (the shiny ones' for a shiny mon);
  - the text "en <NEW>!" comes sooner than in the 7.0 build for the same species (485 frames for Pidgey, 476 now; the cry and the picture
    of each species change the count).
Writes the contact sheet b87_evolutions_sheet.png (one row per species, x2) to ~/Images/pokemon-gx-tests/evolution/."""
import sys, pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "happiness"))
from PIL import Image, ImageDraw
from harness import GX, PROMPT
import happiness_tools as H
import evolution_tools as E
import hatch_tools as HT

# frames from EvolveMon to the text "en <NEW>!" in the 7.0 build, per case (485 for the Pidgey of the other test: the cry and the
# picture of each species change the count)
DURATION_70 = {"Bulbasaur": 518, "Charmeleon (big)": 535, "Caterpie (tiny)": 520, "Abra": 572, "Gastly (wispy)": 559, "Magikarp": 543,
               "Eevee (day)": 526, "Eevee (night)": 511, "Pichu": 488, "Larvitar": 495, "Scyther (item)": 547, "Onix (item)": 619,
               "Pidgey (shiny)": 485, "Pikachu (RED)": 542, "Charmander (RED)": 514, "Gastly (YELLOW)": 560, "Squirtle (YELLOW)": 529}
SHINY_DVS, NORMAL_DVS = (0xEA, 0xAA), (0x88, 0x88)
# (label, species, level, item, happiness, hour, sprite+palette style, DVs, expected result)
CASES = [("Bulbasaur", "BULBASAUR", 16, "RARE_CANDY", 0, 12, 0, NORMAL_DVS, "IVYSAUR"),
         ("Charmeleon (big)", "CHARMELEON", 36, "RARE_CANDY", 0, 12, 0, NORMAL_DVS, "CHARIZARD"),
         ("Caterpie (tiny)", "CATERPIE", 7, "RARE_CANDY", 0, 12, 0, NORMAL_DVS, "METAPOD"),
         ("Abra", "ABRA", 16, "RARE_CANDY", 0, 12, 0, NORMAL_DVS, "KADABRA"),
         ("Gastly (wispy)", "GASTLY", 25, "RARE_CANDY", 0, 12, 0, NORMAL_DVS, "HAUNTER"),
         ("Magikarp", "MAGIKARP", 20, "RARE_CANDY", 0, 12, 0, NORMAL_DVS, "GYARADOS"),
         ("Eevee (day)", "EEVEE", 20, "RARE_CANDY", 255, 12, 0, NORMAL_DVS, "ESPEON"),
         ("Eevee (night)", "EEVEE", 20, "RARE_CANDY", 255, 23, 0, NORMAL_DVS, "UMBREON"),
         ("Pichu", "PICHU", 10, "RARE_CANDY", 255, 12, 0, NORMAL_DVS, "PIKACHU"),
         ("Larvitar", "LARVITAR", 29, "RARE_CANDY", 0, 12, 0, NORMAL_DVS, "PUPITAR"),
         ("Scyther (item)", "SCYTHER", 30, "METAL_COAT", 0, 12, 0, NORMAL_DVS, "SCIZOR"),
         ("Onix (item)", "ONIX", 30, "METAL_COAT", 0, 12, 0, NORMAL_DVS, "STEELIX"),
         ("Pidgey (shiny)", "PIDGEY", 17, "RARE_CANDY", 0, 12, 0, SHINY_DVS, "PIDGEOTTO"),
         ("Pikachu (RED)", "PIKACHU", 20, "THUNDER_STONE", 0, 12, 1, NORMAL_DVS, "RAICHU"),
         ("Charmander (RED)", "CHARMANDER", 15, "RARE_CANDY", 0, 12, 1, NORMAL_DVS, "CHARMELEON"),
         ("Gastly (YELLOW)", "GASTLY", 25, "RARE_CANDY", 0, 12, 2, NORMAL_DVS, "HAUNTER"),
         ("Squirtle (YELLOW)", "SQUIRTLE", 15, "RARE_CANDY", 0, 12, 2, NORMAL_DVS, "WARTORTLE")]

gx = GX("b87f_evolutions", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True
ROM = gx.rom_path.read_bytes()


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def rom_words(label, n=4):
    bank, addr = gx.sym[label]
    off = bank * 0x4000 + (addr & 0x3FFF if bank else addr)
    return [ROM[off + 2 * i] | ROM[off + 2 * i + 1] << 8 for i in range(n)]


rgb = lambda w: ((w & 31) << 3, (w >> 5 & 31) << 3, (w >> 10 & 31) << 3)
NIGHT, WHITE, SPARKLE = (rom_words(x) for x in ("NightPalette", "NightWhitePalette", "NightSparklePalette"))
BLUE = np.array(rgb(NIGHT[0]))
SPARKLE_RGB = [np.array(rgb(w)) for w in SPARKLE[1:]]
BG, BGBUF = C("W2_BgPaletteData"), C("W2_BgPaletteDataBuffer")


def words(base, n=4):
    raw = gx.pb.memory[2, base:base + 2 * n]
    return [raw[2 * i] | raw[2 * i + 1] << 8 for i in range(n)]


def solid(pic):
    return all(pic[i] == pic[i + 1] for i in range(0, len(pic), 2))


def inside_map(pic, base):
    """56 x 56 bool: the picture the tile data pic[base:] makes on screen (tile column c on screen column 6 - c, bit 7 leftmost)."""
    out = np.zeros((56, 56), bool)
    for y in range(56):
        for x in range(56):
            a = base + ((6 - x // 8) * 7 + y // 8) * 16 + 2 * (y % 8)
            out[y, x] = (pic[a] | pic[a + 1]) >> (7 - x % 8) & 1
    return out


def split(frame):
    """(white, sparkle) masks of the 56 x 56 picture area of a screen: white = neither night blue nor a sparkle colour."""
    px = frame[16:72, 56:112].astype(int)
    spark = np.zeros((56, 56), bool)
    for c in SPARKLE_RGB:
        spark |= (px == c).all(axis=2)
    return ~(px == BLUE).all(axis=2) & ~spark, spark


def shows(frame, inside):
    """The picture area is exactly the silhouette `inside`, but for the pixels the sparkles cover."""
    white, spark = split(frame)
    return bool(((white == inside) | spark).all())


def reference(species, slot, shiny):
    gx.w8("wWholeScreenPaletteMonSpecies", C(species))
    gx.call("RunPaletteCommand", regs={"B": C("SET_PAL_POKEMON_WHOLE_SCREEN"), "C": 0})
    if shiny:
        gx.w8("wCurPartySpecies", C(species))
        gx.w8("wWhichPokemon", slot)
        gx.call("ApplyHatchShinyColors")
    pal = words(BG)
    gx.call("RunDefaultPaletteCommand")
    return pal


def play(label, species, level, item, happy, hour, style, dvs, want):
    E.at_time(gx, hour)
    gx.w8("wOptions2", gx.r8("wOptions2") & ~0x0F | style | style << 2)
    gx.call("RunDefaultPaletteCommand")
    E.make_mon(gx, 1, species, level, happy)
    HT.set_dvs(gx, 1, dvs)
    E.bag_clear(gx)
    gx.watch("EvolveMon")
    base = gx.hits["EvolveMon"]
    obp_before = gx.pb.memory[0xFF48]
    E._open_party_menu_with(gx, item, 1)
    rec, frames, start, ended, hold_a = [], [], None, None, 0
    prompts = gx._prompts_done
    for n in range(4000):
        if start is None and gx.hits["EvolveMon"] > base:
            start = n
        if start is not None:
            tm = gx.addr("wTileMap")
            head = gx.screen_text(1, 16, 3)
            raw = gx.pb.memory[gx.addr("wShadowOAM"):gx.addr("wShadowOAM") + 160]
            rec.append(dict(bg=words(BG), buf=words(BGBUF), oam=[tuple(raw[4 * i:4 * i + 4]) for i in range(40)],
                            pic=bytes(gx.pb.memory[0x9000:0x9620]), obp=gx.pb.memory[0xFF48]))
            frames.append(np.array(gx.pb.screen.ndarray[:, :, :3]))
            if ended is None and head == "en " :
                ended = n - start
            if ended is not None and n - start >= ended + 20:
                break
        if hold_a:
            hold_a -= 1
            if not hold_a:
                gx.pb.button_release("a")
        elif gx.hits[PROMPT] > prompts:
            prompts = gx.hits[PROMPT]
            gx.pb.button_press("a")
            hold_a = 4
        gx.tick()
    gx.pb.button_release("a")
    gx._prompts_done = gx.hits[PROMPT]
    assert start is not None and ended is not None, f"{label}: the evolution did not run"
    gx.settle(stable=30, button="b")
    got = E.species_of(gx, 1)
    shiny = dvs == SHINY_DVS
    ref = reference(want, 1, shiny)
    check(f"{label}: {species} -> {want}", got == want, got)
    night = [i for i, r in enumerate(rec) if r["bg"] == NIGHT and r["buf"] == NIGHT]
    # silhouettes
    pic0 = rec[night[40]]["pic"]
    check(f"{label}: both pictures in VRAM are solid silhouettes during the night", all(solid(rec[i]["pic"]) for i in night[1:]),
          len(night))
    old_in, new_in = inside_map(pic0, 0), inside_map(pic0, 784)
    mixed = 0
    colours = 0
    for i in night[1:]:
        if not shows(frames[i], old_in) and not shows(frames[i], new_in):
            mixed += 1
        full = frames[i].astype(int)
        known = (full == BLUE).all(axis=2)
        for c in [np.array(rgb(w)) for w in NIGHT[1:]] + SPARKLE_RGB:
            known |= (full == c).all(axis=2)
        colours += int((~known).sum())
    check(f"{label}: no frame shows a mix of the two silhouettes ({len(night)} night frames)", mixed == 0, mixed)
    check(f"{label}: night frames hold only the night blue, white and the sparkles", colours == 0, colours)
    low = max((e[0] for r in rec for e in r["oam"][12:24] if 0 < e[0] < 160), default=0)
    check(f"{label}: the sparkles never go below the text box (OAM y <= 104)", low <= 104, low)
    end = rec[ended]
    check(f"{label}: the final colours are the whole-screen command's{' + the shiny colours' if shiny else ''}, no sparkle left, OBP0 as before",
          end["bg"] == ref and all(e[0] == 0 for e in end["oam"]) and end["obp"] == obp_before, (end["bg"] == ref, hex(end["obp"])))
    if shiny:
        check(f"{label}: shiny colours differ from the normal ones", ref != reference(want, 1, False))
    check(f"{label}: the text 'en {want}' comes sooner than in the 7.0 build ({DURATION_70[label]} frames)", ended <= DURATION_70[label], f"{ended} frames")
    # key frames for the sheet
    first_night = night[0]
    white_i = next(i for i in range(first_night, 0, -1) if rec[i]["bg"] == WHITE)
    swaps = [i for i in night if i > night[40]]
    old_i = next(i for i in swaps if shows(frames[i], old_in))
    new_i = next(i for i in swaps if shows(frames[i], new_in))
    check(f"{label}: both silhouettes are shown, and swapped more than 10 times", sum(1 for a, b in zip(swaps, swaps[1:]) if shows(frames[a], old_in) != shows(frames[b], old_in)) > 10)
    flash = next(i for i in range(night[-1], len(rec)) if rec[i]["bg"] == WHITE)
    keys = [frames[max(0, first_night - 70)], frames[white_i], frames[old_i], frames[new_i], frames[flash + 14], frames[ended]]
    return rec, ended, [Image.fromarray(k.astype("uint8")) for k in keys]


H.set_all_happy(gx, 33)
rows = []
durations = []
for case in CASES:
    rec, ended, keys = play(*case)
    durations.append((case[0], ended))
    rows.append((case[0], keys))
print("durations:", durations)

scale = 2
w, h = 160 * scale, 144 * scale
sheet = Image.new("RGB", (6 * (w + 4), len(rows) * (h + 4)), (40, 40, 40))
d = ImageDraw.Draw(sheet)
for r, (label, keys) in enumerate(rows):
    for c, im in enumerate(keys):
        sheet.paste(im.resize((w, h), Image.NEAREST), (c * (w + 4), r * (h + 4)))
    d.rectangle((0, r * (h + 4), 8 * len(label) + 6, r * (h + 4) + 12), fill=(0, 0, 0))
    d.text((3, r * (h + 4) + 1), label, fill=(255, 255, 0))
gx.out_dir.mkdir(parents=True, exist_ok=True)
sheet.save(gx.out_dir / "b87_evolutions_sheet.png")
print("sheet:", gx.out_dir / "b87_evolutions_sheet.png")
gx.close()
sys.exit(0 if ok else 1)
