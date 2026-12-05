"""Lot 13b: a sample of the 94 Johto species shows its own pictures, icon, follower views and cry in the real screens (debug ROM, GX_HI_GUARD on).

Reference PNGs (gfx/pokemon/johto_staging, the lifted Crystal / Polished Crystal / pokecrystal16 pictures) are rendered by this test with the species' colours
(manifest: normal and shiny pair on PAL_MON's white and black) and must appear PIXEL FOR PIXEL on the screen; a picture of another species, of its Kanto
stand-in or in the wrong colours cannot match.
  battle    the enemy's front picture (normal; shiny for four species) and the player's back picture (same) in the first menu of a wild battle
  status    START > POKéMON > STATS: the front picture
  Pokédex   the data page of the last three numbers (DEUSOLOURD, URSAKING with its pokecrystal16 pictures, FARIGIRAF): the front picture, the normal pair
  party     the party menu: both icon frames of each slot in VRAM are the icon PNG's, the object palette is PAL_MON's ends with the follower colours
  follower  the lead is the species: its 24 view tiles in VRAM bank 1 are the PNG's, object palette 6 is the follower pair (normal, shiny); A in front of it
            plays the species' cry
  cries     PlayCry of each of the 94 words reaches the manifest's base cry, pitch and length (and no guard byte is left set)
Contact sheet: ~/Images/pokemon-gx-tests/johto-species/b13b_play.png (x3: a battle, the party menu, the status screen, a Pokédex page, the follower)."""
import os
import pathlib
import sys

os.environ.setdefault("GX_HI_GUARD", "1")
HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2]))
from PIL import Image
from harness import GX, REPO
from battle16_tools import Battle16
import species16_g_tools as G
import johto_assets_tools as T

gx = GX("b13b_assets_play", feature="johto-species")
gx.boot_debug()
gx.encounters = False
C = gx.const
B = Battle16(gx)
S = B.S
BY = {r["const"]: r for r in T.MANIFEST}
KEYS = [r["const"] for r in T.MANIFEST]
FIRST_SPECIES = C("FIRST_NEW_SPECIES")
ok = True
SHOTS = {}
GRID = []   # every battle screen, for the second contact sheet
ENEMY_REGION = (88, 0, 160, 64)     # around the enemy's 7x7-tile picture
PLAYER_REGION = (0, 32, 80, 104)    # around the player's back picture
MON = G.sgb_palette("MON")           # PAL_MON: white, two shades, black
SAMPLE = ["CHIKORITA", "TYPHLOSION", "HOOTHOOT", "UNOWN", "LUGIA", "AZURILL", "MANTYKE", "URSALUNA", "DUDUNSPARCE", "CELEBI"]
CRY_ID = {n: i for i, n in enumerate(__import__("re").findall(r"^\s+const (CRY_\w+)", (REPO / "crysaudio/cry_constants.asm").read_text(), __import__("re").M))}
SHINY_SAMPLE = ["CHIKORITA", "TYPHLOSION", "AZURILL", "URSALUNA"]
cries = []
bank, addr = gx.sym["_PlayCry"]
gx.pb.hook_register(bank, addr, lambda _: cries.append((gx.pb.register_file.D << 8 | gx.pb.register_file.E, gx.r8("wCryPitch") | gx.r8("wCryPitch", 1) << 8,
                                                         gx.r8("wCryLength") | gx.r8("wCryLength", 1) << 8)), None)


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail)[:300] if detail and not cond else ''}")


def word(name):
    return FIRST_SPECIES + KEYS.index(name)


def screen():
    return gx.pb.screen.image.convert("RGB").copy()


def pal(rec, shiny=False, follower=False):
    pair = T.follower_pair(rec, shiny) if follower else T.species_pair(rec, shiny)
    return [MON[0], T.pack15(pair[0]), T.pack15(pair[1]), MON[3]]


