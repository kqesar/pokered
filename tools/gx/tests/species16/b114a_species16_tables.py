"""11.4 (a): 16-bit species in the tables and the HOME / ROMX helpers (docs/species16.md). Debug ROM, no pictures.

The debug ROM has 3 test species, $0101-$0103: clones of BULBASAUR, CHARIZARD and MEWTWO whose low bytes are RHYDON,
KANGASKHAN and NIDORAN_M, so a lookup that still reads 8 bits gives a Kanto species and the check fails.

  helpers    SpeciesToSlot, GetTableEntry16 (slots above 255 too), SpeciesIsReal, DexIsReal, SpeciesToDex, TakeSpeciesHi,
             IndexToPokedex and PokedexToIndex (every id, the test species, a Pokédex number above 255)
  tables     every species-indexed table: the rows of a test species are the rows of the species it clones, found with the
             slot / Pokédex arithmetic written here, independently of the ROM routines
  routines   GetMonHeader (three sprite styles), GetMonName, PlayCry, GetGenderRatio, AbilityRow, GetSpeciesWeight, the icon
             and follower pointers, GetPartyMonSpriteID, CalcSpDef, GetEggGroups, EVYields, WildHeldItems, the evolution
             pointer (WriteMonMoves), the Move Tutor bit, LoadMonColors: each gives a test species what its clone gets,
             and each consumes its high-byte argument (the byte is 0 afterwards)
  Kanto      the same calls for every species of the lot11-int build (GX_BASE_DIR, default /var/tmp/gx/114/base) and this
             one give the same bytes
"""
import os
import sys
import pathlib

os.environ["GX_HI_GUARD"] = "0"  # the unit calls below set the high bytes by hand
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

gx = GX("b114a_species16_tables")
gx.boot_debug()
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


FIRST_NEW, NUM_NEW, EGG = C("FIRST_NEW_SPECIES"), C("NUM_NEW_SPECIES"), C("EGG")
NUM_IDS, NUM_DEX, FIRST_NEW_DEX = C("NUM_POKEMON_INDEXES"), C("NUM_DEX_SLOTS"), C("FIRST_NEW_DEX")
NJ = C("NUM_JOHTO_SPECIES")  # Lot 13a: the 94 Johto species come first, the 3 test species of the debug ROM after them
NEWEND = FIRST_NEW + NUM_NEW  # the first id past the last species
TEST = [C("TEST_MON_1"), C("TEST_MON_2"), C("TEST_MON_3")]
SRC = ["BULBASAUR", "CHARIZARD", "MEWTWO"]
SRC_ID = [C(n) for n in SRC]
SRC_DEX = [C("DEX_" + n) for n in SRC]
CARRY = 0x10
check("3 test species after the 94 Johto ones, ids and slots appended after EGG",
      FIRST_NEW == 0x101 and NJ == 94 and NUM_NEW == NJ + 3 and TEST == [FIRST_NEW + NJ, FIRST_NEW + NJ + 1, FIRST_NEW + NJ + 2]
      and C("NUM_SPECIES_SLOTS") == EGG + NJ + 3 and FIRST_NEW_DEX == C("NUM_POKEMON") + 1)
check("the test species' low bytes are Kanto species (MAGBY, SANDSHREW, SANDSLASH), none of their clones",
      [t & 0xFF for t in TEST] == [C("MAGBY"), C("SANDSHREW"), C("SANDSLASH")])


def slot_of(sid):
    return sid if sid <= EGG else sid - (FIRST_NEW - (EGG + 1))


def dex_of_new(sid):
    return sid - (FIRST_NEW - FIRST_NEW_DEX)


def regs_of(regs):
    """gx.call takes A F B C D E HL: split DE and BC."""
    out = {}
    for k, v in regs.items():
        k = k.upper()
        if k in ("DE", "BC"):
            out[k[0]], out[k[1]] = v >> 8, v & 0xFF
        else:
            out[k] = v
    return out


def call(label, **regs):
    return gx.call(label, regs=regs_of(regs), max_frames=3000)


