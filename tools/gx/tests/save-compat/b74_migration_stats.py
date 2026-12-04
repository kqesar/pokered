"""B7.4: the party's stored stats at the migration (docs/natures.md, "The party's stored stats"): `RecalcPartyStats` computes the Attack,
Defense, Speed and Special of every party struct again with the derived nature, once the EVs are converted. The model is
nature_tools.recalc_party_struct (Gen 1's formula, the EVs, the nature after the +5, the cap), written from the plan
(section 5.2), on the ROM's own base stats.

  A. the v3 fixture (6 Pokémon: 2 eggs, a fainted one, a hurt one): after CONTINUE every party struct equals the model
     byte for byte (convert_struct, then recalc_party_struct); max HP, current HP, status, level and every other byte
     are those of the old file; the eggs and the fainted Pokémon are still at 0 HP; the file the migration wrote holds
     the same party; a Pokémon whose derived nature is neutral keeps the stats it had (the old ones were the formula's),
     a natured one moves by 10 % at most (floor), and at least one stat of the party changed;
  B. all 25 natures: 5 crafted copies of the fixture whose 6 party Pokémon got DVs chosen so that DerivedNature is each of
     the 25 natures (30 draws: every nature at least once, an egg and a fainted Pokémon among them): the same checks, the
     party equals the model, nothing but the 4 stats differs from the converted struct, and the nature is the wanted one;
  C. idempotence: the migrated file loads again with no byte changed (b73_v4_migration C) and a recomputation of the
     migrated struct gives the same stats (the model is a fixed point), so the step that a power cut repeats (a v4 party
     with a v3 version byte) changes nothing."""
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
SAV, RTC = FIX / "v3_14480da6.sav", FIX / "v3_14480da6.rtc"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="b74m_", dir=os.environ.get("GX_WORKDIR")))
A = S.A
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def party_offsets(sav):
    return [o for loc, i, o in S.struct_offsets(sav, "saved") if loc == "party"]


def load(label, sav, rtc):
    g = GX(label, debug=False, sav=sav, rtc=rtc, feature="save-compat")
    g.encounters = False
    check(f"{label}: CONTINUE", g.continue_game())
    g.settle(stable=20)
    return g


def party_wram(g):
    base = g.addr("wPartyMon1")
    return [bytes(g.mem(base + 44 * i + k) for k in range(44)) for i in range(g.r8("wPartyCount"))]


def model_party(old_party, base):
    return [N.recalc_party_struct(N.convert_struct(r), base) for r in old_party]


def finish(g, label):
    out, rtc = TMP / f"{label}.sav", TMP / f"{label}.rtc"
    g.stop_save(out, rtc)
    g.close()
    return bytearray(out.read_bytes()), rtc


def saved_party(sav):
    return [bytes(sav[o:o + 44]) for o in party_offsets(sav)]


orig = bytearray(SAV.read_bytes())
old_party = [bytes(orig[o:o + 44]) for o in party_offsets(orig)]
check("the fixture has a party of 6 (2 eggs, one fainted)", len(old_party) == 6 and sum(1 for r in old_party if r[1:3] == b"\0\0") >= 3,
      [r[1:3].hex() for r in old_party])

# ---------------------------------------------------------------- A. the fixture
g = load("b74_fixture", SAV, RTC)
BASE = N.rom_base_stats(g)
want = model_party(old_party, BASE)
got = party_wram(g)
check("A: every party struct equals the model (EVs converted, nature derived, 4 stats recomputed)", got == want,
      [(i, got[i].hex(), want[i].hex()) for i in range(6) if got[i] != want[i]][:2])
new_hp_ok = all(got[i][1:3] == old_party[i][1:3] and got[i][34:36] == old_party[i][34:36] for i in range(6))
check("A: current HP and max HP are the old ones (the nature never touches HP)", new_hp_ok,
      [(i, got[i][1:3].hex(), old_party[i][1:3].hex(), got[i][34:36].hex(), old_party[i][34:36].hex()) for i in range(6)][:3])
others = all(got[i][3:12] == old_party[i][3:12] and got[i][33] == old_party[i][33] and got[i][12:17] == old_party[i][12:17] for i in range(6))
check("A: status, types, moves, OT, experience, level and PP are the old ones", others)
check("A: the eggs and the fainted Pokémon are still at 0 HP",
      all(got[i][1:3] == b"\0\0" for i in range(6) if old_party[i][1:3] == b"\0\0") and sum(1 for i in range(6) if got[i][1:3] == b"\0\0") >= 3)
