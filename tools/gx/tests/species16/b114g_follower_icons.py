"""11.4 (g), model H: the follower and the party menu icons of a species of 256 and above (docs/species16.md "11.4 (g)").

The debug ROM's test species ($0101-$0103) are clones of BULBASAUR, CHARIZARD and MEWTWO; their low bytes are RHYDON, KANGASKHAN and
NIDORAN_M, so any lookup that still reads 8 bits shows a Kanto species' picture or colours. Expected values come from the source
files (gfx/follower_views/*.2bpp, gfx/icons/mon/*.2bpp, data/pokemon/follower_palettes.asm, mon_colors.asm, sgb_palettes.asm), never
from the ROM's own tables.

  follower     the lead is a test species: wFollowerTilesSpecies / Hi, its 24 tiles in VRAM bank 1 (front, back, side) are the clone's, object
               palette 6 is PAL_MON with the clone's FollowerPalettes colours (normal, then shiny); the follower is drawn (4 OAM entries);
               a lead whose low byte is the old lead's but whose high byte differs is a NEW lead (tiles and colours change); A in front of
               it plays the cry of the word (by the cry data)
  icons        START > POKéMON with test species among Kanto ones: both frames of each slot's icon are the clone's, the slot's object
               palette is PAL_MON with the clone's colours (GBC palette style), MonColors' pair in the RED / YELLOW palette styles
               (with the GBC sprite style), the egg of a 256+ species has the egg icon and PAL_EGG
Contact sheet: ~/Images/pokemon-gx-tests/species16-g/follower_icons.png (x3)."""
import os
import sys
import pathlib

os.environ.setdefault("GX_HI_GUARD", "1")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from PIL import Image
from harness import GX, REPO
from battle16_tools import Battle16
import species16_g_tools as G

gx = GX("b114g_follower_icons", feature="species16-g")
gx.boot_debug()
gx.encounters = False
C = gx.const
B = Battle16(gx)
S = B.S
T1, T2, T3 = B.T1, B.T2, B.T3
EGG = C("EGG")
ok = True
NAME = {T1: "TEST_MON_1", T2: "TEST_MON_2", T3: "TEST_MON_3"}
cries = []
bank, addr = gx.sym["_PlayCry"]
gx.pb.hook_register(bank, addr, lambda _: cries.append((gx.pb.register_file.D << 8 | gx.pb.register_file.E, gx.r8("wCryPitch") | gx.r8("wCryPitch", 1) << 8,
                                                         gx.r8("wCryLength") | gx.r8("wCryLength", 1) << 8)), None)


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


def screen():
    return gx.pb.screen.image.convert("RGB").copy()


def views_file(species_name):
    return (REPO / f"gfx/follower_views/{G.clone_of(species_name).lower()}.2bpp").read_bytes()


def icon_file(species_name):
    return (REPO / f"gfx/icons/mon/{G.clone_of(species_name).lower()}.2bpp").read_bytes()


def vram1(first_tile, n):
    return bytes(gx.pb.memory[1, 0x8000 + first_tile * 16 + i] for i in range(n * 16))


def oam():
    base = gx.addr("wShadowOAM")
    return [tuple(gx.mem(base + 4 * i + k) for k in range(4)) for i in range(40)]


def follower_oam():
    return [e for e in oam() if e[3] & 0x0F == 0x08 | 6 and 0 < e[0] < 160]


def set_lead(word, shiny=False, others=()):
    """Party = the lead `word` (a name or constant), then `others`, made by AddPartyMon."""
    mons = [(word, 30)] + [(o, 30) for o in others]
    B.make_party(*mons)
    if shiny:
        gx.w8("wPartyMon1DVs", G.SHINY_DVS[0])
        gx.w8("wPartyMon1DVs", G.SHINY_DVS[1], 1)


def settle_follower(frames=60):
    gx.tick(frames)


def remove_npcs():
    for i in range(15):
        gx.w8("wSprite01StateData1PictureID", 0, 16 * i)


remove_npcs()
gx.settle()
RHYDON, KANGA = C("RHYDON"), C("KANGASKHAN")
PIKACHU = C("PIKACHU")

