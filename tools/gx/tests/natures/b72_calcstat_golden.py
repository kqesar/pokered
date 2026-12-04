"""B7.2, updated by B7.3: CalcStat / CalcStats live in a ROMX bank (section "Stats", engine/pokemon/stats.asm) behind two
homecall stubs in the home bank, and CeilSqrt16. B7.2 changed no behaviour (the stats were byte for byte Gen 1's formula
with the stat exp); B7.3 replaces the stat exp by EVs (save version 4), so the formula written again here in Python, from
the ROM's own base stats, is

    stat = ((Base + DV) * 2 + EV / 4) * Level / 100 + 5      (HP: + Level + 10), cap 999     (the nature has no effect yet)

  A. CalcStats for every species (193) at levels 1, 5, 50, 100 with DVs and EVs at their edges and random (party / box
     mode b = 1 and wild / trainer mode b = 0, which has no EVs), all 10 stat bytes equal the model; the registers the
     old routine kept are kept (hl, b; c = 5; de + 10), CalcStat keeps bc, de, hl;
  B. CalcStat alone for each of the 6 stats (c = 6: the Special's base and DV with the Sp. Def EV); the CalcSpDef split
     (Special DV, Sp. Def EV, the base Sp. Def table) for every species; the Mega stats of ComputeMegaStats for every
     Mega Evolution (the Sp. Def with its own EV);
  C. a real wild battle: the enemy's stats equal the model (b = 0) with the DVs the game drew;
  D. CeilSqrt16 for every value 0-65535 against Python (run by a loop in WRAM), registers kept;
  E. the ROM0 bytes freed (bank_space.py).
The conversion of an old save (stat exp -> EVs, every stat unchanged) is b73_ev_conversion_unit.py.
"""
import math
import os
import random
import re
import subprocess
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO
import breeding_tools as B
import nature_tools as NT

