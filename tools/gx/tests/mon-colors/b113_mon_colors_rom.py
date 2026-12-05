"""11.3: per-species colours in the ROM (docs/mon-colors.md). No pictures: the palette buffers (wram bank 2).

LoadMonColors for the 196 ids, normal and shiny, 16-bit ids (high byte 1 and 2: nothing yet, ids past the table:
nothing), the three sprite styles; then every screen that draws a species picture: battle (both sides, a trainer's
class palette, a transformed mon, a shiny one), status screen, Pokédex, title screen, whole screen (evolution, hatch,
trade, Hall of Fame), the party menu icons and the intro's Nidorino."""
import re
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

REPO = pathlib.Path(__file__).resolve().parents[4]
gx = GX("b113_mon_colors_rom")
gx.boot_debug()
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


BG, OBJ = C("W2_BgPaletteData"), C("W2_SprPaletteData")
SPRITE_GBC, SPRITE_RED, SPRITE_YELLOW = 0, C("SPRITE_STYLE_RED"), C("SPRITE_STYLE_YELLOW")
PAL_STYLES = {"GBC": 0, "RED": C("PALETTE_STYLE_RED"), "YELLOW": C("PALETTE_STYLE_YELLOW")}
SHINY, OBJECT = 1 << C("BIT_MON_COLORS_SHINY"), 1 << C("BIT_MON_COLORS_OBJECT")
NUM = C("NUM_POKEMON_INDEXES")
EGG = C("EGG")


def w2(addr, n):
    return bytes(gx.pb.memory[2, addr + i] for i in range(n))


def put_w2(addr, data):
    for i, b in enumerate(data):
        gx.pb.memory[2, addr + i] = b


def pack(r, g, b):
    return (r | g << 5 | b << 10).to_bytes(2, "little")


# the table as the source says it, by internal id: (normal light, dark, shiny light, dark), as bytes
rows = [[int(v) for v in m.replace(" ", "").split(",")]
        for m in re.findall(r"^\s*RGB ([\d, ]+);", (REPO / "data/pokemon/mon_colors.asm").read_text(), re.M)]
NORMAL = [pack(*r[0:3]) + pack(*r[3:6]) for r in rows]
SHINYP = [pack(*r[6:9]) + pack(*r[9:12]) for r in rows]
names = {i: n for i, n in ((int(m.group(2), 16), m.group(1)) for m in re.finditer(
    r"const (\w+)\s*; \$([0-9A-F]+)", (REPO / "constants/pokemon_constants.asm").read_text()))}
SENT = bytes(range(0xA0, 0xA8))  # a palette that must keep colours 0 and 3


def set_options(sprite=0, palette=0):
    gx.w8("wOptions2", (gx.r8("wOptions2") & ~0x0F) | sprite | palette)


def lmc(species, e, sprite=0, banks=(1,)):
    """LoadMonColors(d = species, e) on a buffer of sentinels; returns the palette-slot bytes."""
    set_options(sprite)
    put_w2(BG, SENT * 8)
    put_w2(OBJ, SENT * 8)
    gx.call("LoadMonColors", regs={"D": species, "E": e})
    return w2(BG, 64), w2(OBJ, 64)


def slot_of(buf, n):
    return buf[8 * n:8 * n + 8]


# ---------------------------------------------------------------- the routine, every id
bad = []
for i in range(1, NUM + 1):
    for shiny in (False, True):
        e = (SHINY if shiny else 0) | (i % 8)
        bg, ob = lmc(i, e)
        want = SENT[0:2] + (SHINYP if shiny else NORMAL)[i - 1] + SENT[6:8]
        others = [slot_of(bg, s) for s in range(8) if s != i % 8]
        if slot_of(bg, i % 8) != want or any(o != SENT for o in others) or ob != SENT * 8:
            bad.append((names[i], shiny))
check(f"all {NUM} ids, normal and shiny, background palette n: colours 1-2 only, the other palettes untouched",
      not bad, bad[:3])
bad = []
for i in (1, 0x25, 0x99, NUM):
    for shiny in (False, True):
        bg, ob = lmc(i, OBJECT | (SHINY if shiny else 0) | 5)
        want = SENT[0:2] + (SHINYP if shiny else NORMAL)[i - 1] + SENT[6:8]
        if slot_of(ob, 5) != want or bg != SENT * 8 or any(slot_of(ob, s) != SENT for s in range(8) if s != 5):
            bad.append((names[i], shiny))
