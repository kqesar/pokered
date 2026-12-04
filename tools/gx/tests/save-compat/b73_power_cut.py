"""B7.3: a power cut at any point of the migration leaves a file that loads to the same final state
(release ROM, the v3 fixture, docs/natures.md "The migration save and a power cut").

One load of fixtures/v3_14480da6.sav records the cartridge RAM at the entry of each step (the moment a cut
would freeze it): before the first seal of the checksum, between the PC box conversions (before the 1st, 2nd, 17th, 41st and 74th struct of the 74 in
SRAM, before bank 3, before the box checksums), after the SRAM stage (before the Day Care slot 2 conversion),
at the entry of the three copies of the migration save (party, extension block, main data) and the end.
Each capture is a file a player could have: it is loaded again (CONTINUE) and
  - the WRAM Pokémon (party, current box, Day Care 1) are the model's (EVs exact, derived natures, nothing
    duplicated or lost; the party's stats are recomputed with the nature, b74_migration_stats.py);
  - the file written by that load equals the file of the uninterrupted load, byte for byte (but the bytes of the
    main data that move by themselves: music channels, play time), whichever step it was cut at;
  - the main checksum is keyed from the first SRAM box write on (MigrateToV4 seals it first, review N4 of B7.3: an
    older build refuses a half-migrated file); before that nothing changed and the file is the old v3 one.
Cuts inside a copy (the checksum is stale) are "file destroyed", as a cut in any save of this game; one in
the middle of the extension block leaves the block without its checksum, so the load clears it (the Day Care
slot 2 is lost: the existing limit of breeding.md, same as in a normal save), the rest of the file loads."""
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
SAV, RTC = FIX / "v3_14480da6.sav", FIX / "v3_14480da6.rtc"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="b73p_", dir=os.environ.get("GX_WORKDIR")))
A = S.A
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def dump(gx):
    return bytes(gx.pb.memory[bank, a] for bank in range(4) for a in range(0xA000, 0xC000))


orig = SAV.read_bytes()
sram_structs = [s for s in S.structs(orig) if s[0].startswith("box")]
check("the fixture has 74 Pokémon in the PC boxes", len(sram_structs) == 74, len(sram_structs))

gx = GX("b73_power_cut", debug=False, sav=SAV, rtc=RTC, feature="save-compat")
gx.encounters = False
caps = {}
counts = {}


def at(label, *ns):
    """Capture the cartridge RAM the n-th time `label` is entered, for each n (one hook per label)."""
    bank, addr = gx.sym[label]

    def hook(_):
        counts[label] = counts.get(label, 0) + 1
        if counts[label] in ns:
            caps[f"{label}#{counts[label]}"] = dump(gx)
    gx.pb.hook_register(bank, addr, hook, label)


at("ConvertBoxMon", 1, 2, 17, 41, 74)
at("ConvertSRAMBoxBank", 2)          # bank 3 not converted yet
at("RecalcBoxChecksums", 1)           # bank 2 converted, its checksums not
at("ConvertDayCare2Play", 1)          # the SRAM stage is over
at("SavePartyAndDexData", 1)          # the first copy of the migration save
at("SaveGXExtData", 1)                # the party is saved
at("SaveMainData", 1)                 # the block is saved
at("SealMainChecksum", 1, 2)          # 1: the file as it was loaded, the first seal not made; 2: the party's data copied, its checksum not (a cut in a copy)
at("SealGXExtSaved", 1)               # the block copied, its checksum not
check("CONTINUE", gx.continue_game())
gx.settle(stable=20)
final, final_rtc = TMP / "final.sav", TMP / "final.rtc"
gx.stop_save(final, final_rtc)
gx.close()
FINAL = bytearray(final.read_bytes())
need = ["SealMainChecksum#1", "ConvertBoxMon#1", "ConvertBoxMon#2", "ConvertBoxMon#17", "ConvertBoxMon#41", "ConvertBoxMon#74",
        "ConvertSRAMBoxBank#2", "RecalcBoxChecksums#1", "ConvertDayCare2Play#1", "SavePartyAndDexData#1",
        "SaveGXExtData#1", "SaveMainData#1", "SealMainChecksum#2", "SealGXExtSaved#1"]
check("every cut point was reached", all(k in caps for k in need), [k for k in need if k not in caps])

chan = [v[1] for n, v in S.SYM.items() if n.startswith("wChannel") and A("wMainDataStart") <= v[1] < A("wMainDataEnd")]
ALLOWED = {S.fpos(1, A("sMainData")) + a - A("wMainDataStart")
           for a in list(range(min(chan), max(chan) + 0x30)) + list(range(A("wPlayTimeHours"), A("wPlayTimeFrames") + 1))}
ALLOWED |= {S.fpos(1, A("sMainData")) + A("wCurMapTileset") - A("wMainDataStart"), S.fpos(1, A("sMainDataCheckSum"))}
v3 = [(l, i, r) for l, i, r in S.structs(bytearray(orig)) if l in ("party", "curbox", "daycare1")]
want_wram = {(l, i): N.convert_struct(r) for l, i, r in v3}

# what each capture holds
n_done = lambda d: sum(N.is_v4(r) for l, _, r in S.structs(d) if l.startswith("box"))
check("SealMainChecksum#1: the old file, untouched: plain checksum, version 3, no struct converted",
      S.main_sum_kind(bytearray(caps["SealMainChecksum#1"])) == "plain" and S.version(bytearray(caps["SealMainChecksum#1"])) == 3
      and n_done(caps["SealMainChecksum#1"]) == 0, "")
