"""B7.3: the save version 4 layout, read from the build (no emulator, both ROMs): the struct fields and their
offsets, the sizes of the box (33) and party (44) structs, the WRAM labels, where the nature byte of the enemy battle mon
sits, and the SRAM addresses that must not move (the main data, the extension block, the PC boxes), so that the
only change of the file is the content of the structs (docs/natures.md). Since B9.3 (save v5, b93_layout.py) the version is 5
and bytes 24-26 are the item, the ball and the 1-byte *Reserved."""
import re
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import REPO

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def read_sym(path):
    syms = {}
    for line in open(path):
        m = re.match(r"([0-9a-f]+):([0-9a-f]+) (\S+)", line)
        if m:
            syms[m[3]] = (int(m[1], 16), int(m[2], 16))
    return syms


def const(path, name):
    for line in (REPO / path).read_text().splitlines():
        m = re.match(rf"DEF {name}\s+EQU\s+(\S+)", line)
        if m:
            return int(m[1].lstrip("$"), 16) if m[1].startswith("$") else int(m[1])


check("GX_SAVE_VERSION is 7 (6 until Lot 15d, 5 until Lot 11.1, 4 until B9.3)", const("constants/ram_constants.asm", "GX_SAVE_VERSION") == 7)
key = const("constants/ram_constants.asm", "GX_V4_CHECKSUM_KEY")
check("GX_V4_CHECKSUM_KEY is nonzero (an old build then reads a wrong checksum)", key not in (None, 0), key)

for rom in ("pokered", "pokered_debug"):
    sym = read_sym(REPO / f"{rom}.sym")
    A = lambda n: sym[n][1]
    B = lambda n: sym[n][0]
    base = "wPartyMon1"
    off = {n: A(base + n) - A(base) for n in ("Species", "HP", "Happiness", "Moves", "OTID", "Exp", "HPEV", "AttackEV", "DefenseEV", "SpeedEV",
                                                 "SpAtkEV", "SpDefEV", "Nature", "Item", "Reserved", "DVs", "PP", "Level", "MaxHP")}
    check(f"{rom}: the party struct fields (EVs at 17-22, nature 23, bytes 24-26 (v5: item, ball, reserved), DVs 27, PP 29, level 33, stats 34)",
          [off[n] for n in ("HPEV", "AttackEV", "DefenseEV", "SpeedEV", "SpAtkEV", "SpDefEV", "Nature", "Item", "Reserved", "DVs", "PP", "Level", "MaxHP")]
          == [17, 18, 19, 20, 21, 22, 23, 24, 26, 27, 29, 33, 34], off)
    check(f"{rom}: the fields before the EVs did not move (species 0, HP 1, happiness 7, moves 8, OT ID 12, exp 14)",
          [off[n] for n in ("Species", "HP", "Happiness", "Moves", "OTID", "Exp")] == [0, 1, 7, 8, 12, 14])
    check(f"{rom}: the box struct is 33 bytes and the party struct 44 (wPartyMon2 - wPartyMon1, wBoxMon2 - wBoxMon1)",
          A("wPartyMon2") - A("wPartyMon1") == 44 and A("wBoxMon2") - A("wBoxMon1") == 33,
          (A("wPartyMon2") - A("wPartyMon1"), A("wBoxMon2") - A("wBoxMon1")))
    check(f"{rom}: wEnemyMonNature is inside wMiscBattleData (cleared at battle start), after wLoadedMonSpDef and before the Bide union",
          A("wMiscBattleData") <= A("wEnemyMonNature") < A("wMiscBattleDataEnd") and A("wEnemyMonNature") == A("wLoadedMonSpDef") + 2,
          (hex(A("wMiscBattleData")), hex(A("wEnemyMonNature")), hex(A("wLoadedMonSpDef"))))
    check(f"{rom}: the main data is where it was (sGameData $a598, checksum $b52f, bank 1) and the extension block after it",
          A("sGameData") == 0xA598 and A("sMainDataCheckSum") == 0xB52F and A("sGameDataEnd") == 0xB52F and B("sGameData") == 1
          and A("sGXExtPlay") == 0xB530 and A("sGXExtSaved") == 0xB530 + 128 and A("sGXExtChecksum") == 0xB530 + 256,
          f"${A('sGameData'):04x} ${A('sMainDataCheckSum'):04x}")
    check(f"{rom}: the PC boxes and the Hall of Fame did not move",
          A("sHallOfFame") == 0xA598 and B("sHallOfFame") == 0 and A("sBox1") == 0xA000 and B("sBox1") == 2 and B("sBox7") == 3
          and A("sBox2") - A("sBox1") == 0x462 and A("sBank2AllBoxesChecksum") == 0xBA4C,
          (hex(A("sBox2") - A("sBox1")), hex(A("sBank2AllBoxesChecksum"))))
    check(f"{rom}: the party save is (count, 7, 6 x 44, OT, nicknames) as before: 404",
          A("wPartyDataEnd") - A("wPartyDataStart") == 404, A("wPartyDataEnd") - A("wPartyDataStart"))
    check(f"{rom}: the current box save is 1122 bytes as before", A("wBoxDataEnd") - A("wBoxDataStart") == 1122, A("wBoxDataEnd") - A("wBoxDataStart"))
    for r in ("MigrateToV4", "ConvertBoxMon", "IsV5BoxMon", "MigrateToV5", "ConvertDayCare2Play", "FinishMigration", "CheckMainChecksum", "SealMainChecksum",
              "GainEVs", "AddVitaminEVs", "PickEnemyMonDVsAndNature", "WriteNewMonNature", "WriteEnemyMonNature", "CeilSqrt16"):
        check(f"{rom}: {r} exists", r in sym)
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