check("object palettes: the same, in W2_SprPaletteData", not bad, bad)

# 16-bit ids: the high byte is e bits 5-7; block 1 (Johto) is empty until 11.4, anything above has no colours
hi_bad = []
for hi in range(1, 8):
    for d in (1, 2, 0x25, 0x99, 0xC4, 0xFE):
        if hi == 1 and d <= C("NUM_MON_COLORS_JOHTO"):
            continue  # a test species of the debug ROM (11.4): b114a_species16_tables.py
        for flags in (0, SHINY):
            bg, ob = lmc(d, flags | hi << C("MON_COLORS_HI_SHIFT"))
            if bg != SENT * 8 or ob != SENT * 8:
                hi_bad.append((hi, d, flags))
check("high byte 1-7: no colours yet, nothing written (the lookup reads no byte past MonColors)", not hi_bad, hi_bad[:3])
edge = []
for d in (0, NUM + 1, EGG, 0xC8, 0xFE, 0xFF):
    for flags in (0, SHINY):
        bg, _ = lmc(d, flags)
        if bg != SENT * 8:
            edge.append((d, flags))
check("id 0, EGG and every id past the table: nothing written", not edge, edge)
check("NUM_MON_COLORS_JOHTO is the 94 Johto species and the debug ROM's 3 test species", C("NUM_MON_COLORS_JOHTO") == C("NUM_NEW_SPECIES") == 97)

# the bank of wram is the caller's on return
before = gx.pb.memory[0xFF70]
gx.call("LoadMonColors", regs={"D": 3, "E": SHINY})
check("rWBK is the caller's again on return", gx.pb.memory[0xFF70] == before, (before, gx.pb.memory[0xFF70]))

# the sprite styles: RED and YELLOW keep their classic palette (no normal colours), but a shiny gets its pair
for sname, style in (("RED", SPRITE_RED), ("YELLOW", SPRITE_YELLOW)):
    bg, _ = lmc(0x25, 0, style)
    check(f"sprite style {sname}: no normal colours", bg == SENT * 8)
    bg, _ = lmc(0x25, SHINY, style)
    check(f"sprite style {sname}: the shiny pair", slot_of(bg, 0)[2:6] == SHINYP[0x25 - 1])
set_options(0, 0)

# ---------------------------------------------------------------- the screens
gx.w8("wLinkState", 0)
sgb_rows = {m[1]: [int(v) for v in m[0].replace(" ", "").split(",")]
            for m in re.findall(r"RGB ([\d, ]+);\s*(PAL_\w+)", (REPO / "data/sgb/sgb_palettes.asm").read_text())}
pal_names = re.findall(r"^\s*const (PAL_\w+)", (REPO / "constants/palette_constants.asm").read_text(), re.M)


def pal_bytes(name, table=None):
    v = (table or sgb_rows)[name]
    return b"".join(pack(*v[3 * k:3 * k + 3]) for k in range(4))


def slot(base, n):
    return w2(base + 8 * n, 8)


def species_pal(i, shiny=False):
    """What a species' picture palette is in the GBC sprite style: white, its pair, black."""
    return pal_bytes("PAL_MON")[0:2] + (SHINYP if shiny else NORMAL)[i - 1] + pal_bytes("PAL_MON")[6:8]


def command(c, **regs):
    gx.call("RunPaletteCommand", regs={"B": C(c), **regs})


def battle(player, enemy, shiny_p=False, shiny_e=False, transformed=0):
    gx.w8("wBattleMonSpecies", player)
    gx.w8("wBattleMonSpecies2", player)
    gx.w8("wEnemyMonSpecies2", enemy)
    gx.w8("wEnemyMonSpecies", enemy)
    for name, shiny in (("wBattleMonDVs", shiny_p), ("wEnemyMonDVs", shiny_e)):
        gx.w8(name, 0xAA if shiny else 0x88)
        gx.w8(name, 0xAA if shiny else 0x88, 1)
    gx.w8("wPlayerBattleStatus3", transformed << C("TRANSFORMED"))
    gx.w8("wEnemyBattleStatus3", 0)
    gx.w8("wTrainerClass", 0)
    command("SET_PAL_BATTLE")
    return slot(BG, 0), slot(BG, 1)