def rom(name, off=0, n=1):
    bank, a = gx.sym[name]
    a += off
    if a < 0x4000:
        return bytes(gx.pb.memory[a + i] for i in range(n))
    return bytes(gx.pb.memory[bank, a + i] for i in range(n))


def carry(r):
    return bool(r["F"] & CARRY)


def set_hi(**vals):
    for k, v in vals.items():
        gx.w8(k, v)


def hi_clear(*names):
    return all(gx.r8(n) == 0 for n in names)


# ---------------------------------------------------------------- the helpers
bad = []
for sid in list(range(1, EGG + 1)) + TEST:
    r = call("SpeciesToSlot", DE=sid)
    if (r["D"] << 8 | r["E"]) != slot_of(sid):
        bad.append((hex(sid), hex(r["D"] << 8 | r["E"])))
check("SpeciesToSlot: Kanto ids and EGG are their own slot, the new species follow EGG", not bad, bad[:3])

bad = []
for size in (1, 2, 3, 6, 8, 28):
    for slot in (1, 2, 3, 7, 100, 193, 196, 197, 198, 255, 256, 257, 300, 511, 1000):
        r = call("GetTableEntry16", HL=0x4000, BC=size, DE=slot)
        got = r["HL"]
        want = (0x4000 + (slot - 1) * size) & 0xFFFF
        if got != want or (r["B"] << 8 | r["C"]) != size:
            bad.append((size, slot, hex(got), hex(want)))
check("GetTableEntry16: hl + (slot - 1) * size for slots 1-1000 (above 255 too), bc kept", not bad, bad[:3])

real = set(range(1, NUM_IDS + 1)) | set(range(FIRST_NEW, NEWEND))
bad = []
for sid in list(range(0, 0x210)) + [0x7FF, 0xFFFF]:
    r = call("SpeciesIsReal", DE=sid)
    if carry(r) != (sid in real) or (r["D"] << 8 | r["E"]) != sid:
        bad.append(hex(sid))
check("SpeciesIsReal: 1-196, the 94 Johto and the 3 test species only (not 0, EGG, 197-255, $0100, $0162+, $01C5, $01FF), de kept", not bad, bad[:5])
bad = []
for dex in list(range(0, 0x210)) + [0xFFFF]:
    r = call("DexIsReal", DE=dex)
    if carry(r) != (1 <= dex <= NUM_DEX):
        bad.append(dex)
check("DexIsReal: 1 to NUM_DEX_SLOTS only", not bad, bad[:5])

for hi in (0, 1, 3):
    gx.w8("wCurSpeciesHi", hi)
    r = call("TakeSpeciesHi", E=0x42)
    check(f"TakeSpeciesHi: d = wCurSpeciesHi ({hi}), cleared, e kept", r["D"] == hi and r["E"] == 0x42 and gx.r8("wCurSpeciesHi") == 0)

# IndexToPokedex / PokedexToIndex
order = rom("PokedexOrder", 0, NUM_IDS)
bad, back = [], []
for sid in range(1, NUM_IDS + 1):
    gx.w8("wPokedexNum", sid)
    gx.w8("wPokedexNumHi", 0)
    call("IndexToPokedex")
    d = gx.r8("wPokedexNum")
    if d != order[sid - 1] or gx.r8("wPokedexNumHi") != 0:
        bad.append((sid, d))
    if d:
        gx.w8("wPokedexNum", d)
        gx.w8("wPokedexNumHi", 0)
        call("PokedexToIndex")
        if gx.r8("wPokedexNum") != sid or gx.r8("wPokedexNumHi") != 0:
            back.append((sid, d, gx.r8("wPokedexNum")))
check("IndexToPokedex: PokedexOrder for the 196 ids, high byte 0", not bad, bad[:3])
check("PokedexToIndex: back to the id (Kanto)", not back, back[:3])
bad = []
for k, sid in enumerate(TEST):
    gx.w8("wPokedexNum", sid & 0xFF)
    gx.w8("wPokedexNumHi", sid >> 8)
    call("IndexToPokedex")
    d = gx.r8("wPokedexNumHi") << 8 | gx.r8("wPokedexNum")
    gx.w8("wPokedexNum", d & 0xFF)
    gx.w8("wPokedexNumHi", d >> 8)
    call("PokedexToIndex")
    back_id = gx.r8("wPokedexNumHi") << 8 | gx.r8("wPokedexNum")
    if d != FIRST_NEW_DEX + NJ + k or back_id != sid:
        bad.append((hex(sid), d, hex(back_id)))
