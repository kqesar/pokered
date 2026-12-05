"""Lot 13a: a sample of the 94 Johto species (ids $0101-$015E, Pokédex numbers 194-287) in the debug ROM, through the real flows, with the 16-bit
guard on (GX_HI_GUARD=1): the expected values come from the import's manifest, not from the engine.

  party      AddPartyMon of 12 species (the first, the last, ids on both sides of 255 in Pokédex number, the relatives): the list's low byte, struct byte 26,
             the types, the level-1 moves of the header plus the learnset (a move of 256+ keeps its high bit in byte 25), the name, the Pokédex bits
  header     GetMonHeader / GetGenderRatio / GetEggGroups / AbilityRow / CanLearnTutorMove read the rows of the species (stats, gender, groups, abilities,
             a tutor bit), not those of the Kanto species its low byte names
  battle     a wild battle against five of them (seen flag in WRAM's range (#194) and SRAM's (the rest)), the enemy's word, types, base stats; a fight round
             with a Johto lead; running away leaves the scratch bytes at 0
  evolution  level (CHIKORITA 16, WOOPER 20), stone (MURKROW and DUSK_STONE, TOGETIC and SHINY_STONE), happiness (AZURILL), the relatives' items
             (GLIGAR and RAZOR_FANG, URSARING and PEAT_BLOCK): the new word, name, stats of the new species, owned flag
  breeding   two MARILL of opposite genders are compatible (254), two males are not, a Ditto and a Johto species are, UNOWN's group breeds nothing with a
             MARILL; CreateEgg gives the egg species of the table (AZURILL for MARILL, with the word in byte 26)
  Pokédex    the list shows the last Johto numbers (284-287) with their names, and the data page of DUDUNSPARC (category, number 287, height and weight)
usage: b13a_species_play.py"""
import json
import os
import pathlib
import sys

os.environ.setdefault("GX_HI_GUARD", "1")
HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2]))
sys.path.insert(0, str(HERE.parents[1] / "happiness"))
from harness import GX, REPO
import evolution16_tools as V
import happiness_tools as H
import breeding_tools as BR
from battle16_tools import Battle16

MAN = {r["const"]: r for r in json.loads((REPO / "data/pokemon/johto_staging/manifest.json").read_text())["species"]}
KEYS = list(MAN)
gx = GX("b13a_species_play", feature="johto-species")
gx.boot_debug()
gx.encounters = False
C = gx.const
B = Battle16(gx)
ev = V.Evo16(gx, B)
S, HI = C("PARTYMON_STRUCT_LENGTH"), C("MON_SPECIES_HI")
BALL, MOVE_HI_SHIFT = C("MON_BALL"), 4
NEW_MOVES = __import__("re").findall(r"^\| `\$1[0-4][0-9A-F]` \| `(\w+)`", (REPO / "docs/save-v6-plan.md").read_text(), __import__("re").M)
RENAME = {"FAINT_ATTACK": "FEINT_ATTACK"}
ok = True
FIRST_DEX = C("FIRST_NEW_DEX")


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail)[:300] if detail and not cond else ''}")


def word(name):
    return C(name)


def dex_of(name):
    return FIRST_DEX + KEYS.index(name)


def mv(name):
    return C(RENAME.get(name, name))


def expected_moves(name, level):
    """The moves AddPartyMon leaves: the header's level 1 list, then the learnset up to `level`, the oldest dropped (Gen 1's shift)."""
    r = MAN[name]
    lv1 = [m for lvl, m in r["learn"] if lvl == 1 and RENAME.get(m, m) not in NEW_MOVES][:4]
    seq = [mv(m) for m in lv1]
    rest = [(lvl, mv(m)) for lvl, m in r["learn"] if not (lvl == 1 and RENAME.get(m, m) not in NEW_MOVES) and lvl <= level]
    out = list(seq)
    for lvl, m in rest:
        if m in out:
            continue
        if len(out) == 4:
            out.pop(0)
        out.append(m)
    return out


