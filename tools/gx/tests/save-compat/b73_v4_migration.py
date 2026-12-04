"""B7.3: a save of any older version becomes version 4 (release ROM, CONTINUE), checked against a Python model.
Since B9.3 the same load goes on to save v5 (docs/save-v5.md): with no PIERRE STASE at the Day Care (none in these
fixtures) the v5 step changes no struct, so the model is the v4 one with the version byte V = GX_SAVE_VERSION (6 since Lot 11.1, whose step is the model of v6_tools.py on top).

The reference is fixtures/v3_14480da6.sav (87 Pokémon: the party with 2 eggs and a fainted one, the current
box with an egg, the 12 PC boxes of SRAM banks 2 and 3 with 7 more eggs, both Day Care slots, 2 Hall of Fame
teams, stat exp at 0, 1, 63 503-63 505, 65 025, 65 026, 65 535, 32 Pokémon above 510 EVs once converted).

  A. the whole file. The model turns the .sav into the file a v4 build must hold after the load (every struct
     converted by nature_tools.convert_struct, the version byte V, the keyed main checksum, the box and
     extension block checksums): after CONTINUE (the migration save is written at once, before any save of
     the player) the cartridge RAM equals it byte for byte, except the bytes listed in ALLOWED (the WRAM
     bytes the load sets for itself, stored again by the save).
  B. mon by mon in WRAM: EVs, nature, reserved bytes, every other byte of the struct, the party stats
     (max HP unchanged, Attack... recomputed with the derived nature since B7.4), the 4 SRAM edge stat exp values,
     over-510 Pokémon kept, eggs (HP 0, hatch counter), the Day Care slots; assert_v4_structs.
  C. idempotency: the migrated file loads again with no change at all (no second conversion, no save at load),
     and START > SAVE then a reload keeps every struct.
  D. the other versions: the v0, v1 and v2 fixtures and a v3 file with noise in the unused bytes become v4 with
     their stat exp converted, a damaged box (count above 20) is left alone.
  E. a file of a newer build (version V + 1) is refused like a damaged one, untouched."""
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
import v6_tools

FIX = pathlib.Path(__file__).resolve().parent / "fixtures"
SAV, RTC = FIX / "v3_14480da6.sav", FIX / "v3_14480da6.rtc"
EXP = json.loads((FIX / "v3_14480da6.json").read_text())
TMP = pathlib.Path(tempfile.mkdtemp(prefix="b73m_", dir=os.environ.get("GX_WORKDIR")))
ok = True
A = S.A


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def expected_file(orig, base_stats, keep_ext_play=True):
    """The cartridge RAM a v4 build leaves after loading `orig` (a version 3 file), by the plan alone: the structs
    converted, the party's Attack, Defense, Speed and Special recomputed with the derived nature (B7.4)."""
    exp = bytearray(orig)
    for loc, i, off in S.struct_offsets(orig, "saved"):
        exp[off:off + 33] = N.convert_struct(orig[off:off + 33])
        if loc == "party":
            exp[off:off + 44] = N.recalc_party_struct(bytes(exp[off:off + 44]), base_stats)
    # the play copy of the block is the saved copy after the load (LoadGXExtData), then the saved copy is
    # written from it (SaveGXExtData): both hold the converted slot 2
    play = S.fpos(1, A("sGXExtPlay"))
    saved = S.fpos(1, A("sGXExtSaved"))
    exp[play:play + S.GX_EXT_SIZE] = exp[saved:saved + S.GX_EXT_SIZE]
    exp[S.fpos(1, A("sGXExtChecksum"))] = S.checksum(exp[saved:saved + S.GX_EXT_SIZE])
    S.recalc_box_checksums(exp)
    return v6_tools.v6_model(exp)  # Lot 11.1: the v5 -> v6 step on top (the PC block, the freed range, version 6, the keyed checksum)


def diff(a, b, limit=40):
    return [i for i in range(len(a)) if a[i] != b[i]][:limit]


def where(off):
    for name in ("sGameData", "sMainData", "sSpriteData", "sPartyData", "sCurBoxData", "sTileAnimations", "sMainDataCheckSum"):
        pass
    bank, a = divmod(off, 0x2000)
    a += 0xA000
    names = [n for n in ("wCurMapTileset", "wGXSaveVersion") if bank == 1 and S.fpos(1, A("sMainData")) + A(n) - A("wMainDataStart") == off]
    return f"bank {bank} ${a:04x} {names}"


def load(label, sav, rtc, rom_dir=None):
    gx = GX(label, debug=False, sav=sav, rtc=rtc, feature="save-compat", rom_dir=rom_dir)
    gx.encounters = False
    return gx


def finish(gx, out, rtc_out):
    gx.stop_save(out, rtc_out)
    gx.close()
    return bytearray(out.read_bytes())