check("every cut after the first seal has the keyed checksum (an older build refuses the file, review N4)",
      all(S.main_sum_kind(bytearray(caps[k])) == "keyed" for k in need if k not in ("SealMainChecksum#1", "SealMainChecksum#2", "SealGXExtSaved#1")),
      {k: S.main_sum_kind(bytearray(caps[k])) for k in need})
check("ConvertBoxMon#1: no struct converted yet", n_done(caps["ConvertBoxMon#1"]) == 0, n_done(caps["ConvertBoxMon#1"]))
check("ConvertBoxMon#2: 1 struct converted", n_done(caps["ConvertBoxMon#2"]) == 1, n_done(caps["ConvertBoxMon#2"]))
check("ConvertBoxMon#17: 16 converted", n_done(caps["ConvertBoxMon#17"]) == 16, n_done(caps["ConvertBoxMon#17"]))
check("ConvertBoxMon#41: 40 converted", n_done(caps["ConvertBoxMon#41"]) == 40, n_done(caps["ConvertBoxMon#41"]))
check("ConvertBoxMon#74: 73 converted", n_done(caps["ConvertBoxMon#74"]) == 73, n_done(caps["ConvertBoxMon#74"]))
check("ConvertDayCare2Play: all 74 converted, the party and the block still v3",
      n_done(caps["ConvertDayCare2Play#1"]) == 74 and S.version(bytearray(caps["ConvertDayCare2Play#1"])) == 3
      and not any(N.is_v4(r) for l, _, r in S.structs(bytearray(caps["ConvertDayCare2Play#1"])) if l in ("party", "daycare2")))
d = bytearray(caps["SavePartyAndDexData#1"])
check("SavePartyAndDexData: keyed since the first seal, version 3, the file is the old one but the PC boxes",
      S.main_sum_kind(d) == "keyed" and S.version(d) == 3)
d = bytearray(caps["SaveGXExtData#1"])
check("SaveGXExtData: the party is v4, the version is still 3, the checksum is keyed (an older build refuses it)",
      all(N.is_v4(r) for l, _, r in S.structs(d) if l == "party") and S.version(d) == 3 and S.main_sum_kind(d) == "keyed")
d = bytearray(caps["SaveMainData#1"])
check("SaveMainData: party and block are v4, the version is still 3 (the byte is in the last copy)",
      all(N.is_v4(r) for l, _, r in S.structs(d) if l in ("party", "daycare2")) and S.version(d) == 3 and S.main_sum_kind(d) == "keyed")
check("SealMainChecksum#2: a stale checksum (cut inside a copy)", S.main_sum_kind(bytearray(caps["SealMainChecksum#2"])) is None)

# every capture loads to the same final state
for key in need:
    cut = TMP / f"{key.replace('#', '_')}.sav"
    cut.write_bytes(caps[key])
    g = GX(f"b73_cut_{key.replace('#', '_')}", debug=False, sav=cut, rtc=final_rtc, feature="save-compat")
    g.encounters = False
    destroyed = key == "SealMainChecksum#2"
    if destroyed:
        g.tick(500)
        for _ in range(40):
            if g.on_screen("truite") or g.on_screen("NOUVELLE"):
                break
            g.press("a", after=40)
        g.tick(30)
        check(f"{key}: a stale checksum is reported as a destroyed file (status 1), no CONTINUE",
              g.r8("wSaveFileStatus") == 1 and not g.on_screen("CONTINUE"), g.r8("wSaveFileStatus"))
        g.close()
        continue
    check(f"{key}: CONTINUE", g.continue_game())
    g.settle(stable=20)
    check(f"{key}: version 5 (B9.3), every WRAM struct v4", g.r8("wGXSaveVersion") & 0x7F == S.CURRENT and g.assert_v4_structs())
    got = {(l, i): (g.struct33(i, w)) for l, i, w in [("party", i, "party") for i in range(g.r8("wPartyCount"))]
           + [("curbox", i, "box") for i in range(g.r8("wBoxCount"))] + ([("daycare1", 0, "daycare")] if g.r8("wDayCareInUse") else [])}
    check(f"{key}: the party, the current box and Day Care 1 are the model's, nothing lost or duplicated",
          got == want_wram, [k for k in want_wram if got.get(k) != want_wram[k]][:3])
    out, out_rtc = TMP / f"{key.replace('#', '_')}_out.sav", TMP / "o.rtc"
    g.stop_save(out, out_rtc)
    g.close()
    res = bytearray(out.read_bytes())
    sealed = key == "SealGXExtSaved#1"
    d = [o for o in range(len(res)) if res[o] != FINAL[o] and o not in ALLOWED]
    if sealed:
        # the block has no checksum: cleared at the load (slot 2 lost), the rest is the final file's
        blk = range(S.fpos(1, A("sGXExtPlay")), S.fpos(1, A("sGXPCItemsChecksum")) + 1)
        d2 = [o for o in d if o not in blk]
        check(f"{key}: the block is cleared (slot 2 lost, the limit of every save), the rest of the file is the final one",
              not d2 and not any(S.ext_saved(res)[:1]) and S.ext_sum_ok(res), (len(d), len(d2)))
    else:
        check(f"{key}: the file written by this load equals the uninterrupted one, byte for byte", not d, d[:8])
    check(f"{key}: keyed checksum, version 5, 87 structs" if not sealed else f"{key}: keyed checksum, version 5",
          S.main_sum_kind(res) == "keyed" and S.version(res) == S.CURRENT and (sealed or len(S.structs(res)) == 87),
          (S.main_sum_kind(res), S.version(res)))

shutil.rmtree(TMP, ignore_errors=True)
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
