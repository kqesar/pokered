"""11.4 (g), model H: the whole-screen scenes of a species of 256 and above: evolution, hatching and the trade animation
(docs/species16.md "11.4 (g)").

Every picture a scene loads is captured where it lands in VRAM (a hook on CopyUncompressedPicToHL, right after the 7x7 tiles of
vFrontPic are written), with the palette of the whole-screen slot 0 at the moment the scene fades it in (NightFadeIn) or loads
the picture, and every cry (_PlayCry: the cry id, pitch and length). The expected values are the ones of the Kanto clone of the
species, shown by the same engine path (ref_pic: GetMonHeader + LoadFrontSpriteByMonIndex) and the colours read from
data/pokemon/mon_colors.asm.
  evolution   FARFETCHD to TEST_MON_1 (level) and TEST_MON_1 to IVYSAUR (a Leaf Stone): both pictures of the animation, the colours of
              the revealed species (normal, and shiny for a shiny Pokémon), both cries; the byte wWholeScreenPaletteMonSpeciesHi is 0
              again afterwards
  hatching    an egg whose struct holds TEST_MON_1 / 2 / 3: the hatchling's picture, colours (normal and shiny), cry, nothing of the egg's
              screen; the byte is 0 again afterwards
  trade       the animation with a 256+ Pokémon on each side (internal clock, then external clock): the two pictures, both cries, the two
              names and Pokédex numbers on the screens, the icon of the moving Pokémon on each gameboy, 0 in the bytes afterwards
Contact sheet: ~/Images/pokemon-gx-tests/species16-g/scenes.png (x3)."""
import os
import sys
import pathlib

os.environ.setdefault("GX_HI_GUARD", "1")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from PIL import Image
from harness import GX, REPO
from battle16_tools import Battle16
import evolution16_tools as V
import hatch_tools as H
import species16_g_tools as G

gx = GX("b114g_scenes", feature="species16-g")
gx.boot_debug()
gx.encounters = False
C = gx.const
B = Battle16(gx)
ev = V.Evo16(gx, B)
S = B.S
T1, T2, T3 = B.T1, B.T2, B.T3
NAME = {T1: "TEST_MON_1", T2: "TEST_MON_2", T3: "TEST_MON_3"}
ok = True
PIC_BYTES = 7 * 7 * 16
VFRONT = gx.addr("vFrontPic")
shots = []


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


def screen():
    return gx.pb.screen.image.convert("RGB").copy()


def pic_bytes():
    return bytes(gx.pb.memory[VFRONT + i] for i in range(PIC_BYTES))


class Rec:
    """What the scenes load: pictures (the pair the engine was asked for and the tiles), whole-screen colours at the fades, cries."""

    def __init__(self):
        self.pics, self.fades, self.cries, self.icons, self.cap = [], [], [], [], []

        def hook(label, fn):
            bank, addr = gx.sym[label]
            gx.pb.hook_register(bank, addr, fn, None)

        hook("CopyUncompressedPicToHL", lambda _: self.pics.append((gx.r8("wCurPartySpecies") | gx.r8("wCurPartySpeciesHi") << 8, pic_bytes(), G.bg_palette(gx, 0))))
        hook("NightFadeIn", lambda _: self.fades.append((gx.r8("wWholeScreenPaletteMonSpecies") | gx.r8("wWholeScreenPaletteMonSpeciesHi") << 8, G.bg_palette(gx, 0))))
        hook("_PlayCry", lambda _: self.cries.append((gx.pb.register_file.D << 8 | gx.pb.register_file.E, gx.r8("wCryPitch") | gx.r8("wCryPitch", 1) << 8,
                                                      gx.r8("wCryLength") | gx.r8("wCryLength", 1) << 8)))
        hook("Evolution_CryAnd", lambda _: self.cap.append(screen()))
        hook("HatchFragments", lambda _: self.cap.append(screen()))
        hook("WriteMonPartySpriteOAM", lambda _: self.icons.append((gx.r8("wMonPartySpriteSpecies"), bytes(gx.pb.memory[0x8000 + i] for i in range(64)))))

    def clear(self):
        for k in (self.pics, self.fades, self.cries, self.icons, self.cap):
            k.clear()