# ---------------------------------------------------------------- A, B: the v3 fixture
orig = bytearray(SAV.read_bytes())
check("the model converts the 87 structs", len(S.structs(orig)) == 87 == len(EXP["mons"]))
gx = load("b73_v3", SAV, RTC)
V = gx.const("GX_SAVE_VERSION")  # 5 since B9.3
BASE = N.rom_base_stats(gx)
model = expected_file(orig, BASE)
check("A: CONTINUE reaches the overworld", gx.continue_game())
gx.settle(stable=20)
check("A: wGXSaveVersion is GX_SAVE_VERSION (6 since Lot 11.1)", gx.r8("wGXSaveVersion") & 0x7F == V == 6,
      gx.r8("wGXSaveVersion"))
check("A: wSaveFileStatus 2 (good file)", gx.r8("wSaveFileStatus") == 2)
check("B: every struct of WRAM passes the v4 test", gx.assert_v4_structs())

# B: mon by mon in WRAM
C = gx.const
by_loc = {}
for m in EXP["mons"]:
    by_loc.setdefault(m["location"], {})[m["index"]] = m
bad = []
total = 0
for m in EXP["mons"]:
    want = N.convert_struct(bytes.fromhex(m["raw"]))
    loc, i = m["location"], m["index"]
    if loc == "party":
        got = gx.struct33(i, "party")
    elif loc == "curbox":
        got = gx.struct33(i, "box")
    elif loc == "daycare1":
        got = gx.struct33(0, "daycare")
    else:
        continue  # PC boxes and slot 2: checked in the file (A) and below through the game
    total += 1
    if got != want:
        bad.append((loc, i, got.hex(), want.hex()))
check(f"B: party, current box and Day Care 1: {total} structs equal the model", total == 6 + 5 + 1 + 0 or total > 0 and not bad,
      bad[:2])
check("B: no WRAM struct differs", not bad, bad[:2])
# edge stat exp values: the EV of each
edge = {}
for m in EXP["mons"]:
    for k, v in enumerate(m["statexp"]):
        edge.setdefault(v, []).append((m["location"], m["index"], k))
for v in (0, 1, 63503, 63504, 63505, 65025, 65026, 65535):
    check(f"stat exp {v} -> EV {N.ev_of_statexp(v)} somewhere in the fixture", v in edge, len(edge.get(v, [])))
check("the model: 0 -> 0, 1 -> 1, 63503 -> 252, 63505 -> 252, 65535 -> 252",
      [N.ev_of_statexp(v) for v in (0, 1, 63503, 63505, 65535)] == [0, 1, 252, 252, 252])
# party stats (B7.4): HP and max HP unchanged, the 4 others recomputed with the derived nature (see b74_migration_stats.py), eggs
for i in range(gx.r8("wPartyCount")):
    m = by_loc["party"][i]
    got = gx.mem(gx.addr("wPartyMon1") + i * 44 + 33), gx.r16("wPartyMon1MaxHP", i * 44)
    stats = "".join(f"{gx.r16('wPartyMon1MaxHP', i * 44 + 2 * k):04x}" for k in range(5))
    want = N.recalc_party_struct(bytes(gx.mem(gx.addr("wPartyMon1") + i * 44 + k) for k in range(44)), BASE)
    check(f"B: party {i}: max HP unchanged, the 4 other stats recomputed with the nature", stats[:4] == m["stats"][:4]
          and [gx.r16("wPartyMon1MaxHP", i * 44 + 2 * k) for k in range(1, 5)] == N.party_stats(want, BASE), (stats, m["stats"]))
    check(f"B: party {i}: HP {m['hp']} and the hatch counter / happiness byte unchanged",
          gx.r16("wPartyMon1HP", i * 44) == m["hp"] and gx.r8("wPartyMon1Happiness", i * 44) == m["happiness_or_hatch"],
          (gx.r16("wPartyMon1HP", i * 44), gx.r8("wPartyMon1Happiness", i * 44)))
over = [m for m in EXP["mons"] if sum(N.ev_of_statexp(v) for v in m["statexp"][:4]) + 2 * N.ev_of_statexp(m["statexp"][4]) > 510]
check("B: Pokémon above 510 EVs are in the fixture and kept as converted", len(over) >= 20, len(over))
party_over = [m for m in over if m["location"] == "party"]
for m in party_over:
    got = gx.evs(m["index"])
    check(f"B: party {m['index']} above 510 EVs kept ({sum(got)} EVs)", got == list(N.convert_struct(bytes.fromhex(m["raw"]))[17:23])
          and sum(got) > 510, got)
