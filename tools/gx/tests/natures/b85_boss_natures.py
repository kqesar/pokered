"""B8.5: the hand-picked natures of the bosses (Lot 11.2: the nature field of their party records in
data/trainers/parties.asm, docs/trainers.md; docs/natures.md "Boss natures").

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
import trainer_tools as T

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
PARTIES = T.parse_parties((REPO / "data/trainers/parties.asm").read_text())
RECORDS = [(p["cls"], p["no"], [m["nature"] for m in p["mons"]], [m["species"] for m in p["mons"]])
           for p in PARTIES if "PARTY_NATURE" in p["flags"]]  # (class name, trainer no, [nature names], [species names])
check("table: records parsed", len(RECORDS) >= 50, len(RECORDS))
check("table: every nature is one of the 25", all(C(n) < 25 for r in RECORDS for n in r[2]))

BOSSES = {"RIVAL1", "RIVAL2", "RIVAL3", "BROCK", "MISTY", "LT_SURGE", "ERIKA", "KOGA", "SABRINA", "BLAINE", "GIOVANNI",
          "LORELEI", "BRUNO", "AGATHA", "LANCE", "JESSIE_JAMES", "YELLOW"}  # B10.3: 4 parties, trainer numbers 1-4; Yellow (docs/yellow.md): 1 party
by_key = {(r[0], r[1]): r for r in RECORDS}
boss_parties = [p for p in PARTIES if p["cls"] in BOSSES]
check("table: every party of the 16 boss classes (Jessie and James too) has a nature record, and the others none",
      all(("PARTY_NATURE" in p["flags"]) == (p["cls"] in BOSSES) for p in PARTIES), len(boss_parties))
check("table: one nature per Pokémon", all(len(r[2]) == len(r[3]) for r in RECORDS))

# ---------------------------------------------------------------- the ROM reads the table
NAT = C("MON_NATURE")
bad = []
for cls, no, natures, species in RECORDS:
    runs = []
    for _ in range(2):  # a second read is a rematch: the same natures
        gx.call("ReadTrainer", on_start=lambda: (gx.set_opponent_trainer(cls), gx.w8("wTrainerNo", no), gx.w8("wLinkState", 0)),
                on_return=lambda: gx.w8("wCurOpponent", 0))
        runs.append([(gx.r8("wEnemyPartySpecies", i), gx.struct33(i, "enemy"))
                     for i in range(gx.r8("wEnemyPartyCount"))])
    if runs[0] != runs[1]:
        bad.append((cls, no, "second read differs"))
    got = [r[1][NAT] & NAT_ONLY for r in runs[0]]
    slots_ok = all(r[1][NAT] >> 5 & 3 for r in runs[0])
    want = [MARK | C(n) for n in natures]
    sp = [gx.species[s] for s, _ in runs[0]]
    species = [gx.species[C(n) & 0xFF] for n in species]  # (the enemy list holds the low byte: a 256+ species of the debug Jessie / James party, 14a, reads as its clone)
    raw_ok = all(N.is_v5_struct(raw[:N.MON_BALL] + bytes([raw[N.MON_BALL] & N.BALL_MASK, 0]) + raw[N.MON_SPARE + 1:]) and  # (v6, docs/save-v6-plan.md: byte 26 is the species' high byte and byte 25's high nibble the moves' ninth bits: the debug Jessie / James party has a 256+ species and 9-bit moves)
                  raw[N.MON_EVS:N.MON_EVS + 6] == bytes(6) and (raw[27], raw[28]) == (0x98, 0x88)
                 for _, raw in runs[0])
    if got != want or sp != species or not raw_ok or not slots_ok:
        bad.append((cls, no, [hex(g) for g in got], [hex(w) for w in want], sp))
check(f"rom: ReadTrainer of the {len(RECORDS)} boss parties gives the table's natures (marker, 0 EVs, fixed DVs), twice", not bad, bad[:3])

# ---------------------------------------------------------------- FindBossNature
# Since 11.2 the nature is a field of the party record: ReadTrainer stages it in wTrainerMonNature (bit 7 set = present)
# and FindBossNature hands it to WriteNewMonNature; ReadTrainer clears it when the party is done.
CARRY = 0x10


def probe(staged):
    regs = gx.call("FindBossNature", on_start=lambda: gx.w8("wTrainerMonNature", staged),
                   on_return=lambda: gx.w8("wTrainerMonNature", 0))
    return regs["A"], bool(regs["F"] & CARRY)


check("lookup: a staged nature 0x80 | 13 -> 13, carry set", probe(0x80 | 13) == (13, True), probe(0x80 | 13))
check("lookup: a staged nature with an ability slot (0x80 | 0x20 | 5) -> the byte without the flag",
      probe(0x80 | 0x20 | 5) == (0x20 | 5, True), probe(0x80 | 0x20 | 5))
check("lookup: nothing staged -> carry clear (the hash applies)", probe(0)[1] is False)
gx.call("ReadTrainer", on_start=lambda: (gx.set_opponent_trainer("BROCK"), gx.w8("wTrainerNo", 2), gx.w8("wLinkState", 0)),
        on_return=lambda: gx.w8("wCurOpponent", 0))
check("lookup: nothing is left staged after ReadTrainer", gx.r8("wTrainerMonNature") == 0 and gx.r8("wTrainerMonItem") == 0,
      (gx.r8("wTrainerMonNature"), gx.r8("wTrainerMonItem")))
gx.call("ReadTrainer", on_start=lambda: (gx.set_opponent_trainer("RIVAL3"), gx.w8("wTrainerNo", C("MIRROR_TRAINER_NO")), gx.w8("wLinkState", 0)),
        on_return=lambda: gx.w8("wCurOpponent", 0))
check("generated trainers: no nature record (the hash)", gx.r8("wTrainerMonNature") == 0)

# ---------------------------------------------------------------- non-boss trainers keep the hash
OTHERS = [("YOUNGSTER", 1), ("YOUNGSTER", 3), ("BUG_CATCHER", 2), ("LASS", 3), ("HIKER", 2), ("ROCKET", 1), ("SCIENTIST", 1),
          ("JR_TRAINER_M", 2), ("COOLTRAINER_M", 1), ("PSYCHIC_TR", 1), ("CHANNELER", 3)]
bad = []
for cls, no in OTHERS:
    gx.call("ReadTrainer", on_start=lambda: (gx.set_opponent_trainer(cls), gx.w8("wTrainerNo", no), gx.w8("wLinkState", 0)),
            on_return=lambda: gx.w8("wCurOpponent", 0))
    for slot in range(gx.r8("wEnemyPartyCount")):
        want = N.trainer_nature(C(cls), no, gx.r8("wEnemyPartySpecies", slot), slot)
        if gx.nature_byte(slot, "enemy") & NAT_ONLY != MARK | want or not gx.nature_byte(slot, "enemy") >> 5 & 3:
            bad.append((cls, no, slot))
check("others: non-boss trainers keep TrainerNatureHash", not bad, bad[:3])

# ---------------------------------------------------------------- a boss mon in battle
gx.call("ReadTrainer", on_start=lambda: (gx.set_opponent_trainer("LANCE"), gx.w8("wTrainerNo", 2), gx.w8("wLinkState", 0)),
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
