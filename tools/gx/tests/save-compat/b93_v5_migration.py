"""B9.3: a save WRITTEN BY THE 8.0 RELEASE (save v4) becomes save v5 at its first load (release ROM; docs/save-v5.md).

fixtures/v4_gx80.sav (make_v4_80_save.py: full party, 260 Pokémon in the boxes, a mint, Hidden Power, the PIERRE STASE
given to the Day Care gentleman, slot 1) and v4_gx80_slot2.sav (the stone given to the old woman, slot 2):
  A. CONTINUE: wGXSaveVersion 5; the migration save is written at once: version 5, keyed checksum, extension block
     checksum right; the PC boxes and the Hall of Fame (SRAM banks 0, 2, 3) are not written at all;
  B. the model: every Pokémon struct of the file is the 8.0 one, byte for byte, but the Day Care Pokémon of the stone's
     slot, whose byte 24 (the held item) is now EVERSTONE; the bits of sGXBreedFlags are not cleared (legacy) and the
     stone of the bag stays (D16); the WRAM regions of the JSON (names, party with the minted nature $83 and Hidden
     Power, bag, current box, Day Care slot 1) are 8.0's, but that byte;
  C. idempotency: the v5 file loads again with no write at all; START > SAUVER then a reload keeps every struct;
  D. a legacy bit with an empty Day Care slot gives no stone to anybody (slot 1 emptied in the file, keyed sum fixed);
  E. the slot 2 file: slot 2 (both copies of the extension block) holds EVERSTONE, slot 1 does not."""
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
TMP = pathlib.Path(tempfile.mkdtemp(prefix="b93m_", dir=os.environ.get("GX_WORKDIR")))
A = S.A
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def run(label, sav, rtc, save=False):
    """CONTINUE `sav` with the release ROM; returns (gx stopped, the cartridge RAM it left, WRAM regions read)."""
    gx = GX(label, debug=False, sav=sav, rtc=rtc, feature="save-compat", video=False)
    gx.encounters = False
    gx.watch("MigrateToV5", "SaveMainData")
    check(f"{label}: CONTINUE", gx.continue_game())
    gx.settle(stable=20)
    if save:
        check(f"{label}: START > SAUVER", gx.save_game())
    out = TMP / f"{label}.sav"
    return gx, out


def stop(gx, out):
    gx.stop_save(out, out.with_suffix(".rtc"))
    gx.close()
    return bytearray(out.read_bytes())


def banks(d, *bs):
    return b"".join(bytes(d[b * 0x2000:(b + 1) * 0x2000]) for b in bs)


