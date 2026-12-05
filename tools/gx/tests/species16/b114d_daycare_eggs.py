"""11.4 (b), model H: the Day Care, the breeding and the eggs with a species of 256 and above (debug ROM, GX_HI_GUARD=1 in the full suite).
The test species $0101-$0103 are clones of BULBASAUR, CHARIZARD and MEWTWO whose low bytes name RHYDON, KANGASKHAN and NIDORAN_M. The
EggSpecies rows of the first two are patched in a copy of the ROM to name the test species themselves (the shipped rows are the clones'),
so that an egg of a family of 256 and above exists; the third keeps its Kanto egg species (MEWTWO): an egg whose species is below 256 made
by a mother of 256 and above.

  - the Day Care with the real scripts: deposit of $0101 (the slot keeps struct byte 26, name, the cry with the high byte), the exp
    per step, the withdrawal (level from the experience with the species' growth rate, the missed moves of the clone, no evolution:
    11.4 (d) owns it), HP at max, byte 26 in the party; the old woman's slot (EnterGrannySlot empties a slot whose high byte names no species);
  - the breeding rules on words: compatibility of $0101 with the Kanto RHYDON (same low byte, other species), a Ditto in either slot, the
    egg of a 256+ mother (EGG in the list, the real species in struct bytes 0 and 26, the hatch counter, level 5, the stats of its own
    header, the moves of its clone, the nickname OEUF) and the Kanto egg of a 256+ mother (byte 26 = 0);
  - hatching the egg for real: list low byte, byte 26, default nickname (ESSAI1), Pokédex bits, stats, the cry with the high byte;
  - an egg of a 256+ species in Bill's PC (STOCKER, RETIRER: byte 26 and the stats survive; RELACHER refuses it)."""
import os
import shutil
import sys
import pathlib

os.environ.setdefault("GX_HI_GUARD", "1")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import harness
from harness import GX, PROMPT
import breeding_tools as B
import daycare_tools as D
import hatch_tools as H

REPO = pathlib.Path(harness.__file__).resolve().parents[2]
work = pathlib.Path(os.environ.get("GX_WORKDIR") or "/var/tmp") / "b114d_rom"
work.mkdir(parents=True, exist_ok=True)
for ext in ("gbc", "sym"):
    shutil.copy(REPO / f"pokered_debug.{ext}", work / f"pokered_debug.{ext}")
sym = {}
for line in open(work / "pokered_debug.sym"):
    parts = line.split()
    if len(parts) == 2 and ":" in parts[0] and not line.startswith(";"):
        b, a = parts[0].split(":")
        sym[parts[1]] = (int(b, 16), int(a, 16))
T1, T2, T3 = 0x015F, 0x0160, 0x0161  # Lot 13a: the test species come after the 94 Johto ones ($0101 + 94)
BULBASAUR_ID = 0x99  # the internal index of BULBASAUR
raw = bytearray((work / "pokered_debug.gbc").read_bytes())
bank, addr = sym["EggSpecies"]
base = bank * 0x4000 + addr - 0x4000
FIRST_NEW_DEX = 288  # the Pokédex number of TEST_MON_1 (Lot 13a: 194 + 94)
for k, sp in enumerate((T1, T2, BULBASAUR_ID)):  # the rows of dex 288 and 289 name the test species themselves, dex 290 a Kanto species
    o = base + 2 * (FIRST_NEW_DEX + k - 1)
    raw[o], raw[o + 1] = sp & 0xFF, sp >> 8
(work / "pokered_debug.gbc").write_bytes(bytes(raw))

gx = GX("b114d_daycare_eggs", feature="species16", rom_dir=work)
gx.boot_debug()
gx.encounters = False
D.watch(gx)
C = gx.const
M = "HandleMenuInput"
gx.watch("DisplayListMenuID")
rom = B.Rom(gx, rom="pokered_debug.gbc")
ok = True
HI, S, BS = C("MON_SPECIES_HI"), C("PARTYMON_STRUCT_LENGTH"), C("BOXMON_STRUCT_LENGTH")
EGG, DITTO = C("EGG"), C("DITTO")
NAMES = {T1: "ESSAI1", T2: "ESSAI2", T3: "ESSAI3"}
BULBASAUR = C("BULBASAUR")
assert BULBASAUR == BULBASAUR_ID


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


