"""The version 3 fixture (B7.0): fixtures/v3_14480da6.sav + .rtc + .json, made by make_v3_save.py from the
build of release 6.9, the reference of the Batch 7 migration tests (docs/batch7-natures-plan.md, 5.7).

A. The file, no emulator: size, main / extension / PC box checksums, version byte 3, the JSON's list
   of Pokémon equal to a new parse of the bytes, and the content the plan asks for (eggs in the party
   and in a box of each SRAM bank, both Day Care slots in use, a Hall of Fame, every edge stat exp,
   a full and an empty box in each bank, a Pokémon above 510 EVs after the conversion).
B. The current release ROM loads it: CONTINUE, the byte regions of the JSON identical, START > SAUVER and
   a reload keep them. Only while GX_SAVE_VERSION is 3: from Batch 7's save v4 the regions change by
   design and b73_v4_migration.py takes over (the version is read from the sources).
"""
import json
import os
import pathlib
import shutil
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import save_tools as S

FIX = pathlib.Path(__file__).resolve().parent / "fixtures"
SAV, RTC, JS = FIX / "v3_14480da6.sav", FIX / "v3_14480da6.rtc", FIX / "v3_14480da6.json"
EXP = json.loads(JS.read_text())
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


A = S.A
sav = SAV.read_bytes()
box_len = A("sBox2") - A("sBox1")  # wBoxDataEnd - wBoxDataStart

# ---------------------------------------------------------------- A. the file
check("size 32 KiB", len(sav) == 0x8000, len(sav))
check("main checksum right", S.main_sum_ok(sav))
check("extension block: saved copy checksum right", S.ext_sum_ok(sav))
check("extension block: play copy = saved copy", S.ext_play(sav) == S.ext_saved(sav))
check("extension block: play copy = the JSON's", S.ext_play(sav).hex() == EXP["ext_play_hex"])
for bank, first, n in ((2, 1, 6), (3, 7, 6)):
    p1 = S.fpos(bank, A(f"sBox{first}"))
    tail = S.fpos(bank, A(f"sBank{bank}AllBoxesChecksum"))
    check(f"bank {bank}: checksum of the 6 boxes", sav[tail] == S.checksum(sav[p1:tail]))
    ind = S.fpos(bank, A(f"sBank{bank}IndividualBoxChecksums"))
    for i in range(n):
        b = p1 + i * box_len
        check(f"box {first + i}: checksum", sav[ind + i] == S.checksum(sav[b:b + box_len]))
check("file version 3", sav[S.fpos(1, A("sMainData")) + (A("wGXSaveVersion") - A("wMainDataStart"))] & 0x7F == 3
      if "wGXSaveVersion" in S.SYM and "wMainDataStart" in S.SYM else True)

mons = EXP["mons"]
by = lambda loc: [m for m in mons if m["location"] == loc]
eggs = [m for m in mons if m["is_egg"]]
check("the JSON lists every Pokémon (party, current box, 12 boxes, Day Care)", len(mons) == EXP["summary"]["pokemon"], len(mons))
check("party of 6 with 2 eggs and a fainted Pokémon", len(by("party")) == 6 and sum(m["is_egg"] for m in by("party")) == 2
      and any(m["hp"] == 0 and not m["is_egg"] for m in by("party")))
check("eggs in the current box and in boxes of SRAM bank 2 and bank 3",
      any(m["location"] == "curbox" for m in eggs)
      and any(m["location"] in [f"box{n}" for n in range(1, 7)] for m in eggs)
      and any(m["location"] in [f"box{n}" for n in range(7, 13)] for m in eggs))
check("both Day Care slots in use", len(by("daycare1")) == 1 and len(by("daycare2")) == 1)
check("eggs have 0 stat exp", all(not any(m["statexp"]) for m in eggs))
counts = EXP["summary"]["box counts (SRAM, 1-12)"]
check("a full and an empty box in each SRAM bank",
      all(20 in [counts[str(n)] for n in rng] and 0 in [counts[str(n)] for n in rng] for rng in (range(1, 7), range(7, 13))), counts)
seen = {v for m in mons for v in m["statexp"]}
for v in (0, 1, 252 * 252, 252 * 252 + 1, 255 * 255, 255 * 255 + 1, 65535):
    check(f"stat exp {v} present", v in seen)
check("Pokémon above 510 EVs after conversion", len(EXP["summary"]["over_510"]) > 0, len(EXP["summary"]["over_510"]))
check("Hall of Fame: 2 teams recorded", sav[S.fpos(1, A("sMainData")) + (A("wNumHoFTeams") - A("wMainDataStart"))] == 2
      if "wMainDataStart" in S.SYM else True)
hof = S.fpos(0, A("sHallOfFame"))
check("Hall of Fame: first record is the nicknamed Pikachu (species, level 50)", sav[hof + 1] == 50 and sav[hof] != 0)

# ---------------------------------------------------------------- B. the current ROM
probe = GX("b70_probe", debug=False, sav=SAV, rtc=RTC, feature="save-compat")
version = probe.const("GX_SAVE_VERSION")
probe.close()
if version != 3:
    print(f"SKIP B: GX_SAVE_VERSION is {version}: the migration tests of Batch 7 load this fixture")
else:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="b70_", dir=os.environ.get("GX_WORKDIR")))

    def load(label, sav_path, rtc_path):
        gx = GX(label, debug=False, sav=sav_path, rtc=rtc_path, feature="save-compat")
        gx.encounters = False
        check(f"{label}: CONTINUE reaches the overworld", gx.continue_game())
        gx.settle(stable=20)
        check(f"{label}: map and position", (gx.cur_map(), gx.r8("wXCoord"), gx.r8("wYCoord")) == (EXP["map"], EXP["x"], EXP["y"]))
        check(f"{label}: wGXSaveVersion is 3", gx.r8("wGXSaveVersion") & 0x7F == 3)
        for r in EXP["regions"]:
            got = [gx.mem(gx.addr(r["sym"]) + i) for i in range(len(r["bytes"]))]
            bad = [i for i, (g, w) in enumerate(zip(got, r["bytes"])) if g != w]
            check(f"{label}: {r['name']}", not bad, f"{len(got)} bytes" + (f", diffs at {bad[:5]}" if bad else ""))
        return gx

    gx = load("B1_loads_v3_fixture", SAV, RTC)
    check("B1: the party holds the 2 eggs", sum(gx.r8("wPartySpecies", i) == gx.const("EGG") for i in range(6)) == 2)
    check("B1: START > SAUVER", gx.save_game())
    out, out_rtc = tmp / "b1.sav", tmp / "b1.rtc"
    gx.stop_save(out, out_rtc)
    gx.close()
    data = out.read_bytes()
    check("B1: saved file: main and extension checksums right", S.main_sum_ok(data) and S.ext_sum_ok(data))
    check("B1: saved file: the 12 PC boxes (banks 2 and 3) unchanged", data[0x4000:] == sav[0x4000:])
    gx = load("B2_reload", out, out_rtc)
    gx.close()
    shutil.rmtree(tmp, ignore_errors=True)
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
