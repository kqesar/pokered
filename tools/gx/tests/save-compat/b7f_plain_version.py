"""Batch 7 final review, B1: the version byte of a plain-checksum file is not trusted (release ROM).

Up to 6.9 the Cable Club exchange wrote a byte of the partner's data over wGXSaveVersion, and the next save stored it
(natures/b7f_link_clobber.py). A file with the plain main checksum was written by a build of version 3 or older, so
RepairPlainSaveVersion (engine/menus/save.asm, docs/natures.md "Version byte of a plain file") takes it as version 3
when its byte is above 3, or when its extension block is one a version 3 build wrote (checksum right, reserved bytes 0,
not empty); otherwise the byte stands. Each file below is loaded up to the main menu (the migration save is written
there) and the cartridge RAM compared with a reference load; ALLOWED are the WRAM bytes a load sets by itself and the
sprite buffers of SRAM bank 0 (the game's scratch).

  A. the v3 fixture (a valid block, the Day Care slot 2 in use) with the version byte 0, 1, 2, 4, 5, $15, $7f, $80, $95,
     $ff: the same file as the fixture itself loaded (version 3), except the step phase bit, kept from the byte; the
     checksum keyed. CONTINUE for 0, $15 and $95: version 4, slot 2 in use, happiness as in the fixture.
  B. older files keep their version: the v2 fixture (block never written) with $15 gives the file of version 2; the v0
     fixture with a block whose checksum is right but whose reserved bytes are noise, and with the empty block a 6.x build
     writes when it loads an older file (ResetGXExtData) without saving it: the file of version 0 (happiness 70).
  C. the v2 fixture with a 6.x block (non-empty, reserved 0) and version 2 (a 6.x file played again in 5.11): version
     3, the block kept, its slot 2 converted; the rest as the v2 file.
  D. the documented limit: the v3 fixture with the empty block keeps a byte of 0 (the version 0 steps run: happiness 70),
     and takes $15 as 3 (happiness kept).
  E. a keyed file with version $15 is still refused like a newer build's file, untouched."""
import json
import os
import pathlib
import shutil
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import nature_tools as N
import save_tools as S

FIX = pathlib.Path(__file__).resolve().parent / "fixtures"
V3, V3_RTC = FIX / "v3_14480da6.sav", FIX / "v3_14480da6.rtc"
V2, V2_RTC = FIX / "v2_205ed4d4.sav", FIX / "v2_205ed4d4.rtc"
V0 = FIX / "b54ff977.sav"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="b7fp_", dir=os.environ.get("GX_WORKDIR")))
A = S.A
MAIN = S.fpos(1, A("sMainData")) - A("wMainDataStart")
VBYTE = MAIN + A("wGXSaveVersion")
EXT_PLAY, EXT_SAVED, EXT_SUM = S.fpos(1, A("sGXExtPlay")), S.fpos(1, A("sGXExtSaved")), S.fpos(1, A("sGXExtChecksum"))
USED = A("sGXExtReserved") - A("sGXExtPlay")
ok = True

# the WRAM bytes of the main data a load sets by itself (b73_v4_migration.py): the music channels, the play time,
# wCurMapTileset (BIT_NO_PREVIOUS_MAP), and the main checksum (it covers them)
chan = [v[1] for n, v in S.SYM.items() if n.startswith("wChannel") and A("wMainDataStart") <= v[1] < A("wMainDataEnd")]
ALLOWED = {MAIN + a for a in list(range(min(chan), max(chan) + 0x30)) + list(range(A("wPlayTimeHours"), A("wPlayTimeFrames") + 1))}
ALLOWED |= {MAIN + A("wCurMapTileset"), S.fpos(1, A("sMainDataCheckSum"))}
# the sprite buffers of SRAM bank 0 are the game's scratch (pic decompression: the title screen's Pokemon), not save data
SCRATCH = set(range(S.fpos(0, A("sSpriteBuffer0")), S.fpos(0, A("sHallOfFame"))))
ALLOWED |= SCRATCH


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}", flush=True)


def craft(label, base, version=None, saved=None, play=None):
    """`base` with its version byte replaced (all 8 bits) and/or an extension block, the plain checksum redone."""
    d = bytearray(base)
    if version is not None:
        d[VBYTE] = version
    if saved is not None:
        S.set_ext(d, play=play if play is not None else saved, saved=saved)
    S.fix_main_sum(d)
    path = TMP / f"{label}.sav"
    path.write_bytes(bytes(d))
    return path