def pstruct(i):
    return bytes(gx.mem(gx.addr("wPartyMon1") + i * S + k) for k in range(S))


def party_word(i):
    return gx.r8("wPartySpecies", i) | gx.r8("wPartyMon1", i * S + HI) << 8


def nick(i):
    out = ""
    for k in range(11):
        b = gx.mem(gx.addr("wPartyMonNicks") + i * 11 + k)
        if b == 0x50:
            break
        out += chr(b - 0x80 + 65) if 0x80 <= b <= 0x99 else chr(b - 0xF6 + 48) if 0xF6 <= b <= 0xFF else "?"
    return out


def dex_bit(array, d):  # (11.4 e: a number past DEX_WRAM_FLAGS is a bit of the GX block in SRAM)
    return gx.dex_flag(array, d)


def clear_dex(d):
    for a in ("wPokedexOwned", "wPokedexSeen"):
        gx.set_dex_flag(a, d, False)


def settle():
    gx.settle(stable=30, button="b")


cries = []
bank_c, addr_c = gx.sym["PlayCry"]
gx.pb.hook_register(bank_c, addr_c, lambda _: cries.append((gx.pb.register_file.A, gx.r8("wCurSpeciesHi"))), None)


def add_party(species, level, moves=None):
    gx.w8("wCurPartySpecies", species & 0xFF)
    gx.w8("wCurPartySpeciesHi", species >> 8)
    gx.w8("wCurEnemyLevel", level)
    gx.w8("wMonDataLocation", 0x40)
    gx.call("AddPartyMon")
    gx.w8("wMonDataLocation", 0)
    slot = gx.r8("wPartyCount") - 1
    if moves:
        for k in range(4):
            gx.w8("wPartyMon1Moves", moves[k] if k < len(moves) else 0, slot * S + k)
            gx.w8("wPartyMon1PP", 35 if k < len(moves) else 0, slot * S + k)
    return slot


def medium_slow(n):
    return (6 * n ** 3) // 5 - 15 * n * n + 100 * n - 140


# ================================================================ the Day Care, real scripts
gx.w8("wPartyCount", 5)
gx.w8("wPartySpecies", 0xFF, 5)
clear_dex(FIRST_NEW_DEX)
t_slot = add_party(T1, 12, moves=[C("TACKLE")])
t_before = pstruct(t_slot)
D.enter(gx)
D.set_money(gx, 99999)
cries.clear()
texts = D.converse(gx, "gentleman", ["yes", t_slot])
s1 = D.slot1(gx)
raw1 = bytes(gx.mem(gx.addr("wDayCareMon") + k) for k in range(BS))
want = bytearray(t_before[:BS])
want[C("MON_BOX_LEVEL")] = 12
check("deposit: the slot is in use with the test species (struct byte 0 and byte 26), its name and a box level of 12",
      s1["in_use"] == 1 and raw1 == bytes(want) and raw1[HI] == 1 and s1["level"] == 12, (s1["in_use"], raw1.hex(), bytes(want).hex()))
check("deposit: the party lost it", gx.r8("wPartyCount") == 5)
check("deposit: the cry of the test species, with its high byte", (T1 & 0xFF, 1) in cries, cries)
badges = bin(gx.r8("wObtainedBadges")).count("1")
e0 = D.slot1(gx)["exp"]
gx.walk_to(3, 2)
gx.walk_to(4, 2)
check("growth: 1 + badges exp per step", D.slot1(gx)["exp"] - e0 == 2 * (1 + badges), D.slot1(gx)["exp"] - e0)