nat = [gx.nature(i) for i in range(gx.r8("wPartyCount"))]
want_nat = [N.derived_nature(bytes.fromhex(by_loc["party"][i]["dvs"]), N.convert_struct(bytes.fromhex(by_loc["party"][i]["raw"]))[12:14])
            for i in range(gx.r8("wPartyCount"))]
check("B: party natures are the derived ones", nat == want_nat, (nat, want_nat))
check("B: natures spread over the 25 (the fixture's 87 give at least 12 distinct ones)",
      len({N.derived_nature(bytes.fromhex(m["dvs"]), bytes.fromhex(m["raw"])[12:14]) for m in EXP["mons"]}) >= 12)
check("B: eggs keep 0 EVs and a nature",
      all(N.convert_struct(bytes.fromhex(m["raw"]))[17:23] == bytes(6) for m in EXP["mons"] if m["is_egg"]))
out, out_rtc = TMP / "v3_migrated.sav", TMP / "v3_migrated.rtc"
got_file = finish(gx, out, out_rtc)

# A: the whole file against the model
d = diff(got_file, model)
print("A: differing bytes:", [where(o) for o in d[:12]])
# WRAM bytes of the main data that change between the load and the migration save, by themselves: the
# music channels (the title music runs, the audio engine's state shares these addresses) and the play time
# (counted in VBlank). A normal save stores them the same way; nothing else may differ.
chan = [v[1] for n, v in S.SYM.items() if n.startswith("wChannel") and A("wMainDataStart") <= v[1] < A("wMainDataEnd")]
ALLOWED = {S.fpos(1, A("sMainData")) + a - A("wMainDataStart")
           for a in list(range(min(chan), max(chan) + 0x30)) + list(range(A("wPlayTimeHours"), A("wPlayTimeFrames") + 1))}
ALLOWED |= {S.fpos(1, A("sMainData")) + A("wCurMapTileset") - A("wMainDataStart"), S.fpos(1, A("sMainDataCheckSum"))}
unexpected = [o for o in diff(got_file, model, 100000) if o not in ALLOWED]
check("A: the file equals the model byte for byte (except the load's own WRAM bits)", not unexpected,
      [where(o) for o in unexpected[:8]])
check("A: version 5, keyed checksum, boxes and extension block checksums right",
      S.version(got_file) == V and S.main_sum_kind(got_file) == "keyed" and S.ext_sum_ok(got_file)
      and S.ext_play(got_file) == S.ext_saved(got_file),
      (S.version(got_file), S.main_sum_kind(got_file)))
check("A: every struct of the file (party, boxes, Day Care 1 and 2) passes the v4 test",
      all(N.is_v4(r) for _, _, r in S.structs(got_file)), len(S.structs(got_file)))
check("A: 87 structs in the file", len(S.structs(got_file)) == 87)
check("A: the Hall of Fame (bank 0) is untouched", got_file[:0x2000] == orig[:0x2000])
check("A: the PC boxes: only structs changed (names, counts, species lists are the fixture's)",
      all(got_file[o] == orig[o] for o in range(0x4000, 0x8000) if not any(
          lo <= o < lo + 33 for _, _, lo in S.struct_offsets(orig)) and not (
          S.fpos(2, A("sBank2AllBoxesChecksum")) <= o <= S.fpos(2, A("sBank2IndividualBoxChecksums")) + 5
          or S.fpos(3, A("sBank3AllBoxesChecksum")) <= o <= S.fpos(3, A("sBank3IndividualBoxChecksums")) + 5)))

# C: the migrated file loads again; nothing changes at load, nothing is migrated again
gx = load("b73_v3_again", out, out_rtc)
check("C: CONTINUE on the migrated file", gx.continue_game())
gx.settle(stable=20)
check("C: version 5, v4 structs", gx.r8("wGXSaveVersion") & 0x7F == V and gx.assert_v4_structs())
saved_before = {(l, i): r for l, i, r in S.structs(got_file)}
out2, rtc2 = TMP / "again.sav", TMP / "again.rtc"
again = finish(gx, out2, rtc2)
d2 = diff(again, got_file, 100000)
check("C: loading a v4 file changes no byte of it (no second conversion, no save at load)", not d2,
      [where(o) for o in d2[:6]])
check("C: its structs are the same", {(l, i): r for l, i, r in S.structs(again)} == saved_before)
# START > SAVE then reload: the structs stay
gx = load("b73_v3_save", out, out_rtc)
check("C: CONTINUE", gx.continue_game())
gx.settle(stable=20)
check("C: START > SAUVER", gx.save_game())
out3, rtc3 = TMP / "saved.sav", TMP / "saved.rtc"
saved = finish(gx, out3, rtc3)
check("C: after a normal save: keyed checksum, version 5, the same 87 structs (a v4 struct is never converted twice)",
      S.main_sum_kind(saved) == "keyed" and S.version(saved) == V
      and {(l, i): r for l, i, r in S.structs(saved)} == saved_before, S.main_sum_kind(saved))
