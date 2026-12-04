"""A save WRITTEN BY THE 7.0 RELEASE (save v4) loaded by the current release ROM (Batch 8 final review M2).

fixtures/v4_gx70.sav + .rtc + .json (make_v4_70_save.py): the v3 fixture CONTINUEd and saved by the 7.0 release ROM;
the JSON holds what 7.0 had in WRAM right after that save. Since B9.3 the file is migrated to save v5 at this first
load (docs/save-v5.md); 7.0 had no PIERRE STASE at the Day Care, so the migration changes no Pokémon:
  1. CONTINUE reaches the overworld on the map and square of the save, version byte 5, every struct passes the
     struct test of the migration;
  2. loading wrote the v5 file at once: version byte 5 with the keyed checksum, every Pokémon struct of the file (party,
     boxes, both Day Care slots) byte for byte the 7.0 file's;
  3. player and rival names, ID, party (count, species, structs, OT names, nicknames, then the whole party area),
     money, badges, options, bag, current box (whole area), Day Care slot, Hall of Fame count: identical to 7.0's;
  4. START > SAUVER, then a new CONTINUE of that file: the same regions again."""
import json
import os
import pathlib
import shutil
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import save_tools as S
import nature_tools as N

FIX = pathlib.Path(__file__).resolve().parent / "fixtures"
SAV, RTC = FIX / "v4_gx70.sav", FIX / "v4_gx70.rtc"
EXP = json.loads((FIX / "v4_gx70.json").read_text())
TMP = pathlib.Path(tempfile.mkdtemp(prefix="v4_70_", dir=os.environ.get("GX_WORKDIR")))
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def load(label, sav, rtc):
    gx = GX(label, debug=False, sav=sav, rtc=rtc, feature="save-compat", video=False)
    gx.encounters = False
    check(f"{label}: CONTINUE reaches the overworld", gx.continue_game())
    check(f"{label}: map and square of the save", (gx.cur_map(), gx.r8("wXCoord"), gx.r8("wYCoord")) == (EXP["map"], EXP["x"], EXP["y"]),
          (gx.cur_map(), gx.r8("wXCoord"), gx.r8("wYCoord")))
    check(f"{label}: version byte 5, every struct passes the migration's test", gx.r8("wGXSaveVersion") & 0x7F == 5 and gx.assert_v4_structs(),
          gx.r8("wGXSaveVersion"))
    for r, want in N.refreshed_regions(EXP["regions"], N.rom_base_stats(gx)):  # B10.6c: the party gets the modern types and stats
        a = gx.addr(r["sym"])
        got = [gx.mem(a + i) for i in range(len(r["bytes"]))]
        bad = [i for i, (g, w) in enumerate(zip(got, want)) if g != w]
        check(f"{label}: {r['name']} identical to 7.0's ({len(got)} bytes)", not bad, f"diffs at {bad[:6]}" if bad else "")
    return gx


gx = load("1_head_loads_70_save", SAV, RTC)
file = SAV.read_bytes()
ram = bytes(gx.pb.memory[b, 0xA000 + i] for b in range(4) for i in range(0x2000))
check("2: loading wrote the v5 file: version 5, keyed checksum, extension block checksum valid",
      (S.version(ram), S.main_sum_kind(ram), S.ext_sum_ok(ram)) == (5, "keyed", True), (S.version(ram), S.main_sum_kind(ram)))
for ext in ("saved", "play"):
    before, after = S.structs(file, ext), S.structs(ram, ext)
    check(f"2: every Pokémon struct of the file unchanged ({ext} copy of the extension block; {len(after)} structs)",
          before == after and len(after) == 87, [(l, i) for (l, i, r), (_, _, q) in zip(before, after) if r != q][:4])
check("4: START > SAUVER", gx.save_game())
gx.stop_save(TMP / "saved.sav", TMP / "saved.rtc")
gx.close()
load("4_reload_after_save", TMP / "saved.sav", TMP / "saved.rtc").close()
shutil.rmtree(TMP, ignore_errors=True)
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