# ================================================================ the follower
# 1. a Kanto lead first (RHYDON, the low byte of TEST_MON_1), then the test species with the same low byte
set_lead(RHYDON)
settle_follower()
check("a Kanto lead (RHYDON): the follower's species word is RHYDON", gx.r8("wFollowerTilesSpecies") == RHYDON and gx.r8("wFollowerTilesSpeciesHi") == 0,
      (gx.r8("wFollowerTilesSpecies"), gx.r8("wFollowerTilesSpeciesHi")))
check("RHYDON's views are in VRAM bank 1", vram1(0, 24) == views_file("RHYDON"))
rhydon_pal = G.obj_palette(gx, C("FOLLOWER_PALETTE"))
check("object palette 6 is RHYDON's (PAL_MON, FollowerPalettes row)", rhydon_pal == G.expect_mon_palette("RHYDON", table="follower"),
      [hex(c) for c in rhydon_pal])

for sp, nm in ((T1, "TEST_MON_1"), (T2, "TEST_MON_2"), (T3, "TEST_MON_3")):
    for shiny in (False, True):
        set_lead(sp, shiny=shiny)
        settle_follower()
        tag = f"{G.DISPLAY[nm]}{' shiny' if shiny else ''}"
        check(f"{tag}: wFollowerTilesSpecies / Hi are the word", (gx.r8("wFollowerTilesSpecies"), gx.r8("wFollowerTilesSpeciesHi")) == (sp & 0xFF, sp >> 8),
              (gx.r8("wFollowerTilesSpecies"), gx.r8("wFollowerTilesSpeciesHi")))
        check(f"{tag}: the 24 tiles in VRAM bank 1 are the clone's views ({G.clone_of(nm)})", vram1(0, 24) == views_file(nm), vram1(0, 2).hex())
        check(f"{tag}: ... and not the views of its low byte", vram1(0, 24) != views_file(gx.species[sp & 0xFF]))
        check(f"{tag}: wFollowerPalette is PAL_MON (a species of 256 and above has no PAL_* of its own)", gx.r8("wFollowerPalette") == C("PAL_MON"), gx.r8("wFollowerPalette"))
        pal = G.obj_palette(gx, C("FOLLOWER_PALETTE"))
        want = G.expect_mon_palette(nm, shiny=shiny, table="follower")
        check(f"{tag}: object palette 6 = PAL_MON's ends, the clone's {'shiny ' if shiny else ''}icon colours", pal == want, ([hex(c) for c in pal], [hex(c) for c in want]))
        check(f"{tag}: ... and not RHYDON / KANGASKHAN / NIDORAN_M's", pal != rhydon_pal)

# 2. a new lead whose LOW byte is the same as the old one's, only the high byte differs: tiles and colours must change
set_lead(RHYDON)
settle_follower()
before = vram1(0, 24)
set_lead(T1)
settle_follower()
check("RHYDON then TEST_MON_1 (same low byte): the lead changed, the views and the colours with it", vram1(0, 24) != before and vram1(0, 24) == views_file("TEST_MON_1")
      and G.obj_palette(gx, C("FOLLOWER_PALETTE")) == G.expect_mon_palette("TEST_MON_1", table="follower"))
set_lead(RHYDON)
settle_follower()
check("... and back to RHYDON", vram1(0, 24) == before and gx.r8("wFollowerTilesSpeciesHi") == 0)

# 3. the follower is drawn with a 256+ lead (FollowerHidden compares the word), one cell behind the player
set_lead(T2, others=(PIKACHU,))
gx.settle()
spot = None
grid = gx._walk_grid()
warps = {(gx.r8("wWarpEntries", 4 * i + 1), gx.r8("wWarpEntries", 4 * i)) for i in range(gx.r8("wNumberOfWarps"))}
for (x, y) in sorted(grid, key=lambda c: abs(c[0] - gx.pos()[0]) + abs(c[1] - gx.pos()[1])):
    cells = [(x + i, y + j) for i in range(-1, 2) for j in range(-1, 2)]
    if all(grid.get(c) and c not in warps for c in cells):
        spot = (x, y)
        break
gx.walk_to(*spot)
gx.settle()
for d in ("right", "left", "left"):
    gx.step(d)
    gx.tick(8)
