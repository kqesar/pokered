"""B9.4 (routines): the ability of a Pokémon and the slot of a new one (engine/pokemon/abilities.asm, docs/abilities.md).

  mon       GetMonAbility of every species index (0 to 255) in slots 1, 2 and 3 equals the model (the table of the ROM, a
            slot the species lacks and a slot that is not built yet (above ABILITY_LAST_ACTIVE) fall back to ability 1, which
            is returned even when it is not built (B9.12: BELLSPROUT's CHLOROPHYLLE); no species, the
            egg and anything above: ability 0); de and hl are kept
  derived   slot 0 (a Pokémon of a save v4 or older): ability 2 when it exists and bit 0 of DV1 ^ DV2 ^ ID hi ^ ID lo is
            set, else ability 1; the nature bits and bit 7 do not matter; the same Pokémon always gives the same answer
  species   GetSpeciesAbility: slot 0 and slot 4+ count as 1
  new       GetNewMonAbilitySlot: wild / gift / egg draw 1 or 2 (1 for a species without ability 2, never 3), alpha is wild
            while stage II is off (hidden when it is on), trade is 1, a trainer's Pokémon is the same at every call and
            follows (species ^ trainer number ^ party slot) & 1, a boss takes the slot of its byte (1 for a slot the species
            lacks; as a trainer for 0), only bits 5-6 come back, bc de hl are kept
  mega      GetMegaAbility: the table of the ROM for a form whose ability is built (<= ABILITY_LAST_ACTIVE), else 0"""
import re
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO

