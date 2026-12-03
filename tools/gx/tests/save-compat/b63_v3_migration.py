"""B6.3 (updated by B7.3): a save of every older version becomes the current version, 4 (release ROM, CONTINUE).

Four saves, each loaded by the CURRENT release ROM:
  v0     fixtures/b54ff977.sav, written by the last build before Batch 5 (no happiness, English)
  v1     the v2 fixture with its version byte set to 1 and the main checksum redone (a save of
         a Batch 5 build before the French switch)
  v2     fixtures/v2_205ed4d4.sav, written by the build just before B6.3 (make_v2_save.py)
  v2 + noise  the same with 257 bytes of noise where the extension block now lives (a real
         cartridge's RAM is not zeroed) and a sentinel pattern in the rest of bank 1
After CONTINUE:
  - wGXSaveVersion is 3 (GX_SAVE_VERSION), step phase bit kept;
  - both copies of the extension block are 0, the saved copy has its checksum (the
    complement of 0 is $ff): the noise is gone, nothing is flagged as corrupted;
  - everything else of the save is as it was (v2 / v1: the 16 byte regions of the JSON, the
    happiness bytes are NOT reset to 70 and a nickname the player typed in version 2, even
    the species' own English name, is not renamed again; v0: happiness 70);
  - bank 1 after the block, banks 2 and 3 are untouched.
Then a block is written in the play copy, START > SAVE: the saved copy equals it, its
checksum and the main checksum are right in the file, nothing outside the block moved
(banks 0, 2, 3 and bank 1 beyond $b631 are the old ones). The file is loaded again: the play
copy is the saved one, and a play copy changed after that is replaced by the saved one at the
next power-on (a reset without saving cannot keep what was only in the play copy)."""
import json
import os
import sys
import pathlib
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import nature_tools as N
import save_tools as S

FIX = pathlib.Path(__file__).resolve().parent / "fixtures"
V0 = (FIX / "b54ff977.sav").read_bytes()
V2 = (FIX / "v2_205ed4d4.sav").read_bytes()
V2_RTC = FIX / "v2_205ed4d4.rtc"
EXP = json.loads((FIX / "v2_205ed4d4.json").read_text())
HAPPY = EXP["summary"]["party happiness"]
EXT_START = S.fpos(1, S.A("sGXExtPlay"))
EXT_END = S.fpos(1, S.A("sGXExtChecksum")) + 1
BANK1_END = S.fpos(1, 0xC000)
ok = True
TMP = pathlib.Path(tempfile.mkdtemp(prefix="b63_", dir=os.environ.get("GX_WORKDIR")))


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def craft(base, version, noisy):
    data = bytearray(base)
    data[S.fpos(1, S.A("sMainData")) + S.A("wGXSaveVersion") - S.A("wMainDataStart")] = version
    if noisy:
        data[EXT_START:EXT_END] = S.noise(EXT_END - EXT_START, 7)
        data[EXT_END:BANK1_END] = bytes([0x5A]) * (BANK1_END - EXT_END)
    S.fix_main_sum(data)
    return data


def ram_ext(gx):
    return (gx.sram(1, S.A("sGXExtPlay"), S.GX_EXT_SIZE), gx.sram(1, S.A("sGXExtSaved"), S.GX_EXT_SIZE),
            gx.sram(1, S.A("sGXExtChecksum"))[0])


def untouched(tag, old, new):
    check(f"{tag}: bank 1 after the extension block is the old one", new[EXT_END:BANK1_END] == old[EXT_END:BANK1_END])
    check(f"{tag}: banks 0, 2 and 3 are the old ones",
          new[:0x2000] == old[:0x2000] and new[0x4000:] == old[0x4000:])


def compare_regions(gx, tag, skip=()):
    for r, want in N.converted_regions(EXP["regions"], N.rom_base_stats(gx)):
        if r["name"] in skip:
            continue
        got = [gx.mem(gx.addr(r["sym"]) + i) for i in range(len(r["bytes"]))]
        bad = [i for i, (g, w) in enumerate(zip(got, want)) if g != w]
        check(f"{tag}: {r['name']}", not bad, f"{len(got)} bytes" + (f", diffs at {bad[:5]}" if bad else ""))


