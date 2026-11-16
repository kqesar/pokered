"""B5.5 saved data: the format version, the step phase, and the migration of a save
made before Batch 5.

An "old" save is crafted with the new ROM: version byte 0, the happiness byte of every
mon (party, current box, day care, 4 SRAM boxes, one of them full and one with an
invalid count) holding the species' catch rate as the old games wrote it. It is saved
with the game's own SaveGameData, the emulator is stopped (cartridge RAM kept), and a
second run continues it: every happiness must be 70, the version 1, the SRAM boxes
checksums valid, nothing else in the boxes changed, a box with an invalid count left
alone. A third run checks that a version 1 save is not migrated again and that the
values, the step counter and the phase bit survive a save."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import happiness_tools as H

check, verdict = H.checker()
NAME = "h6_save_migration"
SPECIES = ["RATTATA", "SNORLAX", "MEWTWO", "PIDGEY", "CHANSEY", "ZUBAT", "GYARADOS", "MEW", "ABRA", "EEVEE"]
VERSION_MASK = 0x7F


def need(gx, cond, what):
    if not cond:
        gx.snap("fail")
        raise SystemExit(f"FAIL {what}")


def craft_box(gx, species):
    """Write a PC box (count, species, structs with the catch rate as happiness) to
    the current box area of the WRAM; `species` may hold up to 20 names."""
    n = len(species)
    gx.w8("wBoxCount", n)
    for i in range(21):
        gx.w8("wBoxSpecies", 0xFF, i)
    for i, name in enumerate(species):
        gx.w8("wBoxSpecies", gx.const(name), i)
        base = gx.addr("wBoxMon1") + i * H.BOX_STRUCT
        for k in range(H.BOX_STRUCT):
            gx.set_mem(base + k, gx.mem(gx.addr("wPartyMon1") + k))    # a real struct (first party mon)
        gx.set_mem(base, gx.const(name))
        gx.set_mem(base + 3, 0x30 + i)                                  # a mark to see the struct move
        gx.set_mem(base + 7, H.catch_rate(name))                        # what the old games wrote


# ================================================================ session 1: an old save
gx = GX(NAME)
gx.boot_debug()
gx.encounters = False
C = gx.const
work = gx.work
check("a new game starts at version 1, step count 0",
      gx.r8("wGXSaveVersion") == 1 and gx.r8("wHappinessStepCount") == 0, (gx.r8("wGXSaveVersion"), gx.r8("wHappinessStepCount")))
check("the new bytes sit in the saved main data, before the play time",
      gx.addr("wMainDataStart") <= gx.addr("wGXSaveVersion") < gx.addr("wHappinessStepCount") < gx.addr("wPlayTimeHours") < gx.addr("wMainDataEnd"))
check("7 bytes: version, step count, 5 reserved", gx.addr("wPlayTimeHours") - gx.addr("wGXSaveVersion") == 7)
check("wOverworldFpsFlags and its 5 spare bytes untouched",
      gx.addr("wStatusFlags1") - gx.addr("wOverworldFpsFlags") == 6)

# party: the catch rate of each species
party = []
for i in range(gx.r8("wPartyCount")):
    name = gx.species[gx.r8("wPartySpecies", i)]
    party.append(name)
    H.set_happy(gx, i, H.catch_rate(name))
print("party", party, H.all_happy(gx))
check("the crafted party has no 70 (every value is a catch rate)", 70 not in H.all_happy(gx), H.all_happy(gx))

# the PC: boxes 2, 7, 8 (empty), 9 (invalid count) and 12 (full), then the current box 1
size = gx.addr("wBoxDataEnd") - gx.addr("wBoxDataStart")
gx.w8("wCurrentBoxNum", 0x80)
boxes = {2: SPECIES[:3], 7: SPECIES[3:8], 8: [], 12 - 1: [SPECIES[i % len(SPECIES)] for i in range(20)]}
for n, names in boxes.items():
    craft_box(gx, names)
    bank, addr = H.sram_box_address(gx, n)
    gx.call("CopyBoxToOrFromSRAM", {"HL": gx.addr("wBoxDataStart"), "D": addr >> 8, "E": addr & 0xFF, "B": bank})
craft_box(gx, SPECIES[:2])
gx.w8("wBoxCount", 0xFF)                           # an invalid count: the migration leaves the box alone
bank, addr = H.sram_box_address(gx, 9)
gx.call("CopyBoxToOrFromSRAM", {"HL": gx.addr("wBoxDataStart"), "D": addr >> 8, "E": addr & 0xFF, "B": bank})
craft_box(gx, ["PIDGEY", "ABRA", "GYARADOS", "MEW"])                       # the current box
check("the SRAM checksums are valid after crafting", H.sram_checksums_ok(gx))
before = {n: H.read_sram_box(gx, n) for n in range(12)}

# the day care mon
gx.w8("wDayCareInUse", 1)
for k in range(H.BOX_STRUCT):
    gx.set_mem(gx.addr("wDayCareMon") + k, gx.mem(gx.addr("wPartyMon1") + H.PARTY_STRUCT + k))
gx.w8("wDayCareMonHappiness", H.catch_rate(gx.species[gx.r8("wDayCareMon")]))
check("the crafted day care mon has a catch rate", gx.r8("wDayCareMonHappiness") not in (70, 0), gx.r8("wDayCareMonHappiness"))

gx.w8("wGXSaveVersion", 0)                        # what a save from before batch 5 holds
gx.w8("wHappinessStepCount", 0)
gx.call("SaveGameData")
H.quit_with_save(gx)
print("old save written")

# ================================================================ session 2: the migration
gx = GX(NAME, workdir=work)
ok = H.continue_game(gx)
need(gx, ok, "continue did not reach the map")
check("the file loads (checksum good)", gx.r8("wSaveFileStatus") == 2, gx.r8("wSaveFileStatus"))
check("version 0 became 1", gx.r8("wGXSaveVersion") & VERSION_MASK == 1, gx.r8("wGXSaveVersion"))
check("the party is back (6 mons)", gx.r8("wPartyCount") == 6, gx.r8("wPartyCount"))
check("party: every mon at 70 (was a catch rate)", H.all_happy(gx) == [70] * 6, H.all_happy(gx))
check("current box: 4 mons, all at 70", gx.r8("wBoxCount") == 4 and all(
    gx.r8("wBoxMon1Happiness", i * H.BOX_STRUCT) == 70 for i in range(4)),
    [gx.r8("wBoxMon1Happiness", i * H.BOX_STRUCT) for i in range(4)])
check("current box: the other bytes untouched",
      [gx.r8("wBoxMon1", i * H.BOX_STRUCT + 3) for i in range(4)] == [0x30, 0x31, 0x32, 0x33], "marks")
check("day care mon at 70", gx.r8("wDayCareMonHappiness") == 70, gx.r8("wDayCareMonHappiness"))

hbyte = gx.addr("wBoxMon1Happiness") - gx.addr("wBoxDataStart")
mons = gx.addr("wBoxMon1") - gx.addr("wBoxDataStart")
for n in range(12):
    img = H.read_sram_box(gx, n)
    want = list(before[n])
    count = want[0]
    if count <= 20:
        for i in range(count):
            want[mons + i * H.BOX_STRUCT + 7] = 70
    check(f"SRAM box {n + 1}: count {count if count <= 20 else 'invalid'}: happiness 70, nothing else changed",
          img == want, f"{sum(a != b for a, b in zip(img, want))} bytes differ")
check("SRAM box checksums valid again", H.sram_checksums_ok(gx))
check("the invalid box (10) still reads 255 mons", H.read_sram_box(gx, 9)[0] == 0xFF)

# the version 1 save: values change, the step counter and the phase are saved
H.set_happy(gx, 0, 200)
H.set_happy(gx, 5, 3)
gx.w8("wBoxMon1Happiness", 9, 0)
gx.w8("wHappinessStepCount", 77)
gx.w8("wGXSaveVersion", 1 | 0x80)
gx.call("SaveGameData")
H.quit_with_save(gx)

# ================================================================ session 3: version 1 is left alone
gx = GX(NAME, workdir=work)
ok = H.continue_game(gx)
need(gx, ok, "continue (3) did not reach the map")
check("version 1 kept, phase bit kept", gx.r8("wGXSaveVersion") == 0x81, hex(gx.r8("wGXSaveVersion")))
check("step counter kept", gx.r8("wHappinessStepCount") == 77, gx.r8("wHappinessStepCount"))
check("not migrated again: 200 and 3 survive", H.happy(gx, 0) == 200 and H.happy(gx, 5) == 3 and gx.r8("wBoxMon1Happiness") == 9,
      (H.all_happy(gx), gx.r8("wBoxMon1Happiness")))
check("the other party mons at 70", [H.happy(gx, i) for i in (1, 2, 3, 4)] == [70] * 4, H.all_happy(gx))

# a version 1 save keeps counting: +1 at the 512th step
gx.w8("wHappinessStepCount", 254)
gx.w8("wGXSaveVersion", 1 | 0x80)
for _ in range(2):
    gx.call("HappinessStep")
check("a loaded save still counts steps (phase 1 -> +1)", gx.r8("wGXSaveVersion") == 1 and H.happy(gx, 0) == 201,
      (hex(gx.r8("wGXSaveVersion")), H.happy(gx, 0)))
gx.close()
verdict()
