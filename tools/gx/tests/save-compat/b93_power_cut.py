"""B9.3: a power cut at any point of the v4 -> v5 migration leaves a file that loads to the same final state
(release ROM, the 8.0 fixtures; docs/save-v5.md "Power cut").

One load of each fixture (fixtures/v4_gx80.sav: the PIERRE STASE at the Day Care slot 1; v4_gx80_slot2.sav: slot 2)
records the cartridge RAM at the entry of each step of FinishMigration, the moment a cut would freeze it: MigrateToV5
(nothing written), MigrateToV5.sealSaved (slot 2 only: the stone in the saved copy, its checksum not yet),
SavePartyAndDexData (MigrateToV5 done: slot 2's stone in the play copy and in the saved copy with its checksum),
SaveGXExtData (the party written), SaveMainData (the extension block written, the main data still v4), and
SealMainChecksum#2 / SealGXExtSaved#1 (cuts inside a copy: #1 of SealMainChecksum is SavePartyAndDexData's seal, #2
SaveMainData's, the main data with version 5 copied and its checksum not). Each capture is loaded again (CONTINUE) and
  - before the main data, the file is still version 4 with the 8.0 structs (slot 2: the saved copy holds the stone, its
    checksum right) and the next load migrates it again;
  - the next load reaches version 5, the slot holds EVERSTONE exactly once, nothing else changed: the file written by
    that load equals the uninterrupted one, byte for byte (but the bytes of the main data that move by themselves);
  - the key case: cut after the block, slot 2 holds EVERSTONE in byte 24 of a v4 file. ConvertDayCare2Play skips a v4
    file, so the next load does not convert it as stat exp (and it passes the migration's test, nature_tools.is_v4);
  - the block copy changes nothing (M1 of the B9.3 review): a cut inside it keeps the slot and loads to the final file.
The one-instruction window between the saved byte and its checksum loses the block (slot 2 lost), and a cut inside the
main data copy is a destroyed file (stale checksum), as in any save of this game."""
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
TMP = pathlib.Path(tempfile.mkdtemp(prefix="b93p_", dir=os.environ.get("GX_WORKDIR")))
A = S.A
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def dump(gx):
    return bytes(gx.pb.memory[bank, a] for bank in range(4) for a in range(0xA000, 0xC000))


chan = [v[1] for n, v in S.SYM.items() if n.startswith("wChannel") and A("wMainDataStart") <= v[1] < A("wMainDataEnd")]
ALLOWED = {S.fpos(1, A("sMainData")) + a - A("wMainDataStart")
           for a in list(range(min(chan), max(chan) + 0x30)) + list(range(A("wPlayTimeHours"), A("wPlayTimeFrames") + 1))}
ALLOWED |= {S.fpos(1, A("sMainData")) + A("wCurMapTileset") - A("wMainDataStart"), S.fpos(1, A("sMainDataCheckSum"))}
BLOCK = range(S.fpos(1, A("sGXExtPlay")), S.fpos(1, A("sGXPCItemsChecksum")) + 1)
NEED_ALL = ["MigrateToV5#1", "SavePartyAndDexData#1", "SaveGXExtData#1", "SaveMainData#1", "SealMainChecksum#2", "SealGXExtSaved#1"]