# the old woman's slot: a slot with a high byte that names no species is emptied (EnterGrannySlot); a good one stays
D.set_slot_exp(gx, "gentleman", medium_slow(20))
gx.w8("wDayCareInUse", 1)
B.put_slot(gx, 2, T2 & 0xFF, level=15, moves=(C("EMBER"), 0, 0, 0), name="ESSAI2")
gx.set_sram(1, gx.addr("sGXDayCare2Mon") + HI, bytes([0x7E]))  # no species $7Exx
r = gx.call("EnterGrannySlot")
check("EnterGrannySlot: a slot whose high byte names no species (past the new ones) is emptied", gx.r8("wDayCareInUse") == 0, gx.r8("wDayCareInUse"))
# swap back: EnterGrannySlot swapped the slots; the gentleman's mon went to the SRAM copy
check("... the swap itself is the old woman's script (the gentleman's mon sits in slot 2 now)", D.slot2(gx)["species"] == T1 & 0xFF and D.slot2(gx)["raw"][23 + HI] == 1)
gx.call("SwapDayCareSlots")  # the gentleman's mon is back in slot 1
check("... and back", D.slot1(gx)["in_use"] == 1 and D.slot1(gx)["raw"][23 + HI] == 1 and D.slot2(gx)["in_use"] == 0)
B.put_slot(gx, 2, T2 & 0xFF, level=15, moves=(C("EMBER"), 0, 0, 0), name="ESSAI2")
gx.set_sram(1, gx.addr("sGXDayCare2Mon") + HI, bytes([1]))  # $0102, a real species
gx.call("SwapDayCareSlots")
gx.call("SwapDayCareSlots")
gx.call("EnterGrannySlot")
check("EnterGrannySlot: a real species of 256 and above keeps its slot", gx.r8("wDayCareInUse") == 1 and D.slot1(gx)["raw"][23 + HI] == 1, D.slot1(gx)["raw"][23 + HI])
gx.call("SwapDayCareSlots")  # the gentleman's again
B.clear_slots(gx)
B.put_slot(gx, 1, T1 & 0xFF, level=12, moves=(C("TACKLE"), 0, 0, 0), name="ESSAI")
gx.w8("wDayCareMon", 1, HI)
gx.w8("wDayCareMon", C("EVERSTONE"), C("MON_ITEM"))  # 11.4 d: the clone evolves at 15 now, so the mon holds an EVERSTONE (the evolution: b114i)
D.set_slot_exp(gx, "gentleman", medium_slow(12))

# the withdrawal at level 20: the exp of the clone's growth rate (medium slow), the missed moves, no evolution (the EVERSTONE)
D.set_slot_exp(gx, "gentleman", medium_slow(20))
cries.clear()
texts = D.converse(gx, "gentleman", ["yes"], forget=2)
n = gx.r8("wPartyCount")
back = pstruct(n - 1)
check("withdrawal: back in the party as the test species (word), level 20 from the experience", n == 6 and party_word(n - 1) == T1
      and back[C("MON_LEVEL")] == 20, (n, hex(party_word(n - 1)), back[C("MON_LEVEL")]))
check("withdrawal: no evolution (its EVERSTONE: 11.4 d evolves a 256+ species, b114i): the species is still $0101", party_word(n - 1) == T1 and back[HI] == 1)
ptr = rom.word("EvosMovesPointerTable", (BULBASAUR - 1) * 2)
o = rom.gx.sym["EvosMovesPointerTable"][0] * 0x4000 + ptr - 0x4000
while rom.rom[o] != 0:
    o += 1
o += 1
learnset = []
while rom.rom[o] != 0:
    learnset.append((rom.rom[o], rom.rom[o + 1]))
    o += 2
missed = [m for lvl, m in learnset if 12 < lvl <= 20]
want_moves = ([C("TACKLE")] + missed + [0, 0, 0, 0])[:4]
check("withdrawal: the missed moves of levels 13-20 are the clone's, in its order", list(back[C("MON_MOVES"):C("MON_MOVES") + 4]) == want_moves,
      (list(back[C("MON_MOVES"):C("MON_MOVES") + 4]), learnset))
check("withdrawal: HP at max, status clear",
      back[C("MON_HP"):C("MON_HP") + 2] == back[C("MON_MAXHP"):C("MON_MAXHP") + 2] and back[C("MON_STATUS")] == 0)