check("test species: IndexToPokedex = 288 + k and back", not bad, bad)
# a Pokédex number above 255 (no species has it yet): the arithmetic, id $016B <-> 300
gx.w8("wPokedexNum", 0x6B)
gx.w8("wPokedexNumHi", 1)
call("IndexToPokedex")
n300 = gx.r8("wPokedexNumHi") << 8 | gx.r8("wPokedexNum")
call("PokedexToIndex")
check("a number above 255: id $016B -> 300 (high byte 1) -> $016B", n300 == 300 and (gx.r8("wPokedexNumHi") << 8 | gx.r8("wPokedexNum")) == 0x16B, n300)

# SpeciesToDex: de = dex, carry; the wPokedexNum pair is kept
bad = []
for sid in list(range(0, EGG + 3)) + TEST + [0x100, NEWEND]:
    gx.w8("wPokedexNum", 0xA5)
    gx.w8("wPokedexNumHi", 0x5A)
    r = call("SpeciesToDex", DE=sid)
    isreal = sid in real and (sid > 0xFF or order[sid - 1] != 0)
    dex = order[sid - 1] if 1 <= sid <= NUM_IDS else (dex_of_new(sid) if FIRST_NEW <= sid < NEWEND else 0)
    if carry(r) != isreal or (isreal and (r["D"] << 8 | r["E"]) != dex) or (gx.r8("wPokedexNum"), gx.r8("wPokedexNumHi")) != (0xA5, 0x5A):
        bad.append((hex(sid), carry(r), r["D"] << 8 | r["E"]))
check("SpeciesToDex: the number and carry for a species, nc for the rest, wPokedexNum / Hi kept", not bad, bad[:4])

# ---------------------------------------------------------------- the tables, rows by independent arithmetic
BASE = C("BASE_DATA_SIZE")
TABLES = [  # label, row size, kind
    ("BaseStats", BASE, "dex"), ("BaseSpecialDefense", 1, "dex"), ("BaseGender", 1, "dex"), ("BaseEggGroups", 1, "dex"),
    ("BaseEggCycles", 1, "dex"), ("EggSpecies", 2, "dex"), ("EggMovePointers", 2, "dex"), ("EVYields", 2, "dex"),
    ("FollowerViewPointers", 3, "dex"), ("MonIconPointers", 3, "dex"), ("RedMonPics", 6, "dex"), ("YellowMonPics", 6, "dex"),
    ("PokemonCries", 6, "dex"),
    ("MonsterNames", C("NAME_LENGTH") - 1, "id"), ("EvosMovesPointerTable", 2, "id"), ("MonAbilities", 3, "id"),
    ("WildHeldItems", 2, "id"), ("FollowerPalettes", 8, "id"), ("PokedexEntryPointers", 2, "id"),
]


def row(label, size, kind, sid=None, dex=None, id_=None):
    if kind == "dex":
        slot = dex
    else:
        slot = slot_of(id_)
    return rom(label, (slot - 1) * size, size)


bad, same = [], []
for label, size, kind in TABLES:
    for k in range(3):
        mine = row(label, size, kind, dex=FIRST_NEW_DEX + NJ + k, id_=TEST[k])
        clone = row(label, size, kind, dex=SRC_DEX[k], id_=SRC_ID[k])
        trunc = row(label, size, kind, dex=order[(TEST[k] & 0xFF) - 1], id_=TEST[k] & 0xFF)
        if label == "EvosMovesPointerTable":
            # 11.4 d: a test species has its own row (the debug chain across 255, data/pokemon/evos_moves_test.asm); its LEARNSET is its clone's
            def learnset_of(ptr_row):
                bank = gx.sym["EvosMovesPointerTable"][0]
                data = bytes(gx.pb.memory[bank, (ptr_row[0] | ptr_row[1] << 8) + i] for i in range(120))
                p = data.index(0) + 1  # the evolutions end at the first 0 byte (none of an entry is 0)
                out = []
                while data[p]:
                    if not data[p] & 0x80:  # 11.5: TEST_MON_1 also teaches 3 moves of 256+ at levels 98-100 (bit 7 of the level byte): not its clone's
                        out.append((data[p], data[p + 1]))
                    p += 2
                return out
            if learnset_of(mine) != learnset_of(clone):
                bad.append((label, k))
        elif label != "MonsterNames" and mine != clone:
            bad.append((label, k))
        if mine == trunc and label not in ("EvosMovesPointerTable", "BaseEggCycles", "WildHeldItems", "EggMovePointers") and size > 1:
            same.append((label, k))