def variant(label, base, version, noisy, rtc=None, tag_no=1):
    print(f"--- {label}")
    sav = TMP / f"{label}.sav"
    data = craft(base, version, noisy) if version is not None else bytearray(base)
    sav.write_bytes(bytes(data))
    old = bytes(data)
    gx = GX(f"b63_{label}", debug=False, sav=sav, rtc=rtc)
    gx.encounters = False
    check(f"{label}: CONTINUE reaches the overworld", gx.continue_game())
    gx.settle(stable=20)
    gx.snap("1_loaded")
    check(f"{label}: wGXSaveVersion is GX_SAVE_VERSION (5 since B9.3)", gx.r8("wGXSaveVersion") & 0x7F == gx.const("GX_SAVE_VERSION") == 5,
          gx.r8("wGXSaveVersion"))
    play, saved, csum = ram_ext(gx)
    check(f"{label}: both copies are zero, the saved one has the checksum of zeros ($ff)",
          not any(play) and not any(saved) and csum == 0xFF, (play.hex()[:16], saved.hex()[:16], csum))
    if base is V2:
        skip = ("party nicknames", "box nicknames") if version == 1 else ()
        compare_regions(gx, label, skip)
        check(f"{label}: happiness kept (not reset to 70)",
              [gx.r8("wPartyMon1Happiness", i * 44) for i in range(4)] == HAPPY, [gx.r8("wPartyMon1Happiness", i * 44) for i in range(4)])
        nick = [gx.r8("wPartyMonNicks", 11 + k) for k in range(11)]
        typed = nick == [gx.mem(gx.addr("wPartyMonNicks") + 11 + k) for k in range(11)]
        if version != 1:
            kept = bytes(nick) == bytes(EXP["regions"][6]["bytes"][11:22])
            check(f"{label}: the nickname BULBASAUR typed in version 2 is not renamed again", kept, bytes(nick).hex())
    else:
        check(f"{label}: happiness 70 (version 0 migration)",
              [gx.r8("wPartyMon1Happiness", i * 44) for i in range(6)] == [70] * 6)
    # play, save
    blk = S.block(tag_no)
    gx.set_sram(1, S.A("sGXExtPlay"), blk)
    check(f"{label}: START > SAVE", gx.save_game())
    play, saved, csum = ram_ext(gx)
    check(f"{label}: saved copy = play copy = the block, checksum right",
          play == blk and saved == blk and csum == S.checksum(blk), (csum, S.checksum(blk)))
    out, rtc_out = TMP / f"{label}_saved.sav", TMP / f"{label}_saved.rtc"
    gx.stop_save(out, rtc_out)
    gx.close()
    new = out.read_bytes()
    check(f"{label}: file: main checksum right", S.main_sum_ok(new))
    check(f"{label}: file: extension block checksum right, saved copy = the block",
          S.ext_sum_ok(new) and S.ext_saved(new) == blk and S.ext_play(new) == blk)
    untouched(f"{label} file", old, new)
    # reload, then a reset that must forget the unsaved play copy
    gx = GX(f"b63_{label}_2", debug=False, sav=out, rtc=rtc_out)
    gx.encounters = False
    check(f"{label}: reload reaches the overworld", gx.continue_game())
    gx.settle(stable=20)
    play, saved, csum = ram_ext(gx)
    check(f"{label}: reload: the play copy is the saved block", play == blk and saved == blk and csum == S.checksum(blk))
    check(f"{label}: reload: version 5 (B9.3)", gx.r8("wGXSaveVersion") & 0x7F == 5)
    gx.set_sram(1, S.A("sGXExtPlay"), S.block(9))  # a Pokemon put in the slot, game reset before saving
    gx.reboot()
    check(f"{label}: CONTINUE after the reset", gx.continue_game())
    gx.settle(stable=20)
    play, saved, csum = ram_ext(gx)
    check(f"{label}: the reset without saving brought the saved block back", play == blk and saved == blk, (play.hex()[:16]))
    gx.snap("2_after_reset")
    gx.close()


variant("v0", V0, None, False)
variant("v1", V2, 1, False, rtc=V2_RTC)
variant("v2", V2, None, False, rtc=V2_RTC, tag_no=2)
variant("v2noise", V2, 2, True, rtc=V2_RTC, tag_no=3)
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
