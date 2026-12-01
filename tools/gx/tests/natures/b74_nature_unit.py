"""B7.4: the nature in CalcStat (engine/pokemon/stats.asm, docs/natures.md), by direct calls.

The model is nature_tools.stat, written again in Python from the plan (section 3.1): after the +5 and before the cap of
999, a raised stat is floor(s * 11 / 10), a lowered one floor(s * 9 / 10), HP is never changed; the nature of the
struct (b = 1) or wEnemyMonNature (b = 0, the enemy battle mon).

  A. every one of the 25 natures x the 6 stats of CalcStat (HP, Atk, Def, Spe, SpA and the Sp. Def of c = 6) x levels
     1, 50, 100 x 8 species (the lowest and highest base of each stat) x DVs and EVs at their bounds (0 / 0, 15 / 252,
     a mixed case), for b = 1 (the struct's nature byte) and b = 0 (wEnemyMonNature, no EVs), against the model;
  B. the 10 neutral-looking cases and the guard: a nature byte that is not a nature changes nothing (no marker, 25, 31,
     $7F, $FF with marker and 31), bits 5-6 (free) are ignored, the 5 neutral natures change nothing, and for each
     of the 20 others exactly one stat is raised and one lowered;
  C. the 999 cap (a maximal stat with a raised nature stays 999 and never wraps), the floors (a stat of 5 gives 5 and 4,
     of 10 gives 11 and 9: the natures at level 1), HP the same for all 25 natures;
  D. registers: CalcStat keeps bc, de, hl for every nature, and the `a` / flags the stub gives are not used (as B7.2);
  E. the Gen 1 Special: CalcStats (c = 5) applies the Sp. Atk column of the nature (a +A.SP nature raises the Special
     of the GEN 1 rules, a -A.SP lowers it), and CalcStats writes the 5 stored stats with the nature.
"""
import random
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import breeding_tools as B
import nature_tools as N