def main_menu(label, sav, rtc):
    """Boots `sav` to the main menu (TryLoadSaveFile has run, the migration save is written); returns (wSaveFileStatus,
    CONTINUE shown, the cartridge RAM)."""
    g = GX(label, debug=False, sav=sav, rtc=rtc, feature="save-compat")
    g.encounters = False
    for _ in range(40):  # A through the title screen; never past "La sauvegarde est détruite" (A would start a NEW GAME)
        if g.on_screen("CONTINUE") or g.on_screen("NOUVEAU") or g.on_screen("truite"):
            break
        g.press("a", after=40)
    g.tick(60)
    status, cont = g.r8("wSaveFileStatus"), g.on_screen("CONTINUE")
    out = TMP / f"{label}_out.sav"
    g.stop_save(out, TMP / f"{label}_out.rtc")
    g.close()
    return status, cont, bytearray(out.read_bytes())


def diff(a, b, allowed=ALLOWED):
    return [i for i in range(len(a)) if a[i] != b[i] and i not in allowed]


def happiness(sav):
    party = S.fpos(1, A("sPartyData"))
    return [sav[party + A("wPartyMons") - A("wPartyDataStart") + i * 44 + 7] for i in range(sav[party])]


def continue_checks(label, sav, rtc, version, happy):
    g = GX(f"{label}_continue", debug=False, sav=sav, rtc=rtc, feature="save-compat")
    g.encounters = False
    check(f"{label}: CONTINUE", g.continue_game())
    g.settle(stable=20)
    got = [g.r8("wPartyMon1Happiness", i * 44) for i in range(g.r8("wPartyCount"))]
    check(f"{label}: wGXSaveVersion ${version:02x}, slot 2 in use, happiness as in the fixture, WRAM structs v4",
          g.r8("wGXSaveVersion") == version and g.sram(1, A("sGXDayCare2InUse"))[0] == 1 and got == happy
          and g.assert_v4_structs(), (hex(g.r8("wGXSaveVersion")), got, happy))
    g.close()


v3 = V3.read_bytes()
check("the v3 fixture: plain checksum, version byte 3, a valid non-empty block, reserved bytes 0",
      S.main_sum_kind(v3) == "plain" and v3[VBYTE] == 3 and S.ext_sum_ok(v3) and any(S.ext_saved(v3)[:USED])
      and not any(S.ext_saved(v3)[USED:]))

# ---------------------------------------------------------------- A: the v3 fixture, every class of version byte
status, cont, ref3 = main_menu("b7fp_v3_ref", V3, V3_RTC)
check("A: the fixture as it is (version 3): migrated at the main menu, keyed, version 4",
      status == 2 and cont and S.main_sum_kind(ref3) == "keyed" and ref3[VBYTE] == S.CURRENT, (status, hex(ref3[VBYTE])))
for byte in (0x00, 0x01, 0x02, 0x04, 0x05, 0x15, 0x7F, 0x80, 0x95, 0xFF):
    label = f"b7fp_v3_{byte:02x}"
    path = craft(label, v3, version=byte)
    status, cont, got = main_menu(label, path, V3_RTC)
    want_v = S.CURRENT | (byte & 0x80)  # the current version (5 since B9.3, 6 since Lot 11.1)
    d = diff(got, ref3, ALLOWED | {VBYTE})
    check(f"A: version byte ${byte:02x}: CONTINUE offered, the file is the v3 migration (phase bit kept: ${want_v:02x})",
          status == 2 and cont and not d and got[VBYTE] == want_v and S.main_sum_kind(got) == "keyed",
          (status, hex(got[VBYTE]), S.main_sum_kind(got), d[:6]))
    if byte in (0x00, 0x15, 0x95):
        continue_checks(label, path, V3_RTC, want_v, happiness(v3))

# ---------------------------------------------------------------- B: older files keep their version
v2 = V2.read_bytes()
status, cont, ref2 = main_menu("b7fp_v2_ref", V2, V2_RTC)
check("B: the v2 fixture (block never written: checksum wrong) migrated, both copies 0, checksum $ff",
      status == 2 and ref2[VBYTE] == S.CURRENT and S.ext_saved(ref2) == bytes(128) == S.ext_play(ref2) and S.ext_sum(ref2) == 0xFF)