f = follower_oam()
check("a TEST_MON_2 lead: the follower is drawn (4 OAM entries, palette 6)", len(f) == 4, f)
check("... with tiles of its views (side view: 16-23)", all(16 <= e[2] < 24 for e in f), [e[2] for e in f])
shot_follower = screen()

# 4. talk to it: the cry of the word, by the cry data (data/pokemon/cries.asm row of the clone's Pokédex number)
# the test species' cry row is the clone's: compare with the cry of the Kanto species it clones (played through PlayCry on its own)
cries.clear()
gx.w8("wCurSpeciesHi", 0)
gx.call("PlayCry", regs={"A": C("CHARIZARD")})
clone_cry = list(cries)
cries.clear()
gx.w8("wCurSpeciesHi", 0)
gx.call("PlayCry", regs={"A": KANGA})
kanga_cry = list(cries)
check("(reference) CHARIZARD's and KANGASKHAN's cry data differ", clone_cry and kanga_cry and clone_cry != kanga_cry, (clone_cry, kanga_cry))
cries.clear()
gx.w8("wOptions3", 0)
# A one-frame or two-frame tap turns the player in place when the game reads the pad once (30 fps: every other frame) and walks
# when it reads it twice, which depends on the phase of the frame the tap lands on, so on how the boot was timed. A tap that
# walks swaps places with the follower (it is then behind the player): aim at the follower again and tap again.
turned = False
start = gx.pos()
for frames in (1, 2, 1, 2, 1, 2, 1, 2):
    fx, fy = gx.r8("wFollowerX"), gx.r8("wFollowerY")
    px, py = gx.pos()
    dirname = None
    for d, (dx, dy), face in (("right", (1, 0), "SPRITE_FACING_RIGHT"), ("left", (-1, 0), "SPRITE_FACING_LEFT"), ("up", (0, -1), "SPRITE_FACING_UP"), ("down", (0, 1), "SPRITE_FACING_DOWN")):
        if (px + dx, py + dy) == (fx, fy):
            dirname, dface = d, face
    assert dirname, ((px, py), (fx, fy))
    start = gx.pos()
    gx.pb.button_press(dirname)
    gx.tick(frames)
    gx.pb.button_release(dirname)
    gx.tick(20)
    if gx.pos() == start and gx.r8("wSpritePlayerStateData1FacingDirection") == C(dface):
        turned = True
        break
check("turned towards the follower", turned, (gx.pos(), start))
cries.clear()
gx.press("a")
gx.until(lambda: len(cries) > 0, None, max_frames=300)
check("A in front of a TEST_MON_2 follower: its cry is CHARIZARD's cry data (not KANGASKHAN's)", cries and cries[0] == clone_cry[0] and cries[0] != kanga_cry[0], (cries, clone_cry))
for _ in range(6):
    gx.press("b", after=30)
gx.settle()

# ================================================================ the party menu icons
RED_PAL = C("PALETTE_STYLE_RED")
YELLOW_PAL = C("PALETTE_STYLE_YELLOW")


def open_party_menu():
    gx.start_menu("POKéMON")
    assert gx.until(lambda: "Sélectionnez" in gx.screen_text(0, 14), None, max_frames=900), "no party menu"
    gx.tick(40)


def close_party_menu():
    for _ in range(4):
        gx.press("b", after=30)
    gx.settle()


def icon_vram(slot):
    f1 = bytes(gx.pb.memory[0x8000 + slot * 64 + i] for i in range(64))
    f2 = bytes(gx.pb.memory[0x8000 + 0x40 * 16 + slot * 64 + i] for i in range(64))
    return f1 + f2