gx = GX("b74_nature_unit", debug=True, video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


rom = B.Rom(gx)
rng = random.Random(0x74)
MON_EVS, MON_DVS, MON_NATURE, MON_MAXHP = C("MON_EVS", "MON_DVS", "MON_NATURE", "MON_MAXHP")
ST = gx.addr("wLoadedMon")
species = [i for i in range(1, C("NUM_POKEMON_INDEXES") + 1) if rom.dex(i) and rom.dex(i) <= C("NUM_POKEMON")]

# the species with the lowest and highest base of each of the 5 stats (their ids are what GetMonHeader takes)
base = {sp: rom.base_stats(sp) for sp in species}
picked = []
for k in range(5):
    picked += [min(species, key=lambda sp: (base[sp][k], sp)), max(species, key=lambda sp: (base[sp][k], sp))]
picked = list(dict.fromkeys(picked))[:8]
check("8 species with extreme bases", len(picked) == 8, [(gx.species[s], base[s]) for s in picked])

MARK = 0x80


def dvs_of(dv):
    atk, de, spd, spc = dv[0] >> 4, dv[0] & 15, dv[1] >> 4, dv[1] & 15
    return atk, de, spd, spc, (atk & 1) << 3 | (de & 1) << 2 | (spd & 1) << 1 | (spc & 1)


def model(sp, c, level, dv, evs, consider, nat):
    """The stat c (1 HP .. 5 Special, 6 Sp. Def) CalcStat gives, from the model."""
    b = base[sp]
    atk, de, spd, spc, hpdv = dvs_of(dv)
    ev = (lambda i: evs[i]) if consider else (lambda i: 0)
    if c == 1:
        return N.stat(b[0], hpdv, ev(0), level, True, nat, None)
    dvc = {2: atk, 3: de, 4: spd, 5: spc, 6: spc}[c]
    return N.stat(b[c - 1] if c < 6 else b[4], dvc, ev(c - 1), level, False, nat, c - 2)


def driver(g):
    """A loop in WRAM (thousands of gx.call would take hours): up to 48 records (species, level, b, DV, DV, 6 EVs,
    nature byte, c, 3 pad = 16 bytes), each: the struct at wLoadedMon filled, wEnemyMonNature set, GetMonHeader, CalcStat;
    the 2 bytes of hMultiplicand + 1 are copied to a table and bc, de, hl are compared with what they were."""
    area = g.addr("wOverworldMap")
    hm = 0xFF00 | (g.sym["hMultiplicand"][1] & 0xFF)
    code, var, recs, outs = area, area + 0x100, area + 0x110, area + 0x410
    # var: +0 record pointer, +2 output pointer, +4 count, +5 b, +6 c, +7 registers kept (0 if so)
    src = g.work / "nature_loop.asm"
    src.write_text(f"""
SECTION "t", ROM0[0]
LOAD "run", WRAM0[{code}]
Start:
	ld a, 0
	ld [{var + 7}], a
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
	ld [{ST + MON_DVS}], a
	ld a, [hli]
	ld [{ST + MON_DVS + 1}], a
	ld de, {ST + MON_EVS}
	ld c, 6
.copyIn
	ld a, [hli]
	ld [de], a
	inc de
	dec c
	jr nz, .copyIn
	ld a, [hli]
	ld [{ST + MON_NATURE}], a
	ld [{g.addr('wEnemyMonNature')}], a
	ld a, [hli]
	ld [{var + 6}], a
	inc hl
	inc hl
	inc hl
	ld a, l
	ld [{var}], a
	ld a, h
	ld [{var + 1}], a
	call {g.addr('GetMonHeader')}
	ld a, [{var + 5}]
	ld b, a
	ld a, [{var + 6}]
	ld c, a
	ld hl, {ST + MON_EVS - 1}
	ld de, $5A3C
	call {g.addr('CalcStat')}
	ld a, d
	cp $5A
	jr nz, .bad
	ld a, e
	cp $3C
	jr nz, .bad
	ld a, h
	cp {(ST + MON_EVS - 1) >> 8}
	jr nz, .bad
	ld a, l
	cp {(ST + MON_EVS - 1) & 0xFF}
	jr nz, .bad
	ld a, c
	ld [{var + 8}], a
	ld a, [{var + 6}]
	ld hl, {var + 8}
	cp [hl]
	jr nz, .bad
	ld a, b
	ld hl, {var + 5}
	cp [hl]
	jr z, .good
.bad
	ld a, 1
	ld [{var + 7}], a
.good
	ld a, [{var + 2}]
	ld e, a
	ld a, [{var + 3}]
	ld d, a
	ldh a, [{hm + 1}]
	ld [de], a
	inc de
	ldh a, [{hm + 2}]
	ld [de], a
	inc de
	ld a, e
	ld [{var + 2}], a
	ld a, d
	ld [{var + 3}], a
	ld a, [{var + 4}]
	dec a
	ld [{var + 4}], a
	jp nz, .next
	ret
ENDL
""")
    import subprocess
    subprocess.run(["rgbasm", "-o", str(g.work / "nature_loop.o"), str(src)], check=True)
    subprocess.run(["rgblink", "-x", "-o", str(g.work / "nature_loop.bin"), str(g.work / "nature_loop.o")], check=True)
    for i, byte in enumerate((g.work / "nature_loop.bin").read_bytes().rstrip(b"\0")):
        g.pb.memory[code + i] = byte
    g.sym["NatureLoop"] = (0, code)

    def run(records):
        """records: [(species, level, b, dv, evs, nature byte, c)] (at most 48); returns [(value, regs_kept)]."""
        assert len(records) <= 48
        for i, (sp, level, consider, dv, evs, nat, c) in enumerate(records):
            row = [sp, level, int(consider), dv[0], dv[1]] + list(evs) + [nat, c, 0, 0, 0]
            for k, byte in enumerate(row):
                g.pb.memory[recs + 16 * i + k] = byte
        for k, v in enumerate((recs & 255, recs >> 8, outs & 255, outs >> 8, len(records))):
            g.pb.memory[var + k] = v
        g.call("NatureLoop")
        kept = g.pb.memory[var + 7] == 0
        return [g.pb.memory[outs + 2 * i] << 8 | g.pb.memory[outs + 2 * i + 1] for i in range(len(records))], kept
    return run


run = driver(gx)


def batch(records):
    """Runs the records through the driver and returns (got list, all registers kept)."""
    out, kept_all = [], True
    for i in range(0, len(records), 48):
        got, kept = run(records[i:i + 48])
        out += got
        kept_all &= kept
    return out, kept_all


# ---------------------------------------------------------------- A. 25 natures x 6 stats x 3 levels x 8 species x bounds
cases = [((0x00, 0x00), [0] * 6), ((0xFF, 0xFF), [252] * 6), ((0xA5, 0x5A), [4, 63 * 4, 100, 252, 200, 31])]
records, wants = [], []
for nat in range(25):
    for c in range(1, 7):
        for level in (1, 50, 100):
            for sp in picked:
                dv, evs = cases[(nat + c + level + sp) % 3]
                for consider in (True, False):
                    records.append((sp, level, consider, dv, evs, MARK | nat, c))
                    wants.append(model(sp, c, level, dv, evs, consider, MARK | nat))
got, kept = batch(records)
bad = [(r, g, w) for r, g, w in zip(records, got, wants) if g != w]
check(f"A: {len(records)} CalcStat calls (25 natures x 6 stats x 3 levels x 8 species x b = 0 / 1) equal the model", not bad and len(records) == 25 * 6 * 3 * 8 * 2, bad[:3])
check("D: bc, de, hl kept by every one of them", kept)
# every case, not only the one picked by the rotation, for 3 species (the three DV / EV cases)
records, wants = [], []
for nat in range(25):
    for c in range(1, 7):
        for dv, evs in cases:
            for sp in picked[:3]:
                records.append((sp, 100, True, dv, evs, MARK | nat, c))
                wants.append(model(sp, c, 100, dv, evs, True, MARK | nat))
got, kept = batch(records)
bad = [(r, g, w) for r, g, w in zip(records, got, wants) if g != w]
check(f"A: {len(records)} more at level 100 with each of the 3 DV / EV cases", not bad, bad[:3])

# ---------------------------------------------------------------- B. the guard and the effects
sp = picked[0]
dv, evs = (0xA5, 0x5A), [0, 40, 40, 40, 40, 40]
neutral = {c: model(sp, c, 100, dv, evs, True, 0) for c in range(1, 7)}
records, wants = [], []
for nat, why in ((0x00, "no marker, nature 0"), (0x13, "no marker, nature 19"), (0x19 | MARK, "25"), (0x1F | MARK, "31"), (0x7F, "bit 7 clear, 31"),
                 (0xFF, "marker, 31"), (0x80 + 25, "marker, 25"), (0x60 | 3, "bits 5-6 without marker")):
    for c in range(2, 7):
        records.append((sp, 100, True, dv, evs, nat, c))
        wants.append(neutral[c])
got, _ = batch(records)
check("B: a byte that is not a nature (no marker, 25-31) is neutral: every stat = the neutral formula",
      got == wants, [(hex(r[5]), r[6], g, w) for r, g, w in zip(records, got, wants) if g != w][:3])
records, wants = [], []
for nat in range(25):
    for c in range(2, 7):
        records.append((sp, 100, True, dv, evs, MARK | 0x60 | nat, c))  # bits 5-6 set: free, ignored
        wants.append(model(sp, c, 100, dv, evs, True, MARK | nat))
got, _ = batch(records)
check("B: bits 5-6 of the nature byte are free and ignored (125 calls)", got == wants, [(hex(r[5]), r[6], g, w) for r, g, w in zip(records, got, wants) if g != w][:3])
records = [(sp, 100, True, dv, evs, MARK | nat, c) for nat in range(25) for c in range(1, 7)]
got, _ = batch(records)
effects = {}
for r, g in zip(records, got):
    nat, c = r[5] & 31, r[6]
    effects.setdefault(nat, {})[c] = 0 if g == neutral[c] else 1 if g > neutral[c] else 2
shape_ok = True
shape_bad = []
for nat, e in effects.items():
    neutral_nat = nat // 5 == nat % 5
    ups = [c for c, v in e.items() if v == 1]
    downs = [c for c, v in e.items() if v == 2]
    want_up, want_down = [] if neutral_nat else [nat // 5 + 2], [] if neutral_nat else [nat % 5 + 2]
    if e[1] != 0 or ups != want_up or downs != want_down:
        shape_ok = False
        shape_bad.append((nat, e))
check("B: HP never changes; the 5 neutral natures (0, 6, 12, 18, 24) change nothing; each of the 20 others raises its stat "
      "(nature / 5) and lowers its stat (nature mod 5), nothing else (Gen 3+ table)", shape_ok, shape_bad[:2])
names = ["HARDY", "LONELY", "BRAVE", "ADAMANT", "NAUGHTY", "BOLD", "DOCILE", "RELAXED", "IMPISH", "LAX", "TIMID", "HASTY",
         "SERIOUS", "JOLLY", "NAIVE", "MODEST", "MILD", "QUIET", "BASHFUL", "RASH", "CALM", "GENTLE", "SASSY", "CAREFUL", "QUIRKY"]
known = {"ADAMANT": (2, 5), "MODEST": (5, 2), "JOLLY": (4, 5), "TIMID": (4, 2), "BOLD": (3, 2), "CALM": (6, 2), "CAREFUL": (6, 5),
         "IMPISH": (3, 5), "NAUGHTY": (2, 6), "SASSY": (6, 4), "BRAVE": (2, 4), "QUIET": (5, 4), "RELAXED": (3, 4), "NAIVE": (4, 6),
         "LAX": (3, 6), "GENTLE": (6, 3), "HASTY": (4, 3), "MILD": (5, 3), "RASH": (5, 6), "LONELY": (2, 3)}
bad = [(n, effects[names.index(n)]) for n, (up, down) in known.items()
       if [c for c, v in effects[names.index(n)].items() if v == 1] != [up] or [c for c, v in effects[names.index(n)].items() if v == 2] != [down]]
check("B: the well-known natures (Adamant +Atk -SpA, Modest +SpA -Atk, Jolly +Spe -SpA, Timid +Spe -Atk, Bold +Def -Atk, Calm +SpD -Atk, "
      "Careful +SpD -SpA, Impish +Def -SpA, Naughty +Atk -SpD, Sassy +SpD -Spe...) match Bulbapedia", not bad, bad[:2])

# ---------------------------------------------------------------- C. floors and the cap
# level 1, DVs 0, EV 0, a small base: ((base + 0) * 2) * 1 / 100 + 5 = 5; raised floor(5.5) = 5, lowered floor(4.5) = 4
tiny = min(species, key=lambda s: base[s][1])
records = [(tiny, 1, True, (0, 0), [0] * 6, MARK | 1, 2),   # LONELY: +Atk
           (tiny, 1, True, (0, 0), [0] * 6, MARK | 5, 2),   # BOLD: -Atk
           (tiny, 1, True, (0, 0), [0] * 6, MARK, 2)]       # HARDY
got, _ = batch(records)
check("C: floors at level 1: a stat of 5 is 5 raised (floor 5.5), 4 lowered (floor 4.5), 5 neutral", got == [5, 4, 5], got)
# level 255 is out of the game's range but a valid byte: ((base + 15) * 2 + 63) * 255 needs the 3-byte Multiply and Divide
# (the biggest base of the game: Steelix's 200 Defense, a raw stat of 1262)
big = max(species, key=lambda s: base[s][2])
records = [(big, 255, True, (0xFF, 0xFF), [252] * 6, MARK | n, 3) for n in (0, 5, 6, 1)]  # neutral, BOLD +Def, DOCILE, LONELY -Def
got, _ = batch(records)
want = [N.stat(base[big][2], 15, 252, 255, False, MARK | n, 1) for n in (0, 5, 6, 1)]
check(f"C: level 255, {gx.species[big]} Defense (raw 1262): neutral, raised, a neutral nature and lowered (1135) all end at the cap: 999 x 4",
      got == want and got == [999] * 4, (got, want))
# a raw stat just under the cap, raised: the cap applies after the nature (910-999 -> 1001-1098 -> 999); just over, lowered
# (1000-1110 -> 900-999): the floor, then no cap
cases = {}
for sp_ in species:
    for k in (1, 2, 3, 4):
        for lv in range(1, 256):
            raw_s = ((base[sp_][k] + 15) * 2 + 63) * lv // 100 + 5
            if 910 <= raw_s <= 999 and "up" not in cases:
                cases["up"] = (sp_, k, lv, raw_s)
            if 1000 <= raw_s <= 1110 and "down" not in cases:
                cases["down"] = (sp_, k, lv, raw_s)
check("C: the search found a raw stat of 910-999 and one of 1000-1110", set(cases) == {"up", "down"}, cases)
for key in ("up", "down"):
    sp_, k, lv, raw_s = cases[key]
    i = k - 1  # the stat in the NATURE_STAT_* order
    nat = MARK | (i * 5 + (i + 1) % 5 if key == "up" else ((i + 1) % 5) * 5 + i)  # a nature that raises / lowers it
    want = N.stat(base[sp_][k], 15, 252, lv, False, nat, k - 1)
    got, _ = batch([(sp_, lv, True, (0xFF, 0xFF), [252] * 6, nat, k + 1)])
    check(f"C: a raw stat of {raw_s} ({gx.species[sp_]} stat {k + 1} level {lv}) {'raised' if key == 'up' else 'lowered'} "
          f"(nature {nat & 31}): {want}, never above 999", got == [want] and want <= 999 and want != raw_s, (got, want))
sp_, k, lv, _ = cases["up"]
check("C: the raised case is capped at 999 after the nature; the lowered one is under it",
      N.stat(base[sp_][k], 15, 252, lv, False, MARK | ((k - 1) * 5 + k % 5), k - 1) == 999)
# at level 100 the highest uncapped stat is 608 (base 255), 668 raised: the cap never reaches a natured stat of the game
records = [(sp_, 100, True, (0xFF, 0xFF), [252] * 6, MARK | 1, c) for sp_ in species for c in (2, 3, 4, 5, 6)]
got, _ = batch(records)
check("C: at level 100 with 252 EVs no raised stat of the 193 species reaches the cap (the plan's 613 bound)", max(got) < 999 and max(got) <= 700, max(got))

# HP: the same for all 25 natures
sp = picked[0]
dv, evs = (0xA5, 0x5A), [0, 40, 40, 40, 40, 40]
records = [(sp, 100, True, dv, evs, MARK | n, 1) for n in range(25)]
got, _ = batch(records)
check("C: HP is the same for the 25 natures", len(set(got)) == 1 and got[0] == neutral[1], set(got))

# ---------------------------------------------------------------- E. CalcStats and the Gen 1 Special
stats_addr = ST + MON_MAXHP
for nat, label in ((15, "MODEST (+Sp. Atk -Atk)"), (13, "JOLLY (+Spe -Sp. Atk)"), (0, "HARDY")):
    sp = picked[1]
    dv, evs = (0x73, 0x9C), [10, 20, 30, 40, 50, 60]
    for i, v in enumerate(evs):
        gx.set_mem(ST + MON_EVS + i, v)
    gx.set_mem(ST + MON_DVS, dv[0])
    gx.set_mem(ST + MON_DVS + 1, dv[1])
    gx.set_mem(ST + MON_NATURE, MARK | nat)
    gx.w8("wCurSpecies", sp)
    gx.call("GetMonHeader")
    gx.w8("wCurEnemyLevel", 77)
    gx.call("CalcStats", {"HL": ST + MON_EVS - 1, "D": stats_addr >> 8, "E": stats_addr & 0xFF, "B": 1})
    got = [gx.mem(stats_addr + 2 * k) << 8 | gx.mem(stats_addr + 2 * k + 1) for k in range(5)]
    want = [model(sp, c, 77, dv, evs, True, MARK | nat) for c in range(1, 6)]
    check(f"E: CalcStats with {label}: the 5 stored stats (the Special is the Sp. Atk column) = the model", got == want, (got, want))
check("E: the MODEST Special (+Sp. Atk) is above the neutral one, the JOLLY one below (GEN 1 rules: Special = Sp. Atk)",
      model(picked[1], 5, 77, (0x73, 0x9C), [10, 20, 30, 40, 50, 60], True, MARK | 15) > model(picked[1], 5, 77, (0x73, 0x9C), [10, 20, 30, 40, 50, 60], True, MARK)
      > model(picked[1], 5, 77, (0x73, 0x9C), [10, 20, 30, 40, 50, 60], True, MARK | 13))
gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