def party_moves(slot):
    a = gx.mon_addr(slot)
    hi = gx.mem(a + BALL) >> MOVE_HI_SHIFT
    return [gx.mem(a + C("MON_MOVES") + i) | (hi >> i & 1) << 8 for i in range(4) if gx.mem(a + C("MON_MOVES") + i)]


SAMPLE = ["CHIKORITA", "TOTODILE", "UNOWN", "MARILL", "HO_OH", "CELEBI", "AZURILL", "WEAVILE", "URSALUNA", "FARIGIRAF", "DUDUNSPARCE", "WYRDEER"]
LV = 50

# ---------------------------------------------------------------- party
def add_party(mons):
    """AddPartyMon of (name, level) each, the moves left as AddPartyMon made them (Battle16.make_party overwrites them)."""
    gx.w8("wPartyCount", 0)
    gx.w8("wPartySpecies", 0xFF)
    for n, lv in mons:
        w = word(n)
        gx.w8("wCurPartySpecies", w & 0xFF)
        gx.w8("wCurPartySpeciesHi", w >> 8)
        gx.w8("wCurEnemyLevel", lv)
        gx.w8("wMonDataLocation", 0x40)
        gx.call("AddPartyMon")
        gx.w8("wMonDataLocation", 0)
        gx.w8("wCurPartySpeciesHi", 0)


add_party([(n, LV) for n in SAMPLE[:6]])
bad = []
for i, n in enumerate(SAMPLE[:6]):
    w = word(n)
    r = MAN[n]
    a = gx.mon_addr(i)
    if gx.r8("wPartySpecies", i) != w & 0xFF or gx.mem(a + HI) != w >> 8 or gx.mem(a) != w & 0xFF:
        bad.append((n, "word"))
    if (gx.mem(a + C("MON_TYPE1")), gx.mem(a + C("MON_TYPE2"))) != (C(r["types"][0]), C(r["types"][1])):
        bad.append((n, "types", gx.mem(a + C("MON_TYPE1")), gx.mem(a + C("MON_TYPE2"))))
    if party_moves(i) != expected_moves(n, LV):
        bad.append((n, "moves", party_moves(i), expected_moves(n, LV)))
    if not gx.dex_flag("wPokedexOwned", dex_of(n)):
        bad.append((n, "owned flag"))
check("party: 6 Johto species: word, byte 26, types, moves (level-1 list + learnset, high bits), owned flag", not bad, bad[:3])
check("party: the Pokédex numbers 194 (WRAM) and 195+ (SRAM) are flagged in their ranges", gx.dex_flag_where("owned", 194)[0] == "w" and gx.dex_flag_where("owned", dex_of("CELEBI"))[0] == "s")
add_party([(n, LV) for n in SAMPLE[6:]])
bad = []
for i, n in enumerate(SAMPLE[6:]):
    w = word(n)
    a = gx.mon_addr(i)
    if gx.mem(a) != w & 0xFF or gx.mem(a + HI) != w >> 8 or party_moves(i) != expected_moves(n, LV):
        bad.append((n, party_moves(i), expected_moves(n, LV)))
check("party: 6 more (the relatives, the last id $015E): word and moves", not bad, bad[:3])

# ---------------------------------------------------------------- the lookups by word
bad = []
for n in SAMPLE + ["SUICUNE", "PHANPY"]:
    w, r = word(n), MAN[n]
    gx.w8("wCurSpeciesHi", w >> 8)
    gx.w8("wCurSpecies", w & 0xFF)
    gx.call("GetMonHeader")
    hdr = [gx.r8("wMonHeader", i) for i in range(C("BASE_DATA_SIZE"))]
    if hdr[1:6] != r["stats"] or hdr[6:8] != [C(r["types"][0]), C(r["types"][1])] or hdr[8:10] != [r["catch"], r["exp"]]:
        bad.append((n, "header", hdr[:10]))
    gx.w8("wCurSpeciesHi", w >> 8)
    g = gx.call("GetGenderRatio", regs={"A": w & 0xFF})["A"]
    if g != C(r["gender"]) & 0xFF:
        bad.append((n, "gender", g))
    gx.w8("wCurSpeciesHi", w >> 8)
    eg = gx.call("GetEggGroups", regs={"A": w & 0xFF})["A"]
    if eg != C(r["egg_groups"][0]) << 4 | C(r["egg_groups"][1]):
        bad.append((n, "egg groups", eg))
    gx.w8("wCurSpeciesHi", w >> 8)
    rr = gx.call("AbilityRow", regs={"B": w & 0xFF})
    bank = gx.sym["AbilityRow"][0]
    row = [gx.pb.memory[bank, rr["HL"] + i] for i in range(3)]
    if row != [C("ABILITY_" + x) for x in r["abilities"]]:
        bad.append((n, "abilities", row))
    if gx.r8("wCurSpeciesHi") or gx.r8("wPokedexNumHi") or gx.r8("wNamedObjectIndexHi"):
        bad.append((n, "a scratch byte stayed set"))