status, cont, got = main_menu("b7fp_v2_15", craft("b7fp_v2_15", v2, version=0x15), V2_RTC)
d = diff(got, ref2)
check("B: v2 with version byte $15: the same file as the v2 one (taken as 3, the block fails its checksum and is cleared)",
      status == 2 and not d, [hex(i) for i in d[:6]])

v0 = V0.read_bytes()
status, cont, ref0 = main_menu("b7fp_v0_ref", V0, None)
check("B: the v0 fixture migrated: version 5, every party happiness 70", status == 2 and ref0[VBYTE] == S.CURRENT
      and set(happiness(ref0)) == {70}, happiness(ref0))
noise = bytearray(S.noise(128, 11))
check("B: the noise block has non-zero reserved bytes", any(noise[USED:]))
for label, blk in (("noise", bytes(noise)), ("empty", bytes(128))):
    path = craft(f"b7fp_v0_{label}", v0, saved=blk)
    data = path.read_bytes()
    check(f"B: v0 + {label} block: its checksum is right in the crafted file", S.ext_sum_ok(data))
    status, cont, got = main_menu(f"b7fp_v0_{label}", path, None)
    d = diff(got, ref0)
    check(f"B: v0 + a {label} block with a right checksum: still version 0 (the same file as the v0 one: happiness 70, "
          "block cleared)", status == 2 and not d, [hex(i) for i in d[:6]])

# ---------------------------------------------------------------- C: a 6.x block in a version 2 file
blk = S.ext_saved(v3)
status, cont, got = main_menu("b7fp_v2_block", craft("b7fp_v2_block", v2, saved=blk), V2_RTC)
want_blk = bytearray(blk)
slot = A("sGXDayCare2Mon") - A("sGXExtPlay")
want_blk[slot:slot + 33] = N.convert_struct(blk[slot:slot + 33])
outside = set(range(EXT_PLAY, EXT_SUM + 1))
d = diff(got, ref2, ALLOWED | outside)
check("C: v2 + a 6.x block: taken as version 3, both copies hold the block with slot 2 converted, its checksum right",
      status == 2 and S.ext_saved(got) == bytes(want_blk) == S.ext_play(got) and S.ext_sum_ok(got), S.ext_saved(got)[:4].hex())
check("C: ... and the rest is the v2 file's", not d, [hex(i) for i in d[:6]])

# ---------------------------------------------------------------- D: the empty block, the limit
status, cont, got = main_menu("b7fp_v3_empty_00", craft("b7fp_v3_empty_00", v3, version=0, saved=bytes(128)), V3_RTC)
eggs = [m["index"] for m in json.loads((FIX / "v3_14480da6.json").read_text())["mons"] if m["location"] == "party" and m["is_egg"]]
non_egg = [h for i, h in enumerate(happiness(got)) if i not in eggs]
check("D: v3 + the empty block + version byte 0: the byte stands, the version 0 steps ran (happiness 70)",
      status == 2 and got[VBYTE] == S.CURRENT and set(non_egg) == {70}, happiness(got))
status, cont, got = main_menu("b7fp_v3_empty_15", craft("b7fp_v3_empty_15", v3, version=0x15, saved=bytes(128)), V3_RTC)
check("D: v3 + the empty block + version byte $15: taken as 3, happiness kept", status == 2 and got[VBYTE] == S.CURRENT
      and happiness(got) == happiness(v3), happiness(got))

# ---------------------------------------------------------------- E: a keyed file is never repaired
newer = bytearray(ref3)
newer[VBYTE] = 0x15
S.fix_main_sum(newer, keyed=True)
path = TMP / "b7fp_keyed_15.sav"
path.write_bytes(bytes(newer))
status, cont, got = main_menu("b7fp_keyed_15", path, V3_RTC)
check("E: a keyed file with version $15: refused ('file destroyed', no CONTINUE), untouched (all but the sprite buffers)",
      status == 1 and not cont and not diff(got, newer, SCRATCH), (status, cont, diff(got, newer, SCRATCH)[:6]))

shutil.rmtree(TMP, ignore_errors=True)
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