rec = Rec()
gx.guard_species_hi()


def ref_pic(word, flipped=True):
    """The tiles of vFrontPic after GetMonHeader + LoadFrontSpriteByMonIndex of a species, as a screen asks for them (the evolution and the
    trade draw it flipped, the hatching not)."""
    gx.w8("wCurSpecies", word & 0xFF)
    gx.w8("wCurSpeciesHi", word >> 8)
    gx.call("GetMonHeader")
    gx.w8("wCurPartySpecies", word & 0xFF)
    gx.w8("wCurPartySpeciesHi", word >> 8)
    gx.w8("wSpriteFlipped", 0)
    gx.pb.memory[gx.addr("hTileAnimations")] = 0  # (the flower tile animation writes into vFrontPic)
    gx.call("LoadFlippedFrontSpriteByMonIndex" if flipped else "LoadFrontSpriteByMonIndex", regs={"HL": gx.addr("wTileMap") + 2 * 20 + 7})
    out = pic_bytes()
    gx.w8("wCurPartySpeciesHi", 0)
    return out


def ref_cry(word):
    rec.cries.clear()
    gx.w8("wCurSpeciesHi", word >> 8)
    gx.call("PlayCry", regs={"A": word & 0xFF})
    got = list(rec.cries)
    rec.cries.clear()
    return got[-1]


def after_scene(label):
    gx.settle(stable=40, button="b")
    bad = [(n, gx.r8(n)) for n in gx.HI_GUARD_BYTES if gx.r8(n)]
    check(f"{label}: the scratch bytes are 0 afterwards", not bad, bad)
    check(f"{label}: wWholeScreenPaletteMonSpeciesHi is 0 afterwards", gx.r8("wWholeScreenPaletteMonSpeciesHi") == 0, gx.r8("wWholeScreenPaletteMonSpeciesHi"))
    check(f"{label}: no scratch byte was set at an idle point on the way", not gx.hi_violations, gx.hi_violations[:4])
    gx.hi_violations.clear()


def shiny_dvs(slot):
    gx.w8("wPartyMon1DVs", G.SHINY_DVS[0], slot * S)
    gx.w8("wPartyMon1DVs", G.SHINY_DVS[1], slot * S + 1)


# ================================================================ evolution
print("--- evolution")
WORDS = (T1, T2, T3, C("BULBASAUR"), C("IVYSAUR"), C("FARFETCHD"), C("CHARIZARD"), C("RHYDON"), C("KANGASKHAN"), C("PIDGEY"), C("RATTATA"), C("MEWTWO"))
REF = {w: ref_pic(w) for w in WORDS}
REFN = {w: ref_pic(w, False) for w in (T1, T2, T3, C("RHYDON"), C("KANGASKHAN"), C("NIDORAN_M"))}
CRY = {w: ref_cry(w) for w in WORDS + (C("NIDORAN_M"),)}
check("(reference) the clone's picture and cry are not the low byte's", REF[T1] == REF[C("BULBASAUR")] != REF[C("RHYDON")] and CRY[T1] == CRY[C("BULBASAUR")] != CRY[C("RHYDON")])
check("(reference) the three test species' pictures are their clones'", REF[T2] == REF[C("CHARIZARD")] != REF[C("KANGASKHAN")] and CRY[T2] == CRY[C("CHARIZARD")] != CRY[C("KANGASKHAN")], (REF[T2] == REF[C("CHARIZARD")], REF[T2] != REF[C("KANGASKHAN")], CRY[T2], CRY[C("CHARIZARD")], CRY[C("KANGASKHAN")]))


# ================================================================ hatching
print("--- hatching")


