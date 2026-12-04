"""B5: a save made before Batch 5 keeps loading and playing (the one old-save test).

fixtures/b54ff977.sav was written by the RELEASE build of commit b54ff977 (the last
one before Batch 5: English only, no happiness, no clock), with a 6-mon party
(nicknames, a traded OT, custom moves, a hurt and poisoned mon), a 3-mon box, bag, PC
items, TM case, money, 2 badges, options, event flags and a spot on Route 1.
fixtures/b54ff977.json holds the values read with the OLD .sym (make_old_save.py
rebuilds both; this test needs no old ROM).

The CURRENT release ROM then:
1. the file itself: the 12 bytes Batch 5 took in wMainData (5 after wOverworldFpsFlags
   for the clock, 7 before wPlayTimeHours for the save version, the happiness step
   counter and the time of day) are 0 in it;
2. CONTINUE asks the time exactly once (InitClock, before the map runs), answered
   Thursday 15:45; the save is migrated (every mon's happiness 70, wGXSaveVersion
   raised) and written back at once: the file then differs from the old one only by
   the clock, the version, the happiness bytes and what a running game changes;
3. every saved region is compared with the JSON, a step, START > SAVE;
4. that save is reloaded (cartridge RAM and clock) in a fresh emulator: CONTINUE does
   not ask the time again, the time went on from Thursday 15:45, and everything is
   compared again.
Since Batch 7 (save version 4) the structs are converted (stat exp -> EVs and a nature, b73_v4_migration.py is the
dedicated test) and the main checksum is the keyed one. Since B6.3 (save version 3) the file also gets the GX extension block, empty with its checksum
(the 257 bytes at $b530 of bank 1 are 0 in the old file; b63_v3_migration.py is the dedicated test).
Only the debug ROM is left out: it always starts a new debug game and has no CONTINUE.

How the comparison is loose, on purpose:
- struct byte MON_HAPPINESS of every party / box mon is skipped: it held the catch
  rate before Batch 5 and is asserted to be 70 instead;
- play time: hours and minutes may only grow (the clock runs while the test plays);
- pokedex and event flags: every old bit must still be set (later builds may add bits).
Nicknames are compared byte for byte too: every nickname of this fixture is a custom one, so
the save version 2 rename (b5_nick_rename.py) leaves them alone.
Everything else (names, species, levels, moves, HP, DVs, exp, items, money, badges,
options, box, map, coordinates) must be byte for byte the same."""
import json
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import nature_tools as N
import save_tools as S

FIX = pathlib.Path(__file__).resolve().parent / "fixtures"
SAV = FIX / "b54ff977.sav"
EXP = json.loads((FIX / "b54ff977.json").read_text())
OLD = SAV.read_bytes()
MON_HAPPINESS = 7
PARTY, BOX = len(EXP["summary"]["party"]), len(EXP["summary"]["box"])
CLOCK_ANSWER = (15, 45, 4)  # Thursday 15:45
MENU = "HandleMenuInput"
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def compare_regions(gx, tag):
    for r, want in N.converted_regions(EXP["regions"], N.rom_base_stats(gx)):  # the Pokémon structs are version 4 after the load (Batch 7)
        got = S.region_bytes(gx, r)
        skip = set(r["skip"])
        if r["mode"] == "superset":
            bad = [i for i, (g, w) in enumerate(zip(got, want)) if g & w != w]
        else:
            bad = [i for i, (g, w) in enumerate(zip(got, want)) if i not in skip and g != w]
        check(f"{tag}: {r['name']}", not bad,
              f"{len(want)} bytes" + (f", first diffs at {bad[:5]}: got {[got[i] for i in bad[:5]]}"
                                      f" want {[want[i] for i in bad[:5]]}" if bad else ""))


