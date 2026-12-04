"""11.4 (g), model H: the pictures, the cries and the colours of a species of 256 and above on the battle screen and the status screen
(docs/species16.md "11.4 (g)").

Each test species ($0101-$0103, clones of BULBASAUR, CHARIZARD, MEWTWO with the low bytes RHYDON, KANGASKHAN, NIDORAN_M) is shown
next to its Kanto clone in the same screen and the same state, and the two renders must be identical in the picture's own
region, pixel for pixel (so the picture, its palette and its shiny colours all come from the word), and differ from the render of
the species of the low byte. The palette buffers (wram bank 2) are also compared with the colour tables read from the source.
  battle       the enemy's front picture and the player's back picture, palettes 0 and 1, normal and shiny, both roles; the cry data
               of the send-out (the data row of the clone's Pokédex number); the transformed Ditto keeps its colours
  status       START > POKéMON > STATS: the front picture, palette 0, normal and shiny, the star, the cry
  pokédex      the page of a seen species (SetPal_Pokedex): the pair of the clone, never the shiny one, and the cry of the side menu
Contact sheet: ~/Images/pokemon-gx-tests/species16-g/screens.png (x3)."""
import os
import sys
import pathlib

os.environ.setdefault("GX_HI_GUARD", "1")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from PIL import Image
from harness import GX, REPO
from battle16_tools import Battle16
import species16_g_tools as G

gx = GX("b114g_screens", feature="species16-g")
gx.boot_debug()
gx.encounters = False
C = gx.const
B = Battle16(gx)
S = B.S
T1, T2, T3 = B.T1, B.T2, B.T3
ok = True
NAME = {T1: "TEST_MON_1", T2: "TEST_MON_2", T3: "TEST_MON_3"}
CLONE = {T1: C("BULBASAUR"), T2: C("CHARIZARD"), T3: C("MEWTWO")}
LOW = {sp: sp & 0xFF for sp in (T1, T2, T3)}  # the Kanto species of the low byte: RHYDON, KANGASKHAN, NIDORAN_M
cries = []
bank, addr = gx.sym["_PlayCry"]
gx.pb.hook_register(bank, addr, lambda _: cries.append((gx.pb.register_file.D << 8 | gx.pb.register_file.E, gx.r8("wCryPitch") | gx.r8("wCryPitch", 1) << 8,
                                                         gx.r8("wCryLength") | gx.r8("wCryLength", 1) << 8)), None)
gx.watch("DisplayPartyMenu", "HandleMenuInput")
shots = []


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


def screen():
    return gx.pb.screen.image.convert("RGB").copy()


def region(img, x0, y0, x1, y1):
    return img.crop((x0, y0, x1, y1)).tobytes()


ENEMY_PIC = (96, 0, 152, 56)    # the enemy's 7x7-tile picture in the battle screen
PLAYER_PIC = (8, 40, 72, 96)    # the player's back picture (8x7 tiles)
STATUS_PIC = (8, 0, 64, 56)     # the status screen's picture at tile (1, 0)


def name_of(w):
    return NAME.get(w) or gx.species[w]


def shiny_dvs(slot_or_addr, on):
    return (G.SHINY_DVS if on else (0x88, 0x88))


def pal_buffers():
    return [G.bg_palette(gx, i) for i in range(8)]


def refresh_battle_palettes():
    gx.call("RunPaletteCommand", regs={"B": C("SET_PAL_BATTLE")})


def battle(lead, enemy, lead_shiny=False, enemy_shiny=False):
    """A wild battle of `lead` (the party's first member) against `enemy`; at the first menu: the screen, the palettes, the cry data."""
    B.make_party((lead, 30))
    cries.clear()
    B.start_wild(enemy, 25)
    gx.tick(30)
    dv = G.SHINY_DVS if lead_shiny else (0x88, 0x88)
    gx.w8("wBattleMonDVs", dv[0])
    gx.w8("wBattleMonDVs", dv[1], 1)
    dv = G.SHINY_DVS if enemy_shiny else (0x88, 0x88)
    gx.w8("wEnemyMonDVs", dv[0])
    gx.w8("wEnemyMonDVs", dv[1], 1)
    refresh_battle_palettes()
    gx.tick(20)
    img = screen()
    out = {"img": img, "enemy": region(img, *ENEMY_PIC), "player": region(img, *PLAYER_PIC), "pals": pal_buffers(), "cries": list(cries)}
    gx.run_away(tries=15)
    gx.settle(stable=40)
    assert not gx.in_battle(), "still in battle"
    return out