C = None
for name in ("v4_gx80", "v4_gx80_slot2"):
    sav, rtc = FIX / f"{name}.sav", FIX / f"{name}.rtc"
    meta = json.loads((FIX / f"{name}.json").read_text())
    slot = meta["everstone_day_care_slot"]
    orig = bytearray(sav.read_bytes())
    check(f"{name}: the fixture is an 8.0 file: version 4, keyed, every struct strict v4 (bytes 24-26 and bits 5-6 at 0)",
          S.version(orig) == 4 and S.main_sum_kind(orig) == "keyed" and all(N.is_strict_v4(r) for _, _, r in S.structs(orig)),
          len(S.structs(orig)))
    gx, out = run(f"{name}_load", sav, rtc)
    C = gx.const
    EVERSTONE, ITEM = C("EVERSTONE"), C("MON_ITEM")
    flags_off = A("sGXBreedFlags") - A("sGXExtPlay")
    # ------------------------------------------------ A
    check(f"A {name}: wGXSaveVersion 5, MigrateToV5 ran once, one migration save", gx.r8("wGXSaveVersion") & 0x7F == S.CURRENT
          and gx.hits["MigrateToV5"] == 1 and gx.hits["SaveMainData"] == 1, (gx.r8("wGXSaveVersion"), gx.hits["MigrateToV5"]))
    check(f"A {name}: the bag still holds the PIERRE STASE (D16: the bag is not touched)", gx.bag_index("EVERSTONE") is not None)
    regions = {r["name"]: (r["sym"], bytes(w)) for r, w in N.refreshed_regions(meta["regions"], N.rom_base_stats(gx))}  # B10.6c
    for rname, (sym, want) in regions.items():
        want = list(want)
        if rname == "day care slot 1" and slot == 1:
            want[A("wDayCareMon") - A("wDayCareInUse") + ITEM] = EVERSTONE
        got = S.region_bytes(gx, {"sym": sym, "bytes": want})
        bad = [i for i in range(len(want)) if got[i] != want[i]]
        check(f"B {name}: {rname} is 8.0's" + (" but the held stone" if rname == "day care slot 1" and slot == 1 else ""), not bad, bad[:6])
    mint = gx.nature_byte(meta["mint_slot"])
    hp = gx.mem(gx.mon_addr(meta["hidden_power_slot"]) + C("MON_MOVES") + 3)
    check(f"B {name}: the minted nature ($83, ADAMANT, slot 0 = derived) and HIDDEN POWER are kept", mint == 0x80 | C("ADAMANT")
          and hp == C("HIDDEN_POWER"), (hex(mint), hp))
    res = stop(gx, out)
    check(f"A {name}: the file: version 5, keyed checksum, extension block checksum right",
          (S.version(res), S.main_sum_kind(res), S.ext_sum_ok(res)) == (S.CURRENT, "keyed", True), (S.version(res), S.main_sum_kind(res)))
    check(f"A {name}: SRAM banks 0, 2 and 3 (Hall of Fame, PC boxes) not written", banks(res, 0, 2, 3) == banks(orig, 0, 2, 3))
    want = []
    for ext in ("saved", "play"):
        for loc, i, raw in S.structs(orig, ext):
            raw = bytearray(raw)
            if loc == f"daycare{slot}":
                raw[ITEM] = EVERSTONE
            want.append((ext, loc, i, bytes(raw)))
    got = [(ext, loc, i, raw) for ext in ("saved", "play") for loc, i, raw in S.structs(res, ext)]
    check(f"B {name}: every struct of the file is 8.0's, the Day Care slot {slot} holds EVERSTONE ({len(got)} structs)",
          got == want, [(g[:3], g[3].hex()) for g, w in zip(got, want) if g != w][:3])
    check(f"B {name}: every struct of the file passes the struct test of the migration (is_v4: 8.0's test, the stone allowed)", all(N.is_v4(g[3]) for g in got))
    other = 2 if slot == 1 else 1
    check(f"B {name}: the other slot ({other}) holds nothing", all(g[3][ITEM] == 0 for g in got if g[1] == f"daycare{other}"))
    check(f"B {name}: sGXBreedFlags unchanged in both copies (the legacy bits are not cleared)",
          S.ext_play(res)[flags_off] == S.ext_play(orig)[flags_off] and S.ext_saved(res)[flags_off] == S.ext_saved(orig)[flags_off],
          hex(S.ext_saved(res)[flags_off]))
    # ------------------------------------------------ C
    gx, out2 = run(f"{name}_again", out, out.with_suffix(".rtc"))
    check(f"C {name}: the v5 file loads with no migration (MigrateToV5 0, no save)", gx.hits["MigrateToV5"] == 0 and gx.hits["SaveMainData"] == 0,
          (gx.hits["MigrateToV5"], gx.hits["SaveMainData"]))
    ram = bytes(gx.pb.memory[b, 0xA000 + i] for b in range(4) for i in range(0x2000))
    check(f"C {name}: loading the v5 file writes no byte", ram == bytes(res), [i for i in range(len(res)) if ram[i] != res[i]][:6])
    check(f"C {name}: START > SAUVER", gx.save_game())
    saved = stop(gx, out2)
    check(f"C {name}: after a save: version 5, keyed, the same structs", S.version(saved) == S.CURRENT and S.main_sum_kind(saved) == "keyed"
          and [s for s in S.structs(saved)] == [s for s in S.structs(res)])

# ------------------------------------------------ D: a legacy bit, an empty slot
d = bytearray((FIX / "v4_gx80.sav").read_bytes())
d[S.fpos(1, A("sMainData")) + A("wDayCareInUse") - A("wMainDataStart")] = 0
S.fix_main_sum(d, keyed=True)
path = TMP / "empty_slot1.sav"
path.write_bytes(bytes(d))
gx, out = run("empty_slot1", path, FIX / "v4_gx80.rtc")
dc = bytes(gx.mem(gx.addr("wDayCareMon") + i) for i in range(33))
res = stop(gx, out)
before = bytes(d[S.fpos(1, A("sMainData")) + A("wDayCareMon") - A("wMainDataStart"):][:33])
check("D: bit SLOT1 set, Day Care slot 1 empty: its (stale) struct is not given the stone, version 5",
      dc == before and dc[C("MON_ITEM")] == 0 and S.version(res) == S.CURRENT, dc.hex())
check("D: no struct of the file holds an item", not any(r[C("MON_ITEM")] for _, _, r in S.structs(res)))

shutil.rmtree(TMP, ignore_errors=True)
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