check("withdrawal: the cry of the test species with its high byte", (T1 & 0xFF, 1) in cries, cries)
check("withdrawal: the nickname", nick(n - 1) == "ESSAI", nick(n - 1))
stats = rom.base_stats(BULBASAUR)
check("withdrawal: the stats are the clone's, not RHYDON's (max HP from BULBASAUR's base HP)",
      (back[C("MON_MAXHP")] << 8 | back[C("MON_MAXHP") + 1]) in range(20, 120)
      and (back[C("MON_MAXHP")] << 8 | back[C("MON_MAXHP") + 1]) < 70, (back[C("MON_MAXHP"):C("MON_MAXHP") + 2].hex(), stats))
settle()

# ================================================================ breeding on words
B.clear_slots(gx)
gx.w8("wPartyCount", 5)
gx.w8("wPartySpecies", 0xFF, 5)
RHYDON = C("RHYDON")


def slot_hi(who, hi):
    if who == 1:
        gx.w8("wDayCareMon", hi, HI)
    else:
        gx.set_sram(1, gx.addr("sGXDayCare2Mon") + HI, bytes([hi]))


def compat(sp1, hi1, sp2, hi2, dvs1=(0x35, 0x62), dvs2=(0xA0, 0x70)):
    B.clear_slots(gx)
    B.put_slot(gx, 1, sp1, dvs=dvs1, otid=0x1111)
    B.put_slot(gx, 2, sp2, dvs=dvs2, otid=0x2222)
    slot_hi(1, hi1)
    slot_hi(2, hi2)
    gx.w8("wDayCareInUse", 1)
    gx.set_sram(1, gx.addr("sGXDayCare2InUse"), bytes([1]))
    gx.call("BreedingUpdate")
    return gx.sram(1, gx.addr("sGXCompatibility"))[0]


# the two Day Care mons: T1 is a male / female of the clone's rate (87.5 % male); dvs picked so that they have opposite genders
female, male = (0x00, 0x00), (0xFF, 0xFF)
c_same = compat(T1 & 0xFF, 1, T1 & 0xFF, 1, dvs1=female, dvs2=male)
check("compatibility: two $0101 of opposite genders are the same species (254)", c_same == 254, c_same)
c_other = compat(T1 & 0xFF, 1, RHYDON, 0, dvs1=female, dvs2=male)
check("compatibility: $0101 and the Kanto RHYDON (same low byte) are NOT the same species", c_other in (128, 128 - 77) and c_other != 254, c_other)
c_none = compat(T1 & 0xFF, 1, T1 & 0xFF, 1, dvs1=male, dvs2=male)
check("compatibility: two males of 256+ do not breed", c_none == 0, c_none)
c_ditto = compat(T1 & 0xFF, 1, DITTO, 0, dvs1=male, dvs2=(0, 0))
check("compatibility: $0101 and a Ditto do (the Ditto is the Ditto, not a species whose low byte is DITTO)", c_ditto in (128, 128 - 77), c_ditto)
c_fake = compat(DITTO, 1, T1 & 0xFF, 1, dvs1=female, dvs2=male)
check("compatibility: the word $014C (low byte DITTO, no species) is not a Ditto: nothing breeds with it", c_fake == 0, c_fake)
c_undiscovered = compat(T3 & 0xFF, 1, T3 & 0xFF, 1, dvs1=female, dvs2=male)
check("compatibility: $0103 (the clone of MEWTWO: undiscovered) does not breed", c_undiscovered == 0, c_undiscovered)

# ---------------------------------------------------------------- the egg of a 256+ mother
def make_egg(sp1, hi1, sp2, hi2, dvs1=female, dvs2=male, draws=(0x35, 0x62, 7, 1, 255)):
    B.clear_slots(gx)
    B.put_slot(gx, 1, sp1, dvs=dvs1, otid=0x1111)
    B.put_slot(gx, 2, sp2, dvs=dvs2, otid=0x2222)
    slot_hi(1, hi1)
    slot_hi(2, hi2)
    gx.w8("wPartyCount", 5)
    gx.w8("wPartySpecies", 0xFF, 5)
    regs, rr = B.call_forced(gx, "CreateEgg", list(draws))
    return regs, pstruct(5)