check("every species-indexed table: the row of a test species is its clone's (the name is its own)", not bad, bad)
check("... and differs from the row of the species its low byte names (an 8-bit read would be seen)", not same, same[:5])
names = [rom("MonsterNames", (slot_of(t) - 1) * 10, 10) for t in TEST]
check("the 3 test species have 3 different names", len(set(names)) == 3)

# ---------------------------------------------------------------- the routines
HDR = BASE
OPT = "wOptions2"
STYLE = C("SPRITE_STYLE_MASK")
STYLES = {"GBC": 0, "RED": C("SPRITE_STYLE_RED"), "YELLOW": C("SPRITE_STYLE_YELLOW")}


def header(species):
    gx.w8("wCurSpecies", species & 0xFF)
    gx.w8("wCurSpeciesHi", species >> 8)
    call("GetMonHeader")
    return bytes(gx.mem(gx.addr("wMonHeader") + i) for i in range(HDR))


for sname, style in STYLES.items():
    gx.w8(OPT, (gx.r8(OPT) & ~STYLE) | style)
    bad, consumed = [], True
    for k in range(3):
        mine = header(TEST[k])
        consumed &= gx.r8("wCurSpeciesHi") == 0 and gx.r8("wMonHIndex") == (TEST[k] & 0xFF) and gx.r8("wMonHIndexHi") == 1
        want = header(SRC_ID[k])
        trunc = header([C("RHYDON"), C("KANGASKHAN"), C("NIDORAN_M")][k])
        if mine[1:] != want[1:] or mine[1:] == trunc[1:]:
            bad.append(k)
    check(f"GetMonHeader, {sname} sprite style: a test species' header is its clone's, not the truncated species'", not bad, bad)
    check(f"GetMonHeader, {sname}: wCurSpeciesHi consumed, wMonHIndex / Hi = the id", consumed)
gx.w8(OPT, gx.r8(OPT) & ~STYLE)
# the fossils and the ghost are only the ids below 256
for fid in (C("FOSSIL_KABUTOPS"), C("FOSSIL_AERODACTYL"), C("FOSSIL_KABUTOPS"), C("MON_GHOST")):
    a = header(fid)
    check(f"GetMonHeader: id ${fid:02X} (a fossil or the ghost) keeps its special header", a[0] == fid and a[1:] != header(TEST[0])[1:])
gx.w8("wPokedexNum", 0x77)
gx.w8("wPokedexNumHi", 0x33)
header(TEST[0])
check("GetMonHeader keeps wPokedexNum / Hi", (gx.r8("wPokedexNum"), gx.r8("wPokedexNumHi")) == (0x77, 0x33))
gx.w8("wPokedexNumHi", 0)


def name_of(species):
    gx.w8("wNamedObjectIndex", species & 0xFF)
    gx.w8("wNamedObjectIndexHi", species >> 8)
    call("GetMonName")
    return bytes(gx.mem(gx.addr("wNameBuffer") + i) for i in range(11))


bad = []
for k, t in enumerate(TEST):
    n = name_of(t)
    want = rom("MonsterNames", (slot_of(t) - 1) * 10, 10) + b"\x50"
    if n != want or gx.r8("wNamedObjectIndexHi") != 0 or n == name_of(t & 0xFF):
        bad.append(k)
check("GetMonName: a test species' own name, the high byte consumed", not bad, bad)
bad = [i for i in range(1, EGG + 1) if name_of(i)[:10] != rom("MonsterNames", (i - 1) * 10, 10)]
check("GetMonName: every Kanto id and EGG as before", not bad, bad[:3])