pk, ms, sp, jx = C("PIKACHU"), C("MEWTWO"), C("SPEAROW"), C("JYNX")
p, e = battle(pk, sp)
check("battle: the player's mon and the enemy's have their own colours", p == species_pal(pk) and e == species_pal(sp),
      (p.hex(), e.hex()))
p, e = battle(ms, jx, shiny_p=True, shiny_e=True)
check("battle: shiny on both sides", p == species_pal(ms, True) and e == species_pal(jx, True), (p.hex(), e.hex()))
p, e = battle(pk, sp, shiny_e=True)
check("battle: a normal player's mon next to a shiny enemy", p == species_pal(pk) and e == species_pal(sp, True))

# a trainer's picture: the enemy "species" has no Pokédex number, the class palette stays (no colours written over it)
gx.w8("wEnemyMonSpecies2", C("MON_GHOST"))  # an id with no Pokédex number
gx.w8("wEnemyMonDVs", 0x88)
gx.w8("wEnemyMonDVs", 0x88, 1)
gx.w8("wTrainerClass", C("YOUNGSTER"))
command("SET_PAL_BATTLE")
trainer_pals = re.findall(r"db (PAL_\w+)", (REPO / "data/pokemon/palettes.asm").read_text().split("TrainerPalettes:")[1]
                          .split("assert_table_length")[0])
check("battle: a trainer's picture keeps its class palette", slot(BG, 1) == pal_bytes(trainer_pals[gx.r8("wTrainerClass")]),
      (slot(BG, 1).hex(), trainer_pals[gx.r8("wTrainerClass")]))
gx.w8("wTrainerClass", 0)

# Transform changes the picture and the stats, not the colours: the mon keeps its own, shiny ones if it is shiny, and
# the DVs Transform copies from the target (they decide shininess elsewhere) must not change them, nor any refresh.
def set_dvs(name, shiny):
    gx.w8(name, 0xAA if shiny else 0x88)
    gx.w8(name, 0xAA if shiny else 0x88, 1)


ditto = C("DITTO")
for own_shiny, target_shiny in ((False, False), (True, False), (False, True), (True, True)):
    label = f"{'shiny' if own_shiny else 'plain'} Ditto into a {'shiny' if target_shiny else 'plain'} mon"
    p0, _ = battle(ditto, sp, shiny_p=own_shiny)
    want = species_pal(ditto, own_shiny)
    check(f"battle: {label}: its own colours before the move", p0 == want, p0.hex())
    gx.w8("wBattleMonSpecies", sp)        # Transform copies the species and the DVs of the target
    set_dvs("wBattleMonDVs", target_shiny)
    gx.w8("wPlayerBattleStatus3", 1 << C("TRANSFORMED"))
    seen = []
    for _ in range(3):                    # every refresh (menu closed, switch menu, ...) gives the same colours
        command("SET_PAL_BATTLE")
        seen.append(slot(BG, 0))
    check(f"battle: {label}: the same colours on every refresh while transformed", all(s == want for s in seen),
          [s.hex() for s in seen])
    gx.w8("wPlayerBattleStatus3", 0)
battle(pk, sp)
p, _ = battle(pk, sp)
for orig_shiny, now_shiny in ((False, True), (True, False)):
    battle(pk, sp)
    gx.w8("wEnemyBattleStatus3", 1 << C("TRANSFORMED"))
    set_dvs("wEnemyMonDVs", now_shiny)    # the target's DVs, copied by Transform
    gx.w8("wTransformedEnemyMonOriginalDVs", 0xAA if orig_shiny else 0x88)
    gx.w8("wTransformedEnemyMonOriginalDVs", 0xAA if orig_shiny else 0x88, 1)
    command("SET_PAL_BATTLE")
    check(f"battle: a transformed enemy is shiny by the DVs it had ({'shiny' if orig_shiny else 'plain'}), not the target's",
          slot(BG, 1) == species_pal(sp, orig_shiny), slot(BG, 1).hex())
    gx.w8("wEnemyBattleStatus3", 0)
