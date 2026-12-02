"""B8.7: the solid silhouettes of the evolution screen (Evolution_Silhouette) on 20 varied species in the 3 sprite styles (and the same
COLOR PALETTE), both the old picture and the new one: each is a solid white shape on the night blue, with no night blue left inside it
(a flood fill of the 56 x 56 picture from its border through night blue and sparkles reaches every blue pixel). The shot is taken in
the first wait of the back and forth, when the tile map has not changed for 14 frames (the original swap is a 2-frame wipe, see
docs/evolution.md); the new picture is read from VRAM (vBackPic) and drawn the way the screen draws tiles: the screen shows it only in a wipe (the window is redrawn a third a frame), and the VRAM-to-screen geometry is checked in b87_evolution_screen.py.
The fill keeps its seeds off the CPU stack (an interrupt runs its handler on WRAM bank 1 with the SP it finds: a deep SP let it overwrite
the box below the stack, B8 final review RB1): for every fill, SP is the entry one at each seed and the seed stack (128 at most) is
reported; a current box of 20 nicknamed Pokémon is unchanged by each evolution; the fill started at 100 phases of the frame (a WRAM
stub, entry SP as measured on the bag, Day Care and battle paths, and a deeper one) leaves bank 1 $DA8C-$DEFF unchanged for the deepest
picture (GASTLY, RED style); crafted pictures that overflow the seed stack still give the breadth-first fill (dropped seeds, rescan).
Writes b87_silhouettes_<style>.png (old and new side by side, x2) to ~/Images/pokemon-gx-tests/evolution/."""
import sys, pathlib
from collections import deque
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "happiness"))
from PIL import Image, ImageDraw
from harness import GX
import happiness_tools as H
import evolution_tools as E

CASES = [("BULBASAUR", 16, "RARE_CANDY", 0), ("CHARMANDER", 16, "RARE_CANDY", 0), ("SQUIRTLE", 16, "RARE_CANDY", 0),
         ("CATERPIE", 7, "RARE_CANDY", 0), ("PIDGEY", 17, "RARE_CANDY", 0), ("RATTATA", 20, "RARE_CANDY", 0),
         ("PIKACHU", 20, "THUNDER_STONE", 0), ("ABRA", 16, "RARE_CANDY", 0), ("GASTLY", 25, "RARE_CANDY", 0),
         ("EEVEE", 20, "WATER_STONE", 0), ("MAGIKARP", 20, "RARE_CANDY", 0), ("PORYGON", 30, "UP_GRADE", 0),
         ("MUNCHLAX", 20, "RARE_CANDY", 255), ("MACHOP", 27, "RARE_CANDY", 0), ("GEODUDE", 24, "RARE_CANDY", 0),
         ("ZUBAT", 21, "RARE_CANDY", 0), ("POLIWAG", 24, "RARE_CANDY", 0), ("SLOWPOKE", 36, "RARE_CANDY", 0),
         ("GRIMER", 37, "RARE_CANDY", 0), ("KRABBY", 27, "RARE_CANDY", 0)]
STYLES = ((0, "GBC"), (1, "RED"), (2, "YELLOW"))
gx = GX("b87e_silhouettes", video=False)
gx.boot_debug()
gx.encounters = False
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
NIGHT, SPARKLE = rom_words("NightPalette"), rom_words("NightSparklePalette")
BLUE, SPARKLE_RGB = rgb(NIGHT[0]), {rgb(w) for w in SPARKLE[1:]}
WHITE_RGB = {rgb(w) for w in NIGHT[1:]}


def holes(img):
    """(night-blue pixels of the 56 x 56 picture area that the border can not reach through blue and sparkles, white pixels)."""
    px = img.crop((56, 16, 112, 72)).load()
    open_ = {BLUE} | SPARKLE_RGB
    seen = set()
    todo = [(x, y) for x in range(56) for y in range(56) if (x in (0, 55) or y in (0, 55)) and px[x, y] in open_]
    while todo:
        x, y = todo.pop()
        if (x, y) in seen or not (0 <= x < 56 and 0 <= y < 56) or px[x, y] not in open_:
            continue
        seen.add((x, y))
        todo += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    enclosed = sum(1 for x in range(56) for y in range(56) if px[x, y] == BLUE and (x, y) not in seen)
    white = sum(1 for x in range(56) for y in range(56) if px[x, y] in WHITE_RGB)
    return enclosed, white