gx = GX("b72_calcstat_golden", debug=True, video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


rom = B.Rom(gx)
rng = random.Random(0x72)
N = C("NUM_POKEMON")
MON_EVS, MON_DVS, MON_MAXHP = C("MON_EVS", "MON_DVS", "MON_MAXHP")
STRUCT = gx.addr("wLoadedMon")          # a party-format struct, free on the overworld
BASE = STRUCT + MON_EVS - 1          # the hl CalcStat takes
OUT = STRUCT + MON_MAXHP
species = [i for i in range(1, C("NUM_POKEMON_INDEXES") + 1) if rom.dex(i) and rom.dex(i) <= N]
check("193 species", len(species) == N, len(species))


# ---------------------------------------------------------------- the model
def dvs_of(dv):
    atk, de, spd, spc = dv[0] >> 4, dv[0] & 15, dv[1] >> 4, dv[1] & 15
    return atk, de, spd, spc, (atk & 1) << 3 | (de & 1) << 2 | (spd & 1) << 1 | (spc & 1)


def stat(base, dv, ev, level, hp, consider=True):
    v = ((base + dv) * 2 + (ev // 4 if consider else 0)) * level // 100
    v += level + 10 if hp else 5
    return min(v, 999)


def model(sp, level, dv, evs, consider, nat=0):
    """The 5 stats [hp, atk, def, spd, spc] of CalcStats (EVs: HP, Atk, Def, Spe, SpA, SpD); `nat` is the nature byte
    (B7.4; the golden calls use 0, an invalid byte: neutral, the nature itself is b74_nature_unit.py)."""
    b = rom.base_stats(sp)
    atk, de, spd, spc, hpdv = dvs_of(dv)
    out = [stat(b[0], hpdv, evs[0], level, True, consider), stat(b[1], atk, evs[1], level, False, consider),
           stat(b[2], de, evs[2], level, False, consider), stat(b[3], spd, evs[3], level, False, consider),
           stat(b[4], spc, evs[4], level, False, consider)]
    return [out[0]] + [NT.apply_nature(out[k], nat, k - 1) for k in range(1, 5)]


def setup(dv, evs, level):
    gx.set_mem(STRUCT + C("MON_NATURE"), 0)  # no nature: neutral
    gx.w8("wEnemyMonNature", 0)
    for i, v in enumerate(evs):
        gx.set_mem(STRUCT + MON_EVS + i, v)
    gx.set_mem(STRUCT + MON_DVS, dv[0])
    gx.set_mem(STRUCT + MON_DVS + 1, dv[1])
    gx.w8("wCurEnemyLevel", level)


EDGE_EXPS = [[0] * 6, [252] * 6, [1, 3, 4, 5, 251, 252], [255, 128, 100, 63, 64, 250]]
EDGE_DVS = [(0x00, 0x00), (0xFF, 0xFF), (0xA5, 0x5A), (0x01, 0x10)]
LEVELS = (1, 5, 50, 100)
HMULT = 0xFF00 | (gx.sym["hMultiplicand"][1] & 0xFF)
spdef_base = lambda sp: rom.rom[rom.off("BaseSpecialDefense", rom.dex(sp) - 1)]
text = (REPO / "data/pokemon/mega_forms.asm").read_text()
forms = re.findall(r"^\t; MEGA_(\w+)\n\tdw (\w+)\n\tdb \w+\n\tdb\s+(\d+),\s+(\d+),\s+(\d+),\s+(\d+),\s+(\d+) ; atk def spd spa spd", text, re.M)
check("the Mega table has 20 forms", len(forms) == 20, len(forms))


def batch_driver(g):
    """Assembles a loop that runs GetMonHeader + CalcStats for up to 32 records (species, level, b, DVs, 6 EV
    bytes, 5 pad = 16 bytes) and copies the 10 stat bytes of each to a table; run in WRAM, because
    thousands of calls through gx.call would take half an hour. Returns (set_records, run, read_stats)."""
    mon_evs, mon_dvs, mon_maxhp = g.const("MON_EVS", "MON_DVS", "MON_MAXHP")
    st = g.addr("wLoadedMon")
    area = g.addr("wOverworldMap")
    code, var, recs, outs = area + 0x100, area + 0x180, area + 0x1A0, area + 0x3A0
    # var: +0 record pointer, +2 output pointer, +4 count, +5 b
    src = g.work / "stats_loop.asm"
    src.write_text(f"""
SECTION "t", ROM0[0]
Start:
.next
	ld a, [{var}]
	ld l, a
	ld a, [{var + 1}]
	ld h, a
	ld a, [hli]
	ld [{g.addr('wCurSpecies')}], a
	ld a, [hli]
	ld [{g.addr('wCurEnemyLevel')}], a
	ld a, [hli]
	ld [{var + 5}], a
	ld a, [hli]
	ld [{st + mon_dvs}], a
	ld a, [hli]
	ld [{st + mon_dvs + 1}], a
	ld de, {st + mon_evs}
	ld c, 6
.copyIn
	ld a, [hli]
	ld [de], a
	inc de
	dec c
	jr nz, .copyIn
	ld bc, 5
	add hl, bc
	ld a, l
	ld [{var}], a
	ld a, h
	ld [{var + 1}], a
	xor a ; a byte that is not a nature: neutral (the natures are tested by b74_nature_unit.py)
	ld [{st + g.const('MON_NATURE')}], a
	ld [{g.addr('wEnemyMonNature')}], a
	call {g.addr('GetMonHeader')}
	ld a, [{var + 5}]
	ld b, a
	ld hl, {st + mon_evs - 1}
	ld de, {st + mon_maxhp}
	call {g.addr('CalcStats')}
	ld a, [{var + 2}]
	ld e, a
	ld a, [{var + 3}]
	ld d, a
	ld hl, {st + mon_maxhp}
	ld c, 10
.copyOut
	ld a, [hli]
	ld [de], a
	inc de
	dec c
	jr nz, .copyOut
	ld a, e
	ld [{var + 2}], a
	ld a, d
	ld [{var + 3}], a
	ld a, [{var + 4}]
	dec a
	ld [{var + 4}], a
	jr nz, .next
	ret
""")
    subprocess.run(["rgbasm", "-o", str(g.work / "stats_loop.o"), str(src)], check=True)
    subprocess.run(["rgblink", "-x", "-o", str(g.work / "stats_loop.bin"), str(g.work / "stats_loop.o")], check=True)
    for i, byte in enumerate((g.work / "stats_loop.bin").read_bytes().rstrip(b"\0")):
        g.pb.memory[code + i] = byte
    g.sym["StatsLoop"] = (0, code)

    def run(records):
        """records: [(species, level, b, dv, exps)] (at most 32); returns the stats of each, 5 values."""
        assert len(records) <= 32
        for i, (sp, level, consider, dv, exps) in enumerate(records):
            row = [sp, level, int(consider), dv[0], dv[1]] + list(exps) + [0] * 5
            for k, byte in enumerate(row):
                g.pb.memory[recs + 16 * i + k] = byte
        for k, v in enumerate((recs & 255, recs >> 8, outs & 255, outs >> 8, len(records))):
            g.pb.memory[var + k] = v
        g.call("StatsLoop")
        return [[g.pb.memory[outs + 10 * i + 2 * k] << 8 | g.pb.memory[outs + 10 * i + 2 * k + 1] for k in range(5)]
                for i in range(len(records))]
    return run


def collect(g):
    """Runs every routine under test on the build `g` with draws that do not depend on it, and
    returns what each call gave: ([(args, got, registers)], one list per routine)."""
    rng = random.Random(0x72)
    st = g.addr("wLoadedMon")
    base, out = st + MON_EVS - 1, st + MON_MAXHP
    mem = lambda a: g.mem(a)

    def setup(dv, evs, level):
        g.set_mem(st + C("MON_NATURE"), 0)  # no nature: neutral
        g.w8("wEnemyMonNature", 0)
        for i, v in enumerate(evs):
            g.set_mem(st + MON_EVS + i, v)
        g.set_mem(st + MON_DVS, dv[0])
        g.set_mem(st + MON_DVS + 1, dv[1])
        g.w8("wCurEnemyLevel", level)

    res = {"stats": [], "stat": [], "spdef": [], "mega": [], "regs": []}
    run = batch_driver(g)
    todo = []
    for sp in species:
        for level in LEVELS:
            cases = [(EDGE_DVS[k % 4], EDGE_EXPS[k % 4]) for k in range(2)] + [
                ((rng.randrange(256), rng.randrange(256)), [rng.randrange(253) for _ in range(6)]) for _ in range(2)]
            for dv, exps in cases:
                for consider in (True, False):
                    todo.append((sp, level, consider, dv, exps))
    for i in range(0, len(todo), 32):
        for rec, got in zip(todo[i:i + 32], run(todo[i:i + 32])):
            sp, level, consider, dv, exps = rec
            res["stats"].append(((sp, level, dv, tuple(exps), consider), got))
    # the registers CalcStats gives back, on a sample (a call each)
    for sp in rng.sample(species, 30):
        g.w8("wCurSpecies", sp)
        g.call("GetMonHeader")
        for consider in (True, False):
            setup((rng.randrange(256), rng.randrange(256)), [rng.randrange(253) for _ in range(6)], rng.choice(LEVELS))
            r = g.call("CalcStats", {"HL": base, "D": out >> 8, "E": out & 0xFF, "B": int(consider), "C": 0x77})
            res["regs"].append(((sp, consider), (r["HL"] - base, r["B"], r["C"], (r["D"] << 8 | r["E"]) - out)))
    for sp in rng.sample(species, 20):
        g.w8("wCurSpecies", sp)
        g.call("GetMonHeader")
        dv, exps, level = (rng.randrange(256), rng.randrange(256)), [rng.randrange(253) for _ in range(6)], rng.choice(LEVELS)
        for consider in (True, False):
            for c in range(1, 7):
                setup(dv, exps, level)
                r = g.call("CalcStat", {"HL": base, "B": int(consider), "C": c, "D": 0x56, "E": 0x78})
                got = mem(HMULT + 1) << 8 | mem(HMULT + 2)
                res["stat"].append(((sp, c, level, dv, tuple(exps), consider), got,
                                    (r["HL"] - base, r["B"], r["C"], r["D"] << 8 | r["E"])))
    for sp in species:
        level = rng.choice(LEVELS)
        dv, exps = (rng.randrange(256), rng.randrange(256)), [rng.randrange(253) for _ in range(6)]
        for consider in (True, False):
            setup(dv, exps, 99)
            r = g.call("CalcSpDef", {"D": sp, "E": level, "B": int(consider), "HL": base})
            res["spdef"].append(((sp, level, dv, tuple(exps), consider), r["B"] << 8 | r["C"], g.r8("wCurEnemyLevel")))
    dest = g.addr("wBuffer")
    for i, (name, base_sp, *_rest) in enumerate(forms, 1):
        sp = C(base_sp)
        for level in (50, 100):
            dv, exps = (rng.randrange(256), rng.randrange(256)), [rng.randrange(253) for _ in range(6)]
            setup(dv, exps, 77)
            g.call("ComputeMegaStats", {"A": i, "B": sp, "C": level, "D": base >> 8, "E": base & 0xFF, "HL": dest})
            got = [mem(dest + 2 * k) << 8 | mem(dest + 2 * k + 1) for k in range(4)] + [g.r8("wMegaTemp") << 8 | g.r8("wMegaTemp", 1)]
            res["mega"].append(((name, level, dv, tuple(exps)), got, g.r8("wCurEnemyLevel")))
    return res


R = collect(gx)

# ---------------------------------------------------------------- A. CalcStats against the formula
bad = [(a, g, model(a[0], a[1], a[2], a[3], a[4])) for a, g in R["stats"] if g != model(a[0], a[1], a[2], a[3], a[4])]
check(f"CalcStats: {len(R['stats'])} calls (193 species x 4 levels x 4 cases x b = 0 / 1) = the Gen 1 formula", not bad and len(R["stats"]) == 193 * 4 * 4 * 2, bad[:3])
nreg = [(a, r) for a, r in R["regs"] if r != (0, int(a[1]), 5, 10)]
check("CalcStats: hl and b kept, c = 5, de advanced by 10 (as before)", not nreg and len(R["regs"]) == 60, nreg[:2])

# ---------------------------------------------------------------- B. CalcStat, CalcSpDef, Mega stats
def stat_model(sp, c, level, dv, evs, consider):
    if c < 6:
        return model(sp, level, dv, evs, consider)[c - 1]
    return stat(rom.base_stats(sp)[4], dvs_of(dv)[3], evs[5], level, False, consider)  # c = 6: the Special's base and DV, the Sp. Def EV


badc = [(a, g) for a, g, _ in R["stat"] if g != stat_model(a[0], a[1], a[2], a[3], a[4], a[5])]
check(f"CalcStat: {len(R['stat'])} calls (20 species x 6 stats x b = 0 / 1), each stat = the model (c = 6 included)", not badc and len(R["stat"]) == 240, badc[:3])
badreg = [(a, r) for a, _, r in R["stat"] if r != (0, int(a[5]), a[1], 0x5678)]
check("CalcStat: bc, de, hl kept", not badreg, badreg[:2])
bad = [(a, g) for a, g, lv in R["spdef"] if g != stat(spdef_base(a[0]), dvs_of(a[2])[3], a[3][5], a[1], False, a[4]) or lv != 99]
check("CalcSpDef: 386 calls (193 species x b = 0 / 1) = Special DV, Sp. Def EV, base Sp. Def; level kept",
      not bad and len(R["spdef"]) == 386, bad[:3])
bad = []
for (name, level, dv, exps), got, lv in R["mega"]:
    base_sp, atk, de_, spd, spa, spdef = next(f[1:] for f in forms if f[0] == name)
    a, d, s, spc = dvs_of(dv)[:4]
    want = [stat(int(atk), a, exps[1], level, False), stat(int(de_), d, exps[2], level, False),
            stat(int(spd), s, exps[3], level, False), stat(int(spa), spc, exps[4], level, False),
            stat(int(spdef), spc, exps[5], level, False)]
    if got != want or lv != 77:
        bad.append((name, level, got, want))
check("ComputeMegaStats: the 20 Megas at levels 50 and 100 = the form's base stats with the mon's DVs and EVs (Sp. Def: its own)",
      not bad and len(R["mega"]) == 40, bad[:3])

# ---------------------------------------------------------------- C. a real wild battle
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
bad = []
for mon, level in (("PIDGEY", 12), ("MEWTWO", 70), ("SNORLAX", 100)):
    gx.w8("wCurEnemyLevel", level)
    gx.w8("wCurOpponent", C(mon))
    assert gx.battle_menu(), "no battle"
    dv = (gx.r8("wEnemyMonDVs"), gx.r8("wEnemyMonDVs", 1))
    want = model(C(mon), level, dv, [0] * 6, False, gx.r8("wEnemyMonNature"))  # the nature the game drew (B7.4)
    got = [gx.r16("wEnemyMonMaxHP")] + [gx.r16("wEnemyMonAttack", 2 * i) for i in range(4)]
    if got != want:
        bad.append((mon, level, dv, got, want))
    if not gx.run_away():
        gx.win_battle()
    gx.settle()
    gx.wait_ready(extra=20)
check("wild battle: the enemy's stats (b = 0) equal the model with the DVs drawn", not bad, bad[:2])

# ---------------------------------------------------------------- D. CeilSqrt16
bank, addr = gx.sym["CeilSqrt16"]
HRAM_BANK = 0xFF00 | (gx.sym["hLoadedROMBank"][1] & 0xFF)
CODE, XBASE, OUTB = gx.addr("wOverworldMap") + 0x200, gx.addr("wOverworldMap") + 0x1F0, gx.addr("wOverworldMap") + 0x300
src = gx.work / "sqrt.asm"
src.write_text(f"""
SECTION "t", ROM0[0]
Start:
	ldh a, [{HRAM_BANK}]
	push af
	ld a, {bank}
	ldh [{HRAM_BANK}], a
	ld [$2000], a
	ld de, {OUTB}
	ld c, 0
.loop
	ld a, [{XBASE}]
	ld h, a
	ld l, c
	push bc
	push de
	call {addr}
	pop de
	pop bc
	ld [de], a
	inc de
	inc c
	jr nz, .loop
	pop af
	ldh [{HRAM_BANK}], a
	ld [$2000], a
	ret
""")
subprocess.run(["rgbasm", "-o", str(gx.work / "sqrt.o"), str(src)], check=True)
subprocess.run(["rgblink", "-x", "-o", str(gx.work / "sqrt.bin"), str(gx.work / "sqrt.o")], check=True)
for i, b in enumerate((gx.work / "sqrt.bin").read_bytes().rstrip(b"\0")):
    gx.pb.memory[CODE + i] = b
gx.sym["SqrtLoop"] = (0, CODE)
want_all = [0 if x == 0 else min(255, math.isqrt(x - 1) + 1) for x in range(65536)]
wrong = []
for hi in range(256):
    gx.pb.memory[XBASE] = hi
    gx.call("SqrtLoop")
    for lo in range(256):
        got = gx.pb.memory[OUTB + lo]
        if got != want_all[hi << 8 | lo]:
            wrong.append((hi << 8 | lo, got))
check("CeilSqrt16: every value 0-65535 = min(255, ceil(sqrt(x)))", not wrong, wrong[:5])
check("CeilSqrt16: known values", [want_all[v] for v in (0, 1, 2, 4, 5, 63504, 63505, 65025, 65026, 65535)] == [0, 1, 2, 2, 3, 252, 253, 255, 255, 255])
for x in (0, 1, 4, 5, 63504, 63505, 65535):
    r = gx.call("CeilSqrt16", {"HL": x, "B": 0x12, "C": 0x34, "D": 0x56, "E": 0x78})
    check(f"CeilSqrt16({x}) = {want_all[x]} and bc, de, hl kept", (r["A"], r["B"] << 8 | r["C"], r["D"] << 8 | r["E"], r["HL"]) ==
          (want_all[x], 0x1234, 0x5678, x), r)

# ---------------------------------------------------------------- E. ROM0
out = subprocess.run([sys.executable, str(REPO / "tools/gx/bank_space.py")], capture_output=True, text=True, cwd=REPO).stdout
m = re.search(r"ROM0: (\d+) bytes free", out)
check("ROM0: at least 300 bytes free (100 before this step, about 245 freed)", m and int(m.group(1)) >= 300, m and m.group(1))

gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