for name, slot in (("v4_gx80", 1), ("v4_gx80_slot2", 2)):
    sav, rtc = FIX / f"{name}.sav", FIX / f"{name}.rtc"
    orig = bytearray(sav.read_bytes())
    gx = GX(f"b93_cut_{name}", debug=False, sav=sav, rtc=rtc, feature="save-compat", video=False)
    gx.encounters = False
    C = gx.const
    ITEM, EVERSTONE = C("MON_ITEM", "EVERSTONE")
    caps, counts = {}, {}
    NEED = NEED_ALL + (["MigrateToV5.sealSaved#1"] if slot == 2 else [])

    def at(label, *ns):
        bank, addr = gx.sym[label]

        def hook(_, label=label, ns=ns):
            counts[label] = counts.get(label, 0) + 1
            if counts[label] in ns:
                caps[f"{label}#{counts[label]}"] = dump(gx)
        gx.pb.hook_register(bank, addr, hook, label)

    at("MigrateToV5", 1)
    at("SavePartyAndDexData", 1)
    at("SaveGXExtData", 1)
    at("SaveMainData", 1)
    at("MigrateToV5.sealSaved", 1)  # slot 2: the saved byte written, its checksum not
    at("SealMainChecksum", 2)   # #1 SavePartyAndDexData's, #2 SaveMainData's: the main data (version 5) copied, its checksum not
    at("SealGXExtSaved", 1)     # the block copied, its checksum not
    check(f"{name}: CONTINUE", gx.continue_game())
    gx.settle(stable=20)
    final = TMP / f"{name}_final.sav"
    gx.stop_save(final, TMP / "final.rtc")
    gx.close()
    FINAL = bytearray(final.read_bytes())
    check(f"{name}: every cut point was reached", all(k in caps for k in NEED), sorted(caps))
    want_structs = []
    for ext in ("saved", "play"):
        for loc, i, raw in S.structs(orig, ext):
            raw = bytearray(raw)
            if loc == f"daycare{slot}":
                raw[ITEM] = EVERSTONE
            want_structs.append((loc, i, bytes(raw)))
    check(f"{name}: the uninterrupted load: version 5, the model's structs",
          S.version(FINAL) == S.CURRENT and [s for e in ("saved", "play") for s in S.structs(FINAL, e)] == want_structs)

    # what each capture holds
    dc2_item = S.fpos(1, A("sGXExtSaved")) + A("sGXDayCare2Mon") - A("sGXExtPlay") + ITEM
    stoned = bytearray(S.ext_saved(orig))
    if slot == 2:
        stoned[dc2_item - S.fpos(1, A("sGXExtSaved"))] = EVERSTONE
    # B10.6c: the party that FinishMigration saves is the refreshed one (the species' types, the stats of the base data)
    party_at = S.fpos(1, A("sPartyData"))
    mons_at = party_at + A("wPartyMons") - A("wPartyDataStart")
    refreshed = bytearray(orig)
    base = N.rom_base_stats(gx)
    for k in range(orig[party_at]):
        refreshed[mons_at + k * 44:mons_at + k * 44 + 44] = N.recalc_party_struct(bytes(orig[mons_at + k * 44:mons_at + k * 44 + 44]), base, egg=orig[party_at + 1 + k] == gx.const("EGG"))
    S.fix_main_sum(refreshed, keyed=True)  # the party differs, so the main checksum does
    for key in ("MigrateToV5#1", "SavePartyAndDexData#1", "SaveGXExtData#1"):
        d = bytearray(caps[key])
        want_saved = S.ext_saved(orig) if key == "MigrateToV5#1" else bytes(stoned)
        file_orig = refreshed if key == "SaveGXExtData#1" else orig  # (the party is saved after SavePartyAndDexData's entry)
        check(f"{name} {key}: the 8.0 file but the block (version 4, main data, boxes; the saved copy "
              f"{'as it was' if want_saved == S.ext_saved(orig) else 'with the stone of slot 2'}, its checksum right)",
              S.version(d) == 4 and S.main_sum_kind(d) == "keyed" and all(d[o] == file_orig[o] for o in range(len(d)) if o not in BLOCK)
              and S.ext_saved(d) == want_saved and S.ext_sum_ok(d))
    if slot == 2:
        d = bytearray(caps["MigrateToV5.sealSaved#1"])
        check(f"{name} MigrateToV5.sealSaved#1: the saved byte written, its checksum one store behind",
              d[dc2_item] == EVERSTONE and not S.ext_sum_ok(d) and S.version(d) == 4)
    d = bytearray(caps["SaveMainData#1"])
    dc2 = [r for l, _, r in S.structs(d, "saved") if l == "daycare2"]
    if slot == 2:
        check(f"{name} SaveMainData#1: the block is written (slot 2 holds the stone), the main data is still v4",
              S.version(d) == 4 and S.ext_sum_ok(d) and dc2 and dc2[0][ITEM] == EVERSTONE, (S.version(d), dc2[0][ITEM] if dc2 else None))
        check(f"{name} SaveMainData#1: that slot 2 struct fails 8.0's strict test but passes the migration's model (is_v4: the stone)",
              not N.is_strict_v4(dc2[0]) and N.is_v4(dc2[0]))
    else:
        check(f"{name} SaveMainData#1: the block is written, the main data is still v4 (Day Care slot 1 without the stone)",
              S.version(d) == 4 and S.ext_sum_ok(d)
              and d[S.fpos(1, A("sMainData")) + A("wDayCareMon") - A("wMainDataStart") + ITEM] == 0)

    for key in NEED:
        cut = TMP / f"{name}_{key.replace('#', '_')}.sav"
        cut.write_bytes(caps[key])
        g = GX(f"b93_cut_{name}_{key.replace('#', '_')}", debug=False, sav=cut, rtc=TMP / "final.rtc", feature="save-compat", video=False)
        g.encounters = False
        g.watch("MigrateToV5")
        g.watch("ConvertBoxMon")
        if key == "SealMainChecksum#2":
            g.tick(500)
            for _ in range(40):
                if g.on_screen("truite") or g.on_screen("NOUVELLE"):
                    break
                g.press("a", after=40)
            g.tick(30)
            check(f"{name} {key}: a stale checksum is a destroyed file (status 1), no CONTINUE",
                  g.r8("wSaveFileStatus") == 1 and not g.on_screen("CONTINUE"), g.r8("wSaveFileStatus"))
            g.close()
            continue
        check(f"{name} {key}: CONTINUE", g.continue_game())
        g.settle(stable=20)
        check(f"{name} {key}: version 5, migrated again at this load, every WRAM struct well formed, no struct converted "
              f"(slot 2 of a v4 file is not converted)",
              g.r8("wGXSaveVersion") & 0x7F == S.CURRENT and g.hits["MigrateToV5"] == 1 and g.hits["ConvertBoxMon"] == 0 and g.assert_v4_structs(),
              (g.hits["MigrateToV5"], g.hits["ConvertBoxMon"]))
        out = TMP / f"{name}_{key.replace('#', '_')}_out.sav"
        g.stop_save(out, TMP / "o.rtc")
        g.close()
        res = bytearray(out.read_bytes())
        diff = [o for o in range(len(res)) if res[o] != FINAL[o] and o not in ALLOWED]
        if key == "SealGXExtSaved#1":
            # the play copy equals the saved one (slot 2: MigrateToV5 wrote both), so the copy left the block as it was
            check(f"{name} {key}: the block copy changed nothing (its checksum holds, slot 2 kept): the file is the final one",
                  S.ext_sum_ok(bytearray(caps[key])) and not diff, diff[:8])
        elif key == "MigrateToV5.sealSaved#1":
            rest = [o for o in diff if o not in BLOCK]
            check(f"{name} {key}: the block is cleared (slot 2 lost: the one-instruction window), the rest is the final file",
                  not rest and not S.ext_saved(res)[0] and S.ext_sum_ok(res) and S.version(res) == S.CURRENT, (len(diff), len(rest)))
        else:
            check(f"{name} {key}: the file written by this load equals the uninterrupted one, byte for byte (one stone, no conversion)",
                  not diff, diff[:8])

shutil.rmtree(TMP, ignore_errors=True)
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