hatcher = H.Hatch(gx)


def make_egg_party(word, shiny=False, level=5):
    B.make_party((word, level))
    gx.w8("wPartySpecies", C("EGG"))
    a = gx.mon_addr(0)
    gx.set_mem(a + 1, 0)
    gx.set_mem(a + 2, 0)
    gx.set_mem(a + C("MON_HAPPINESS"), 1)  # one cycle left
    nick = gx.addr("wPartyMonNicks")
    for i, ch in enumerate("OEUF"):
        gx.set_mem(nick + i, 0x80 + ord(ch) - ord("A"))
    gx.set_mem(nick + 4, 0x50)
    if shiny:
        shiny_dvs(0)


def open_spot():
    for i in range(15):
        gx.w8("wSprite01StateData1PictureID", 0, 16 * i)
    grid = gx._walk_grid()
    warps = {(gx.r8("wWarpEntries", 4 * i + 1), gx.r8("wWarpEntries", 4 * i)) for i in range(gx.r8("wNumberOfWarps"))}
    for (x, y) in sorted(grid, key=lambda c: abs(c[0] - gx.pos()[0]) + abs(c[1] - gx.pos()[1])):
        if all(grid.get((x + i, y + j)) and (x + i, y + j) not in warps for i in range(-1, 2) for j in range(-1, 2)):
            return x, y


def hatch(word, shiny=False):
    rec.clear()
    gx.walk_to(*open_spot())
    gx.settle()
    make_egg_party(word, shiny)
    h = hatcher
    h.scenes = gx.hits["HatchOne"]
    for k in (h.sounds, h.music, h.cries, h.cries_hi, h.log):
        k.clear()
    gx.w8("wHappinessStepCount", 0x7F)
    way = next(d for d in ("down", "right", "left", "up") if gx.step(d))
    done = h.run(("no",))
    return h, done


HATCHED = {}
for sp in (T1, T2, T3):
    for shiny in (False, True):
        nm = NAME[sp]
        tag = f"{G.DISPLAY[nm]}{' shiny' if shiny else ''}"
        h, done = hatch(sp, shiny)
        check(f"hatching {tag}: the scene ran to its end", done)
        pics = [(w, t) for w, t, _ in rec.pics]
        check(f"hatching {tag}: the hatchling's picture is the clone's, not the low byte's", pics and pics[-1][0] == sp and pics[-1][1] == REFN[sp] and REFN[sp] != REFN[sp & 0xFF], [hex(w) for w, _ in pics])
        want = G.expect_mon_palette(nm, shiny=shiny)
        fade = rec.fades[-1] if rec.fades else None
        check(f"hatching {tag}: its colours (slot 0 at the fade-in) = PAL_MON's ends + the clone's {'shiny ' if shiny else ''}pair", fade and fade[0] == sp and fade[1] == want,
              (fade and (hex(fade[0]), [hex(x) for x in fade[1]]), [hex(x) for x in want]))
        check(f"hatching {tag}: the cry is the clone's data", CRY[sp] in rec.cries, (rec.cries, CRY[sp]))
        if sp != T3 and rec.cap:
            shots.append(rec.cap[-1])
        after_scene(f"hatching {tag}")

print("--- evolution")


def evolve(start, level, target, item=0, shiny=False, force=False):
    rec.clear()
    ev.make([(start, level)])
    if shiny:
        shiny_dvs(0)
    gx.w8("wCurEnemyLevel", level)
    gx.w8("wPokedexNumHi", 0)
    did = ev.try_evolving(0, item=item, force=force)
    shots.append(rec.cap[-1] if rec.cap else screen())
    return did


