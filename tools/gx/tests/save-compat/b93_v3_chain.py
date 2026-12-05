"""B9.3: a save older than v4 reaches v5 in ONE load (release ROM; docs/save-v5.md "Version chain").

For the v3 fixture (fixtures/v3_14480da6.sav: 87 Pokémon, both Day Care slots) and the v2 one (v0 and v1, whose
happiness step changes byte 7 and writes once more, reach v5 in b73_v4_migration.py D):
  - CONTINUE runs every step once: MigrateToV4 (the stat exp -> EVs conversion, b73_v4_migration.py checks it byte
    for byte), then MigrateToV5, then one migration save (FinishMigration: SaveMainData once);
  - wGXSaveVersion and the file's version byte are 5 at once (no intermediate v4 file is ever written: the version
    byte is in the last copy), keyed checksum;
  - every struct of the file is the v4 conversion of the old one (nature_tools.convert_struct) and no struct holds an
    item: the v3 extension block has no PIERRE STASE bit (bits 3-4 of sGXBreedFlags are 0 before 7.0);
  - a second load migrates nothing and writes nothing."""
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
TMP = pathlib.Path(tempfile.mkdtemp(prefix="b93c_", dir=os.environ.get("GX_WORKDIR")))
A = S.A
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


WATCH = ("MigrateToV4", "MigrateToV5", "FinishMigration", "SaveMainData")
for label, name, rtc in (("v3", "v3_14480da6.sav", "v3_14480da6.rtc"), ("v2", "v2_205ed4d4.sav", "v2_205ed4d4.rtc")):
    src = bytearray((FIX / name).read_bytes())
    rtc = FIX / rtc if rtc else None
    flags = S.ext_saved(src)[A("sGXBreedFlags") - A("sGXExtPlay")] if S.version(src) == 3 else 0
    check(f"{label}: the fixture is version {S.version(src)}, no PIERRE STASE bit", S.version(src) < 4 and not flags & 0x18, hex(flags))
    gx = GX(f"b93_chain_{label}", debug=False, sav=FIX / name, rtc=rtc, feature="save-compat", video=False)
    gx.encounters = False
    gx.watch(*WATCH)
    check(f"{label}: CONTINUE", gx.continue_game())
    gx.settle(stable=20)
    hits = [gx.hits[w] for w in WATCH]
    check(f"{label}: one load ran MigrateToV4, MigrateToV5, FinishMigration once each and SaveMainData 3 times (the migration save, then the two of MigrateToV7, Lot 15d)", hits == [1, 1, 1, 3], hits)
    check(f"{label}: wGXSaveVersion 5, every WRAM struct passes IsV5BoxMon", gx.r8("wGXSaveVersion") & 0x7F == S.CURRENT and gx.assert_v4_structs())
    out = TMP / f"{label}.sav"
    gx.stop_save(out, TMP / f"{label}.rtc")
    gx.close()
    res = bytearray(out.read_bytes())
    check(f"{label}: the file is version 5, keyed checksum", S.version(res) == S.CURRENT and S.main_sum_kind(res) == "keyed")
    got = [r for _, _, r in S.structs(res)]
    check(f"{label}: every struct is the v4 conversion of the old one, none holds an item ({len(got)} structs)",
          got == [N.convert_struct(r) for _, _, r in S.structs(src)] and not any(r[N.MON_ITEM] for r in got))
    g = GX(f"b93_chain_{label}_again", debug=False, sav=out, rtc=TMP / f"{label}.rtc", feature="save-compat", video=False)
    g.encounters = False
    g.watch(*WATCH)
    check(f"{label}: second load: CONTINUE, no step runs", g.continue_game() and [g.hits[w] for w in WATCH] == [0, 0, 0, 0],
          [g.hits[w] for w in WATCH])
    ram = bytes(g.pb.memory[b, 0xA000 + i] for b in range(4) for i in range(0x2000))
    g.close()
    check(f"{label}: second load: nothing written", ram == bytes(res))

shutil.rmtree(TMP, ignore_errors=True)
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
