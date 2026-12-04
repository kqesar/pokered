"""B8.5: the hand-picked natures of the bosses (data/trainers/boss_natures.asm, docs/natures.md "Boss natures").

  table     every party of the 8 gym leaders, the Elite Four, the rival (3 classes), Giovanni and Jessie and James (B10.3) in
            data/trainers/parties.asm has a record (class, trainer number); the species noted at the end of a
            record are the party's, in order; no record for anything else; the natures are real ones.
  rom       ReadTrainer of each record: the nature of every Pokémon in the enemy struct is the table's, with the
            v4 marker, 0 EVs and the fixed trainer DVs; the same at a second read (a rematch).
  lookup    FindBossNature: a class that is in the table with another trainer number, and a party slot, answer
            "not found" (carry clear) or the right byte.
  others    a non-boss trainer (and a class that has records, with a number that has none) keeps
            TrainerNatureHash, as in B7.3.
  battle    a boss Pokémon sent out: wEnemyMonNature is the table's byte, and its stats take it.
Since B9.3 the nature byte also holds the ability slot (bits 5-6, docs/save-v5.md): the natures are compared with
the slot masked (NAT_ONLY), and every trainer Pokémon has a slot (1-3)."""
import re
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO
import nature_tools as N

gx = GX("b85_boss_natures", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


MARK = 0x80
NAT_ONLY = 0x9F  # the marker and the nature, without the ability slot (bits 5-6)
BOSS_FILE = (REPO / "data/trainers/boss_natures.asm").read_text()
RECORDS = []  # (class name, trainer no, [nature names], [species names])
for m in re.finditer(r"^\tboss_natures (\w+), (\d+), ([A-Z, ]+?) ; ([A-Z_, ]+)$", BOSS_FILE, re.M):
    RECORDS.append((m.group(1), int(m.group(2)), [s.strip() for s in m.group(3).split(",")],
                    [s.strip() for s in m.group(4).split(",")]))
check("table: records parsed", len(RECORDS) >= 50, len(RECORDS))
check("table: every nature is one of the 25", all(C(n) < 25 for r in RECORDS for n in r[2]))


def party_species(data_label):
    """The parties of data/trainers/parties.asm under a label: a list of species-name lists."""
    text = (REPO / "data/trainers/parties.asm").read_text().split(data_label + ":")[1]
    parties = []
    for line in text.split("\n"):
        line = line.strip()
        if re.match(r"^[A-Za-z0-9]+Data:", line):
            break
        if not line.startswith("db "):
            continue
        parts = [p.strip() for p in line[3:].split(";")[0].split(",")]
        if parts[0] == "$FF":
            parties.append(parts[2:-1:2])
        else:
            parties.append(parts[1:-1])
    return parties


BOSSES = [("Rival1", "RIVAL1"), ("Rival2", "RIVAL2"), ("Rival3", "RIVAL3"), ("Brock", "BROCK"), ("Misty", "MISTY"),
          ("LtSurge", "LT_SURGE"), ("Erika", "ERIKA"), ("Koga", "KOGA"), ("Sabrina", "SABRINA"), ("Blaine", "BLAINE"),
          ("Giovanni", "GIOVANNI"), ("Lorelei", "LORELEI"), ("Bruno", "BRUNO"), ("Agatha", "AGATHA"), ("Lance", "LANCE"),
          ("JessieJames", "JESSIE_JAMES")]  # B10.3: 4 parties, trainer numbers 1-4
by_key = {(r[0], r[1]): r for r in RECORDS}
missing, wrong = [], []
total = 0
for label, cls in BOSSES:
    for no, species in enumerate(party_species(label + "Data"), 1):
        total += 1
        rec = by_key.get((cls, no))
        if not rec:
            missing.append((cls, no))
        elif rec[3] != species or len(rec[2]) != len(species):
            wrong.append((cls, no, rec[3], species))
check("table: every party of the 16 boss classes (Jessie and James too) has a record", not missing, missing)
check("table: the species noted in each record are the party's, one nature each", not wrong, wrong[:3])
check("table: no record for another class or a missing party", len(RECORDS) == total, (len(RECORDS), total))

# ---------------------------------------------------------------- the ROM reads the table
NAT = C("MON_NATURE")
bad = []
for cls, no, natures, species in RECORDS:
    runs = []
    for _ in range(2):  # a second read is a rematch: the same natures
        gx.call("ReadTrainer", on_start=lambda: (gx.w8("wCurOpponent", C("OPP_" + cls)), gx.w8("wTrainerNo", no), gx.w8("wLinkState", 0)),
                on_return=lambda: gx.w8("wCurOpponent", 0))
        runs.append([(gx.r8("wEnemyPartySpecies", i), gx.struct33(i, "enemy"))
                     for i in range(gx.r8("wEnemyPartyCount"))])
    if runs[0] != runs[1]:
        bad.append((cls, no, "second read differs"))
    got = [r[1][NAT] & NAT_ONLY for r in runs[0]]
    slots_ok = all(r[1][NAT] >> 5 & 3 for r in runs[0])
    want = [MARK | C(n) for n in natures]
    sp = [gx.species[s] for s, _ in runs[0]]
    raw_ok = all(N.is_v5_struct(raw) and raw[N.MON_EVS:N.MON_EVS + 6] == bytes(6) and (raw[27], raw[28]) == (0x98, 0x88)
                 for _, raw in runs[0])
    if got != want or sp != species or not raw_ok or not slots_ok:
        bad.append((cls, no, [hex(g) for g in got], [hex(w) for w in want], sp))
check(f"rom: ReadTrainer of the {len(RECORDS)} boss parties gives the table's natures (marker, 0 EVs, fixed DVs), twice", not bad, bad[:3])

# ---------------------------------------------------------------- FindBossNature
CARRY = 0x10


def probe(cls, no, slot):
    """FindBossNature for (class, trainer no, party slot): (a, carry)."""
    def start():
        gx.w8("wCurOpponent", C("OPP_" + cls))
        gx.w8("wTrainerNo", no)
        gx.w8("hNewPartyLength", slot + 1)
    regs = gx.call("FindBossNature", on_start=start, on_return=lambda: gx.w8("wCurOpponent", 0))
    return regs["A"], bool(regs["F"] & CARRY)


b2 = by_key[("BROCK", 2)]
check("lookup: BROCK 2, slot 4 -> the record's byte, carry set",
      probe("BROCK", 2, 4) == (C(b2[2][4]), True), probe("BROCK", 2, 4))
check("lookup: BROCK 2, slot 0 (the first record byte)", probe("BROCK", 2, 0) == (C(b2[2][0]), True))
check("lookup: LANCE 2, slot 5 (the last of a gym-style table)", probe("LANCE", 2, 5) == (C(by_key[("LANCE", 2)][2][5]), True))
last = RECORDS[-1]  # the last record of the table: the end marker must not hide it
check(f"lookup: the last record of the table ({last[0]} {last[1]}, its last slot)",
      probe(last[0], last[1], len(last[2]) - 1) == (C(last[2][-1]), True), (last[0], last[1], probe(last[0], last[1], len(last[2]) - 1)))
check("lookup: BROCK 3 (the class has records, this number none) -> carry clear", probe("BROCK", 3, 0)[1] is False)
check("lookup: a class without a record (YOUNGSTER 1) -> carry clear", probe("YOUNGSTER", 1, 0)[1] is False)
check("lookup: trainer number 0xF0 (the generated trainers) -> carry clear", probe("RIVAL3", 0xF0, 0)[1] is False)

# ---------------------------------------------------------------- non-boss trainers keep the hash
OTHERS = [("YOUNGSTER", 1), ("YOUNGSTER", 3), ("BUG_CATCHER", 2), ("LASS", 3), ("HIKER", 2), ("ROCKET", 1), ("SCIENTIST", 1),
          ("JR_TRAINER_M", 2), ("COOLTRAINER_M", 1), ("PSYCHIC_TR", 1), ("CHANNELER", 3)]
bad = []
for cls, no in OTHERS:
    gx.call("ReadTrainer", on_start=lambda: (gx.w8("wCurOpponent", C("OPP_" + cls)), gx.w8("wTrainerNo", no), gx.w8("wLinkState", 0)),
            on_return=lambda: gx.w8("wCurOpponent", 0))
    for slot in range(gx.r8("wEnemyPartyCount")):
        want = N.trainer_nature(C(cls), no, gx.r8("wEnemyPartySpecies", slot), slot)
        if gx.nature_byte(slot, "enemy") & NAT_ONLY != MARK | want or not gx.nature_byte(slot, "enemy") >> 5 & 3:
            bad.append((cls, no, slot))
check("others: non-boss trainers keep TrainerNatureHash", not bad, bad[:3])

# ---------------------------------------------------------------- a boss mon in battle
gx.call("ReadTrainer", on_start=lambda: (gx.w8("wCurOpponent", C("OPP_LANCE")), gx.w8("wTrainerNo", 2), gx.w8("wLinkState", 0)),
        on_return=lambda: gx.w8("wCurOpponent", 0))
lance2 = by_key[("LANCE", 2)]
want = MARK | C(lance2[2][5])  # DRAGONITE
check("battle: LANCE 2's last Pokémon is DRAGONITE with its table nature", gx.r8("wEnemyPartySpecies", 5) == C("DRAGONITE")
      and gx.nature_byte(5, "enemy") & NAT_ONLY == want, hex(gx.nature_byte(5, "enemy")))
gx.w8("wIsInBattle", 2)
gx.w8("wWhichPokemon", 5)
gx.w8("wEnemyMonSpecies2", C("DRAGONITE"))
gx.w8("wEnemyBattleStatus3", 0)
gx.w8("wCurEnemyLevel", gx.r8("wEnemyMon1Level", 5 * 44))
gx.call("LoadEnemyMonData", on_return=lambda: [gx.w8(n, 0) for n in ("wIsInBattle", "wCurOpponent")])
check("battle: wEnemyMonNature = the party struct's byte (the table's nature, its slot)",
      gx.r8("wEnemyMonNature") == gx.nature_byte(5, "enemy") and gx.r8("wEnemyMonNature") & NAT_ONLY == want, hex(gx.r8("wEnemyMonNature")))
# Adamant: +Attack, -Special Attack: its Attack is 10 % above the neutral value of the same struct
# (the party struct holds the stats of ReadTrainer, computed with the same nature)
neutral = N.apply_nature(500, want, 0), N.apply_nature(500, want, 3)
check("battle: the table's ADAMANT raises the Attack, lowers the Special Attack", neutral == (550, 450), neutral)

gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