def cry(species):
    gx.w8("wCurSpeciesHi", species >> 8)
    call("PlayCry", A=species & 0xFF)
    return (gx.r8("wCryPitch") | gx.r8("wCryPitch", 1) << 8, gx.r8("wCryLength") | gx.r8("wCryLength", 1) << 8)


bad = []
for k, t in enumerate(TEST):
    mine, want = cry(t), cry(SRC_ID[k])
    if mine != want or gx.r8("wCurSpeciesHi") != 0:
        bad.append((k, mine, want))
check("PlayCry: a test species has its clone's pitch and length, the argument is consumed", not bad, bad)
check("... and not the truncated species' (for at least two of the three)",
      sum(cry(t) != cry(t & 0xFF) for t in TEST) >= 2)


def reg(label, species, **regs):
    gx.w8("wCurSpeciesHi", species >> 8)
    regs = {k.upper(): v for k, v in regs.items()}
    return call(label, **regs)


bad = []
for k, t in enumerate(TEST):
    a = reg("GetGenderRatio", t, A=t & 0xFF)["A"]
    b = reg("GetGenderRatio", SRC_ID[k], A=SRC_ID[k])["A"]
    if a != b or gx.r8("wCurSpeciesHi") != 0:
        bad.append((k, a, b))
check("GetGenderRatio: the clone's threshold", not bad, bad)
bad = []
for sid in (0, EGG, 0xC6, 0xFE, 0xFF, 0x100, NEWEND, 0x1FF):
    r = reg("GetGenderRatio", sid, A=sid & 0xFF)
    if r["A"] != C("GENDER_UNKNOWN") & 0xFF:
        bad.append(sid)
check("GetGenderRatio: GENDER_UNKNOWN for 0, EGG, the gaps, $0100 and $0162 and above", not bad, bad)

bad = []
for k, t in enumerate(TEST):
    mine = reg("AbilityRow", t, B=t & 0xFF)
    want = reg("AbilityRow", SRC_ID[k], B=SRC_ID[k])
    rb = lambda r: bytes(gx.pb.memory[gx.sym["AbilityRow"][0], r["HL"] + i] for i in range(3))
    if rb(mine) != rb(want) or mine["B"] != (t & 0xFF) or gx.r8("wCurSpeciesHi") != 0:
        bad.append(k)
egg = reg("AbilityRow", EGG, B=EGG)["HL"]
check("AbilityRow: the clone's row, the egg's row for $0100 and $0162", not bad and reg("AbilityRow", 0x100, B=0)["HL"] == egg
      and reg("AbilityRow", NEWEND, B=NEWEND & 0xFF)["HL"] == egg, bad)

bad = []
for k, t in enumerate(TEST):
    mine = reg("GetSpeciesWeight", t, B=t & 0xFF, C=0)["HL"]
    want = reg("GetSpeciesWeight", SRC_ID[k], B=SRC_ID[k], C=0)["HL"]
    if mine != want or not mine or gx.r8("wCurSpeciesHi") != 0:
        bad.append((k, mine, want))
check("GetSpeciesWeight: the clone's weight", not bad, bad)
check("GetSpeciesWeight: 0 for the egg, $0100 and $0162",
      all(reg("GetSpeciesWeight", s, B=s & 0xFF, C=0)["HL"] == 0 for s in (EGG, 0x100, NEWEND)))

bad = []
for k, t in enumerate(TEST):
    for label in ("GetMonIconPointer", "GetFollowerViewPointer"):
        mine = reg(label, t, A=t & 0xFF)
        want = reg(label, SRC_ID[k], A=SRC_ID[k])
        if (mine["B"], mine["HL"]) != (want["B"], want["HL"]) or gx.r8("wCurSpeciesHi") != 0:
            bad.append((k, label))
check("GetMonIconPointer / GetFollowerViewPointer: the clone's icon and views", not bad, bad)
check("... the egg has its own icon", reg("GetMonIconPointer", EGG, A=EGG)["B"] == gx.sym["EggIcon"][0])