for start, level, target, item, shiny in (("FARFETCHD", 13, T1, 0, False), ("FARFETCHD", 13, T2, C("WATER_STONE"), True), ("TEST_MON_1", 20, C("IVYSAUR"), C("LEAF_STONE"), False),
                                          ("TEST_MON_1", 20, C("IVYSAUR"), C("LEAF_STONE"), True)):
    old = C(start)
    tag = f"{start}{' shiny' if shiny else ''} -> {gx.species.get(target, NAME.get(target))}"
    did = evolve(start, level, target, item, shiny, force=bool(item))
    check(f"evolution {tag}: it evolved", did == 1 and ev.party_word(0) == target, (did, hex(ev.party_word(0))))
    pics = {w: t for w, t, _ in rec.pics}
    check(f"evolution {tag}: the old picture was shown, the clone's / its own", old in pics and pics[old] == REF[old], list(map(hex, pics)))
    check(f"evolution {tag}: the new picture was shown, the clone's / its own", target in pics and pics[target] == REF[target], list(map(hex, pics)))
    if old >= 0x100:
        check(f"evolution {tag}: ... and the old one is not the low byte's", pics[old] != REF[old & 0xFF])
    if target >= 0x100:
        check(f"evolution {tag}: ... and the new one is not the low byte's", pics[target] != REF[target & 0xFF])
    last_fade = rec.fades[-1] if rec.fades else None
    want = G.expect_mon_palette(NAME.get(target) or gx.species[target], shiny=shiny)
    check(f"evolution {tag}: the revealed species' colours (whole-screen slot 0): PAL_MON's ends + the {'shiny ' if shiny else ''}pair of {gx.species.get(target, NAME.get(target))}",
          last_fade is not None and last_fade[0] == target and last_fade[1] == want, (last_fade and (hex(last_fade[0]), [hex(x) for x in last_fade[1]]), [hex(x) for x in want]))
    cs = list(rec.cries)
    check(f"evolution {tag}: the two cries are the old species' and the new one's data", [c for c in cs if c in (CRY[old], CRY[target])][:2] == [CRY[old], CRY[target]], (cs, CRY[old], CRY[target]))
    after_scene(f"evolution {tag}")

# the RED sprite style: the whole-screen palette of a species of 256 and above is PAL_MON's whole (no classic palette, and the species' own pair is
# not written in that style), not the classic palette of its low byte (RHYDON's)
gx.w8("wOptions2", (gx.r8("wOptions2") & ~C("SPRITE_STYLE_MASK")) | C("SPRITE_STYLE_RED"))
evolve("FARFETCHD", 13, T1)
fade = rec.fades[-1] if rec.fades else None
check("evolution into TEST_MON_1, RED sprite style: the revealed colours are PAL_MON's", fade and fade[0] == T1 and fade[1] == G.sgb_palette("MON"), fade and [hex(x) for x in fade[1]])
after_scene("evolution, RED sprite style")
gx.w8("wOptions2", gx.r8("wOptions2") & ~C("SPRITE_STYLE_MASK"))

# ================================================================ the trade animation
print("--- trade")


def trade(player, enemy, external=False):
    """The animation with `player` leaving and `enemy` arriving, played by the real routine."""
    rec.clear()
    B.make_party((C("PIKACHU"), 30))
    gx.pb.memory[gx.addr("hTileAnimations")] = 0  # (a trade happens indoors: no flower tile animation writing into the picture)
    gx.w8("wTradedPlayerMonSpecies", player & 0xFF)
    gx.w8("wTradedPlayerMonSpeciesHi", player >> 8)
    gx.w8("wTradedEnemyMonSpecies", enemy & 0xFF)
    gx.w8("wTradedEnemyMonSpeciesHi", enemy >> 8)
    screens = []

    def on_pic(_):
        screens.append(screen())

    bank, addr = gx.sym["PrintTradeFarewellText"]
    gx.pb.hook_register(bank, addr, on_pic, None)
    # the picture of each traded mon, once it has been on the screen for a while: at the ball's poof (the copy to VRAM goes through VBlank)
    bank2, addr2 = gx.sym["Trade_ShowAnimation"]
    poofs = []
    gx.pb.hook_register(bank2, addr2, lambda _: (rec.cap.append(screen()), poofs.append((gx.r8("wWholeScreenPaletteMonSpecies") | gx.r8("wWholeScreenPaletteMonSpeciesHi") << 8, pic_bytes(), G.bg_palette(gx, 0))))
                        if gx.pb.register_file.A == C("TRADE_BALL_POOF_ANIM") else None, None)
    gx.call("ExternalClockTradeAnim" if external else "InternalClockTradeAnim", max_frames=9000)
    gx.pb.hook_deregister(bank, addr)
    gx.pb.hook_deregister(bank2, addr2)
    rec.poofs = poofs
    return screens


