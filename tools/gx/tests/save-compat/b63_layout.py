"""B6.3: where the GX extension block lives in SRAM, read from the build (no emulator).

The block is `SECTION "GX Save Data", SRAM`: bank 1, right after the main checksum of the
game ($b530), GX_EXT_SIZE (128) bytes of play copy, 128 bytes of saved copy, 1 checksum
byte. Nothing the game of Batch 5 and before saved moves: the main save area, the Hall of
Fame, the sprite buffers and the PC boxes keep their addresses, and the new bytes are
all in space the old layout left unused (so a save of an older build still loads)."""
import re, sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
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


def const(name):
    for line in (REPO / "constants/ram_constants.asm").read_text().splitlines():
        m = re.match(rf"DEF {name}\s+EQU\s+(\S+)", line)
        if m:
            return int(m[1])


for rom in ("pokered", "pokered_debug"):
    sym = read_sym(REPO / f"{rom}.sym")
    A = lambda n: sym[n][1]
    B = lambda n: sym[n][0]
    size = const("GX_EXT_SIZE")
    check(f"{rom}: GX_EXT_SIZE is 128, GX_SAVE_VERSION is 7 (3: the block; 4: EVs and natures; 5: B9.3; 6: Lot 11.1; 7: Lot 15d)", size == 128 and const("GX_SAVE_VERSION") == 7,
          (size, const("GX_SAVE_VERSION")))
    check(f"{rom}: the main data is where it was (sGameData $a598, checksum $b52f, bank 1)",
          A("sGameData") == 0xA598 and A("sMainDataCheckSum") == 0xB52F and A("sGameDataEnd") == 0xB52F
          and B("sGameData") == 1 and B("sMainDataCheckSum") == 1,
          f"${A('sGameData'):04x} ${A('sMainDataCheckSum'):04x}")
    check(f"{rom}: the play copy is at $b530 in bank 1, right after the main checksum",
          A("sGXExtPlay") == 0xB530 == A("sMainDataCheckSum") + 1 and B("sGXExtPlay") == 1,
          f"{B('sGXExtPlay')}:${A('sGXExtPlay'):04x}")
    check(f"{rom}: saved copy right after the play copy, checksum right after the saved copy",
          A("sGXExtSaved") == A("sGXExtPlay") + size and A("sGXExtChecksum") == A("sGXExtSaved") + size
          and B("sGXExtSaved") == B("sGXExtChecksum") == 1,
          f"${A('sGXExtSaved'):04x} ${A('sGXExtChecksum'):04x}")
    end = A("sGXExtChecksum") + 1
    check(f"{rom}: 257 bytes in all, inside the bank (ends at ${end:04x} <= $c000)",
          end - A("sGXExtPlay") == 2 * size + 1 and end <= 0xC000, end - A("sGXExtPlay"))
    # the fields of one copy: the 56 bytes of a Day Care slot in the order of wDayCare*, then 3 bytes
    fields = ["sGXDayCare2InUse", "sGXDayCare2MonName", "sGXDayCare2MonOT", "sGXDayCare2Mon",
              "sGXBreedFlags", "sGXStepsToEgg", "sGXCompatibility", "sGXDexOwnedExt", "sGXDexSeenExt", "sGXExtReserved"]
    offs = [A(f) - A("sGXExtPlay") for f in fields]
    check(f"{rom}: fields 1 + 11 + 11 + 33 (day care slot), flags, steps, compatibility, the dex flags 201-296 (12 + 12, 11.4 e), then the reserved bytes",
          offs == [0, 1, 12, 23, 56, 57, 58, 59, 71, 83], offs)
    check(f"{rom}: the day care slot has the layout of wDayCare*",
          [A("wDayCareMonName") - A("wDayCareInUse"), A("wDayCareMonOT") - A("wDayCareInUse"),
           A("wDayCareMon") - A("wDayCareInUse")] == offs[1:4]
          and A("wDayCareMon") + 33 - A("wDayCareInUse") == 56,
          [A("wDayCareMonName") - A("wDayCareInUse"), A("wDayCareMonOT") - A("wDayCareInUse"),
           A("wDayCareMon") - A("wDayCareInUse")])
    check(f"{rom}: 45 reserved bytes (69 before the dex flags took 24)", size - offs[-1] == 45, size - offs[-1])
    check(f"{rom}: the SRAM bank 0, 2 and 3 symbols did not move",
          A("sSpriteBuffer0") == 0xA000 and A("sHallOfFame") == 0xA598 and B("sHallOfFame") == 0
          and A("sBox1") == 0xA000 and B("sBox1") == 2 and A("sBank2AllBoxesChecksum") == 0xBA4C
          and A("sBank3AllBoxesChecksum") == 0xBA4C and B("sBank3AllBoxesChecksum") == 3,
          f"{B('sBox1')}:${A('sBox1'):04x}")
    for r in ("SaveGXExtData", "LoadGXExtData", "ResetGXExtData", "ClearGXExtPlay"):
        check(f"{rom}: {r} exists", r in sym)
    # the flags
    consts = re.findall(r"^\tconst (BIT_BREED_\w+)", (REPO / "constants/ram_constants.asm").read_text(), re.M)
    check(f"{rom}: the flag bits (egg ready, compatible, old woman met; B7.7: the stone held by slot 1 / 2, given) are 0-5 in this order",
          consts == ["BIT_BREED_EGG_READY", "BIT_BREED_COMPATIBLE", "BIT_BREED_WOMAN_MET", "BIT_BREED_EVERSTONE_SLOT1",
                     "BIT_BREED_EVERSTONE_SLOT2", "BIT_BREED_EVERSTONE_GIVEN"], consts)

print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