bad = []
for k, t in enumerate(TEST):
    mine = reg("GetPartyMonSpriteID", t, A=t & 0xFF)["A"]
    want = reg("GetPartyMonSpriteID", SRC_ID[k], A=SRC_ID[k])["A"]
    if mine != want or gx.r8("wCurSpeciesHi") != 0 or gx.r8("wPokedexNumHi") != 0:
        bad.append((k, mine, want))
check("GetPartyMonSpriteID: the clone's icon family", not bad, bad)

# CalcSpDef: d = species, e = level, hl = a struct base for CalcStat
gx.w8("wCurEnemyLevel", 50)
base = gx.addr("wPartyMon1") + C("MON_EVS") - 1
bad = []
for k, t in enumerate(TEST):
    outs = []
    for sp in (t, SRC_ID[k], t & 0xFF):
        gx.w8("wCurSpeciesHi", sp >> 8)
        r = call("CalcSpDef", D=sp & 0xFF, E=50, B=0, HL=base)
        outs.append(r["B"] << 8 | r["C"])
    if outs[0] != outs[1] or gx.r8("wCurSpeciesHi") != 0:
        bad.append((k, outs))
check("CalcSpDef: a test species has its clone's Sp. Def (BaseSpecialDefense by Pokédex number)", not bad, bad)

# the breeding tables: egg groups and cycles by species, through the real routines
bad = []
for k, t in enumerate(TEST):
    g = reg("GetEggGroups", t, A=t & 0xFF)["A"]
    w = reg("GetEggGroups", SRC_ID[k], A=SRC_ID[k])["A"]
    if g != w or gx.r8("wCurSpeciesHi") != 0:
        bad.append((k, g, w))
check("GetEggGroups: the clone's groups", not bad, bad)
bad = []
for sid in (EGG, 0, 0x100, NEWEND):
    if reg("GetEggGroups", sid, A=sid & 0xFF)["A"] != C("EGG_NONE") * 0x11:
        bad.append(sid)
check("GetEggGroups: Undiscovered for what is not a species", not bad, bad)

# the learnset pointer through WriteMonMoves: the moves a species has at level 100, written to a buffer
gx.w8("wCurEnemyLevel", 90)  # (11.5: below the three moves of 256+ that TEST_MON_1 learns at 98-100)
gx.w8("wLearningMovesFromDayCare", 0)
buf = gx.addr("wBuffer") if "wBuffer" in gx.sym else 0xCD6D
bad = []
for k, t in enumerate(TEST):
    outs = []
    for sp in (t, SRC_ID[k], t & 0xFF):
        for i in range(4):
            gx.set_mem(buf + i, 0)
        gx.w8("wCurPartySpecies", sp & 0xFF)
        gx.w8("wCurPartySpeciesHi", sp >> 8)
        gx.w16("wPredefHL", 0)
        gx.w16("wPredefDE", buf)
        gx.w16("wPredefBC", 0)
        call("WriteMonMoves")
        outs.append(bytes(gx.mem(buf + i) for i in range(4)))
    if outs[0] != outs[1] or outs[0] == outs[2]:
        bad.append((k, outs))
gx.w8("wCurPartySpeciesHi", 0)
check("WriteMonMoves (EvosMovesPointerTable): a test species learns its clone's moves, not the truncated species'", not bad, bad)