for sp1, name in ((T1, "$0101"), (T2, "$0102")):
    clear_dex(sp1 - 0x3F)
    dex_before = [dex_bit(a, sp1 - 0x3F) for a in ("wPokedexOwned", "wPokedexSeen")]
    regs, egg = make_egg(sp1 & 0xFF, 1, DITTO, 0, dvs1=female, dvs2=(0x23, 0x45))
    check(f"egg of {name} and a Ditto: party 6, EGG in the list, struct byte 0 and byte 26 = the species word, level 5, 0 HP",
          gx.r8("wPartyCount") == 6 and gx.r8("wPartySpecies", 5) == EGG and gx.r8("wPartySpecies", 6) == 0xFF and egg[0] == sp1 & 0xFF
          and egg[HI] == 1 and egg[C("MON_LEVEL")] == 5 and egg[C("MON_HP"):C("MON_HP") + 2] == b"\0\0", (gx.r8("wPartyCount"), egg.hex()))
    check(f"... the hatch counter is the cycles of its species ({rom.cycles(BULBASAUR if sp1 == T1 else C('CHARIZARD'))}), name OEUF",
          egg[C("MON_HAPPINESS")] == rom.cycles(BULBASAUR if sp1 == T1 else C("CHARIZARD")) and nick(5) == "OEUF", (egg[C("MON_HAPPINESS")], nick(5)))
    check("... the Pokédex bits are as they were (an egg is neither seen nor owned)",
          [dex_bit(a, sp1 - 0x3F) for a in ("wPokedexOwned", "wPokedexSeen")] == dex_before, [dex_bit(a, sp1 - 0x3F) for a in ("wPokedexOwned", "wPokedexSeen")])
    base = rom.base_stats(BULBASAUR if sp1 == T1 else C("CHARIZARD"))
    dv1, dv2 = egg[C("MON_DVS")], egg[C("MON_DVS") + 1]
    hp_dv = (dv1 >> 4 & 1) << 3 | (dv1 & 1) << 2 | (dv2 >> 4 & 1) << 1 | (dv2 & 1)
    hp = ((base[0] + hp_dv) * 2) * 5 // 100 + 5 + 10
    check("... the stats of level 5 are those of the species' own header (max HP)", (egg[C("MON_MAXHP")] << 8 | egg[C("MON_MAXHP") + 1]) == hp, (egg[C("MON_MAXHP"):C("MON_MAXHP") + 2].hex(), hp))
    gx.w8("wPartyCount", 5)
    gx.w8("wPartySpecies", 0xFF, 5)

# a mother of 256+ whose egg species is below 256 (the row of dex 196 is patched to BULBASAUR): byte 26 = 0
regs, egg = make_egg(T3 & 0xFF, 1, DITTO, 0, dvs1=female, dvs2=(0x23, 0x45))
check("egg of $0103 whose egg species row names BULBASAUR: EGG in the list, struct species BULBASAUR, byte 26 = 0",
      gx.r8("wPartySpecies", 5) == EGG and egg[0] == BULBASAUR_ID and egg[HI] == 0, (gx.r8("wPartySpecies", 5), egg[0], egg[HI]))
gx.w8("wPartyCount", 5)
gx.w8("wPartySpecies", 0xFF, 5)
# a Kanto mother with a 256+ partner (the non-Ditto rule: slot 1 is the female)
regs, egg = make_egg(C("PIKACHU"), 0, T1 & 0xFF, 1, dvs1=female, dvs2=male)
check("a Kanto mother with a 256+ father: the egg is the Kanto one (byte 26 = 0)", egg[0] == C("PICHU") and egg[HI] == 0, (egg[0], egg[HI]))
gx.w8("wPartyCount", 5)
gx.w8("wPartySpecies", 0xFF, 5)

# ================================================================ hatching, for real
romb = gx.rom_path.read_bytes()


def icon_of(species):
    d = species - 0x3F if species >= 0x100 else None
    b, a = gx.sym["MonIconPointers"]
    o = b * 0x4000 + a - 0x4000 + (d - 1) * 3
    ib, ptr = romb[o], romb[o + 1] | romb[o + 2] << 8
    o = ib * 0x4000 + ptr - 0x4000
    return romb[o:o + 64]


