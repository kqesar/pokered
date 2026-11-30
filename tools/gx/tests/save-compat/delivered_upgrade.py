"""A save of the build DELIVERED to the players (2026-11-17, commit ee879cef, save version 2) against
the current release ROM, and the way back.

A. fixtures/v2_ee879cef.sav (+ .rtc, .json: make_delivered_save.py): the party, box, Day Care and bag
   were injected with that build's DEBUG ROM, then that build's release ROM did CONTINUE, one step and
   SAUVER. Loaded by the CURRENT release ROM: CONTINUE reaches the overworld, the 16 byte
   regions of the JSON are identical (player, rival, party with its nicknames and happiness, bag, money,
   badges, options, box, Day Care mon), the clock is still set and runs, the save is upgraded to
   GX_SAVE_VERSION, START > SAUVER writes it, and the file loads again (same regions, same version).
B. The way back, only when the old build can be had (commit ee879cef in the git history, its release
   ROM must have the SHA1 DELIVERED_SHA1 of the file given to the players; else SKIP): the save written
   by the new ROM is loaded by the OLD ROM (docs/breeding.md "No way back": it plays, the extension
   block is outside its checksum and ignored), saved by it, and loaded again by the NEW ROM: the
   regions are still identical, the file's main checksum is right. The way back is checked WITHOUT an egg
   or a second Day Care slot: with an egg the old build (no EGG species) is not supported and not tested,
   see docs/release.md "The way back".
Never a ROM in the repo: the old build is rebuilt outside it ($GX_OLD_ROMS or $GX_WORKDIR/old-ee879cef)."""
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO
import save_tools as S

COMMIT = "ee879cef"
DELIVERED_SHA1 = "09f1ac171b322317cc697fe1655172e18f3e7ef7"
FIX = pathlib.Path(__file__).resolve().parent / "fixtures"
SAV, RTC = FIX / f"v2_{COMMIT}.sav", FIX / f"v2_{COMMIT}.rtc"
EXP = json.loads((FIX / f"v2_{COMMIT}.json").read_text())
TMP = pathlib.Path(tempfile.mkdtemp(prefix="deliv_", dir=os.environ.get("GX_WORKDIR")))
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def compare_regions(gx, tag):
    for r in EXP["regions"]:
        got = [gx.mem(gx.addr(r["sym"]) + i) for i in range(len(r["bytes"]))]
        bad = [i for i, (g, w) in enumerate(zip(got, r["bytes"])) if g != w]
        check(f"{tag}: {r['name']}", not bad, f"{len(got)} bytes" + (f", diffs at {bad[:5]}" if bad else ""))
    happy = [gx.r8("wPartyMon1Happiness", i * 44) for i in range(4)]
    check(f"{tag}: happiness kept", happy == EXP["summary"]["party happiness"], happy)
    check(f"{tag}: the Day Care mon is there", gx.r8("wDayCareInUse") == 1 and gx.r8("wDayCareMonHappiness") == 77)


def load(label, sav, rtc, rom_dir=None, version=None):
    gx = GX(label, debug=False, sav=sav, rtc=rtc, rom_dir=rom_dir, feature="save-compat")
    gx.encounters = False
    check(f"{label}: CONTINUE reaches the overworld", gx.continue_game())
    gx.settle(stable=20)
    check(f"{label}: map and position of the save", (gx.cur_map(), gx.r8("wXCoord"), gx.r8("wYCoord")) ==
          (EXP["map"], EXP["x"], EXP["y"]), (gx.cur_map(), gx.r8("wXCoord"), gx.r8("wYCoord")))
    if version == "current":
        version = gx.const("GX_SAVE_VERSION")
    if version is not None:
        check(f"{label}: wGXSaveVersion is {version}", gx.r8("wGXSaveVersion") & 0x7F == version, gx.r8("wGXSaveVersion"))
    gx.version = gx.r8("wGXSaveVersion") & 0x7F
    compare_regions(gx, label)
    return gx


def clock_ok(gx, tag):
    check(f"{tag}: the clock is set and runs", gx.r8("wRTCFlags") & 1 == 1 and not gx.rtc_flags()[1], (gx.r8("wRTCFlags"), gx.get_rtc()))


# ---------------------------------------------------------------- A. delivered save, new ROM
gx = load("A1_new_loads_delivered_save", SAV, RTC, version="current")
GX_VER = gx.version
clock_ok(gx, "A1")
check("A1: the extension block of the new format is empty and valid",
      not any(gx.sram(1, S.A("sGXExtPlay"), 128)) and gx.sram(1, S.A("sGXExtChecksum"))[0] == 0xFF)
check("A1: START > SAUVER", gx.save_game())
new_sav, new_rtc = TMP / "A_new.sav", TMP / "A_new.rtc"
gx.stop_save(new_sav, new_rtc)
gx.close()
data = new_sav.read_bytes()
check("A1: file: main checksum right", S.main_sum_ok(data))
check("A1: file: extension block checksum right", S.ext_sum_ok(data))
gx = load("A2_reload_after_upgrade", new_sav, new_rtc, version=GX_VER)
clock_ok(gx, "A2")
gx.close()

# ---------------------------------------------------------------- B. the way back, old ROM
old = pathlib.Path(os.environ.get("GX_OLD_ROMS") or TMP.parent / f"old-{COMMIT}")


def old_build():
    if (old / "pokered.gbc").exists() and (old / "pokered.sym").exists():
        return True
    if subprocess.run(["git", "-C", str(REPO), "cat-file", "-e", f"{COMMIT}^{{commit}}"], capture_output=True).returncode:
        return False
    old.mkdir(parents=True, exist_ok=True)
    tar = subprocess.Popen(["git", "-C", str(REPO), "archive", COMMIT], stdout=subprocess.PIPE)
    subprocess.run(["tar", "-x", "-C", str(old)], stdin=tar.stdout, check=True)
    tar.wait()
    return subprocess.run(["make", "-j4", "pokered.gbc"], cwd=old, capture_output=True).returncode == 0


if not old_build() or hashlib.sha1((old / "pokered.gbc").read_bytes()).hexdigest() != DELIVERED_SHA1:
    print(f"SKIP B: the delivered build ({COMMIT}, SHA1 {DELIVERED_SHA1}) is not available here")
else:
    g = load("B1_old_loads_new_save", new_sav, new_rtc, rom_dir=old)
    check("B1: the old build keeps the version byte of the new save (no downgrade, no reset of the format)",
          g.r8("wGXSaveVersion") & 0x7F == GX_VER, g.r8("wGXSaveVersion"))
    check("B1: START > SAUVER by the old build", g.save_game())
    back, back_rtc = TMP / "B_old.sav", TMP / "B_old.rtc"
    g.stop_save(back, back_rtc)
    g.close()
    bdata = back.read_bytes()
    main = S.fpos(1, S.A("sMainData"))
    check("B1: file written by the old build: main checksum right", S.main_sum_ok(bdata))
    check("B1: file written by the old build: banks 2 and 3 (PC boxes) as the new build wrote them",
          bdata[0x4000:] == data[0x4000:])
    print("INFO the old build leaves the extension block as it found it:",
          S.ext_play(bdata) == S.ext_play(data) and S.ext_saved(bdata) == S.ext_saved(data))
    g = load("B2_new_loads_back", back, back_rtc, version=GX_VER)
    clock_ok(g, "B2")
    g.close()
shutil.rmtree(TMP, ignore_errors=True)
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