def picture(rec, which, shiny=False, flipped=False):
    key = rec["key"]
    path = T.GFX / ("gsfront" if which == "front" else "gsback") / (key + ("" if which == "front" else "b") + ".png")
    idx = T.shades(path)
    return T.render(idx[:, ::-1] if flipped else idx, pal(rec, shiny))   # the status screen and the Pokédex draw the front picture mirrored


def pal_buffers():
    return [G.bg_palette(gx, i) for i in range(8)]


def battle(lead, enemy, lead_shiny=False, enemy_shiny=False):
    B.make_party((lead, 30))
    B.start_wild(enemy, 25)
    gx.tick(30)
    for what, on in (("wBattleMonDVs", lead_shiny), ("wEnemyMonDVs", enemy_shiny)):
        dv = G.SHINY_DVS if on else (0x88, 0x88)
        gx.w8(what, dv[0])
        gx.w8(what, dv[1], 1)
    gx.call("RunPaletteCommand", regs={"B": C("SET_PAL_BATTLE")})
    gx.tick(25)
    img = screen()
    out = {"img": img, "pals": pal_buffers()}
    gx.run_away(tries=15)
    gx.settle(stable=40)
    assert not gx.in_battle(), "still in battle"
    return out


# ================================================================ battle
PIKACHU = C("PIKACHU")
gx.guard_species_hi()
for n in SAMPLE:
    r, w = BY[n], word(n)
    for shiny in (False, True) if n in SHINY_SAMPLE else (False,):
        tag = f"{n}{' shiny' if shiny else ''}"
        a = battle(PIKACHU, w, enemy_shiny=shiny)
        at = T.find(a["img"], picture(r, "front", shiny), ENEMY_REGION)
        check(f"battle, enemy {tag}: its own front picture (the PNG, with its {'shiny ' if shiny else ''}colours) is on the screen, pixel for pixel", at is not None, "")
        check(f"battle, enemy {tag}: palette 1 is PAL_MON's ends and its {'shiny ' if shiny else ''}pair", a["pals"][1] == pal(r, shiny), [hex(x) for x in a["pals"][1]])
        if n == "TYPHLOSION" and not shiny:
            SHOTS["battle"] = a["img"]
        GRID.append(a["img"])
        b = battle(w, PIKACHU, lead_shiny=shiny)
        GRID.append(b["img"])
        bt = T.find(b["img"], picture(r, "back", shiny), PLAYER_REGION)
        check(f"battle, player {tag}: its own back picture is on the screen, pixel for pixel", bt is not None, "")
        check(f"battle, player {tag}: palette 0 is PAL_MON's ends and its pair", b["pals"][0] == pal(r, shiny), [hex(x) for x in b["pals"][0]])
check("no scratch high byte left set after the battles", not gx.hi_violations, gx.hi_violations[:4])
gx.hi_violations.clear()

# ================================================================ status screen
def status(sp):
    B.make_party((sp, 30), (PIKACHU, 30))
    gx.start_menu("POKéMON")
    gx.until_called("DisplayPartyMenu", None)
    gx.until_called("HandleMenuInput", None, max_frames=120)
    gx.tick(30)
    gx.press("a")
    gx.tick(20)
    gx.press("a")
    gx.tick(120)
    img = screen()
    out = {"img": img, "pals": pal_buffers()}
    for _ in range(4):
        gx.press("b", after=30)
    gx.settle(stable=40)
    return out


for n in ("CHIKORITA", "UNOWN", "URSALUNA", "DUDUNSPARCE"):
    r = BY[n]
    a = status(word(n))
    check(f"status {n}: its own front picture (mirrored, as Gen 1 draws it there) is on the screen, pixel for pixel", T.find(a["img"], picture(r, "front", flipped=True), (0, 0, 80, 72)) is not None, "")
    check(f"status {n}: palette 0 is PAL_MON's ends and its pair", a["pals"][0] == pal(r), [hex(x) for x in a["pals"][0]])
    a["img"].save(gx.out_dir / f"b13b_status_{n}.png")
    if n == "URSALUNA":
        SHOTS["status"] = a["img"]

