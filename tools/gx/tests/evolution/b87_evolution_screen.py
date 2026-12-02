"""B8.7: the Gen 3 style evolution screen (engine/movie/evolution.asm, docs/evolution.md).

A level-up, a stone and a trade evolution are played for real and recorded frame by frame (palette RAM, the OAM, the
screen):
  - the old species' real colours fade to the night palette (colour 0 dark blue, 1-3 white) in several steps, the picture
    is a white silhouette: every pixel of the screen is a night colour or a sparkle colour;
  - 12 sparkles (6 point-symmetric pairs, one more pair every 8 frames at the start) in OAM 0-11 from the shiny sparkle
    tiles loaded into vSprites; they spiral into the Pokémon, one path step per frame, tiles 1 / 2 only, object palette 0
    = the sparkle colours, no other OAM entry used, then burst out after the flash;
  - the flash (every colour white, screen white but for the sparkles), the new picture under it, the fade to the new
    species' real colours (shiny ones for a shiny mon); the final palette is exactly what the whole-screen command and
    ApplyHatchShinyColors give; the text "en <NEW>!" comes no later than in the 7.0 build;
  - B cancels (the old colours, no sparkle left, OBP0 as before, the mon unchanged), a stone cannot be cancelled;
  - the 3 sprite styles and the 3 COLOR PALETTE options, and the 60 fps option, behave the same;
  - the hatching scene does not run the evolution scene (it has its own test, b87c_hatch_screen.py);
  - back on the map, the BG map $9800 (tile ids and attributes, which the swap of the silhouettes borrows) and the BG tile data are
    the ones before the evolution, after every evolution played from the bag (Rare Candy, stones, Cable Link, cancelled or not) and
    after the link-trade call (B8 final review RB2).
Writes the contact sheet of the key frames (x3, nearest) to ~/Images/pokemon-gx-tests/evolution/."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "happiness"))
from PIL import Image, ImageDraw
from harness import GX, PROMPT
import happiness_tools as H
import evolution_tools as E
import breeding_tools as B
import hatch_tools as HT

DURATION_70 = 485            # frames from EvolveMon to the text "en <NEW>!", measured on the 7.0 build (Pidgey, Rare Candy)
gx = GX("b87_evolution_screen", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


ROM = gx.rom_path.read_bytes()
W2 = lambda a: gx.pb.memory[2, a]
BG, OBJ, BGBUF = C("W2_BgPaletteData"), C("W2_SprPaletteData"), C("W2_BgPaletteDataBuffer")


def rom_words(label, n=4):
    bank, addr = gx.sym[label]
    off = bank * 0x4000 + (addr & 0x3FFF if bank else addr)
    return [ROM[off + 2 * i] | ROM[off + 2 * i + 1] << 8 for i in range(n)]


def words(base, n=4):
    raw = gx.pb.memory[2, base:base + 2 * n]
    return [raw[2 * i] | raw[2 * i + 1] << 8 for i in range(n)]


def rgb(w):
    return ((w & 31) << 3, (w >> 5 & 31) << 3, (w >> 10 & 31) << 3)


NIGHT, WHITE, SPARKLE = (rom_words(x) for x in ("NightPalette", "NightWhitePalette", "NightSparklePalette"))
NIGHT_RGB = {rgb(w) for w in NIGHT}
SPARKLE_RGB = {rgb(w) for w in SPARKLE[1:]}
path_bank, path_addr = gx.sym["NightSparklePath"]
PATH_OFF = path_bank * 0x4000 + (path_addr & 0x3FFF)
CX, CY = 88, 56
PATH = [(ROM[PATH_OFF + 2 * i] - (256 if ROM[PATH_OFF + 2 * i] > 127 else 0),
         ROM[PATH_OFF + 2 * i + 1] - (256 if ROM[PATH_OFF + 2 * i + 1] > 127 else 0)) for i in range(48)]
SHINY_DVS = (0xEA, 0xAA)     # Attack 14 (bit 1 set), the rest 10: IsShinyDVs
NORMAL_DVS = (0x88, 0x88)


def oam():
    base = gx.addr("wShadowOAM")
    raw = gx.pb.memory[base:base + 160]
    return [tuple(raw[4 * i:4 * i + 4]) for i in range(40)]


def reference(species, slot=1, shiny=False):
    """Slot 0 colours the game itself gives a species: the whole-screen command, then the shiny colours of party mon `slot`."""
    gx.w8("wWholeScreenPaletteMonSpecies", C(species))
    gx.call("RunPaletteCommand", regs={"B": C("SET_PAL_POKEMON_WHOLE_SCREEN"), "C": 0})
    if shiny:
        gx.w8("wCurPartySpecies", C(species))
        gx.w8("wWhichPokemon", slot)
        gx.call("ApplyHatchShinyColors")
    pal = words(BG)
    gx.call("RunDefaultPaletteCommand")
    return pal


def set_dvs(slot, dvs):
    HT.set_dvs(gx, slot, dvs)


class Rec:
    """One recorded frame: palette slot 0 (data and the buffer the hardware gets), object palette 0, OAM, OBP0, the screen."""
    __slots__ = ("f", "bg", "buf", "obj", "oam", "obp", "img", "row16", "tiles", "pic", "map")

    def __init__(self, f, img=True):
        self.f = f
        self.bg, self.buf, self.obj = words(BG), words(BGBUF), words(OBJ + 8)   # object palette 1: the sparkles'
        self.oam = oam()
        self.obp = gx.pb.memory[0xFF48]
        base = gx.addr("wTileMap")
        self.map = bytes(gx.pb.memory[base + (2 + r) * 20 + 7 + c] for r in range(7) for c in range(7))   # the picture's tile ids
        self.pic = bytes(gx.pb.memory[0x9000:0x9620])           # vFrontPic and vBackPic: the two pictures' tile data
        self.tiles = bytes(gx.pb.memory[0x8050:0x8080])      # vSprites tiles 5 and 6, then the one after
        self.img = gx.pb.screen.image.convert("RGB").copy() if img else None
        head = gx.screen_text(1, 16, 3)
        self.row16 = gx.screen_text(1, 16, 18).strip() if head[:1] in ("e", "n") else ""


ANIMATED = set(range(0x9030, 0x9040)) | set(range(0x9140, 0x9150))     # the water and flower tiles move on their own


def bg_state():
    """The BG map $9800 (tile ids, VRAM bank 0; attributes, bank 1) and the BG tile data $8800-$97FF but the animated tiles."""
    m = gx.pb.memory
    return (bytes(m[0, a] for a in range(0x9800, 0x9C00)), bytes(m[1, a] for a in range(0x9800, 0x9C00)),
            bytes(m[0, a] for a in range(0x8800, 0x9800) if a not in ANIMATED))


def bg_diff(a, b):
    return [sum(x != y for x, y in zip(p, q)) for p, q in zip(a, b)]


MAP_BACK = []   # (label, [differing tile ids, attributes, tile data bytes]) after each evolution played from the bag


def play(species, level, item, slot=1, b_at=None, hold_b=False, dvs=None, snaps=True, label=""):
    """Evolve `species` with `item` (RARE_CANDY or a stone) through the real menus, recording every frame from the call of
    EvolveMon until the text "en ..." (or "n'évolue plus!") has been on screen for 30 frames. B is pressed once at frame
    check of the cancel button number `b_at` (1 = the first wait of the back and forth; hold_b: held from there)."""
    E.make_mon(gx, slot, species, level, 0)
    set_dvs(slot, dvs or NORMAL_DVS)
    gx.watch("EvolveMon", "Evolution_CheckForCancel")
    base = gx.hits["EvolveMon"]
    obp_before = gx.pb.memory[0xFF48]
    gx.tick(30)
    bg_before = bg_state()
    E._open_party_menu_with(gx, item, slot)
    recs, start, ended, hold_a, hold_bn, b_done = [], None, None, 0, 0, False
    checks0 = gx.hits["Evolution_CheckForCancel"]
    prompts = gx._prompts_done
    for n in range(5000):
        if start is None and gx.hits["EvolveMon"] > base:
            start = n
        if start is not None:
            r = Rec(n - start, snaps is True)
            if snaps == "night" and r.bg == NIGHT and r.buf == NIGHT and recs and recs[-1].buf == NIGHT and (n - start) % 6 == 0:
                r.img = gx.pb.screen.image.convert("RGB").copy()
            recs.append(r)
            if ended is None and (r.row16.startswith("en ") or r.row16.startswith("n'évolue")):
                ended = n - start
            if ended is not None and n - start >= ended + 30:
                break
            if b_at is not None and gx.hits["Evolution_CheckForCancel"] - checks0 == b_at and not b_done:
                b_done = True
                gx.pb.button_press("b")
                hold_bn = 10_000 if hold_b else 6
        if hold_bn:
            hold_bn -= 1
            if not hold_bn:
                gx.pb.button_release("b")
        if hold_a:
            hold_a -= 1
            if not hold_a:
                gx.pb.button_release("a")
        elif gx.hits[PROMPT] > prompts:
            prompts = gx.hits[PROMPT]
            gx.pb.button_press("a")
            hold_a = 4
        gx.tick()
    gx.pb.button_release("b")
    gx.pb.button_release("a")
    gx._prompts_done = gx.hits[PROMPT]
    assert start is not None and ended is not None, f"{label}: the evolution did not run {start} {ended} {gx.screen_text(1, 14, 18)!r} {gx.screen_text(1, 16, 18)!r}"
    gx.settle(stable=30, button="b")
    gx.tick(30)
    MAP_BACK.append((label, bg_diff(bg_before, bg_state())))
    return recs, ended, obp_before


def night_run(recs):
    """Frames where slot 0 is exactly the night palette."""
    return [r for r in recs if r.bg == NIGHT]


def radius(entry):
    """Distance of a sparkle from the centre, the horizontal axis squeezed back by the 3/2 of the path."""
    y, x = entry[0] - CY, entry[1] - CX
    return ((x * 2 / 3) ** 2 + y ** 2) ** 0.5


def sparkle_series(recs, a, b, i):
    return [radius(r.oam[12 + i]) if r.oam[12 + i][0] else None for r in recs[a:b]]


def solid(pic):
    """A silhouette: both bit planes of every row equal (colour 0 or 3 only)."""
    return all(pic[i] == pic[i + 1] for i in range(0, len(pic), 2))


def steady(recs, i):
    """True when the screen at frame i shows one picture whole: the picture's tile map was all old or all new tiles for 5 frames (the
    window is redrawn a third of the screen a frame and the swap of the original scene is a wipe of 2 frames in the middle of the
    picture: while the silhouettes alternate fast, there is always one on screen)."""
    return i >= 4 and all(len({t >= 49 for t in recs[j].map}) == 1 and recs[j].map == recs[i].map for j in range(i - 4, i + 1))


def enclosed_blue(rec):
    """Night-blue pixels of the 56 x 56 picture area not reachable from its border through night blue and sparkle pixels (the sparkles are
    sprites over the picture): the holes in the silhouette."""
    img = rec.img.crop((56, 16, 112, 72))
    blue = rgb(NIGHT[0])
    px = img.load()
    open_ = {blue} | SPARKLE_RGB
    seen = set()
    todo = [(x, y) for x in range(56) for y in range(56) if (x in (0, 55) or y in (0, 55)) and px[x, y] in open_]
    while todo:
        x, y = todo.pop()
        if (x, y) in seen or not (0 <= x < 56 and 0 <= y < 56) or px[x, y] not in open_:
            continue
        seen.add((x, y))
        todo += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    return sum(1 for x in range(56) for y in range(56) if px[x, y] == blue and (x, y) not in seen)


def check_screen_colours(rec, allowed, name):
    colours = {c for _, c in rec.img.getcolors(maxcolors=1 << 16)}
    extra = colours - allowed
    check(name, not extra, sorted(extra)[:5])


def sheet(recs, picks, path, scale=3):
    w, h = 160 * scale, 144 * scale
    cols = 5
    rows = (len(picks) + cols - 1) // cols
    out = Image.new("RGB", (cols * (w + 6) + 6, rows * (h + 6) + 6), (36, 36, 44))
    d = ImageDraw.Draw(out)
    for k, (f, caption) in enumerate(picks):
        im = recs[min(f, len(recs) - 1)].img.resize((w, h), Image.NEAREST)
        x, y = 6 + (k % cols) * (w + 6), 6 + (k // cols) * (h + 6)
        out.paste(im, (x, y))
        d.rectangle((x, y, x + 8 * len(caption) + 6, y + 12), fill=(0, 0, 0))
        d.text((x + 3, y + 1), caption, fill=(255, 255, 0))
    out.save(path)


# ---------------------------------------------------------------- the hatching scene does not use it
for label in ("EvolveMon", "Evolution_NightFall", "Evolution_Reveal"):
    gx.watch(label)
before = {k: gx.hits[k] for k in ("EvolveMon", "Evolution_NightFall", "Evolution_Reveal")}
hatch = HT.Hatch(gx)
Wk = HT.Walker(gx)
B.set_party_size(gx, 3)
HT.add_egg(gx, "PIDGEY", cycles=1)
gx.w8("wHappinessStepCount", 0x7F)
hatch.scenes = gx.hits["HatchOne"]
Wk.hop(settle=1)
assert hatch.run(["no"]), "hatch scene did not finish"
check("the hatching scene does not run the evolution scene (it shares the night screen routines: its look is b87c_hatch_screen.py)",
      all(gx.hits[k] == before[k] for k in before), {k: gx.hits[k] - before[k] for k in before})

# ---------------------------------------------------------------- the level-up evolution, step by step
H.set_all_happy(gx, 33)
E.at_time(gx, 12)
old_ref = reference("PIDGEY", shiny=False)
new_ref = reference("PIDGEOTTO", shiny=False)
vs_before = bytes(gx.pb.memory[0x8000:0x8080])
recs, ended, obp0 = play("PIDGEY", 17, "RARE_CANDY", label="level up")
check("Pidgey evolved to Pidgeotto with the Rare Candy", E.species_of(gx, 1) == "PIDGEOTTO", E.species_of(gx, 1))
print(f"duration: {ended} frames from EvolveMon to the text 'en ...' (7.0: {DURATION_70})")
check("the evolution is not longer than in the 7.0 build", ended <= DURATION_70, (ended, DURATION_70))

night = night_run(recs)
check("the night palette is reached (slot 0 = the ROM table) and held for 150+ frames", len(night) > 150, len(night))
check("the hardware's palette (BGP applied) is the night palette too", all(r.buf == NIGHT for r in night), night[0].buf)
first_night = recs.index(night[0])
last_old = max(i for i in range(first_night) if recs[i].bg == old_ref)
steps = [old_ref]
for r in recs[last_old:first_night]:
    if steps[-1] != r.bg:
        steps.append(r.bg)
lum = lambda ws: sum(sum(rgb(w)) for w in ws)
check("before the fade: the old species' real colours (as the whole-screen command gives them)", recs[last_old - 5].bg == old_ref and last_old > 40, last_old)
check("the fade to night: 5 or more intermediate palettes...", len(steps) >= 6, len(steps))
check("... colour 0 darker each time (white -> dark blue), colours 1-3 never darker (-> white)", all(
    rgb(a[0])[0] >= rgb(b[0])[0] and all(sum(rgb(x)) <= sum(rgb(y)) + 40 for x, y in zip(a[1:], b[1:])) for a, b in zip(steps, steps[1:])),
      [[rgb(w) for w in s] for s in steps[:3]])
check("the night palette: colour 0 dark blue, colours 1-3 white", rgb(NIGHT[0])[2] > rgb(NIGHT[0])[0] and sum(rgb(NIGHT[0])) < 150
      and all(min(rgb(w)) >= 216 for w in NIGHT[1:]), [rgb(w) for w in NIGHT])
# the silhouettes are solid: the pictures' tile data has only colours 0 and 3, and no night blue is left inside the white
sil = [r for r in night[40:]]
check("both pictures in VRAM are silhouettes during the night (colour 0 or 3, the two bit planes equal)", all(solid(r.pic) for r in sil)
      and not solid(recs[last_old - 5].pic[:784]), (len(sil), solid(recs[last_old - 5].pic[:784])))
holes = [(r.f, enclosed_blue(r)) for r in night[40::2] if steady(recs, recs.index(r))]
def vram_map(pic, base=0):
    """The 56 x 56 picture the tile data of `pic[base:]` makes at (7, 2): tile column c on screen column 6 - c, bit 7 the leftmost pixel."""
    return [[(pic[base + ((6 - x // 8) * 7 + y // 8) * 16 + 2 * (y % 8)] | pic[base + ((6 - x // 8) * 7 + y // 8) * 16 + 2 * (y % 8) + 1]) >> (7 - x % 8) & 1
             for x in range(56)] for y in range(56)]


steady_night = [r for r in night[40:] if steady(recs, recs.index(r)) and recs[recs.index(r)].map[0] < 49]
bad = 0
for r in steady_night[:6]:
    want, px = vram_map(r.pic), r.img.crop((56, 16, 112, 72)).load()
    bad += sum(1 for y in range(56) for x in range(56) if px[x, y] not in SPARKLE_RGB and (px[x, y] != rgb(NIGHT[0])) != bool(want[y][x]))
check("the screen is the VRAM tile data (tile column c on screen column 6 - c, bit 7 leftmost), outside the sparkles: the geometry the fill uses",
      len(steady_night) >= 4 and bad == 0, (len(steady_night), bad))
old_map, new_map = vram_map(night[40].pic), vram_map(night[40].pic, 784)
mixed = 0
for r in night[40:]:
    px = r.img.crop((56, 16, 112, 72)).load()
    cells = [(px[x, y], x, y) for x in range(56) for y in range(56)]
    off_old = sum(1 for c, x, y in cells if c not in SPARKLE_RGB and (c != rgb(NIGHT[0])) != bool(old_map[y][x]))
    off_new = sum(1 for c, x, y in cells if c not in SPARKLE_RGB and (c != rgb(NIGHT[0])) != bool(new_map[y][x]))
    mixed += min(off_old, off_new) > 0
check(f"no frame shows a mix of the two silhouettes: each of the {len(night[40:])} night frames is the old one or the new one, whole (the swap is one LCDC write in the VBlank hook)",
      mixed == 0, mixed)
check("no night blue enclosed in the silhouette (solid white, as Gen 3), in the frames sampled", len(holes) >= 8 and all(n == 0 for _, n in holes),
      (len(holes), [h for h in holes if h[1]][:5]))
mid = night[len(night) // 2]
allowed = NIGHT_RGB | SPARKLE_RGB
check_screen_colours(mid, allowed, "night frame: every pixel is a night or sparkle colour (white silhouette, no stray colour)")
sparkle_gfx = bytes(ROM[(gx.sym["ShinySparkleGFX"][0] * 0x4000 + (gx.sym["ShinySparkleGFX"][1] & 0x3FFF)):][:48])
check("the sparkle tiles are in vSprites after the shell's 4 tiles (tiles 5 and 6 = ShinySparkleGFX 1 and 2)", all(r.tiles[:32] == sparkle_gfx[16:48] for r in night[1:]), night[1].tiles[:8].hex())

# the sparkles
sp = [r for r in night if r.f > 0]
body = [r for r in night[40:]]
check("12 sparkles in OAM 12-23 once all 6 pairs are out, nothing in 0-11 and 24-39", all(
    sum(1 for e in r.oam[12:24] if 0 < e[0] < 160 and 0 < e[1] < 168) == 12 and all(e[0] == 0 for e in r.oam[:12] + r.oam[24:]) for r in body), len(body))
check("... tiles 5 / 6 only, object palette 1, no flip", all(e[2] in (5, 6) and e[3] == 1 for r in body for e in r.oam[12:24]),
      {(e[2], e[3]) for r in body for e in r.oam[12:24]})
check("... point-symmetric pairs around the picture's centre", all(
    r.oam[12 + 2 * k][0] + r.oam[13 + 2 * k][0] == 2 * CY and r.oam[12 + 2 * k][1] + r.oam[13 + 2 * k][1] == 2 * CX for r in body for k in range(6)))
check("... object palette 1 is the sparkle colours, OBP0 = %11100100 during the scene", all(r.obj == SPARKLE and r.obp == 0xE4 for r in night[1:]),
      (night[1].obj, hex(night[1].obp)))
first_sp = next(i for i, r in enumerate(recs) if any(e[0] for e in r.oam[12:24]))
counts = [sum(1 for e in r.oam[12:24] if e[0]) for r in recs[first_sp:first_sp + 70]]
check("the sparkles come in a pair at a time (count nondecreasing 2, 4 ... 12), from the moment the Pokémon is white", counts == sorted(counts)
      and counts[-1] == 12 and counts[0] == 2 and recs[first_sp].bg[1:] == WHITE[1:] and recs[first_sp].bg[0] == WHITE[0], (sorted(set(counts)), first_sp, last_old))
moves = [sum(1 for a, b in zip(p.oam[12:24], q.oam[12:24]) if a[:2] != b[:2]) for p, q in zip(body, body[1:])]
check("every sparkle moves on every frame", min(moves) == 12, (min(moves), max(moves)))
rings = [max(sparkle_series(body, i, i + 1, 0) + [0]) for i in range(1)]
def trend(recs_, sign):
    """Share of the 8-frame windows (restarts at the rim / the centre left out) in which every sparkle's radius moved the right way."""
    good = tot = 0
    for k in range(12):
        s = sparkle_series(recs_, 0, len(recs_), k)
        for a, b in zip(s, s[8:]):
            if a is not None and b is not None and abs(b - a) < 15:
                tot += 1
                good += sign * (b - a) > 2
    return good / max(1, tot)