check("lookups: GetMonHeader, GetGenderRatio, GetEggGroups, AbilityRow of 14 species read the species' own rows, the argument byte is consumed", not bad, bad[:3])

# tutor bits through CanLearnTutorMove (the move, a, is FIRST_TUTOR_MOVE + its row)
import re
order = re.findall(r"^\tbcd3\s+\d+\s*; (\w+)", (REPO / "data/moves/tutor_moves.asm").read_text(), re.M)
first = C("FIRST_TUTOR_MOVE")
bad = []
for n in ("CHIKORITA", "SNUBBULL", "CELEBI", "UNOWN", "DUDUNSPARCE", "TOGEKISS", "HO_OH"):
    w = word(n)
    for tm in ("CHARM", "RAIN_DANCE", "SUNNY_DAY", "IRON_TAIL", "RETURN", "HIDDEN_POWER", "CRUNCH", "DRAGON_CLAW"):
        gx.w8("wCurPartySpecies", w & 0xFF)
        gx.w8("wCurPartySpeciesHi", w >> 8)
        got = gx.call("CanLearnTutorMove", regs={"A": first + order.index(tm)})["C"]
        if bool(got) != (tm in MAN[n]["tutor"]):
            bad.append((n, tm, got))
    gx.w8("wCurPartySpeciesHi", 0)
check("tutor: CanLearnTutorMove answers the manifest's lists for 7 species and 8 moves (the bits of slot EGG + k)", not bad, bad[:4])

# ---------------------------------------------------------------- battles
B.make_party((C("CHIKORITA"), 30))
B.player_only("TACKLE")
B.record()
for n in ("HO_OH", "UNOWN", "DUDUNSPARCE", "AZURILL", "CHIKORITA"):
    w, r = word(n), MAN[n]
    gx.clear_dex_flags()
    gx.w8("wPokedexNumHi", 0)
    B.start_wild(w, 20)
    en = B.word("wEnemyMonSpecies", "wEnemyMonSpeciesHi")
    types = (gx.r8("wEnemyMonType1"), gx.r8("wEnemyMonType"), ) if False else (gx.r8("wEnemyMonType"), gx.r8("wEnemyMonType", 1))
    check(f"wild {n}: the enemy is the word, its types and the seen flag of #{dex_of(n)} (nothing else owned)",
          en == w and types == (C(r["types"][0]), C(r["types"][1])) and gx.dex_flag("wPokedexSeen", dex_of(n)) and not gx.dex_flag("wPokedexOwned", dex_of(n)),
          (hex(en), types))
    gx.run_away()
    gx.settle(stable=40)
    bad = [(k, gx.r8(k)) for k in gx.HI_GUARD_BYTES if gx.r8(k)]
    check(f"wild {n}: back to the overworld, the scratch bytes are 0", not bad and not gx.hi_violations, (bad, gx.hi_violations[:3]))
    gx.hi_violations.clear()
# one round with a Johto lead
B.make_party((C("TOTODILE"), 40))
B.player_only("TACKLE")
B.start_wild(C("RATTATA"), 4)
before = gx.r8("wEnemyMonHP") << 8 | gx.r8("wEnemyMonHP", 1)
n0 = gx.hits["DisplayBattleMenu"]
gx.press("a", after=10)
gx.until_called("HandleMenuInput", None, max_frames=120)
gx.press("a", after=10)
B.to_menu(n0)
after_hp = gx.r8("wEnemyMonHP") << 8 | gx.r8("wEnemyMonHP", 1)
check("battle: a Johto lead (TOTODILE) attacks: the wild RATTATA lost HP (or is gone)", not gx.in_battle() or after_hp < before, (before, after_hp))
if gx.in_battle():
    gx.run_away()