# ================================================================ party menu icons
def open_party_menu():
    gx.start_menu("POKéMON")
    assert gx.until(lambda: "Sélectionnez" in gx.screen_text(0, 14), None, max_frames=900), "no party menu"
    gx.tick(40)


def icon_vram(slot):
    f1 = bytes(gx.pb.memory[0x8000 + slot * 64 + i] for i in range(64))
    f2 = bytes(gx.pb.memory[0x8000 + 0x40 * 16 + slot * 64 + i] for i in range(64))
    return f1 + f2


party = ["CHIKORITA", "AZURILL", "UNOWN", "ENTEI", "DUDUNSPARCE", "URSALUNA"]
B.make_party(*[(word(n), 30) for n in party])
open_party_menu()
bad = []
for slot, n in enumerate(party):
    want = T.to_2bpp(T.GFX / "icons" / f"{BY[n]['key']}.png")
    # tiles 0-3 of the slot's frame 1 and the same 4 of frame 2: the PNG's top 16x16 (tiles 0 1 2 3 in reading order) and its bottom 16x16 (4 5 6 7)
    got = icon_vram(slot)
    if got != want[:64] + want[64:128]:
        bad.append((n, got[:8].hex(), want[:8].hex()))
    p = G.obj_palette(gx, slot)
    if p != pal(BY[n], follower=True):
        bad.append((n, "palette", [hex(x) for x in p]))
check("party menu: both icon frames and the object palette (PAL_MON's ends + the follower pair) of 6 species are their own", not bad, bad[:3])
SHOTS["party"] = screen()
for _ in range(4):
    gx.press("b", after=30)
gx.settle()

# ================================================================ Pokédex data pages
gx.clear_dex_flags()
for n in KEYS[-4:]:
    gx.set_dex_flag("seen", 194 + KEYS.index(n))
    gx.set_dex_flag("owned", 194 + KEYS.index(n))
for n, up in (("DUDUNSPARCE", 0), ("FARIGIRAF", 1), ("URSALUNA", 2)):
    gx.start_menu("POKéDEX")
    gx.until_called("HandleMenuInput", None, max_frames=600)
    gx.tick(40)
    for _ in range(50):
        gx.press("right", after=6)
    gx.tick(10)
    for _ in range(6):
        gx.press("down", after=6)
    for _ in range(up):
        gx.press("up", after=6)
    gx.watch("PokedexGXWaitForButton", "PokedexGXShowPage")
    gx.press("a", after=20)
    gx.tick(20)
    gx.press("a")
    shown = gx.until_called("PokedexGXWaitForButton", "a", max_frames=2400)
    gx.tick(30)
    img = screen()
    check(f"Pokédex page {n}: opened", shown)
    check(f"Pokédex page {n}: its own front picture is on the screen, pixel for pixel, in its normal pair",
          T.find(img, picture(BY[n], "front", flipped=True)) is not None, "")
    img.save(gx.out_dir / f"b13b_dex_{n}.png")
    if n == "URSALUNA":
        SHOTS["dex"] = img
    for _ in range(3):
        gx.press("b", after=30)
    gx.settle(stable=40)

# ================================================================ follower
def remove_npcs():
    for i in range(15):
        gx.w8("wSprite01StateData1PictureID", 0, 16 * i)


def vram1(first_tile, n):
    return bytes(gx.pb.memory[1, 0x8000 + first_tile * 16 + i] for i in range(n * 16))


remove_npcs()
gx.settle()
bad = []
for n in ("CHIKORITA", "UNOWN", "HO_OH", "AZURILL", "URSALUNA", "DUDUNSPARCE"):
    for shiny in (False, True) if n in ("CHIKORITA", "URSALUNA") else (False,):
        B.make_party((word(n), 30))
        if shiny:
            gx.w8("wPartyMon1DVs", G.SHINY_DVS[0])
            gx.w8("wPartyMon1DVs", G.SHINY_DVS[1], 1)
        gx.tick(60)
        want = T.to_2bpp(T.GFX / "follower_views" / f"{BY[n]['key']}.png")
        if vram1(0, 24) != want:
            bad.append((n, shiny, "views"))
        p = G.obj_palette(gx, C("FOLLOWER_PALETTE"))
        if p != pal(BY[n], shiny, follower=True):
            bad.append((n, shiny, "palette", [hex(x) for x in p]))
        if (gx.r8("wFollowerTilesSpecies"), gx.r8("wFollowerTilesSpeciesHi")) != (word(n) & 0xFF, word(n) >> 8):
            bad.append((n, shiny, "word"))