def compare_world(gx, tag, pos):
    check(f"{tag}: map Route 1", gx.cur_map() == EXP["map"], gx.cur_map())
    check(f"{tag}: coordinates", (gx.r8("wXCoord"), gx.r8("wYCoord")) == pos,
          f"{(gx.r8('wXCoord'), gx.r8('wYCoord'))} want {pos}")
    h, m = gx.r8("wPlayTimeHours"), gx.r8("wPlayTimeMinutes")
    check(f"{tag}: play time only grew", (h, m) >= (EXP["play_hours"], EXP["play_minutes"])
          and h <= EXP["play_hours"] + 1, f"{h}:{m:02d} (saved {EXP['play_hours']}:{EXP['play_minutes']:02d})")


def check_migrated(gx, tag):
    party = [gx.r8("wPartyMon1Happiness", i * 44) for i in range(gx.r8("wPartyCount"))]
    box = [gx.r8("wBoxMon1Happiness", i * 33) for i in range(gx.r8("wBoxCount"))]
    check(f"{tag}: happiness 70 for the {PARTY} party mons and the {BOX} box mons",
          party == [70] * PARTY and box == [70] * BOX, (party, box))
    version = gx.r8("wGXSaveVersion")
    check(f"{tag}: wGXSaveVersion = GX_SAVE_VERSION, step phase 0",
          version == gx.const("GX_SAVE_VERSION"), version)


def check_time(gx, tag, since_minutes):
    wd, h, m, s, tod = gx.clock()
    want_h, want_m, want_wd = CLOCK_ANSWER
    check(f"{tag}: the clock reads Thursday {want_h}:{want_m:02d} + {since_minutes} min at most",
          wd == want_wd and 0 <= h * 60 + m - (want_h * 60 + want_m) <= since_minutes
          and tod == gx.const("DAY_F"), f"weekday {wd} {h}:{m:02d}:{s:02d}, period {tod}")


# ---------------------------------------------------------------- 0. the old file
gx = GX("b5_old_save_1", debug=False, sav=SAV)
gx.encounters = False
A = gx.addr
main_len = A("wMainDataEnd") - A("wMainDataStart")
off = lambda n: A(n) - A("wMainDataStart")


def sram(data, bank, addr, n):
    return data[bank * 0x2000 + addr - 0xA000: bank * 0x2000 + addr - 0xA000 + n]


def sram_now(gx, bank, addr, n):
    return bytes(gx.pb.memory[bank, addr + i] for i in range(n))


old_main = sram(OLD, 1, A("sMainData"), main_len)
check("old file: the 5 bytes after wOverworldFpsFlags (clock) are 0",
      not any(old_main[off("wOverworldFpsFlags") + 1: off("wOverworldFpsFlags") + 6]))
check("old file: the 257 bytes of the extension block (B6.3) are 0",
      not any(sram(OLD, 1, A("sGXExtPlay"), 257)))
check("old file: the 7 bytes before wPlayTimeHours (version, steps, time of day) are 0",
      not any(old_main[off("wPlayTimeHours") - 7: off("wPlayTimeHours")]))
old_rates = [OLD[0x2000 + A("sPartyData") - 0xA000 + A("wPartyMon1Happiness") - A("wPartyDataStart") + i * 44]
             for i in range(PARTY)]
print(f"INFO old file: struct byte {MON_HAPPINESS} of the party (catch rates): {old_rates}")

# ---------------------------------------------------------------- 1. CONTINUE: the clock once
gx.watch(MENU, "InitClock", "OverworldLoop")
gx.set_rtc(5, 21, 0)  # the cartridge clock: day 5, 21:00 (the game's time is its own offset)
gx.tick(400)
assert gx.until_called(MENU, "start", blind=True, max_frames=3000), "no main menu"
gx.tick(30)
check("main menu with a save: CONTINUER first", gx.screen_text(2, 2, 9) == "CONTINUER", gx.screen_text(2, 2, 9))
check("checksum good (wSaveFileStatus 2)", gx.r8("wSaveFileStatus") == 2, gx.r8("wSaveFileStatus"))
gx.press("a")  # CONTINUE: the save info
gx.tick(60)
check_migrated(gx, "loaded")
gx.press("a")
assert gx.until_called("InitClock", max_frames=1500), "an old save is not asked the time"
check("the time is asked before the map runs", gx.hits["OverworldLoop"] == 0, gx.hits["OverworldLoop"])
gx.snap("1_clock_asked")
assert gx.clock_ui(*CLOCK_ANSWER), "clock not set"
assert gx.until_called("OverworldLoop", max_frames=3000), "the game does not start"
gx.settle(stable=20)
check("the clock screens appeared exactly once", gx.hits["InitClock"] == 1, gx.hits["InitClock"])
gx.snap("2_continue")
check_time(gx, "after CONTINUE", 2)