class NamingHatch(H.Hatch):
    seen = None

    def type_name(self, name):
        gx.until(lambda: gx.hits["DisplayNamingScreen"] > 0, button=None, max_frames=300)
        gx.tick(40)
        self.seen = ([gx.screen_text(0, r) for r in range(18)], bytes(gx.mem(0x8000 + k) for k in range(64)))
        super().type_name(name)



B.clear_slots(gx)
regs, egg = make_egg(T1 & 0xFF, 1, DITTO, 0, dvs1=female, dvs2=(0x23, 0x45))
e_slot = 5
gx.w8("wPartyMon1", 1, e_slot * S + C("MON_HAPPINESS"))  # one cycle left
clear_dex(FIRST_NEW_DEX)
egg_before = pstruct(e_slot)
gx.w8("wPartyMon1HP", 0, e_slot * S + 1)
gx.pb.hook_deregister(bank_c, addr_c)  # (the Hatch helper hooks PlayCry itself and keeps the high byte too)
hatch = NamingHatch(gx)
gx.w8("wHappinessStepCount", 0x7F)
way = next(d for d in ("down", "right", "left", "up") if gx.step(d))
check("the hatch scene ran to its end (naming: NON)", hatch.run(("no",)), "the scene did not end")
settle()
hat = pstruct(e_slot)
check("hatched: the list holds the species' low byte, byte 26 stays 1, the party size is unchanged",
      party_word(e_slot) == T1 and gx.r8("wPartyCount") == 6 and hat[HI] == 1, (hex(party_word(e_slot)), hat[HI]))
check("hatched: the default nickname is the species name (GetMonName with the high byte)", nick(e_slot) == "ESSAI1", nick(e_slot))
check(f"hatched: Pokédex seen and owned for number {FIRST_NEW_DEX}", dex_bit("wPokedexOwned", FIRST_NEW_DEX) and dex_bit("wPokedexSeen", FIRST_NEW_DEX))
check("hatched: full HP, happiness 120, level 5, the DVs the egg carried",
      hat[C("MON_HP"):C("MON_HP") + 2] == hat[C("MON_MAXHP"):C("MON_MAXHP") + 2] and hat[C("MON_HAPPINESS")] == 120
      and hat[C("MON_DVS"):C("MON_DVS") + 2] == egg_before[C("MON_DVS"):C("MON_DVS") + 2], hat.hex())
check("hatched: the cry of the hatchling has its high byte", (T1 & 0xFF) in hatch.cries and hatch.cries_hi[hatch.cries.index(T1 & 0xFF)] == 1, (hatch.cries, hatch.cries_hi))

# the nickname question answered OUI: the naming screen shows the species' name and its icon, the name typed is kept
B.clear_slots(gx)
gx.w8("wPartyCount", 5)
gx.w8("wPartySpecies", 0xFF, 5)
regs, egg = make_egg(T1 & 0xFF, 1, DITTO, 0, dvs1=female, dvs2=(0x23, 0x45))
gx.w8("wPartyMon1", 1, 5 * S + C("MON_HAPPINESS"))
hatch.scenes = gx.hits["HatchOne"]
hatch.seen = None
gx.w8("wHappinessStepCount", 0x7F)
way = next(d for d in ("down", "right", "left", "up") if gx.step(d))
check("the hatch scene with a nickname ran to its end", hatch.run(("yes",), name="ZZ"), "the scene did not end")
settle()
rows, vram = hatch.seen
check("the naming screen of the hatchling shows its species' name (GetMonName with the high byte)", any("ESSAI1" in r for r in rows), rows[:4])
check("... and its icon (the test species', not RHYDON's) in the first sprite slot", vram == icon_of(T1), vram[:8].hex())
check("the typed nickname is kept, the species word too", nick(5) == "ZZ" and party_word(5) == T1, (nick(5), hex(party_word(5))))
gx.w8("wPartyCount", 5)
gx.w8("wPartySpecies", 0xFF, 5)

# ================================================================ an egg of a 256+ species through Bill's PC
B.clear_slots(gx)
gx.w8("wPartyCount", 5)
gx.w8("wPartySpecies", 0xFF, 5)
regs, egg = make_egg(T2 & 0xFF, 1, DITTO, 0, dvs1=female, dvs2=(0x23, 0x45))
gx.w8("wBoxCount", 0)
gx.w8("wBoxSpecies", 0xFF, 0)
egg_struct = pstruct(5)