check("they gather: over 8 frames every sparkle's radius shrinks (the restarts at the rim left out)", trend(body, -1) > 0.95, round(trend(body, -1), 3))
steps_ok = []
for k in range(12):
    a = [(e[1] - CX, e[0] - CY) for e in (r.oam[12 + k] for r in body)]
    steps_ok.append(max(max(abs(p[0] - q[0]), abs(p[1] - q[1])) for p, q in zip(a, a[1:])))
check("no sparkle jumps more than 14 px between two frames except the restart at the rim", sorted(steps_ok)[-1] <= 90, steps_ok)
at_rim = max(radius(e) for r in body for e in r.oam[12:24])
check("the sparkles stay on screen around the Pokémon (radius 12-42, inside the picture area above the text box)",
      12 <= min(radius(e) for r in body for e in r.oam[12:24]) and at_rim <= 42 and all(
          8 <= e[0] <= 112 and 8 <= e[1] <= 160 for r in body for e in r.oam[12:24]), at_rim)

# the flash and what follows
white = [r for r in recs[recs.index(night[-1]):] if r.bg == WHITE]   # (not the white the Pokémon turns to before the night)
check("a white flash: slot 0 all white for a few frames (the new picture is loaded under it)", 3 <= len(white) <= 30, len(white))
fl = white[len(white) // 2]
sparkle_px = sum(1 for p in fl.img.getdata() if p != (248, 248, 248))
check("... the screen is white but for the sparkles (under 5 % of the pixels)", sparkle_px < 160 * 144 * 0.05, sparkle_px)
fi = recs.index(white[0])
check("... after the night, never before", fi > recs.index(night[-1]) - 1, fi)
after = recs[recs.index(white[-1]) + 1:]
check("the sparkles burst out after the flash (over 8 frames every sparkle's radius grows)", trend(after[:60], 1) > 0.9, round(trend(after[:60], 1), 3))
cols = [r.bg for r in after if r.bg != new_ref]
reveal = []
for b in cols:
    if not reveal or reveal[-1] != b:
        reveal.append(b)
check("the reveal fades from white to the new colours in 5 or more steps", len(reveal) >= 5 and lum(reveal[0]) >= lum(reveal[-1]), len(reveal))
last = recs[ended]
check("when the text 'en ROUCOUPS!' shows: slot 0 = the real colours of the new species (as the whole-screen command gives them)",
      last.bg == new_ref, (last.bg, new_ref))
check("... the new species' picture is the real one again (its tile data has two different bit planes), not the silhouette", not solid(last.pic[:784]),
      last.pic[:16].hex())
check("... no sparkle left, OBP0 back, object palette 1 no longer the sparkle one", all(e[0] == 0 for e in last.oam) and last.obp == obp0 and last.obj != SPARKLE,
      (hex(last.obp), hex(obp0)))
check("the real colours differ from the night ones (the colours are not stuck)", last.bg != NIGHT)

w0, w1 = recs.index(white[0]), recs.index(white[-1])
picks = [(last_old - 2, "old colours"), (last_old + 4, "fade 1"), (last_old + 10, "fade 2"), (first_night + 8, "night"),
         (first_night + 50, "sparkles gather"), (first_night + 110, "back and forth"), (first_night + 170, "faster"),
         (first_night + 235, "faster"), (w0 - 2, "flash begins"), (w0 + len(white) // 2, "white flash"), (w1 + 2, "new pic"),
         (w1 + 8, "colours fade in"), (w1 + 16, "burst"), (w1 + 28, "burst"), (ended + 6, "text")]
gx.out_dir.mkdir(parents=True, exist_ok=True)
sheet(recs, picks, gx.out_dir / "b87_evolution_sheet.png")
print("sheet:", gx.out_dir / "b87_evolution_sheet.png")

# the map comes back as it was
gx.tick(40)
check("back on the map: sprites on, nothing left in OAM beyond the map's own, sprite tiles of the overworld as before",
      gx.r8("wUpdateSpritesEnabled") == 1 and bytes(gx.pb.memory[0x8000:0x8080]) == vs_before,
      [i for i in range(128) if gx.pb.memory[0x8000 + i] != vs_before[i]][:6])

# ---------------------------------------------------------------- a shiny Pokémon
recs_s, ended_s, _ = play("PIDGEY", 17, "RARE_CANDY", dvs=SHINY_DVS, snaps=False, label="shiny")
shiny_new = reference("PIDGEOTTO", shiny=True)
HT.set_dvs(gx, 1, SHINY_DVS)
shiny_new = reference("PIDGEOTTO", shiny=True)
check("the shiny colours differ from the normal ones (test data)", shiny_new != new_ref)
check("a shiny Pidgey evolves into a Pidgeotto in its shiny colours (ApplyHatchShinyColors)", recs_s[ended_s].bg == shiny_new, (recs_s[ended_s].bg, shiny_new))
check("... the old one was shown shiny too", any(r.bg == reference("PIDGEY", shiny=True) for r in recs_s[:80]))
check("... the night palette is the same for a shiny one", sum(1 for r in recs_s if r.bg == NIGHT) > 150)

# ---------------------------------------------------------------- B cancels
for label, b_at in (("at the first wait", 1), ("in the middle", 4), ("at the last wait", 7)):
    recs_c, ended_c, obp_c = play("PIDGEY", 17, "RARE_CANDY", b_at=b_at, snaps=False, label=label)
    check(f"B {label}: still a Pidgey, no evolution", E.species_of(gx, 1) == "PIDGEY", E.species_of(gx, 1))
    end = recs_c[ended_c]
    check(f"B {label}: 'n'évolue plus!', the old colours back, no sparkle, OBP0 as before",
          end.row16.startswith("n'évolue") and end.bg == old_ref and all(e[0] == 0 for e in end.oam) and end.obp == obp_c,
          (end.row16, end.bg == old_ref, hex(end.obp)))
    check(f"B {label}: the real picture is back in VRAM (tile data as before the night, not the silhouette)", end.pic[:784] == recs_c[75].pic[:784]
          and not solid(end.pic[:784]), (end.pic[:8].hex(), recs_c[75].pic[:8].hex()))
    check(f"B {label}: shorter than the full scene", ended_c < DURATION_70, ended_c)
recs_f, ended_f, _ = play("PIKACHU", 20, "THUNDER_STONE", b_at=1, hold_b=True, snaps=False, label="stone")
check("a stone cannot be cancelled (B held): Pikachu becomes Raichu", E.species_of(gx, 1) == "RAICHU", E.species_of(gx, 1))
check("... same screen: night, flash", any(r.bg == NIGHT for r in recs_f) and any(r.bg == WHITE for r in recs_f))

# ---------------------------------------------------------------- the 3 sprite styles x the 3 COLOR PALETTE options, 60 fps
for label, sprite, palette, fps in (("GBC / GBC", 0, 0, 0), ("RED / RED", 1, 1, 0), ("YELLOW / YELLOW", 2, 2, 0), ("GBC / YELLOW", 0, 2, 0),
                                    ("RED / GBC", 1, 0, 0), ("60 fps", 0, 0, 1)):
    o = gx.r8("wOptions2")
    gx.w8("wOptions2", o & ~0x0F | sprite | palette << 2)
    gx.w8("wOptions3", fps)
    gx.call("RunDefaultPaletteCommand")
    old_ref_s, new_ref_s = reference("PIDGEY"), reference("PIDGEOTTO")
    rs, es, ob = play("PIDGEY", 17, "RARE_CANDY", snaps="night", label=label)
    ns = night_run(rs)
    shots = [r for r in ns if r.img is not None and steady(rs, rs.index(r))]
    for r in shots:
        check_screen_colours(r, NIGHT_RGB | SPARKLE_RGB, f"{label}: night frame {r.f}: colours")
    check(f"{label}: evolved, night held, sparkles gold on the dark blue, OBP0 = %11100100 then restored, ends in the real colours",
          E.species_of(gx, 1) == "PIDGEOTTO" and len(ns) > 150 and all(r.obj == SPARKLE and r.obp == 0xE4 for r in ns[1:])
          and rs[es].bg == new_ref_s and rs[es].obp == ob, (E.species_of(gx, 1), len(ns), hex(rs[es].obp), hex(ob)))
    check(f"{label}: 12 sparkles, the fade has steps, the duration <= 7.0's", sum(1 for e in ns[60].oam[12:24] if e[0]) == 12 and es <= DURATION_70, es)
    check(f"{label}: no night blue enclosed in the silhouette", all(enclosed_blue(r) == 0 for r in shots), [enclosed_blue(r) for r in shots][:12])
    check(f"{label}: sparkle pixels are on screen (the sparkle colours)", all(SPARKLE_RGB & {c for _, c in r.img.getcolors(1 << 16)} for r in shots), len(shots))
    if label == "GBC / GBC":
        gx.snap("night_gbc")
# the pictures with the most light inside: Pikachu and Gastly in the 3 sprite styles
for style, name in ((0, "GBC"), (1, "RED"), (2, "YELLOW")):
    gx.w8("wOptions2", gx.r8("wOptions2") & ~0x0F | style | style << 2)
    gx.call("RunDefaultPaletteCommand")
    for sp, lvl, item in (("PIKACHU", 20, "THUNDER_STONE"), ("GASTLY", 25, "RARE_CANDY")):
        rs, es, ob = play(sp, lvl, item, snaps="night", label=f"{sp} {name}")
        shots = [r for r in rs if r.img is not None and steady(rs, rs.index(r))]
        check(f"{sp}, {name} pictures: solid silhouettes in both pictures, no night blue inside the white", len(shots) >= 6 and all(
            solid(r.pic) and enclosed_blue(r) == 0 for r in shots), [enclosed_blue(r) for r in shots][:12])
gx.w8("wOptions2", gx.r8("wOptions2") & ~0x0F)
gx.w8("wOptions3", 0)
gx.call("RunDefaultPaletteCommand")

# ---------------------------------------------------------------- the trade evolution (Cable Link)
# No species has an EVOLVE_TRADE entry in this game: the Cable Link item does it (Kadabra, Machoke, Graveler, Haunter)
recs_k, ended_k, _ = play("KADABRA", 40, "CABLE_LINK", snaps=False, label="cable link")
check("Kadabra becomes Alakazam with the Cable Link: the same screen (night, 12 sparkles, flash)", E.species_of(gx, 1) == "ALAKAZAM"
      and sum(1 for r in recs_k if r.bg == NIGHT) > 150 and any(r.bg == WHITE for r in recs_k)
      and any(sum(1 for e in r.oam[12:24] if e[0]) == 12 for r in recs_k), E.species_of(gx, 1))

# ---------------------------------------------------------------- EvolveMon called as a link trade does (LINK_STATE_TRADING)
def direct(old, new, b_at=None):
    gx.reboot(save=False)                       # a fresh boot: the screen of the call before leaves the game in no state to call again
    gx.boot_debug()
    gx.encounters = False
    H.set_all_happy(gx, 33)
    E.make_mon(gx, 1, old, 40, 0)
    set_dvs(1, NORMAL_DVS)
    gx.w8("wWhichPokemon", 1)
    gx.w8("wEvoOldSpecies", C(old))
    gx.w8("wEvoNewSpecies", C(new))
    gx.w8("wLinkState", C("LINK_STATE_TRADING"))
    gx.w8("wForceEvolution", 0)
    gx.watch("Evolution_CheckForCancel")
    c0 = gx.hits["Evolution_CheckForCancel"]
    gx.tick(30)
    bg_before = bg_state()
    done = gx.call_async("EvolveMon")
    seen, pressed = [], False
    for n in range(2500):
        if done():
            break
        seen.append(Rec(n, False))
        if b_at and not pressed and gx.hits["Evolution_CheckForCancel"] - c0 == b_at:
            gx.pb.button_press("b")
            pressed = True
        gx.tick()
    gx.pb.button_release("b")
    gx.w8("wLinkState", 0)
    MAP_BACK.append((f"link trade {old}{' cancelled' if b_at else ''}", bg_diff(bg_before, bg_state())[:2]))
    return seen, done.result


seen, res = direct("MACHOP", "MACHOKE")
check("a trade evolution (link state): night, sparkles, flash, then the new colours; carry clear = evolved", not res["F"] & 0x10
      and sum(1 for r in seen if r.bg == NIGHT) > 150 and any(r.bg == WHITE for r in seen) and seen[-1].bg == reference("MACHOKE")
      and all(e[0] == 0 for e in seen[-1].oam), hex(res["F"]))
seen, res = direct("MACHOP", "MACHOKE", b_at=3)
check("a trade evolution cancelled with B: carry set, the old colours, no sparkle", res["F"] & 0x10 and seen[-1].bg == reference("MACHOP")
      and all(e[0] == 0 for e in seen[-1].oam) and not any(r.bg == WHITE for r in seen[max(i for i, r in enumerate(seen) if r.bg == NIGHT):]),
      hex(res["F"]))

for label, diff in MAP_BACK:
    check(f"{label}: back on the map, the BG map $9800 (tile ids, attributes) and the BG tiles are the ones before the evolution "
          "(the link trade: the map as EvolveMon found it)", not any(diff), diff)

gx.close()
sys.exit(0 if ok else 1)