party = (("TEST_MON_1", T1), ("PIKACHU", PIKACHU), ("TEST_MON_2", T2), ("RHYDON", RHYDON), ("TEST_MON_3", T3), ("KANGASKHAN", KANGA))
sheets = []
for style_name, style in (("GBC", 0), ("RED", RED_PAL), ("YELLOW", YELLOW_PAL)):
    gx.w8("wOptions2", (gx.r8("wOptions2") & ~C("PALETTE_STYLE_MASK")) | style)
    B.make_party(*[(w, 30) for _, w in party])
    gx.w8("wPartyMon1DVs", G.SHINY_DVS[0], 2 * S)  # slot 2 (TEST_MON_2) is shiny: a menu icon never is (only the follower is)
    gx.w8("wPartyMon1DVs", G.SHINY_DVS[1], 2 * S + 1)
    open_party_menu()
    for slot, (nm, w) in enumerate(party):
        data = icon_file(nm)
        check(f"[{style_name}] slot {slot} {G.DISPLAY.get(nm, nm)}: both frames of the icon are the clone's / its own", icon_vram(slot) == data[:128], icon_vram(slot)[:8].hex())
        if w >= 0x100:
            check(f"[{style_name}] slot {slot}: ... not the icon of its low byte", icon_vram(slot) != icon_file(gx.species[w & 0xFF])[:128])
    for slot, (nm, w) in enumerate(party):
        pal = G.obj_palette(gx, slot)
        if style == 0:
            want = G.expect_mon_palette(nm, shiny=False, table="follower", base="MON") if w >= 0x100 else None
            if w >= 0x100:
                check(f"[{style_name}] slot {slot} {G.DISPLAY[nm]}: object palette = PAL_MON's ends + the clone's icon colours", pal == want, ([hex(c) for c in pal], [hex(c) for c in want]))
        else:
            if w >= 0x100:
                # RED / YELLOW palette style, GBC sprite style: the species' picture colours (MonColors) in colours 1-2
                want = G.expect_mon_palette(nm, base="MON", table="mon")
                check(f"[{style_name}] slot {slot} {G.DISPLAY[nm]}: colours 1-2 are MonColors' pair of the clone", pal[1:3] == want[1:3], ([hex(c) for c in pal], [hex(c) for c in want]))
    sheets.append(screen())
    close_party_menu()
gx.w8("wOptions2", gx.r8("wOptions2") & ~C("PALETTE_STYLE_MASK"))

# the RED sprite style (classic pictures and palettes): a species of 256 and above has no classic palette, so it is PAL_MON's: the palette id
# of the WORD (the low byte's classic palette would be RHYDON's, KANGASKHAN's, NIDORAN_M's)
gx.w8("wOptions2", (gx.r8("wOptions2") & ~C("SPRITE_STYLE_MASK")) | C("SPRITE_STYLE_RED"))
B.make_party(*[(w, 30) for _, w in party])
open_party_menu()
mon = G.sgb_palette("MON")
for slot, (nm, w) in enumerate(party):
    if w >= 0x100:
        pal = G.obj_palette(gx, slot)
        check(f"[RED sprite style] slot {slot} {G.DISPLAY[nm]}: colours 0 and 3 are PAL_MON's (not the classic palette of its low byte)", [pal[0], pal[3]] == [mon[0], mon[3]], [hex(c) for c in pal])
sheets.append(screen())
close_party_menu()
gx.w8("wOptions2", gx.r8("wOptions2") & ~C("SPRITE_STYLE_MASK"))

# the egg of a 256+ species: the list says EGG, its struct keeps the word
B.make_party((T1, 30), (T2, 30))
gx.w8("wPartySpecies", EGG, 1)  # slot 1 becomes an egg: the list holds EGG, the struct byte 26 stays 1
open_party_menu()
egg = bytes(REPO.joinpath("gfx/icons/mon/egg.2bpp").read_bytes())
check("an egg whose struct holds a 256+ species: the egg icon", icon_vram(1) == egg[:128], icon_vram(1)[:8].hex())
close_party_menu()

check("no scratch high byte was left set at an idle point (the guard)", not gx.hi_violations, gx.hi_violations[:4])

# ---- the contact sheet: the follower, then the three party menus, x3
out = pathlib.Path(os.path.expanduser("~/Images/pokemon-gx-tests/species16-g"))
out.mkdir(parents=True, exist_ok=True)
imgs = [shot_follower] + sheets
w, h = imgs[0].size
sheet = Image.new("RGB", (w * len(imgs), h))
for i, im in enumerate(imgs):
    sheet.paste(im, (i * w, 0))
sheet = sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST)
sheet.save(out / "follower_icons.png")
gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