# the Move Tutor bit: slot - 1 of a row of TUTOR_FLAGS_LENGTH bytes
first = C("FIRST_TUTOR_MOVE")
rows = C("NUM_TUTOR_ROWS")
RL = C("TUTOR_FLAGS_LENGTH")
bad = []
for mv in range(rows):
    raw = rom("TutorCompatibility", mv * RL, RL)
    for sid in list(range(1, EGG + 1)) + TEST:
        sl = slot_of(sid)
        want = (raw[(sl - 1) // 8] >> ((sl - 1) % 8)) & 1
        gx.w8("wCurPartySpecies", sid & 0xFF)
        gx.w8("wCurPartySpeciesHi", sid >> 8)
        got = call("CanLearnTutorMove", A=first + mv)["C"]
        if got != want:
            bad.append((mv, hex(sid), got, want))
gx.w8("wCurPartySpeciesHi", 0)
check("CanLearnTutorMove: bit slot - 1 for every tutor move and every id (EGG and the test species included)", not bad, bad[:4])
univ = [mv for mv in range(rows) if all(
    (rom("TutorCompatibility", mv * RL, RL)[(slot_of(t) - 1) // 8] >> ((slot_of(t) - 1) % 8)) & 1 for t in TEST)]
check("the test species learn the 3 universal tutor moves (RETURN, FRUSTRATION, HIDDEN_POWER) and no other",
      len(univ) == 3 and all(not any((rom("TutorCompatibility", mv * RL, RL)[(slot_of(t) - 1) // 8] >> ((slot_of(t) - 1) % 8)) & 1
                                       for t in TEST) for mv in range(rows) if mv not in univ), univ)

# EVYields / WildHeldItems by the same arithmetic as GainEVs and HeldWildRoll
bad = []
for k, t in enumerate(TEST):
    if rom("EVYields", (FIRST_NEW_DEX + NJ + k - 1) * 2, 2) != rom("EVYields", (SRC_DEX[k] - 1) * 2, 2):
        bad.append(("EVYields", k))
    if rom("WildHeldItems", (slot_of(t) - 1) * 2, 2) != rom("WildHeldItems", (SRC_ID[k] - 1) * 2, 2):
        bad.append(("WildHeldItems", k))
check("EVYields and WildHeldItems: the clone's rows", not bad, bad)

# colours: LoadMonColors with the high byte in e bits 5-7 (MonColorsJohto)
BG = C("W2_BgPaletteData")


def colours(d, e):
    for i in range(64):
        gx.pb.memory[2, BG + i] = 0xA0
    call("LoadMonColors", D=d, E=e)
    return bytes(gx.pb.memory[2, BG + 2 + i] for i in range(4))


bad = []
for k, t in enumerate(TEST):
    shift = C("MON_COLORS_HI_SHIFT")
    for flags in (0, 1 << C("BIT_MON_COLORS_SHINY")):
        if colours(t & 0xFF, flags | (t >> 8) << shift) != colours(SRC_ID[k], flags):
            bad.append((k, flags))
check("LoadMonColors: a test species (high byte 1 in e bits 5-7) has its clone's colours, normal and shiny", not bad, bad)

# ---------------------------------------------------------------- Kanto: the build before and this one
base_dir = os.environ.get("GX_BASE_DIR", "/var/tmp/gx/114/base")


def dump(g, new_build):
    out = {}

    def c(label, **regs):
        return g.call(label, regs=regs_of(regs), max_frames=3000)

    gen = lambda: range(1, EGG + 1)

    def pic(g, h):
        """The first 64 bytes of the front pic's compressed data: its content, not its address."""
        return blob(g, h[HDR - 1], h[11] | h[12] << 8)

    def blob(g, bank, ptr, n=64):
        n = min(n, 0x8000 - ptr) if ptr >= 0x4000 else min(n, 0x4000 - ptr)
        return bytes(g.pb.memory[bank, ptr + j] if ptr >= 0x4000 else g.pb.memory[ptr + j] for j in range(n))
    hdr_addr = g.addr("wMonHeader")
    for style_name, style in STYLES.items():
        g.w8(OPT, (g.r8(OPT) & ~STYLE) | style)
        for i in gen():
            g.w8("wCurSpecies", i)
            c("GetMonHeader")
            h = bytes(g.mem(hdr_addr + j) for j in range(HDR))
            # the pic pointers and the pic bank are addresses of this build: the picture is compared below
            out[("hdr", style_name, i)] = (h[:11] + h[15:HDR - 1]) if i != EGG else b""
            # (11.4 c) the fossil sprite and the ghost are pictures shorter than the 64 bytes read: what follows them depends on the layout
            out[("pic", style_name, i)] = pic(g, h) if i not in (EGG, C("FOSSIL_AERODACTYL"), C("FOSSIL_KABUTOPS"), C("MON_GHOST")) else b""
    g.w8(OPT, g.r8(OPT) & ~STYLE)
    # a fixed party struct (the debug party's nature and DVs are random)
    pm = g.addr("wPartyMon1")
    for j in range(C("MON_EVS"), C("MON_PP")):
        g.set_mem(pm + j, 0x11 + j)
    g.set_mem(pm + C("MON_NATURE"), 1 << C("BIT_NATURE_V4"))
    for i in gen():
        g.w8("wNamedObjectIndex", i)
        c("GetMonName")
        out[("name", i)] = bytes(g.mem(g.addr("wNameBuffer") + j) for j in range(11))
        out[("gender", i)] = c("GetGenderRatio", A=i)["A"]
        out[("weight", i)] = c("GetSpeciesWeight", B=i, C=0)["HL"]
        r = c("AbilityRow", B=i)
        bank = g.sym["AbilityRow"][0]
        out[("abil", i)] = bytes(g.pb.memory[bank, r["HL"] + j] for j in range(3))
        r = c("GetMonIconPointer", A=i)
        out[("icon", i)] = blob(g, r["B"], r["HL"])
        r = c("GetFollowerViewPointer", A=i)
        out[("views", i)] = blob(g, r["B"], r["HL"], 128)
        out[("sprite", i)] = c("GetPartyMonSpriteID", A=i)["A"]
        out[("eggg", i)] = c("GetEggGroups", A=i)["A"]
        g.w8("wPokedexNum", i)
        c("IndexToPokedex")
        out[("dex", i)] = g.r8("wPokedexNum")
        g.w8("wCurPartySpecies", i)
        g.w8("wCurEnemyLevel", 100)
        for j in range(4):
            g.set_mem(0xCD6D + j, 0)
        g.w16("wPredefHL", 0)
        g.w16("wPredefDE", 0xCD6D)
        g.w16("wPredefBC", 0)
        c("WriteMonMoves")
        out[("moves", i)] = bytes(g.mem(0xCD6D + j) for j in range(4))
        g.w8("wCurPartySpecies", i)
        out[("tutor", i)] = tuple(c("CanLearnTutorMove", A=first + mv)["C"] for mv in range(0, rows, 3))
        if i != EGG:
            g.w8("wCurEnemyLevel", 50)
            r = c("CalcSpDef", D=i, E=50, B=0, HL=g.addr("wPartyMon1") + C("MON_EVS") - 1)
            out[("spdef", i)] = r["B"] << 8 | r["C"]
        # the fossils and the ghost have no number: PlayCry reads the 6 bytes before the table (garbage that depends on the build, and that
        # can be a long cry: the harness gives up). Nothing calls it for them, and the base build's garbage is not this build's (Lot 13a)
        r = c("PlayCry", A=i) if i not in (EGG, C("FOSSIL_KABUTOPS"), C("FOSSIL_AERODACTYL"), C("MON_GHOST")) else {}
        out[("cry", i)] = (g.r8("wCryPitch"), g.r8("wCryPitch", 1), g.r8("wCryLength"), g.r8("wCryLength", 1))
    for i in range(1, NUM_IDS + 1):
        g.w8("wPokedexNum", out[("dex", i)])
        if out[("dex", i)]:
            c("PokedexToIndex")
            out[("back", i)] = g.r8("wPokedexNum")
    return out


this = dump(gx, True)
if os.path.exists(base_dir + "/pokered_debug.gbc"):
    ref = GX("b114a_base", rom_dir=base_dir, own_consts=True)
    ref.boot_debug()
    prev = dump(ref, False)
    ref.close()
    # the three ids without a Pokédex number (the fossils and the ghost) have no icon, views, Sp. Def or cry: those lookups read
    # whatever lies before the table, an address of the build (nothing calls them: the callers test the number)
    nodex = {C("FOSSIL_KABUTOPS"), C("FOSSIL_AERODACTYL"), C("MON_GHOST")}
    diff = [k for k in prev if prev[k] != this.get(k) and not (k[0] in ("icon", "views", "spdef", "cry") and k[1] in nodex)]
    check(f"Kanto parity with the lot11-int build: {len(prev)} lookups of the 196 ids and EGG, the same bytes", not diff, diff[:6])
else:
    check("Kanto parity: the lot11-int build is in " + base_dir, False)

gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