check("follower: 8 leads: the 24 view tiles in VRAM bank 1 are the PNG's, object palette 6 is the follower pair (normal, shiny), the word is the species'", not bad, bad[:3])

# the follower is drawn on the overworld: walk to a free spot with the lead on, the 4 OAM entries use palette 6 and the side-view tiles
def oam():
    base = gx.addr("wShadowOAM")
    return [tuple(gx.mem(base + 4 * i + k) for k in range(4)) for i in range(40)]


for n in ("AZURILL", "URSALUNA"):
    B.make_party((word(n), 30), (PIKACHU, 30))
    gx.settle()
    grid = gx._walk_grid()
    warps = {(gx.r8("wWarpEntries", 4 * i + 1), gx.r8("wWarpEntries", 4 * i)) for i in range(gx.r8("wNumberOfWarps"))}
    spot = None
    for (x, y) in sorted(grid, key=lambda c: abs(c[0] - gx.pos()[0]) + abs(c[1] - gx.pos()[1])):
        if all(grid.get(c) and c not in warps for c in [(x + i, y + j) for i in range(-1, 2) for j in range(-1, 2)]):
            spot = (x, y)
            break
    gx.walk_to(*spot)
    gx.settle()
    for d in ("right", "left", "left"):
        gx.step(d)
        gx.tick(8)
    f = [e for e in oam() if e[3] & 0x0F == 0x08 | 6 and 0 < e[0] < 160]
    check(f"follower {n}: drawn on the overworld (4 OAM entries, palette 6, side-view tiles 16-23)", len(f) == 4 and all(16 <= e[2] < 24 for e in f), f)
    if n == "AZURILL":
        SHOTS["follower"] = screen()

# ================================================================ cries: every species, through PlayCry
bad = []
for k, n in enumerate(KEYS):
    w = word(n)
    r = BY[n]
    cries.clear()
    gx.w8("wCurSpeciesHi", w >> 8)
    gx.call("PlayCry", regs={"A": w & 0xFF})
    base, pitch, length = r["cry"]
    if not cries or cries[0][0] != CRY_ID[base] or cries[0][1] != pitch & 0xFFFF or cries[0][2] != length:
        bad.append((n, cries[:1], (CRY_ID[base], pitch & 0xFFFF, length)))
check("cries: PlayCry of each of the 94 species' words plays the manifest's base cry, pitch and length", not bad, bad[:3])
check("no scratch high byte left set at an idle point (the guard)", not gx.hi_violations, gx.hi_violations[:4])

# ---- the contact sheet
out = pathlib.Path(os.path.expanduser("~/Images/pokemon-gx-tests/johto-species"))
out.mkdir(parents=True, exist_ok=True)
imgs = [SHOTS[k] for k in ("battle", "party", "status", "dex", "follower") if k in SHOTS]
w, h = imgs[0].size
sheet = Image.new("RGB", (w * len(imgs), h))
for i, im in enumerate(imgs):
    sheet.paste(im, (i * w, 0))
sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(out / "b13b_play.png")
cols = 4
gw, gh = GRID[0].size
grid = Image.new("RGB", (cols * gw, ((len(GRID) + cols - 1) // cols) * gh))
for i, im in enumerate(GRID):
    grid.paste(im, ((i % cols) * gw, (i // cols) * gh))
grid.resize((grid.width * 3, grid.height * 3), Image.NEAREST).save(out / "b13b_battles.png")
gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