gx = GX("b94_slots", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


ROM = gx.rom_path.read_bytes()


def rom(label, size):
    bank, addr = gx.sym[label]
    off = addr if bank == 0 else bank * 0x4000 + (addr - 0x4000)
    return ROM[off:off + size]


NUM_INDEXES, EGG, LAST_ACTIVE, STAGE, NUM_MEGA = C("NUM_POKEMON_INDEXES", "EGG", "ABILITY_LAST_ACTIVE", "ABILITIES_STAGE", "NUM_MEGA_FORMS")
MON_NATURE, MON_DVS, MON_OTID = C("MON_NATURE", "MON_DVS", "MON_OTID")
TABLE = rom("MonAbilities", (NUM_INDEXES + 1) * 3)
MEGA = rom("MegaAbilities", NUM_MEGA)
STRUCT = gx.addr("wPartyMon1")
SLOT1, SLOT2, HIDDEN = C("ABILITY_SLOT_1", "ABILITY_SLOT_2", "ABILITY_SLOT_HIDDEN")
O_WILD, O_ALPHA, O_EGG, O_TRAINER, O_BOSS, O_TRADE = C("ABILITY_ORIGIN_WILD", "ABILITY_ORIGIN_ALPHA", "ABILITY_ORIGIN_EGG",
                                                         "ABILITY_ORIGIN_TRAINER", "ABILITY_ORIGIN_BOSS", "ABILITY_ORIGIN_TRADE")
STAGE_II = STAGE >= 2  # alpha Pokémon take the hidden ability from stage II
print(f"stage {STAGE}: ability {LAST_ACTIVE} is the last one built")


def row(sp):
    return tuple(TABLE[(sp - 1) * 3:(sp - 1) * 3 + 3]) if 1 <= sp <= NUM_INDEXES + 1 else (0, 0, 0)


def has(sp, slot):
    return bool(row(sp)[slot - 1])


def ability(sp, slot):
    """The model: the entry of the slot, ability 1 when the species lacks it or it is not built."""
    r = row(sp)
    slot = slot if 1 <= slot <= 3 else 1
    a = r[slot - 1]
    return a if a and a <= LAST_ACTIVE else r[0]


def put(sp, nature=0x87, dvs=(0x98, 0x88), otid=(0x12, 0x34)):
    gx.set_mem(STRUCT, sp)
    gx.set_mem(STRUCT + MON_NATURE, nature)
    gx.set_mem(STRUCT + MON_DVS, dvs[0])
    gx.set_mem(STRUCT + MON_DVS + 1, dvs[1])
    gx.set_mem(STRUCT + MON_OTID, otid[0])
    gx.set_mem(STRUCT + MON_OTID + 1, otid[1])


def get_ability(sp, nature=0x87, **kw):
    put(sp, nature, **kw)
    return gx.call("GetMonAbility", regs={"HL": STRUCT, "D": 0x12, "E": 0x34})


# ---------------------------------------------------------------- GetMonAbility, the three slots
bad, kept_bad = [], []
for sp in list(range(0, NUM_INDEXES + 4)) + [0x80, 0xFF]:
    for slot in (1, 2, 3):
        regs = get_ability(sp, 0x80 | slot << 5 | 7)
        want = ability(sp, slot) if 1 <= sp <= NUM_INDEXES else 0
        if regs["A"] != want:
            bad.append((sp, slot, regs["A"], want))
        if regs["HL"] != STRUCT or (regs["D"] << 8 | regs["E"]) != 0x1234:
            kept_bad.append((sp, slot))
check(f"mon: GetMonAbility of the {NUM_INDEXES + 6} indexes tried x slots 1-3 equals the model", not bad, bad[:5])
check("mon: de and hl are kept", not kept_bad, kept_bad[:3])
check("mon: no species (0), the egg and indexes above give 0", all(get_ability(sp, 0xA7)["A"] == 0 for sp in (0, EGG, EGG + 1, 0xFF)))
rattata = C("RATTATA")
check("mon: RATTATA (FUITE / CRAN / AGITATION*) slot 1 = FUITE, slot 2 = CRAN", (get_ability(rattata, 0xA0)["A"], get_ability(rattata, 0xC0)["A"]) == (
    C("ABILITY_RUN_AWAY"), C("ABILITY_GUTS")))
check("mon: RATTATA's hidden slot is AGITATION when stage II is built, else FUITE (fallback)",
      get_ability(rattata, 0xE0)["A"] == (C("ABILITY_HUSTLE") if STAGE_II else C("ABILITY_RUN_AWAY")), get_ability(rattata, 0xE0)["A"])
pikachu = C("PIKACHU")
check("mon: PIKACHU (STATIK, no ability 2, PARATONNERRE hidden): slot 2 falls back to STATIK, the hidden slot gives PARATONNERRE",
      (get_ability(pikachu, 0xC0)["A"], get_ability(pikachu, 0xE0)["A"]) == (C("ABILITY_STATIC"), C("ABILITY_LIGHTNING_ROD")))
mew = C("MEW")
check("mon: MEW (SYNCHRO only): every slot is SYNCHRO", {get_ability(mew, n)["A"] for n in (0xA0, 0xC0, 0xE0)} == {C("ABILITY_SYNCHRONIZE")})
papi = C("BUTTERFREE")
check("mon: BUTTERFREE (OEIL COMPOSE, hidden LENTITEINTEE*): the hidden slot is a stage II ability, built or not",
      get_ability(papi, 0xE0)["A"] == (C("ABILITY_TINTED_LENS") if STAGE_II else C("ABILITY_COMPOUND_EYES")), get_ability(papi, 0xE0)["A"])

bell = C("BELLSPROUT")
check("mon: BELLSPROUT (ability 1 CHLOROPHYLLE is stage III): ability 1 is returned even when it is not built",
      get_ability(bell, 0xA0)["A"] == C("ABILITY_CHLOROPHYLL") == row(bell)[0], (get_ability(bell, 0xA0)["A"], LAST_ACTIVE))
tangela = C("TANGELA")
check("mon: TANGELA (CHLOROPHYLLE / FEUILLE GARDE, both stage III): slot 2 falls back to ability 1 until stage III is built",
      (row(tangela)[:2] == (C("ABILITY_CHLOROPHYLL"), C("ABILITY_LEAF_GUARD")) and get_ability(tangela, 0xC0)["A"] == (C("ABILITY_LEAF_GUARD") if STAGE >= 3 else C("ABILITY_CHLOROPHYLL"))),
      (row(tangela), get_ability(tangela, 0xC0)["A"]))

# ---------------------------------------------------------------- the derived slot (slot 0)
cases = [(sp, nat, dv, ot) for sp in (rattata, pikachu, C("DODUO"), C("MACHOP"), C("ONIX"))
         for nat in (0x80, 0x80 | 12, 0x80 | 24)
         for dv in ((0x98, 0x88), (0xFF, 0xFF), (0x10, 0x01), (0x23, 0x45), (0x01, 0x00), (0x00, 0x00))
         for ot in ((0x00, 0x00), (0x12, 0x34), (0xFF, 0x01), (0x80, 0x80))]
bad = []
for sp, nat, dv, ot in cases:
    bit = (dv[0] ^ dv[1] ^ ot[0] ^ ot[1]) & 1
    want = ability(sp, 2 if bit and has(sp, 2) else 1)
    got = get_ability(sp, nat, dvs=dv, otid=ot)["A"]
    if got != want:
        bad.append((sp, hex(nat), dv, ot, got, want))
check(f"derived: slot 0 of {len(cases)} Pokémon = ability 2 when it exists and the 4 bytes xor to an odd number", not bad, bad[:4])
second = {a for a in (get_ability(rattata, 0x80, dvs=(0, 1), otid=(0, 0))["A"], get_ability(rattata, 0x80, dvs=(0, 0), otid=(0, 0))["A"])}
check("derived: RATTATA gives both its abilities depending on the DVs", second == {C("ABILITY_GUTS"), C("ABILITY_RUN_AWAY")}, second)
check("derived: nature bits 0-4 and the v4 marker (bit 7) do not matter, nor does a missing marker",
      len({get_ability(rattata, n, dvs=(0, 1), otid=(0, 0))["A"] for n in (0x00, 0x80, 0x0C, 0x8C, 0x18, 0x98)}) == 1)
check("derived: bits 5-6 set override the derivation", get_ability(rattata, 0xA0, dvs=(0, 1), otid=(0, 0))["A"] == C("ABILITY_RUN_AWAY"))

# ---------------------------------------------------------------- GetSpeciesAbility
bad = []
for sp in (rattata, pikachu, mew, C("ONIX")):
    for slot in (0, 1, 2, 3, 4, 7, 255):
        got = gx.call("GetSpeciesAbility", regs={"B": sp, "C": slot, "D": 0x43, "E": 0x21})
        if got["A"] != ability(sp, slot) or (got["D"] << 8 | got["E"]) != 0x4321:
            bad.append((sp, slot, got["A"], ability(sp, slot)))
check("species: GetSpeciesAbility (slot 0 and 4+ count as 1, de kept)", not bad, bad[:3])

# ---------------------------------------------------------------- GetNewMonAbilitySlot


def new_slot(sp, origin, boss=0, trainer_no=0, party_len=1, regs_in=None):
    def start():
        gx.w8("wTrainerNo", trainer_no)
        gx.w8("hNewPartyLength", party_len)
    regs = {"B": sp, "C": origin, "D": boss, "E": 0x55, "HL": 0xC123}
    got = gx.call("GetNewMonAbilitySlot", regs=regs, on_start=start)
    saved = (got["B"], got["C"], got["D"], got["E"], got["HL"]) == (sp, origin, boss, 0x55, 0xC123)
    return got["A"], saved


def draws(sp, origin, n=40):
    out = set()
    for _ in range(n):
        a, saved = new_slot(sp, origin)
        out.add(a)
        if not saved:
            out.add("regs")
    return out


wild_sp = {"RATTATA (1, 2, hidden)": rattata, "PIKACHU (1, hidden)": pikachu, "MEW (1 only)": mew}
for label, sp in wild_sp.items():
    for oname, o in (("wild", O_WILD), ("egg", O_EGG)):
        got = draws(sp, o)
        want = {SLOT1, SLOT2} if has(sp, 2) else {SLOT1}
        check(f"new: {oname} {label} draws {sorted(hex(x) for x in want)} (never the hidden slot), registers kept", got == want, sorted(map(str, got)))
alpha = draws(rattata, O_ALPHA)
check("new: alpha RATTATA = " + ("the hidden slot" if STAGE_II else "wild (stage II is off)"),
      alpha == ({HIDDEN} if STAGE_II else {SLOT1, SLOT2}), alpha)
check("new: alpha PIKACHU" + (" = the hidden slot (PARATONNERRE)" if STAGE_II else " = wild slot 1"), draws(pikachu, O_ALPHA) == ({HIDDEN} if STAGE_II else {SLOT1}))
check("new: alpha MEW (no hidden ability) = wild", draws(mew, O_ALPHA) == {SLOT1})
check("new: in-game trade is slot 1 for every species and every call", all(new_slot(sp, O_TRADE)[0] == SLOT1 for sp in range(1, NUM_INDEXES + 1)))

bad = []
for sp in range(1, NUM_INDEXES + 1):
    for no, idx in ((1, 0), (2, 1), (7, 3), (30, 5)):
        a, saved = new_slot(sp, O_TRAINER, trainer_no=no, party_len=idx + 1)
        want = (SLOT2 if (sp ^ no ^ idx) & 1 and has(sp, 2) else SLOT1)
        if a != want or not saved:
            bad.append((sp, no, idx, a, want))
check("new: a trainer's Pokémon = slot (species ^ trainer number ^ party slot) & 1 + 1 (1 without ability 2), 784 cases", not bad, bad[:4])
same = {new_slot(rattata, O_TRAINER, trainer_no=5, party_len=3)[0] for _ in range(20)}
check("new: the same trainer Pokémon gets the same slot at every fight", len(same) == 1, same)
both = {new_slot(rattata, O_TRAINER, trainer_no=n, party_len=1)[0] for n in range(1, 9)}
check("new: both slots occur across trainers", both == {SLOT1, SLOT2}, both)

bad = []
for sp in (rattata, pikachu, mew, C("ONIX"), C("CATERPIE")):
    for slot in (0, 1, 2, 3):
        for nat in (0x80 | 5, 0x13, 0x00):
            boss = slot << 5 | nat
            a, saved = new_slot(sp, O_BOSS, boss=boss, trainer_no=3, party_len=2)
            if slot == 0:
                want = SLOT2 if (sp ^ 3 ^ 1) & 1 and has(sp, 2) else SLOT1
            else:
                want = slot << 5 if has(sp, slot) else SLOT1
            if a != want or not saved:
                bad.append((sp, slot, hex(nat), hex(a), hex(want)))
check("new: a boss takes the slot of its byte (slot the species lacks: 1; 0 = as a trainer; nature and marker bits ignored)", not bad, bad[:4])
check("new: only bits 5-6 come back", all(new_slot(sp, o, boss=0xFF)[0] & ~0x60 == 0 for sp in (rattata, pikachu, mew) for o in range(6)))

# ---------------------------------------------------------------- GetMegaAbility
bad = []
for form in list(range(0, NUM_MEGA + 3)):
    got = gx.call("GetMegaAbility", regs={"A": form})["A"]
    want = MEGA[form - 1] if 1 <= form <= NUM_MEGA and MEGA[form - 1] <= LAST_ACTIVE else 0
    if got != want:
        bad.append((form, got, want))
check("mega: GetMegaAbility = the table of the ROM for a built ability, 0 for a form whose ability is not built (and for 0 and above 20)", not bad, bad[:3])

gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