for sname, style in (("RED", SPRITE_RED), ("YELLOW", SPRITE_YELLOW)):
    set_options(style, 0)
    p0, _ = battle(ditto, sp, shiny_p=True)
    gx.w8("wBattleMonSpecies", sp)
    set_dvs("wBattleMonDVs", False)
    gx.w8("wPlayerBattleStatus3", 1 << C("TRANSFORMED"))
    command("SET_PAL_BATTLE")
    check(f"sprite style {sname}: a shiny Ditto keeps its colours after Transform too", slot(BG, 0) == p0, slot(BG, 0).hex())
    gx.w8("wPlayerBattleStatus3", 0)
set_options(0, 0)


# the RED and YELLOW sprite styles: the classic PAL_* of the 151, whatever the palette style
cls = re.findall(r"db (PAL_\w+)", (REPO / "data/pokemon/palettes.asm").read_text().split("MonsterPalettesGen1:")[1])
classic_src = (REPO / "data/sgb/sgb_palettes_classic.asm").read_text()
red_tab, yellow_tab = classic_src.split("SuperPalettesYellow:")[0], classic_src.split("SuperPalettesYellow:")[1]
tables = {"GBC": sgb_rows,
          "RED": {m[1]: [int(v) for v in m[0].replace(" ", "").split(",")] for m in re.findall(r"RGB ([\d, ]+);\s*(PAL_\w+)", red_tab)},
          "YELLOW": {m[1]: [int(v) for v in m[0].replace(" ", "").split(",")] for m in re.findall(r"RGB ([\d, ]+);\s*(PAL_\w+)", yellow_tab)}}
dex_order = [m for m in re.findall(r"db (DEX_\w+|0)\b", (REPO / "data/pokemon/dex_order.asm").read_text())]
dexnum = {m[0]: int(m[1]) for m in re.findall(r"const (DEX_\w+)\s*; (\d+)", (REPO / "constants/pokedex_constants.asm").read_text())}
bad = []
for sname, style in (("RED", SPRITE_RED), ("YELLOW", SPRITE_YELLOW)):
    for pname, pstyle in PAL_STYLES.items():
        set_options(style, pstyle)
        for sp_id in (pk, ms, sp, C("BULBASAUR"), C("ANNIHILAPE"), C("ESPEON")):
            p, e = battle(sp_id, sp_id)
            d = dexnum[dex_order[sp_id - 1]] if dex_order[sp_id - 1] in dexnum else 0
            table = tables["GBC"] if pstyle == 0 else tables[pname]
            pal = cls[d]
            # PAL_* below NUM_CLASSIC_PALS have a classic variant, the others are the same in every style
            tab = table if pal in table else sgb_rows
            if p != pal_bytes(pal, tab) or e != pal_bytes(pal, tab):
                bad.append((sname, pname, names[sp_id], pal))
check("sprite styles RED and YELLOW x the 3 palette styles: the classic PAL_*, no species colours", not bad, bad[:3])
set_options(0, 0)
battle(pk, sp)
for sname, style in (("RED", SPRITE_RED), ("YELLOW", SPRITE_YELLOW)):
    set_options(style, 0)
    p, e = battle(pk, sp, shiny_p=True, shiny_e=True)
    check(f"sprite style {sname}: a shiny mon still gets its shiny pair over the classic palette",
          p[2:6] == SHINYP[pk - 1] and e[2:6] == SHINYP[sp - 1])
set_options(0, 0)

# status screen
gx.w8("wCurPartySpecies", ms)
gx.w8("wLoadedMonDVs", 0x88)
gx.w8("wLoadedMonDVs", 0x88, 1)
command("SET_PAL_STATUS_SCREEN")
check("status screen: the species' colours", slot(BG, 0) == species_pal(ms), slot(BG, 0).hex())
gx.w8("wLoadedMonDVs", 0xAA)
gx.w8("wLoadedMonDVs", 0xAA, 1)
command("SET_PAL_STATUS_SCREEN")
check("status screen: shiny colours", slot(BG, 0) == species_pal(ms, True))
gx.w8("wCurPartySpecies", EGG)
command("SET_PAL_STATUS_SCREEN")
check("status screen: the egg keeps PAL_EGG", slot(BG, 0) == pal_bytes("PAL_EGG"), slot(BG, 0).hex())