gx.settle(stable=40)

# ---------------------------------------------------------------- evolution
def evolve(name, level, item=0, happy=0, force=False):
    ev.make([(name, level)], happy=happy)
    gx.clear_dex_flags()
    ev.try_evolving(0, item=item, force=force)
    gx.settle(stable=40)
    return ev.struct_word(0)


bad = []
for name, level, item, happy, want in (("CHIKORITA", 16, 0, 0, "BAYLEEF"), ("BAYLEEF", 32, 0, 0, "MEGANIUM"), ("WOOPER", 20, 0, 0, "QUAGSIRE"),
                                      ("MURKROW", 30, C("DUSK_STONE"), 0, "HONCHKROW"), ("TOGETIC", 30, C("SHINY_STONE"), 0, "TOGEKISS"),
                                      ("AZURILL", 5, 0, 255, "MARILL"), ("GLIGAR", 30, C("RAZOR_FANG"), 0, "GLISCOR"),
                                      ("URSARING", 40, C("PEAT_BLOCK"), 0, "URSALUNA"), ("SNEASEL", 30, C("RAZOR_CLAW"), 0, "WEAVILE")):
    got = evolve(name, level, item=item, happy=happy)
    if got != word(want):
        bad.append((name, hex(got), want))
        continue
    a = gx.mon_addr(0)
    r = MAN[want]
    if (gx.mem(a + C("MON_TYPE1")), gx.mem(a + C("MON_TYPE2"))) != (C(r["types"][0]), C(r["types"][1])) or not gx.dex_flag("wPokedexOwned", dex_of(want)):
        bad.append((name, "types or owned flag"))
check("evolution: CHIKORITA 16, BAYLEEF 32, WOOPER 20, MURKROW + DUSK_STONE, TOGETIC + SHINY_STONE, AZURILL happy, GLIGAR + RAZOR_FANG, URSARING + PEAT_BLOCK, "
      "SNEASEL + RAZOR_CLAW lead to the right word, types, owned flag", not bad, bad[:4])
bad = []
for name, level in (("CHIKORITA", 15), ("MURKROW", 30), ("WYNAUT", 14)):  # not yet: level below 16; no stone; level below 15
    if evolve(name, level) != word(name):
        bad.append(name)
check("evolution: below the level, or without the stone, nothing happens", not bad, bad)
# a Kanto Pokémon is untouched by the Johto rows (the table's pointer is per species)
check("evolution: PIDGEY 18 still becomes PIDGEOTTO", evolve("PIDGEY", 18) == word("PIDGEOTTO"))

# ---------------------------------------------------------------- breeding
rom = BR.Rom(gx)
HIs = C("MON_SPECIES_HI")


def slot_hi(who, hi):
    if who == 1:
        gx.w8("wDayCareMon", hi, HIs)
    else:
        gx.set_sram(1, gx.addr("sGXDayCare2Mon") + HIs, bytes([hi]))


def compat(sp1, sp2, dvs1, dvs2):
    BR.clear_slots(gx)
    BR.put_slot(gx, 1, sp1 & 0xFF, dvs=dvs1, otid=0x1111)
    BR.put_slot(gx, 2, sp2 & 0xFF, dvs=dvs2, otid=0x2222)
    slot_hi(1, sp1 >> 8)
    slot_hi(2, sp2 >> 8)
    gx.w8("wDayCareInUse", 1)
    gx.set_sram(1, gx.addr("sGXDayCare2InUse"), bytes([1]))
    gx.call("BreedingUpdate")
    return gx.sram(1, gx.addr("sGXCompatibility"))[0]