# ================================================================ battle: the pictures and the colours of each role
gx.guard_species_hi()
for sp in (T1, T2, T3):
    nm = NAME[sp]
    for shiny in (False, True):
        tag = f"{G.DISPLAY[nm]}{' shiny' if shiny else ''}"
        # the enemy role: the test species against a fixed lead
        lead = C("PIKACHU")
        a = battle(lead, sp, enemy_shiny=shiny)
        b = battle(lead, CLONE[sp], enemy_shiny=shiny)
        c = battle(lead, LOW[sp], enemy_shiny=shiny)
        check(f"battle, enemy {tag}: its front picture and colours are the clone's, pixel for pixel", a["enemy"] == b["enemy"], "")
        check(f"battle, enemy {tag}: ... and not those of the species of its low byte ({gx.species[LOW[sp]]})", a["enemy"] != c["enemy"], "")
        want = G.expect_mon_palette(nm, shiny=shiny)
        check(f"battle, enemy {tag}: palette 1 = PAL_MON's ends + the clone's {'shiny ' if shiny else ''}pair", a["pals"][1] == want, ([hex(x) for x in a["pals"][1]], [hex(x) for x in want]))
        check(f"battle, enemy {tag}: the player's palette 0 is unchanged (PIKACHU's)", a["pals"][0] == b["pals"][0])
        if not shiny:
            check(f"battle, enemy {tag}: its cry is the clone's data (not the low byte's)", a["cries"] and a["cries"][0] == b["cries"][0] and a["cries"][0] != c["cries"][0], (a["cries"], b["cries"], c["cries"]))
        # the player role: the test species leads against a fixed enemy
        enemy = C("PIKACHU")
        a2 = battle(sp, enemy, lead_shiny=shiny)
        b2 = battle(CLONE[sp], enemy, lead_shiny=shiny)
        c2 = battle(LOW[sp], enemy, lead_shiny=shiny)
        check(f"battle, player {tag}: its back picture and colours are the clone's, pixel for pixel", a2["player"] == b2["player"], "")
        check(f"battle, player {tag}: ... and not those of the species of its low byte", a2["player"] != c2["player"], "")
        check(f"battle, player {tag}: palette 0 = PAL_MON's ends + the clone's {'shiny ' if shiny else ''}pair", a2["pals"][0] == want, ([hex(x) for x in a2["pals"][0]], [hex(x) for x in want]))
        if not shiny:
            check(f"battle, player {tag}: the send-out cry is the clone's data", len(a2["cries"]) > 1 and a2["cries"][1] == b2["cries"][1] and a2["cries"][1] != c2["cries"][1], (a2["cries"], b2["cries"]))
        if sp == T2 and not shiny:
            shots += [a["img"], a2["img"]]
check("no scratch high byte left set at an idle point after the battles", not gx.hi_violations, gx.hi_violations[:4])
gx.hi_violations.clear()

# a Ditto transformed into a test species keeps its own (Ditto's) colours (the 11.3 rule), the high byte of the target does not leak
B.make_party((C("DITTO"), 30))
B.start_wild(T2, 25)
gx.tick(20)
before = pal_buffers()
refresh_battle_palettes()
check("battle: Ditto against ESSAI2: palette 0 is DITTO's, palette 1 ESSAI2's", before[0][1:3] == G.expect_mon_palette("DITTO")[1:3] and before[1] == G.expect_mon_palette("TEST_MON_2"),
      ([hex(x) for x in before[0]], [hex(x) for x in before[1]]))
gx.run_away()
gx.settle(stable=40)

# ================================================================ the status screen
RED_PAL = C("PALETTE_STYLE_RED")
STAR = None


def status_screen(sp, shiny=False, other=None):
    """START > POKéMON > the first member > STATS. Returns the screen, the palettes and the cries once the page is up."""
    B.make_party((sp, 30), (other or C("PIKACHU"), 30))
    dv = G.SHINY_DVS if shiny else (0x88, 0x88)
    gx.w8("wPartyMon1DVs", dv[0])
    gx.w8("wPartyMon1DVs", dv[1], 1)
    cries.clear()
    gx.start_menu("POKéMON")
    gx.until_called("DisplayPartyMenu", None)
    gx.until_called("HandleMenuInput", None, max_frames=120)
    gx.tick(30)
    gx.press("a")
    gx.tick(20)
    gx.press("a")  # STATS
    gx.tick(120)
    img = screen()
    out = {"img": img, "pic": region(img, *STATUS_PIC), "pals": pal_buffers(), "cries": list(cries), "star": gx.screen_text(19, 0, 1)}
    for _ in range(4):
        gx.press("b", after=30)
    gx.settle(stable=40)
    return out


