"""Lot 11.1: the v5 -> v6 migration is one way (docs/save-v6-plan.md, "The migration rule" 5; docs/save-v5.md "No way back").

A v6 file (the 10.0 fixture with a PC of 50 stacks, migrated and written by this build) is started with every older release
ROM that can be had: 10.0 (save_tools.ref100_dir), 9.0.1, 9.0, 8.0 and 7.0 (link_tools: the tags built outside the repo, SHA1
checked). Each one runs TryLoadSaveFile at the title screen and must
  - refuse the file like a damaged one (wSaveFileStatus 1: its `cp GX_SAVE_VERSION + 1` sees version 6 above its own);
  - offer no CONTINUE;
  - write nothing: the cartridge RAM after the title screen is the v6 file, byte for byte (the PC block included).
Then this build loads the file again: still v6, the PC list of the file, no migration, nothing written at the load.
What it does NOT protect, as for every version: an older build that starts a NEW GAME and saves overwrites the file
(docs/natures.md warning), and the main menu there offers NEW GAME only."""
import os
import pathlib
import shutil
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from harness import GX
import link_tools as L
import save_tools as S
import v6_tools as V

TMP = pathlib.Path(tempfile.mkdtemp(prefix="b111d_", dir=os.environ.get("GX_WORKDIR")))
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}", flush=True)


src = V.FIX / "v5_gx100_pc50"
gx = GX("b111_downgrade_make", debug=False, sav=src.with_suffix(".sav"), rtc=src.with_suffix(".rtc"), feature="save-compat", video=False)
gx.encounters = False
check("this build: CONTINUE of the 10.0 file", gx.continue_game())
gx.settle(stable=20)
pc = gx.pc_items()
v6, rtc = TMP / "v6.sav", TMP / "v6.rtc"
gx.stop_save(v6, rtc)
gx.close()
data = v6.read_bytes()
check("the file is v7 (this build's), keyed checksum, a PC of 50 stacks", S.version(bytearray(data)) == 7 and S.main_sum_kind(bytearray(data)) == "keyed"
      and len(pc) == 50, (S.version(bytearray(data)), len(pc)))

for label, ref in (("10.0", S.ref100_dir()), ("9.0.1", L.ref901_dir()), ("9.0", L.ref90_dir()), ("8.0", L.ref80_dir()), ("7.0", L.ref70_dir())):
    if ref is None:
        print(f"SKIP {label}: the release build cannot be had here (tag missing, as in CI, or SHA1 not the release ROM's)")
        continue
    g = GX(f"b111_downgrade_{label}", debug=False, sav=v6, rtc=rtc, rom_dir=ref, feature="save-compat", video=False)
    g.encounters = False
    g.tick(500)  # logo, title screen
    for _ in range(40):  # A through the title screen, until the main menu has run TryLoadSaveFile
        if g.on_screen("truite") or g.on_screen("NOUVELLE"):
            break
        g.press("a", after=40)
    g.tick(30)
    status, cont = g.r8("wSaveFileStatus"), g.on_screen("CONTINUE")
    ram = V.dump(g)
    g.close()
    check(f"{label}: the v6 file is refused like a damaged one (wSaveFileStatus 1), no CONTINUE", status == 1 and not cont, (status, cont))
    check(f"{label}: the file is untouched, byte for byte", ram == data, [i for i in range(len(data)) if ram[i] != data[i]][:6])

g = GX("b111_downgrade_back", debug=False, sav=v6, rtc=rtc, feature="save-compat", video=False)
g.encounters = False
g.watch("MigrateToV6", "FinishMigration")
check("this build again: CONTINUE, v7, no migration, the same PC list",
      g.continue_game() and g.r8("wGXSaveVersion") & 0x7F == 7 and g.hits["MigrateToV6"] == 0 and g.hits["FinishMigration"] == 0
      and g.pc_items() == pc)
ram = V.dump(g)
g.close()
noisy = V.noise()
check("this build again: nothing written at the load", all(ram[o] == data[o] for o in range(len(data)) if o not in noisy))
shutil.rmtree(TMP, ignore_errors=True)
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