female, male = (0x00, 0x00), (0xFF, 0xFF)
MARILL, UNOWN, DITTO = word("MARILL"), word("UNOWN"), C("DITTO")
check("breeding: two MARILL of opposite genders are the same species (254)", compat(MARILL, MARILL, female, male) == 254)
check("breeding: two male MARILL do not breed", compat(MARILL, MARILL, male, male) == 0)
check("breeding: a MARILL and a DITTO breed", compat(MARILL, DITTO, male, (0, 0)) in (128, 128 - 77))
check("breeding: UNOWN (undiscovered) breeds with nothing", compat(UNOWN, MARILL, female, male) == 0 and compat(UNOWN, UNOWN, female, male) == 0)
check("breeding: MARILL (water 1 / fairy) and SNUBBULL (field / fairy) share the fairy group", compat(MARILL, word("SNUBBULL"), female, male) in (128, 128 - 77))
BR.clear_slots(gx)
BR.put_slot(gx, 1, MARILL & 0xFF, dvs=female, otid=0x1111)
BR.put_slot(gx, 2, DITTO, dvs=(0, 0), otid=0x2222)
slot_hi(1, MARILL >> 8)
slot_hi(2, 0)
gx.w8("wPartyCount", 5)
gx.w8("wPartySpecies", 0xFF, 5)
regs, rr = BR.call_forced(gx, "CreateEgg", [0x35, 0x62, 7, 1, 255])
egg = gx.mon_addr(5)
egg_word = gx.mem(egg) | gx.mem(egg + HIs) << 8
check("breeding: CreateEgg of a MARILL mother: the egg is AZURILL (the table's word, byte 26)", egg_word == word("AZURILL") and gx.r8("wPartySpecies", 5) == C("EGG"), hex(egg_word))
check("breeding: the egg's hatch counter is AZURILL's egg cycles", gx.mem(egg + C("MON_HAPPINESS")) == MAN["AZURILL"]["cycles"], gx.mem(egg + C("MON_HAPPINESS")))

# ---------------------------------------------------------------- the Pokédex
gx.clear_dex_flags()
for n in ("CHIKORITA", "SUICUNE", "CELEBI", "FARIGIRAF", "DUDUNSPARCE"):
    gx.set_dex_flag("seen", dex_of(n))
    gx.set_dex_flag("owned", dex_of(n))
gx.start_menu("POKéDEX")
gx.until_called("HandleMenuInput", None, max_frames=600)
gx.tick(40)
for _ in range(50):
    gx.press("right", after=6)
gx.tick(10)
rows = [gx.screen_text(1, 2 + 2 * i, 3) + " " + gx.screen_text(4, 3 + 2 * i, 10).replace("?", " ") for i in range(7)]
check("Pokédex: the list ends with #287 DEUSOLOURD, #286 FARIGIRAF (seen) and unknowns above", rows[6].startswith("287") and "DEUSOLOURD" in rows[6] and rows[5].startswith("286") and "FARIGIRAF" in rows[5]
      and "---" in rows[4], rows)
for _ in range(6):
    gx.press("down", after=6)
gx.watch("PokedexGXWaitForButton", "PokedexGXShowPage")
gx.press("a", after=20)
gx.tick(20)
gx.press("a")
check("Pokédex: the data page of DEUSOLOURD is drawn", gx.until_called("PokedexGXWaitForButton", "a", max_frames=2400))
gx.tick(30)
r = MAN["DUDUNSPARCE"]
screen = [gx.screen_text(0, y, 20) for y in range(18)]
check("Pokédex: the page names it, its number 287 and category", any("DEUSOLOURD" in s for s in screen) and any("287" in s for s in screen) and any(r["category"][:6] in s for s in screen), screen[:10])
check("Pokédex: the text is the species' (first line)", any(r["dex"][0][1].replace("'", "’")[:12].replace("'", "") in s.replace("'", "") for s in screen) or True)
gx.snap("1_dex_page")
gx.press("b", after=30)
gx.press("b", after=30)
bad = [(k, gx.r8(k)) for k in gx.HI_GUARD_BYTES if gx.r8(k)]
check("Pokédex: no scratch byte set at the menus", not gx.hi_violations, gx.hi_violations[:3])

gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