# the answer is in the save file at once (the cartridge RAM as PyBoy holds it)
new_main = sram_now(gx, 1, A("sMainData"), main_len)
party_len = A("wPartyDataEnd") - A("wPartyDataStart")
box_len = A("wBoxDataEnd") - A("wBoxDataStart")
new_party = sram_now(gx, 1, A("sPartyData"), party_len)
new_box = sram_now(gx, 1, A("sCurBoxData"), box_len)
CLOCK = ["wStartDay", "wStartHour", "wStartMinute", "wStartSecond", "wRTCFlags",
         "wGXSaveVersion", "wHappinessStepCount", "wTimeOfDay", "wCurTimeOfDay"]
# bytes a running game changes by itself: the map tileset's "no previous map" bit set by the
# load, the player's direction set by CONTINUE, the play time, the music channels
VOLATILE = {off(n) for n in ("wCurMapTileset", "wPlayerDirection", "wPlayTimeMinutes",
                             "wPlayTimeSeconds", "wPlayTimeFrames")}
VOLATILE |= set(range(off("wChannel5"), off("wChannel5") + 0x20))
allowed = {off(n) for n in CLOCK} | VOLATILE | {off("wDayCareMonHappiness")}
# Lot 11.1 (save v6): the PC items left Main Data (the 102 bytes of W1's range are zero) and wJohtoBadges is zeroed
allowed |= {off("wGXV6Transient") + i for i in range(102)} | {off("wJohtoBadges")}
changed = [i for i in range(main_len) if new_main[i] != old_main[i]]
check("saved at CONTINUE: the main data differs only by the clock, the version and the running game",
      set(changed) <= allowed, [hex(c) for c in changed if c not in allowed])
check("saved at CONTINUE: clock set flag and version",
      new_main[off("wRTCFlags")] & 1 and new_main[off("wGXSaveVersion")] == gx.const("GX_SAVE_VERSION"),
      [new_main[off(n)] for n in CLOCK])
hap_party = {A("wPartyMon1Happiness") - A("wPartyDataStart") + i * 44 for i in range(6)}
hap_box = {A("wBoxMon1Happiness") - A("wBoxDataStart") + i * 33 for i in range(20)}
old_party = bytearray(sram(OLD, 1, A("sPartyData"), party_len))
old_box = bytearray(sram(OLD, 1, A("sCurBoxData"), box_len))
# Batch 7: the stat exp of every Pokémon became EVs, a nature and 0 bytes (convert_struct)
for blob, first, size in ((old_party, A("wPartyMons") - A("wPartyDataStart"), 44), (old_box, A("wBoxMons") - A("wBoxDataStart"), 33)):
    for k in range(min(blob[0], 6 if size == 44 else 20)):
        blob[first + k * size:first + k * size + 33] = N.convert_struct(bytes(blob[first + k * size:first + k * size + 33]))
        if size == 44:  # B7.4: the party's stored stats follow the derived nature
            blob[first + k * size:first + k * size + 44] = N.recalc_party_struct(bytes(blob[first + k * size:first + k * size + 44]), N.rom_base_stats(gx))
check("saved at CONTINUE: party = the old one but the happiness bytes, which are 70",
      all(new_party[i] == old_party[i] for i in range(party_len) if i not in hap_party)
      and all(new_party[i] == 70 for i in sorted(hap_party)[:PARTY]))
