"""B9.3: the migration is one way. A save v5 is refused by the 8.0 and 7.0 releases, untouched (docs/save-v5.md).

fixtures/v4_gx80.sav is loaded by this release (CONTINUE: migrated to v5 and written at once), then that v5 file is
started with the 8.0 release ROM and the 7.0 one (link_tools.ref80_dir / ref70_dir: the tags built outside the repo,
SHA1 checked). Each one runs TryLoadSaveFile at the title screen and must:
  - refuse the file like a damaged one (wSaveFileStatus 1: its `cp GX_SAVE_VERSION + 1` sees version 5 above its 4);
  - offer no CONTINUE;
  - write nothing: the cartridge RAM after the title screen is the v5 file, byte for byte.
Then this release loads the same file again: still v5, still the same structs (the old builds did no harm)."""
import os
import pathlib
import shutil
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import link_tools as L
import save_tools as S

FIX = pathlib.Path(__file__).resolve().parent / "fixtures"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="b93d_", dir=os.environ.get("GX_WORKDIR")))
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


gx = GX("b93_downgrade_v5", debug=False, sav=FIX / "v4_gx80.sav", rtc=FIX / "v4_gx80.rtc", feature="save-compat", video=False)
gx.encounters = False
check("this release: CONTINUE of the 8.0 file", gx.continue_game())
gx.settle(stable=20)
v5, rtc = TMP / "v5.sav", TMP / "v5.rtc"
gx.stop_save(v5, rtc)
gx.close()
data = v5.read_bytes()
check("the file is the current version (keyed checksum)", S.version(bytearray(data)) == S.CURRENT and S.main_sum_kind(bytearray(data)) == "keyed")

for label, ref in (("8.0", L.ref80_dir()), ("7.0", L.ref70_dir())):
    if ref is None:
        print(f"SKIP {label}: the release build cannot be had here (tag gx-{label} missing, as in CI, or SHA1 not the release ROM's)")
        continue
    g = GX(f"b93_downgrade_{label}", debug=False, sav=v5, rtc=rtc, rom_dir=ref, feature="save-compat", video=False)
    g.encounters = False
    g.tick(500)  # logo, title screen
    for _ in range(40):  # A through the title screen, until the main menu has run TryLoadSaveFile
        if g.on_screen("truite") or g.on_screen("NOUVELLE"):
            break
        g.press("a", after=40)
    g.tick(30)
    check(f"{label}: the v5 file is refused like a damaged one (wSaveFileStatus 1)", g.r8("wSaveFileStatus") == 1, g.r8("wSaveFileStatus"))
    check(f"{label}: no CONTINUE entry", not g.on_screen("CONTINUE"))
    ram = bytes(g.pb.memory[b, 0xA000 + i] for b in range(4) for i in range(0x2000))
    g.close()
    check(f"{label}: the file is untouched", ram == data, [i for i in range(len(data)) if ram[i] != data[i]][:6])

g = GX("b93_downgrade_back", debug=False, sav=v5, rtc=rtc, feature="save-compat", video=False)
g.encounters = False
g.watch("MigrateToV5")
check("this release again: CONTINUE, version 5, no migration", g.continue_game() and g.r8("wGXSaveVersion") & 0x7F == S.CURRENT
      and g.hits["MigrateToV5"] == 0)
ram = bytes(g.pb.memory[b, 0xA000 + i] for b in range(4) for i in range(0x2000))
g.close()
check("this release again: nothing written at the load", ram == data)
shutil.rmtree(TMP, ignore_errors=True)
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