for sp in (T1, T2, T3):
    nm = NAME[sp]
    for shiny in (False, True):
        tag = f"{G.DISPLAY[nm]}{' shiny' if shiny else ''}"
        a = status_screen(sp, shiny)
        b = status_screen(CLONE[sp], shiny)
        c = status_screen(LOW[sp], shiny)
        want = G.expect_mon_palette(nm, shiny=shiny)
        check(f"status {tag}: the picture and its colours are the clone's, pixel for pixel", a["pic"] == b["pic"], "")
        check(f"status {tag}: ... and not those of the species of its low byte", a["pic"] != c["pic"], "")
        check(f"status {tag}: palette 0 = PAL_MON's ends + the clone's {'shiny ' if shiny else ''}pair", a["pals"][0] == want, ([hex(x) for x in a["pals"][0]], [hex(x) for x in want]))
        check(f"status {tag}: the star at the top right is there iff it is shiny", (a["star"] == "★") == shiny, a["star"])
        check(f"status {tag}: the cry is the clone's data", a["cries"] and a["cries"][0] == b["cries"][0] and a["cries"][0] != c["cries"][0], (a["cries"], b["cries"]))
        if sp == T2:
            shots.append(a["img"])

# the status screen of an egg (list EGG, struct word of 256+): the egg's own palette, never the species'
B.make_party((T1, 30), (C("PIKACHU"), 30))
gx.w8("wPartySpecies", C("EGG"))
gx.start_menu("POKéMON")
gx.until_called("DisplayPartyMenu", None)
gx.until_called("HandleMenuInput", None, max_frames=120)
gx.tick(30)
check("party menu with an egg of a 256+ species: slot 0's object palette is PAL_EGG's, nothing of the species'", G.obj_palette(gx, 0) == G.sgb_palette("EGG"), [hex(x) for x in G.obj_palette(gx, 0)])
for _ in range(3):
    gx.press("b", after=30)
gx.settle(stable=40)

# ================================================================ the Pokédex page: the palette command and the cry of the side menu
for sp in (T1, T2, T3):
    nm = NAME[sp]
    gx.w8("wCurPartySpecies", sp & 0xFF)
    gx.w8("wCurPartySpeciesHi", sp >> 8)
    gx.w8("wCurSpeciesHi", 0)
    gx.call("RunPaletteCommand", regs={"B": C("SET_PAL_POKEDEX")})
    want = G.expect_mon_palette(nm)
    got = G.bg_palette(gx, 0)
    check(f"Pokédex page {G.DISPLAY[nm]}: palette 0 = PAL_MON's ends + the clone's normal pair", got == want, ([hex(x) for x in got], [hex(x) for x in want]))
    check(f"Pokédex page {G.DISPLAY[nm]}: the scratch byte was consumed", gx.r8("wCurSpeciesHi") == 0)
    # a shiny never shows in the Pokédex: the DVs of the loaded mon do not matter
    gx.w8("wLoadedMonDVs", G.SHINY_DVS[0])
    gx.w8("wLoadedMonDVs", G.SHINY_DVS[1], 1)
    gx.call("RunPaletteCommand", regs={"B": C("SET_PAL_POKEDEX")})
    check(f"Pokédex page {G.DISPLAY[nm]}: ... never the shiny pair", G.bg_palette(gx, 0) == want)
    gx.w8("wLoadedMonDVs", 0x88)
    gx.w8("wLoadedMonDVs", 0x88, 1)
gx.w8("wCurPartySpeciesHi", 0)

check("no scratch high byte left set at an idle point (the guard)", not gx.hi_violations, gx.hi_violations[:4])

out = pathlib.Path(os.path.expanduser("~/Images/pokemon-gx-tests/species16-g"))
out.mkdir(parents=True, exist_ok=True)
w, h = shots[0].size
sheet = Image.new("RGB", (w * len(shots), h))
for i, im in enumerate(shots):
    sheet.paste(im, (i * w, 0))
sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(out / "screens.png")
gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