# Pokédex (species: never shiny), title screen, whole screen
gx.w8("wCurPartySpecies", jx)
command("SET_PAL_POKEDEX")
check("Pokédex: the species' colours", slot(BG, 0) == species_pal(jx), slot(BG, 0).hex())
gx.w8("wWhichTrade", sp)
command("SET_PAL_TITLE_SCREEN")
check("title screen: the cycling species' colours", slot(BG, 0) == species_pal(sp), slot(BG, 0).hex())
gx.w8("wWholeScreenPaletteMonSpecies", jx)
command("SET_PAL_POKEMON_WHOLE_SCREEN", C=0)
check("whole screen (evolution, hatch, trade, Hall of Fame): the species' colours", slot(BG, 0) == species_pal(jx), slot(BG, 0).hex())
command("SET_PAL_POKEMON_WHOLE_SCREEN", C=1)
check("whole screen, c = 1: black", slot(BG, 0) == pal_bytes("PAL_BLACK"))
command("SET_PAL_POKEMON_WHOLE_SCREEN", C=2)
check("whole screen, c = 2: PAL_MEWMON", slot(BG, 0) == pal_bytes("PAL_MEWMON"))
gx.w8("wWholeScreenPaletteMonSpecies", EGG)
command("SET_PAL_POKEMON_WHOLE_SCREEN", C=0)
check("whole screen: the egg's palette", slot(BG, 0) == pal_bytes("PAL_EGG"), slot(BG, 0).hex())
gx.w8("wWholeScreenPaletteMonSpecies", C("MON_GHOST"))
command("SET_PAL_POKEMON_WHOLE_SCREEN", C=0)
check("whole screen: an id with no Pokédex number (the Hall of Fame's player) keeps the hero palette", slot(BG, 0) == pal_bytes("PAL_HERO"),
      slot(BG, 0).hex())

# the party menu icons (object palette n = party mon n): the icon colours of FollowerPalettes in the GBC palette
# style, the species' picture colours in the RED and YELLOW ones (what the PAL_* gave them before 11.3)
fol = [[int(v) for v in m.replace(" ", "").split(",")] for m in
       re.findall(r"RGB ([\d, ]+) ;", (REPO / "data/pokemon/follower_palettes.asm").read_text())]
n = gx.r8("wPartyCount")
party = [gx.r8("wPartySpecies", k) for k in range(n)]
check("the debug party has mons to test", n >= 3, n)
for pname, pstyle in PAL_STYLES.items():
    set_options(0, pstyle)
    command("SET_PAL_PARTY_MENU")
    bad = []
    for k, sid in enumerate(party):
        got = slot(OBJ, k)
        if pstyle == 0:
            f = fol[sid - 1]
            want = pal_bytes("PAL_MON")[0:2] + pack(*f[0:3]) + pack(*f[3:6]) + pal_bytes("PAL_MON")[6:8]
        else:
            want = species_pal(sid)
        if got != want:
            bad.append((names[sid], got.hex(), want.hex()))
    check(f"party menu icons, palette style {pname}", not bad, bad[:2])
set_options(SPRITE_RED, PAL_STYLES["RED"])
command("SET_PAL_PARTY_MENU")
check("party menu icons, sprite style RED + palette style RED: the classic palettes, nothing written over",
      all(slot(OBJ, k)[2:6] != NORMAL[party[k] - 1] for k in range(n)))
set_options(0, 0)

# the intro: the Nidorino of the fight is Nidorino's colours (sprite palette 0 and the picture palette)
command("SET_PAL_NIDORINO_INTRO")
check("intro (SET_PAL_NIDORINO_INTRO): sprite palette 0 = Nidorino's colours", slot(OBJ, 0) == species_pal(C("NIDORINO")),
      slot(OBJ, 0).hex())
put_w2(BG, SENT * 8)
gx.call("GetNidorinoPalID")
check("intro (GetNidorinoPalID): the picture palette = Nidorino's colours", slot(BG, 0) == species_pal(C("NIDORINO")),
      slot(BG, 0).hex())
set_options(SPRITE_RED, 0)
gx.call("GetNidorinoPalID")
check("intro, sprite style RED: PAL_PURPLEMON as before", slot(BG, 0) == pal_bytes("PAL_PURPLEMON"), slot(BG, 0).hex())
set_options(0, 0)

gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