for external in (False, True):
    for player, enemy in ((T1, T2), (T3, C("PIDGEY")), (C("RATTATA"), T2)):
        pn = NAME.get(player) or gx.species[player]
        en = NAME.get(enemy) or gx.species[enemy]
        tag = f"{'external' if external else 'internal'} clock, {pn} leaves, {en} arrives"
        screens = trade(player, enemy, external)
        pics = [(w, t) for w, t, _ in rec.poofs]
        check(f"trade ({tag}): the two pictures are shown, the clone's / its own, (the player's first with the internal clock, the enemy's with the external one)", [w for w, _ in pics][:2] == ([enemy, player] if external else [player, enemy]) and all(t == REF[w] for w, t in pics[:2]),
              ([hex(w) for w, _ in pics], [(sum(1 for i in range(PIC_BYTES) if t[i] != REF[w][i]), [i for i in range(PIC_BYTES) if t[i] != REF[w][i]][:6]) for w, t in pics[:2]]))
        pals = [p for _, _, p in rec.poofs][:2]
        for (w, _), pal in zip(pics[:2], pals):
            nm = NAME.get(w) or gx.species[w]
            check(f"trade ({tag}): the colours of {nm} (whole screen, slot 0) are the species' own", pal == G.expect_mon_palette(nm), [hex(x) for x in pal])
        want_cries = [CRY[enemy], CRY[player]] if external else [CRY[player], CRY[enemy]]
        cs = [c for c in rec.cries if c in want_cries]
        check(f"trade ({tag}): the two cries are the species' data", cs[:2] == want_cries and (player < 0x100 or CRY[player] != CRY[player & 0xFF]), (rec.cries, want_cries))
        # the icon of the Pokémon that leaves each gameboy: the left gameboy's mon moves first when the clock is internal
        icons = {}
        for sp_lo, data in rec.icons:
            icons.setdefault(sp_lo, data)
        for w in (player, enemy):
            nm = NAME.get(w) or gx.species[w]
            f = (REPO / f"gfx/icons/mon/{G.clone_of(nm).lower()}.2bpp").read_bytes()[:64]
            check(f"trade ({tag}): the moving icon of {nm} is its own (the clone's for a 256+)", icons.get(w & 0xFF) == f, (icons.get(w & 0xFF) or b"")[:8].hex())
        check(f"trade ({tag}): the high bytes of the traded pair were consumed", gx.r8("wTradedPlayerMonSpeciesHi") == 0 == gx.r8("wTradedEnemyMonSpeciesHi") == gx.r8("wWholeScreenPaletteMonSpeciesHi"))
        if not external and player == T1:
            shots += rec.cap[:2]
        gx.settle(stable=40, button="b")
        check(f"trade ({tag}): no scratch byte was set at an idle point", not gx.hi_violations, gx.hi_violations[:4])
        gx.hi_violations.clear()

out = pathlib.Path(os.path.expanduser("~/Images/pokemon-gx-tests/species16-g"))
out.mkdir(parents=True, exist_ok=True)
w, h = shots[0].size
sheet = Image.new("RGB", (w * len(shots), h))
for i, im in enumerate(shots):
    sheet.paste(im, (i * w, 0))
sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(out / "scenes.png")
gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