neutral_nat = lambda r: N.nature_effect(r[N.MON_NATURE], 0) == 0 and all(N.nature_effect(r[N.MON_NATURE], k) == 0 for k in range(4))
moved, same, within = 0, 0, True
for i in range(6):
    o_stats = [old_party[i][36 + 2 * k] << 8 | old_party[i][37 + 2 * k] for k in range(4)]
    n_stats = [got[i][36 + 2 * k] << 8 | got[i][37 + 2 * k] for k in range(4)]
    formula = [N.stat(BASE(got[i][0])[1 + k], (got[i][N.MON_DVS + k // 2] >> (4 if k % 2 == 0 else 0)) & 15, got[i][N.MON_EVS + 1 + k], got[i][33], False, 0, k)
               for k in range(4)]
    if neutral_nat(got[i]):
        same += n_stats == o_stats
    for k in range(4):
        within &= abs(n_stats[k] - formula[k]) <= formula[k] // 10 + 1
    moved += n_stats != o_stats
check("A: every stat is within 10 % of the neutral formula (floor); the party has natured Pokémon whose stats moved", within and moved >= 1, (moved, within))
check("A: a Pokémon whose derived nature is neutral keeps its old stats", same == sum(1 for r in got if neutral_nat(r)) , (same, [hex(r[N.MON_NATURE]) for r in got]))
file_a, rtc_a = finish(g, "a_migrated")
check("A: the migration save holds the same party, the current version (B9.3)", saved_party(file_a) == want and S.version(file_a) == S.CURRENT)

# ---------------------------------------------------------------- B. the 25 natures
def with_nature(raw, target, used):
    """A copy of the party struct whose DVs give DerivedNature `target` (the OT ID stays): the first DVs found from a
    seed that depends on the slot, to vary them."""
    r = bytearray(raw)
    for k in range(65536):
        dv = ((k * 40503 + used * 977) & 0xFFFF)
        r[N.MON_DVS], r[N.MON_DVS + 1] = dv >> 8, dv & 255
        if N.derived_nature(r[N.MON_DVS:N.MON_DVS + 2], r[N.MON_OTID:N.MON_OTID + 2]) == target:
            return bytes(r)
    raise AssertionError(target)


seen = set()
all_bad = []
for save_no in range(5):
    sav = bytearray(orig)
    wanted = []
    for slot, o in enumerate(party_offsets(sav)):
        target = (save_no * 6 + slot) % 25
        wanted.append(target)
        sav[o:o + 44] = with_nature(bytes(sav[o:o + 44]), target, save_no * 6 + slot)
        # a level for each Pokémon and EVs through the stat exp (a different one each: the 5 stats of the old struct)
        sav[o + 33] = (7 + 19 * (save_no * 6 + slot)) % 100 + 1
        for k in range(5):
            v = ((save_no * 6 + slot + 1) * (k + 3) * 2347) & 0xFFFF
            sav[o + 17 + 2 * k], sav[o + 18 + 2 * k] = v >> 8, v & 255
    S.fix_main_sum(sav)
    path = TMP / f"crafted{save_no}.sav"
    path.write_bytes(bytes(sav))
    old = [bytes(sav[o:o + 44]) for o in party_offsets(sav)]
    g = load(f"b74_crafted{save_no}", path, RTC)
    got = party_wram(g)
    want = model_party(old, BASE)
    natures = [r[N.MON_NATURE] & 31 for r in got]
    seen |= set(natures)
    if got != want or natures != wanted:
        all_bad.append((save_no, natures, wanted, [(i, got[i].hex(), want[i].hex()) for i in range(6) if got[i] != want[i]][:1]))
    for i in range(6):  # nothing but the 4 stats differs from the converted struct
        conv = N.convert_struct(old[i])
        diff_bytes = [k for k in range(44) if got[i][k] != conv[k]]
        if any(not 36 <= k <= 43 for k in diff_bytes):
            all_bad.append((save_no, i, "other bytes", diff_bytes))
    f, _ = finish(g, f"b_crafted{save_no}")
    if saved_party(f) != want:
        all_bad.append((save_no, "file"))
check("B: 5 crafted saves x 6 Pokémon (levels 1-100, varied EVs): the party equals the model, the nature is the wanted one, only the 4 stats "
      "differ from the converted struct, the file holds the same", not all_bad, all_bad[:2])
check("B: the 30 draws cover the 25 natures", seen == set(range(25)), sorted(set(range(25)) - seen))

# ---------------------------------------------------------------- C. the model is a fixed point (a repeated step changes nothing)
fixed = all(N.recalc_party_struct(r, BASE) == r for r in saved_party(file_a))
check("C: recomputing a migrated party struct gives the same bytes (the step a power cut repeats is a no-op)", fixed)
shutil.rmtree(TMP, ignore_errors=True)
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