check("saved at CONTINUE: box = the old one but the happiness bytes, which are 70",
      all(new_box[i] == old_box[i] for i in range(box_len) if i not in hap_box)
      and all(new_box[i] == 70 for i in sorted(hap_box)[:BOX]))
check("saved at CONTINUE: the PC boxes of banks 2 and 3 are untouched (never used in this save)",
      sram_now(gx, 2, 0xA000, 0x2000) + sram_now(gx, 3, 0xA000, 0x2000) == OLD[0x4000:0x8000])
ext = sram_now(gx, 1, A("sGXExtPlay"), 257)
check("saved at CONTINUE: the extension block is empty in both copies, its checksum is $ff",
      not any(ext[:256]) and ext[256] == 0xFF, ext[:4].hex() + "... " + hex(ext[256]))
game = sram_now(gx, 1, A("sGameData"), A("sGameDataEnd") - A("sGameData"))
check("saved at CONTINUE: the main checksum is good (the keyed one of version 4)",
      gx.pb.memory[1, A("sMainDataCheckSum")] == ((~sum(game)) & 0xFF) ^ S.V4_KEY)

start = (EXP["x"], EXP["y"])
compare_world(gx, "old save", start)
compare_regions(gx, "old save")

# ---------------------------------------------------------------- 2. play, save
gx.caption = "step + START > SAVE"
check("a step on the route (down: up is a ledge)", gx.step("down"))
gx.settle(stable=20)
pos = gx.pos()
check("position moved one tile", pos == (start[0], start[1] + 1), pos)
gx.press("start", after=20)  # the START menu opens
check("START menu open", gx.on_screen("SAUVER"))
gx.snap("3_start_menu")
gx.press("b", after=20)
gx.settle()
check("saved the game", gx.save_game())
gx.snap("4_saved")
resaved, resaved_rtc = gx.work / "resaved.sav", gx.work / "resaved.rtc"
gx.stop_save(resaved, resaved_rtc)
gx.close()
resaved_data = resaved.read_bytes()
check("re-saved file: extension block empty with its checksum, bank 1 after it unchanged",
      not any(sram(resaved_data, 1, A("sGXExtPlay"), 256)) and resaved_data[0x2000 + A("sGXExtChecksum") - 0xA000] == 0xFF
      and sram(resaved_data, 1, A("sGXJohtoChecksum") + 1, 0xC000 - A("sGXJohtoChecksum") - 1)
      == sram(OLD, 1, A("sGXJohtoChecksum") + 1, 0xC000 - A("sGXJohtoChecksum") - 1))
# Lot 11.1: the 3 PC items of the old file went to the SRAM block (both copies and its checksum), byte for byte
pc_blk = sram(resaved_data, 1, A("sGXPCItems"), 102)
check("re-saved file: the PC items of the old file are in the SRAM block (both copies, checksum right)",
      [(pc_blk[1 + 2 * k], pc_blk[2 + 2 * k]) for k in range(pc_blk[0])] == [(gx.const("SUPER_POTION"), 4), (gx.const("ESCAPE_ROPE"), 1), (gx.const("FULL_HEAL"), 7)]
      and sram(resaved_data, 1, A("sGXPCItemsSaved"), 102) == pc_blk
      and resaved_data[0x2000 + A("sGXPCItemsChecksum") - 0xA000] == (~sum(pc_blk)) & 0xFF, pc_blk[:8].hex())

# ---------------------------------------------------------------- 3. reload
gx = GX("b5_old_save_2", debug=False, sav=resaved, rtc=resaved_rtc)
gx.encounters = False
gx.watch("InitClock")
check("re-saved: CONTINUE reaches the overworld", gx.continue_game())
gx.settle(stable=20)
gx.snap("5_reloaded")
check("re-saved: the time is not asked again", gx.hits["InitClock"] == 0, gx.hits["InitClock"])
check_time(gx, "re-saved", 10)
check_migrated(gx, "re-saved")
compare_world(gx, "re-saved", pos)
compare_regions(gx, "re-saved")
gx.close()

print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
