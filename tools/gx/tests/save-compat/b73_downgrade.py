"""B7.3: a build that does not know save version 4 refuses a v4 file (keyed main checksum), without touching it.

The older build is the one that made the fixture, release 6.9 (commit 60ead444, 14480da6 before the history squash): $GX_OLD_ROM_DIR if set (a
folder holding its pokered.gbc and pokered.sym), else built here from `git archive` in the work folder (a
minute). Without the commit (a shallow clone) the test is skipped.

  1. the v4 build migrates the v3 fixture; the file it writes has the keyed checksum and version 4 (5 since B9.3);
  2. the OLD build loads that file: the checksum is wrong for it, "file destroyed" (wSaveFileStatus 1), no
     CONTINUE; the cartridge RAM it holds afterwards is the file, byte for byte;
  3. the same for a half-migrated file (version 3, v4 party and block: what a power cut between the copies of the
     migration save leaves): the keyed checksum makes it unreadable for the old build too;
  3b. the window of the migration before its first copy (review N4 of B7.3: MigrateToV4 seals the checksum before
     it converts the first PC box): the cartridge RAM taken after the first PC box bank is converted (version 3,
     boxes v4, the party not saved yet) is refused by the OLD build too;
  4. the OLD build loads the v3 fixture normally (control: the refusal is the checksum's, not a broken build);
  5. the v4 build loads the plain-checksum v3 file (the fixture itself, done by b73_v4_migration.py) and a v4
     file with the plain checksum (a damaged file passes 2 times in 256 in theory: here the sum is right) and
     writes the keyed one at its next save."""
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO
import nature_tools as N
import save_tools as S

# The squash of 2026-12-02 renamed release 6.9 from 14480da6 to 60ead444 (same tree); fixture file names keep the old id.
SHA = "60ead444"
FIX = pathlib.Path(__file__).resolve().parent / "fixtures"
SAV, RTC = FIX / "v3_14480da6.sav", FIX / "v3_14480da6.rtc"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="b73d_", dir=os.environ.get("GX_WORKDIR")))
A = S.A
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def old_build():
    env = os.environ.get("GX_OLD_ROM_DIR")
    if env:
        return pathlib.Path(env)
    if subprocess.run(["git", "-C", str(REPO), "cat-file", "-e", f"{SHA}^{{commit}}"], capture_output=True).returncode:
        return None
    src = TMP / "old_src"
    src.mkdir()
    tar = subprocess.Popen(["git", "-C", str(REPO), "archive", SHA], stdout=subprocess.PIPE)
    subprocess.run(["tar", "-x", "-C", str(src)], stdin=tar.stdout, check=True)
    tar.wait()
    subprocess.run(["make", f"-j{os.environ.get('GX_JOBS', '4')}", "pokered.gbc"], cwd=src, check=True, capture_output=True)
    return src


OLD = old_build()
if OLD is None:
    print(f"SKIP: commit {SHA} is not in this clone")
    sys.exit(0)


def refused(label, sav, rtc, rom_dir):
    g = GX(label, debug=False, sav=sav, rtc=rtc, feature="save-compat", rom_dir=rom_dir)
    g.tick(500)
    for _ in range(40):
        if g.on_screen("truite") or g.on_screen("NOUVELLE") or g.on_screen("CONTINU"):
            break
        g.press("a", after=40)
    g.tick(30)
    g.snap("screen")
    status, cont = g.r8("wSaveFileStatus"), g.on_screen("CONTINU")
    out = TMP / f"{label}_out.sav"
    g.stop_save(out, TMP / f"{label}.rtc")
    g.close()
    return status, cont, out.read_bytes()


# 1. the v4 build migrates the fixture
g = GX("b73_down_make", debug=False, sav=SAV, rtc=RTC, feature="save-compat")
g.encounters = False
window, calls = {}, [0]


def at_bank_convert(_):
    calls[0] += 1
    if calls[0] == 2:  # the second bank is next: the first one is converted, the migration save not started
        window["sav"] = bytes(g.pb.memory[bank, a] for bank in range(4) for a in range(0xA000, 0xC000))


g.pb.hook_register(*g.sym["ConvertSRAMBoxBank"], at_bank_convert, "ConvertSRAMBoxBank")
check("v4 build: CONTINUE on the v3 fixture", g.continue_game())
g.settle(stable=20)
v4_sav, v4_rtc = TMP / "v4.sav", TMP / "v4.rtc"
g.stop_save(v4_sav, v4_rtc)
g.close()
v4 = bytearray(v4_sav.read_bytes())
check("the migrated file: version 5 (4 until B9.3), keyed checksum", S.version(v4) == S.CURRENT and S.main_sum_kind(v4) == "keyed",
      (S.version(v4), S.main_sum_kind(v4)))

# 2. the old build refuses it
status, cont, after = refused("b73_down_old", v4_sav, v4_rtc, OLD)
check("old build: wSaveFileStatus 1 ('file destroyed')", status == 1, status)
check("old build: no CONTINUE entry", not cont)
check("old build: the cartridge RAM is the v4 file, byte for byte", after == bytes(v4),
      [i for i in range(len(after)) if after[i] != v4[i]][:5])

# 3. a half-migrated file: version 3 with the v4 data, keyed checksum
half = bytearray(v4)
S.set_version(half, 3)
S.fix_main_sum(half, keyed=True)
(TMP / "half.sav").write_bytes(bytes(half))
status, cont, after = refused("b73_down_half", TMP / "half.sav", v4_rtc, OLD)
check("old build: a version 3 file with a keyed checksum (half-migrated) is refused too", status == 1 and not cont and after == bytes(half), status)

# 3b. the window before the first copy of the migration save
check("the window file was captured", "sav" in window)
(TMP / "window.sav").write_bytes(window["sav"])
wf = bytearray(window["sav"])
check("the window file: version 3, boxes converted, a keyed checksum", S.version(wf) == 3 and S.main_sum_kind(wf) == "keyed"
      and any(N.is_v4(r) for l, _, r in S.structs(wf) if l.startswith("box")), (S.version(wf), S.main_sum_kind(wf)))
status, cont, after = refused("b73_down_window", TMP / "window.sav", v4_rtc, OLD)
check("old build: the window file is refused, untouched", status == 1 and not cont and after == bytes(wf), status)

# 4. control: the old build loads the v3 fixture
g = GX("b73_down_control", debug=False, sav=SAV, rtc=RTC, feature="save-compat", rom_dir=OLD)
g.encounters = False
check("old build: CONTINUE on the v3 fixture (control)", g.continue_game() and g.r8("wSaveFileStatus") == 2)
g.close()

# 5. the v4 build and a plain checksum on a version 4 file
plain = bytearray(v4)
S.fix_main_sum(plain, keyed=False)
(TMP / "plain.sav").write_bytes(bytes(plain))
g = GX("b73_down_plain", debug=False, sav=TMP / "plain.sav", rtc=v4_rtc, feature="save-compat")
g.encounters = False
check("v4 build: loads a version 4 file with a plain checksum", g.continue_game() and g.r8("wSaveFileStatus") == 2)
g.settle(stable=20)
check("v4 build: START > SAUVER writes the keyed checksum", g.save_game())
o = TMP / "plain_saved.sav"
g.stop_save(o, TMP / "plain_saved.rtc")
g.close()
check("v4 build: the file after a save is keyed", S.main_sum_kind(bytearray(o.read_bytes())) == "keyed")

shutil.rmtree(TMP, ignore_errors=True)
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