def render(tiles):
    """What the screen would show of a picture's 49 tiles at (7, 2): colour 0 night blue, the rest the silhouette white, on top of the
    night blue; tile column c of the data is on screen column 6 - c (the pictures are flipped), bit 7 of a row is the leftmost pixel."""
    im = Image.new("RGB", (160, 144), BLUE)
    px = im.load()
    for y in range(56):
        for sc in range(7):
            a = ((6 - sc) * 7 + y // 8) * 16 + 2 * (y % 8)
            v = tiles[a] | tiles[a + 1]
            for k in range(8):
                if v >> (7 - k) & 1:
                    px[56 + sc * 8 + k, 16 + y] = rgb(NIGHT[3])
    return im


def ink_map(buf):
    """56 x 56 map of the pixels that are not colour 0, from 2bpp tile data (784 bytes), as the screen shows it."""
    return [[(buf[((6 - x // 8) * 7 + y // 8) * 16 + 2 * (y % 8)] | buf[((6 - x // 8) * 7 + y // 8) * 16 + 2 * (y % 8) + 1]) >> (7 - x % 8) & 1
             for x in range(56)] for y in range(56)]


def reference_silhouette(ink):
    """Breadth-first 4-neighbour fill from a ring round the picture: 1 = not outside."""
    out = [[0] * 58 for _ in range(58)]
    out[0][0] = 1
    q = deque([(0, 0)])
    while q:
        y, x = q.popleft()
        for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= ny < 58 and 0 <= nx < 58 and not out[ny][nx] and not (1 <= ny <= 56 and 1 <= nx <= 56 and ink[ny - 1][nx - 1]):
                out[ny][nx] = 1
                q.append((ny, nx))
    return [[0 if out[y + 1][x + 1] else 1 for x in range(56)] for y in range(56)]


def shot():
    return gx.pb.screen.image.convert("RGB").copy()


bank, addr = gx.sym["Evolution_Silhouette"]
buffers = []
rf = gx.pb.register_file
fills = []      # per fill: [SP on entry, lowest SP at a seed, deepest seed stack (seeds)]


def on_fill(_):
    buffers.append(bytes(gx.pb.memory[gx.sym["sSpriteBuffer1"][1]:gx.sym["sSpriteBuffer1"][1] + 784]))
    fills.append([rf.SP, rf.SP, 0])


def on_seed(_):
    f = fills[-1]
    f[1] = min(f[1], rf.SP)
    f[2] = max(f[2], rf.E // 2)


gx.pb.hook_register(bank, addr, on_fill, None)
gx.pb.hook_register(*gx.sym["Evolution_Silhouette.seed"], on_seed, None)
gx.pb.hook_register(*gx.sym["Evolution_Silhouette.nextSeed"], on_seed, None)
H.set_all_happy(gx, 33)
E.at_time(gx, 12)
# a full current box of 20 nicknamed Pokémon: an interrupt frame below the stack would land in it (saved data)
gx.w8("wBoxCount", 20)
for i in range(20):
    gx.pb.memory[gx.addr("wBoxSpecies") + i] = gx.const("RATTATA")
    for j in range(10):
        gx.pb.memory[gx.addr("wBoxMonNicks") + 11 * i + j] = 0x80 + i
    gx.pb.memory[gx.addr("wBoxMonNicks") + 11 * i + 10] = 0x50
gx.pb.memory[gx.addr("wBoxSpecies") + 20] = 0xFF
BOX_LO, BOX_HI = gx.addr("wBoxDataStart"), gx.addr("wBoxDataEnd")
deepest = (0, "")
gx.watch("EvolveMon", "Evolution_CheckForCancel")
out = {}
for style, style_name in STYLES:
    gx.w8("wOptions2", gx.r8("wOptions2") & ~0x0F | style | style << 2)
    gx.call("RunDefaultPaletteCommand")
    tiles = []
    for sp, lvl, item, happy in CASES:
        E.make_mon(gx, 1, sp, lvl, happy)
        E.bag_clear(gx)
        c0, e0 = gx.hits["Evolution_CheckForCancel"], gx.hits["EvolveMon"]
        box = bytes(gx.pb.memory[BOX_LO:BOX_HI])
        E._open_party_menu_with(gx, item, 1)
        old = new = None
        t0 = None
        del buffers[:]
        del fills[:]
        for f in range(3000):
            if t0 is None and gx.hits["Evolution_CheckForCancel"] > c0:
                t0 = f
            if t0 is not None and f - t0 == 9:
                old = shot()
                new = render(bytes(gx.pb.memory[0x9310:0x9620]))     # vBackPic: the new picture's silhouette
                vram = (bytes(gx.pb.memory[0x9310:0x9620]), bytes(gx.pb.memory[0x9000:0x9310]))
            gx.tick()
            if gx.hits["WaitForTextScrollButtonPress"] > gx._prompts_done:
                gx.press("a", after=0)
            if new is not None:
                break
        gx.settle(stable=30, button="b")
        results = [holes(im) for im in (old, new)]
        # the game's fill is the reference fill of the tile data it was given (new picture first, then the old one)
        same = len(buffers) == 2 and all(ink_map(v + bytes(784 - len(v))) == reference_silhouette(ink_map(b)) for v, b in zip(vram, buffers))
        check(f"{style_name}: {sp}: the game's fill = a breadth-first 4-neighbour fill of the same data (both pictures)", same, len(buffers))
        check(f"{style_name}: {sp}: solid silhouettes, old and new (enclosed blue pixels, white pixels)",
              gx.hits["EvolveMon"] > e0 and all(e == 0 and w > 300 for e, w in results), results)
        check(f"{style_name}: {sp}: the fill pushes nothing on the CPU stack (SP at every seed = SP on entry), seed stack <= 127",
              len(fills) == 2 and all(f[1] == f[0] and f[2] <= 127 for f in fills), [(hex(a), hex(b), d) for a, b, d in fills])
        gx.tick(30)
        check(f"{style_name}: {sp}: the current box (20 nicknamed Pokémon, saved data) is unchanged", bytes(gx.pb.memory[BOX_LO:BOX_HI]) == box)
        for f in fills:
            if f[2] > deepest[0]:
                deepest = (f[2], f"{sp} {style_name}")
        tiles.append((sp, old, new))
    out[style_name] = tiles

print(f"deepest seed stack: {deepest[0]} seeds ({deepest[1]}), of 127")
check("the deepest pictures need well under the 127 seeds of the stack (GASTLY RED: 111)", 100 <= deepest[0] <= 127, deepest)

# ---------------------------------------------------------------- interrupts during the fill (B8 final review RB1)
# The fill of GASTLY in the RED style (the deepest) is started at 100 phases of the frame from a WRAM stub (a busy loop of n
# iterations, then the call with SP = the entry SP of a real evolution, $DFC1 on the bag, Day Care and battle paths, or a deeper one):
# bank 1 $DA8C-$DEFF (the box, the bytes below the stack section) must not change.
gx.w8("wOptions2", gx.r8("wOptions2") & ~0x0F | 1 | 1 << 2)
stub = gx.addr("wLinkOwnSideChannel")
save_sp = stub + 30
sil = gx.sym["Evolution_Silhouette"][1]
gx.sym["B87eStub"] = (gx.sym["Evolution_Silhouette"][0], stub)
LO, HI = gx.addr("wBoxDataStart"), 0xDF00
for i in range(BOX_HI - BOX_LO):
    gx.pb.memory[BOX_LO + i] = (i * 7 + 3) & 0xFF   # every byte recognisable
snap = bytes(gx.pb.memory[LO:HI])
for entry_sp in (0xDFC1, 0xDF41):
    changed = []
    for n in range(1, 2600, 26):
        gx.w8("wCurPartySpecies", gx.const("GASTLY"))
        gx.w8("wCurSpecies", gx.const("GASTLY"))
        gx.call("Evolution_LoadPic")
        top = entry_sp + 2
        code = [0x08, save_sp & 0xFF, save_sp >> 8, 0x31, top & 0xFF, top >> 8, 0x01, n & 0xFF, n >> 8,
                0x0B, 0x78, 0xB1, 0x20, 0xFB, 0xCD, sil & 0xFF, sil >> 8,
                0x21, save_sp & 0xFF, save_sp >> 8, 0x2A, 0x66, 0x6F, 0xF9, 0xC9]
        for i, b in enumerate(code):
            gx.pb.memory[stub + i] = b
        del fills[:]
        gx.call("B87eStub")
        now = bytes(gx.pb.memory[LO:HI])
        if now != snap or not fills or fills[-1][2] < 100:
            changed.append((n, sum(a != b for a, b in zip(now, snap)), fills[-1][2] if fills else None))
            for i, b in enumerate(snap):
                gx.pb.memory[LO + i] = b
    check(f"GASTLY RED, fill started at 100 phases of the frame, entry SP {entry_sp:#06x}: bank 1 $DA8C-$DEFF unchanged every time "
          "(and the seed stack 100 deep or more)", not changed, changed[:4])

# ---------------------------------------------------------------- pictures that overflow the seed stack
# Not a Pokémon: random ink (20 %) needs ~290 seeds, a grid of single pixels ~1500. The seeds that find the stack full are dropped,
# then the map is scanned again: the result must still be the breadth-first fill.
rescans = []
gx.pb.hook_register(*gx.sym["Evolution_Silhouette.rescan"], lambda _: rescans.append(gx.pb.memory[gx.const("W4_SilhouetteLost")]), None)
SB = gx.sym["sSpriteBuffer1"][1]
rng = __import__("random").Random(8)
for name, ink in (("random ink 20 %", [[rng.random() < 0.2 for x in range(56)] for y in range(56)]),
                  ("a grid of single pixels", [[x % 2 == 1 and y % 2 == 1 for x in range(56)] for y in range(56)])):
    data = bytearray(784)
    for y in range(56):
        for x in range(56):
            if ink[y][x]:
                a = ((6 - x // 8) * 7 + y // 8) * 16 + 2 * (y % 8)
                data[a + (x + y) % 2] |= 0x80 >> (x % 8)    # colour 1 or 2: either bit plane is ink
    for i, b in enumerate(data):
        gx.pb.memory[0, SB + i] = b
    del rescans[:]
    del fills[:]
    f0 = gx.pb.frame_count
    gx.call("Evolution_Silhouette")
    got = bytes(gx.pb.memory[0, SB + i] for i in range(784))
    want = reference_silhouette([[int(v) for v in row] for row in ink])
    check(f"{name}: the seed stack fills up (127 seeds) and the dropped seeds are found again by a rescan of the map",
          fills and fills[-1][2] == 127 and any(rescans), (fills[-1][2] if fills else None, len(rescans)))
    check(f"{name}: the result is still the breadth-first fill, both bit planes ({gx.pb.frame_count - f0} frames)",
          ink_map(got) == want and all(got[i] == got[i + 1] for i in range(0, 784, 2)))

for style_name, tiles in out.items():
    w, h = 160, 96
    sheet = Image.new("RGB", (5 * 2 * (w + 2), 4 * (h + 2)), (40, 40, 40))
    d = ImageDraw.Draw(sheet)
    for i, (sp, old, new) in enumerate(tiles):
        for k, im in enumerate((old, new)):
            sheet.paste(im.crop((0, 0, w, h)), (((i % 5) * 2 + k) * (w + 2), (i // 5) * (h + 2)))
        d.text(((i % 5) * 2 * (w + 2) + 3, (i // 5) * (h + 2) + 2), sp, fill=(255, 255, 0))
    path = gx.out_dir / f"b87_silhouettes_{style_name.lower()}.png"
    sheet.resize((sheet.width * 2 // 1, sheet.height * 2 // 1), Image.NEAREST).save(path)
    print("sheet:", path)

gx.close()
sys.exit(0 if ok else 1)