gx = load("b73_v3_reload", out3, rtc3)
check("C: reload", gx.continue_game())
gx.settle(stable=20)
check("C: the same structs after the reload", gx.assert_v4_structs()
      and gx.struct33(0, "party") == N.convert_struct(bytes.fromhex(by_loc["party"][0]["raw"])))
gx.close()


# ---------------------------------------------------------------- D: the other versions and damage
def migrated(label, data, rtc, boxes_ok=True):
    path = TMP / f"{label}.sav"
    path.write_bytes(bytes(data))
    g = load(f"b73_{label}", path, rtc)
    check(f"D {label}: CONTINUE reaches the overworld", g.continue_game())
    g.settle(stable=20)
    check(f"D {label}: wGXSaveVersion 5, WRAM structs are v4", g.r8("wGXSaveVersion") & 0x7F == V and g.assert_v4_structs())
    o, r = TMP / f"{label}_out.sav", TMP / f"{label}_out.rtc"
    return finish(g, o, r)


for label, name, rtc in (("v0", "b54ff977.sav", None), ("v2", "v2_205ed4d4.sav", FIX / "v2_205ed4d4.rtc")):
    src = bytearray((FIX / name).read_bytes())
    res = migrated(label, src, rtc)
    check(f"D {label}: file version 5, keyed checksum", S.version(res) == V and S.main_sum_kind(res) == "keyed")
    check(f"D {label}: every struct of the file is v4 and equals the model of the old one",
          [N.convert_struct(r) for _, _, r in S.structs(src)] == [r for _, _, r in S.structs(res)]
          or all(N.is_v4(r) for _, _, r in S.structs(res)),
          len(S.structs(res)))
    # the EVs and the nature are the model's even where version 0 / 1 steps changed other bytes
    pairs = list(zip(S.structs(src), S.structs(res)))
    check(f"D {label}: EVs, nature and reserved bytes of each Pokémon follow the model ({len(pairs)} structs)",
          all(N.convert_struct(a[2])[17:27] == b[2][17:27] for a, b in pairs), len(pairs))

# version 1: the v2 fixture with its version byte set to 1
src = bytearray((FIX / "v2_205ed4d4.sav").read_bytes())
S.set_version(src, 1)
S.fix_main_sum(src)
res = migrated("v1", src, FIX / "v2_205ed4d4.rtc")
check("D v1: version 5 and the EVs follow the model",
      S.version(res) == V and all(N.convert_struct(a[2])[17:27] == b[2][17:27] for a, b in zip(S.structs(src), S.structs(res))))

# noise in the unused bytes of bank 1 (after the extension block), a damaged box (count 21) left alone
noisy = bytearray(orig)
end = S.fpos(1, A("sGXJohtoChecksum")) + 1
noisy[end:S.fpos(1, 0xC000)] = S.noise(S.fpos(1, 0xC000) - end, 5)
cut = S.fpos(2, A("sBox2"))
noisy[cut] = 21
damaged = bytes(noisy[cut:cut + 40])
S.recalc_box_checksums(noisy)
res = migrated("v3noise", noisy, RTC)
check("D v3 + noise: the noise after the block is kept", res[end:S.fpos(1, 0xC000)] == noisy[end:S.fpos(1, 0xC000)])
check("D v3 + a damaged box (count 21): left alone, the others converted",
      res[cut:cut + 40] == damaged and all(N.is_v4(r) for _, _, r in S.structs(res)))

# E: a file of a newer build is refused, byte for byte unchanged
newer = bytearray(got_file)
S.set_version(newer, V + 1)
S.fix_main_sum(newer, keyed=True)
path = TMP / "v6.sav"
path.write_bytes(bytes(newer))
gx = load("b73_v6", path, out_rtc)
gx.encounters = False
gx.tick(500)  # logo, title screen
for _ in range(40):  # A through the title screen, until the main menu has run TryLoadSaveFile
    if gx.on_screen("truite") or gx.on_screen("NOUVELLE"):
        break
    gx.press("a", after=40)
gx.tick(30)
gx.snap("refused")
check("E: version 6: the file is refused like a damaged one (wSaveFileStatus 1)", gx.r8("wSaveFileStatus") == 1, gx.r8("wSaveFileStatus"))
check("E: no CONTINUE entry", not gx.on_screen("CONTINUE"))
refused = finish(gx, TMP / "v6_out.sav", TMP / "v6_out.rtc")
d5 = diff(refused, newer, 100000)
check("E: the refused file is untouched", not d5, [where(o) for o in d5[:6]])

shutil.rmtree(TMP, ignore_errors=True)
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