def open_pc():
    gx.set_event("EVENT_GOT_BOX_LINK", True)
    gx.start_menu("PC")
    gx.until_called(M, None, max_frames=900)
    gx.tick(20)
    gx.press("a", after=30)
    gx.a_until(lambda: gx.on_screen("STOCKER"), 20, gap=40)
    gx.tick(20)


def list_of(entry):
    gx.menu_select(entry)
    gx.press("a", after=1)
    gx.until_called(M, None, max_frames=300)
    gx.tick(30)


def leave_to_pc_menu():
    for _ in range(6):
        if gx.on_screen("RELACHER") and gx.on_screen("SALUT") and not gx.on_screen("Niveau"):
            return True
        gx.press("b", after=40)
    return gx.on_screen("RELACHER")


def pick(index):
    gx.list_select(index)
    gx.press("a", after=1)
    gx.until_called(M, None, max_frames=300)
    gx.tick(20)
    gx.press("a", after=1)


def say():
    return " ".join(gx.screen_text(1, y, 18).strip() for y in range(13, 17)).strip()


open_pc()
list_of(1)
pick(5)
gx.until(lambda: gx.r8("wBoxCount") == 1, button="a", max_frames=1500)
gx.tick(200)
leave_to_pc_menu()
bs = bytes(gx.mem(gx.addr("wBoxMon1") + k) for k in range(BS))
check("STOCKER of an egg of 256+: EGG in the box list, the struct (byte 0 and 26) is the egg's, the name OEUF",
      gx.r8("wBoxSpecies", 0) == EGG and bs[HI] == 1 and bs[0] == T2 & 0xFF and gx.r8("wPartyCount") == 5, (gx.r8("wBoxSpecies", 0), bs.hex()))
list_of(2)
gx.list_select(0)
gx.press("a", after=1)
seen = []
for k in range(300):
    gx.tick()
    t = say()
    if t and t not in seen:
        seen.append(t)
    if any("relâche pas" in x for x in seen):
        break
    if k % 40 == 39:
        gx.press("a", after=0)
check("RELACHER refuses the egg", any("relâche pas" in x for x in seen) and gx.r8("wBoxCount") == 1, seen)
gx.tick(40)
gx.press("b", after=40)
leave_to_pc_menu()
list_of(0)
pick(0)
gx.until(lambda: gx.r8("wBoxCount") == 0, button="a", max_frames=1500)
gx.tick(200)
leave_to_pc_menu()
n = gx.r8("wPartyCount")
back = pstruct(n - 1)
check("RETIRER of the egg: EGG in the party list again, byte 26 = 1, the struct as it was (level, hatch counter, stats of its species)",
      n == 6 and gx.r8("wPartySpecies", n - 1) == EGG and back[HI] == 1 and back[0] == egg_struct[0]
      and back[C("MON_HAPPINESS")] == egg_struct[C("MON_HAPPINESS")] and back[C("MON_LEVEL")] == 5
      and back[C("MON_MAXHP"):C("MON_MAXHP") + 10] == egg_struct[C("MON_MAXHP"):C("MON_MAXHP") + 10], (back.hex(), egg_struct.hex()))
check("... its name", nick(n - 1) == "OEUF", nick(n - 1))
gx.press("b", after=40)
settle()

# ---------------------------------------------------------------- SAUVER and CONTINUE: byte 26 survives the save and the load
def blocks():
    rd = lambda a, b: bytes(gx.mem(x) for x in range(gx.addr(a), gx.addr(b)))
    return rd("wPartyDataStart", "wPartyDataEnd"), rd("wBoxDataStart", "wBoxDataEnd"), rd("wDayCareInUse", "wMainDataEnd")


before = blocks()
check("SAUVER writes the game", gx.save_game())
gx.reboot()
gx.boot_main_menu()
check("CONTINUE loads it", gx.continue_game())
after = blocks()
check("the party, the box and the Day Care block (byte 26 of every struct included) are byte for byte what was saved", after == before,
      [i for i in range(3) if after[i] != before[i]])

gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
