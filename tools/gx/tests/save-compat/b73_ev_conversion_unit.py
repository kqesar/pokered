"""B7.3: the stat exp -> EV conversion of the migration, for all 65 536 stat exp values (unit, debug ROM).

  A. ConvertBoxMon (the routine the migration runs on every struct) on 65 536 structs whose five stat exp words are
     (r, r + 13107, r + 2 * 13107, ...) mod 65 536, so every value goes through every one of the five slots: the
     EVs are min(252, ceil(sqrt(x))) (Python, independent of CeilSqrt16), the Sp. Def EV is the Special's, the nature
     is the derived one, the 3 reserved bytes are 0, the struct passes the v4 test, and a struct that already
     passes it is not touched (a second conversion changes nothing); registers kept. A loop in WRAM does the
     calls (thousands of gx.call would take hours).
  B. The bonus equality of docs/natures.md, "Migration, save version 4": for every stat exp x, floor(EV / 4) equals the old stat exp bonus
     floor(min(255, ceil(sqrt(x))) / 4) (and 0 for x = 0), in Python for all 65 536 values;
  C. through the ROM: 600 random Pokémon (species, level, DVs, five stat exp): the stats CalcStats gives from the
     converted struct (b = 1) equal Gen 1's formula with the stat exp and the derived nature (B7.4: before it, without
     any nature), the Sp. Def (CalcSpDef) equals Gen 2's formula with the Special stat exp and the nature's Sp. Def column; the stats of the migrated edges (0, 1, 63 504, 63 505, 65 535) too."""
import random
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import breeding_tools as B
import nature_tools as N

gx = GX("b73_ev_conversion", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


# ---------------------------------------------------------------- B (pure Python)
bad = [x for x in range(65536) if N.old_bonus(x) != N.ev_of_statexp(x) // 4]
check("B: floor(EV / 4) = the old stat exp bonus for all 65 536 values", not bad, bad[:5])
check("B: EV = min(252, ceil(sqrt(x))): 0 -> 0, 1 -> 1, 63 504 -> 252, 63 505 -> 252, 65 535 -> 252, 65 025 -> 252",
      [N.ev_of_statexp(x) for x in (0, 1, 63504, 63505, 65535, 65025)] == [0, 1, 252, 252, 252, 252])
check("B: the old bonus: 0 -> 0 (b = 1), 63 504 -> 63, 63 505 -> 63, 65 535 -> 63", [N.old_bonus(x) for x in (0, 63504, 63505, 65535)] == [0, 63, 63, 63])

# ---------------------------------------------------------------- A
S = gx.addr("wLoadedMon")
MON_EVS, MON_DVS, MON_NATURE, MON_OTID = C("MON_EVS"), C("MON_DVS"), C("MON_NATURE"), C("MON_OTID")
area = gx.addr("wOverworldMap")
code, var, table, out = area, area + 0x60, area + 0x70, area + 0x70 + 64 * 10
BANK, ADDR = gx.sym["ConvertBoxMon"]
BATCH = 64
src = f"""
SECTION "t", ROM0[0]
Start:
	ldh a, [{gx.addr('hLoadedROMBank')}]
	ld [{var + 2}], a ; the bank to come back to
	ld hl, {table}
	ld de, {out}
	ld a, {BATCH}
	ld [{var}], a
.next
	push hl
	push de
	ld de, {S + MON_EVS}
	ld c, 10
.copyIn
	ld a, [hli]
	ld [de], a
	inc de
	dec c
	jr nz, .copyIn
	ld a, {BANK}
	ldh [{gx.addr('hLoadedROMBank')}], a
	ld [$2000], a
	ld hl, {S}
	call {ADDR}
	ld a, [{var + 2}]
	ldh [{gx.addr('hLoadedROMBank')}], a
	ld [$2000], a
	pop de
	ld hl, {S + MON_EVS}
	ld c, 7
.copyOut
	ld a, [hli]
	ld [de], a
	inc de
	dec c
	jr nz, .copyOut
	pop hl
	ld bc, 10
	add hl, bc
	ld a, [{var}]
	dec a
	ld [{var}], a
	jr nz, .next
	ret
"""
N.run_in_wram(gx, src, code, "convert")
# the struct: OT ID and DVs fixed, so the nature is a constant
OT, DV = (0x12, 0x34), (0x5A, 0x3C)
for i, b in enumerate(OT):
    gx.set_mem(S + MON_OTID + i, b)
for i, b in enumerate(DV):
    gx.set_mem(S + MON_DVS + i, b)
want_nature = N.V4_MARK | N.derived_nature(DV, OT)
bad, v4_bad = [], 0
for first in range(0, 65536, BATCH):
    recs = []
    for r in range(first, first + BATCH):
        recs.append([(r + k * 13107) % 65536 for k in range(5)])
    for i, words in enumerate(recs):
        for k, w in enumerate(words):
            gx.set_mem(table + 10 * i + 2 * k, w >> 8)
            gx.set_mem(table + 10 * i + 2 * k + 1, w & 255)
    gx.call("Prog_convert", max_frames=3000)
    for i, words in enumerate(recs):
        got = bytes(gx.mem(out + 7 * i + k) for k in range(7))
        evs = [N.ev_of_statexp(w) for w in words]
        want = bytes(evs + [evs[4], want_nature])
        if got != want:
            bad.append((words, got.hex(), want.hex()))
check("A: 65 536 structs: EVs = min(252, ceil(sqrt(x))) in each of the 5 slots, Sp. Def = Sp. Atk, the derived nature", not bad, bad[:2])
check("A: the reserved bytes 24-26 are 0 and the struct is v4 after the last conversion",
      [gx.mem(S + MON_NATURE + 1 + i) for i in range(3)] == [0, 0, 0] and N.is_v4(bytes(gx.mem(S + i) for i in range(33))))

# a v4 struct is not converted again: bytes and registers
before = bytes(gx.mem(S + i) for i in range(33))
r = gx.call("ConvertBoxMon", {"HL": S, "B": 0x12, "C": 0x34, "D": 0x56, "E": 0x78, "A": 0x9A})
after = bytes(gx.mem(S + i) for i in range(33))
check("A: a second conversion changes nothing", before == after)
check("A: ConvertBoxMon keeps every register", (r["HL"], r["B"], r["C"], r["D"], r["E"], r["A"]) == (S, 0x12, 0x34, 0x56, 0x78, 0x9A),
      {k: hex(v) for k, v in r.items()})

# ---------------------------------------------------------------- C
rom = B.Rom(gx)
rng = random.Random(0x7303)
species = [i for i in range(1, C("NUM_POKEMON_INDEXES") + 1) if rom.dex(i) and rom.dex(i) <= C("NUM_POKEMON")]
EDGES = [0, 1, 4, 63503, 63504, 63505, 65025, 65026, 65535, 255, 256, 12345]


def old_stat(base, dv, exp, level, hp, nat=0, which=None):
    """Gen 1's stat with the stat exp bonus, then (B7.4) the nature of the converted struct and the cap."""
    return N.apply_nature(((base + dv) * 2 + N.old_bonus(exp)) * level // 100 + (level + 10 if hp else 5), nat, None if hp else which)


bad = []
for n in range(600):
    sp = rng.choice(species)
    level = rng.choice((1, 5, 20, 50, 77, 100))
    dv = (rng.randrange(256), rng.randrange(256))
    exps = [rng.choice(EDGES) if rng.random() < 0.5 else rng.randrange(65536) for _ in range(5)]
    for i, w in enumerate(exps):
        gx.set_mem(S + MON_EVS + 2 * i, w >> 8)
        gx.set_mem(S + MON_EVS + 2 * i + 1, w & 255)
    for i, b in enumerate(OT):
        gx.set_mem(S + MON_OTID + i, b)
    for i, b in enumerate(dv):
        gx.set_mem(S + MON_DVS + i, b)
    if N.is_v4(bytes(gx.mem(S + i) for i in range(33))):
        continue  # (a stat exp pattern that looks like v4: out of reach in play)
    gx.call("ConvertBoxMon", {"HL": S})
    gx.w8("wCurSpecies", sp)
    gx.call("GetMonHeader")
    gx.w8("wCurEnemyLevel", level)
    out_at = S + C("MON_MAXHP")
    gx.call("CalcStats", {"HL": S + MON_EVS - 1, "D": out_at >> 8, "E": out_at & 255, "B": 1})
    got = [gx.mem(out_at + 2 * k) << 8 | gx.mem(out_at + 2 * k + 1) for k in range(5)]
    base = rom.base_stats(sp)
    atk, df, spd, spc = dv[0] >> 4, dv[0] & 15, dv[1] >> 4, dv[1] & 15
    hpdv = (atk & 1) << 3 | (df & 1) << 2 | (spd & 1) << 1 | (spc & 1)
    nat = gx.mem(S + MON_NATURE)  # the derived nature (the migration's), applied since B7.4
    want = [old_stat(base[0], hpdv, exps[0], level, True), old_stat(base[1], atk, exps[1], level, False, nat, 0),
            old_stat(base[2], df, exps[2], level, False, nat, 1), old_stat(base[3], spd, exps[3], level, False, nat, 2),
            old_stat(base[4], spc, exps[4], level, False, nat, 3)]
    r = gx.call("CalcSpDef", {"D": sp, "E": level, "B": 1, "HL": S + MON_EVS - 1})
    sd = r["B"] << 8 | r["C"]
    sd_base = rom.rom[rom.off("BaseSpecialDefense", rom.dex(sp) - 1)]
    want_sd = old_stat(sd_base, spc, exps[4], level, False, nat, 4)
    if got != want or sd != want_sd:
        bad.append((gx.species[sp], level, dv, exps, got, want, sd, want_sd))
check("C: 600 random Pokémon: the stats from the converted struct equal Gen 1's formula with the stat exp and the derived nature; the Sp. Def Gen 2's", not bad, bad[:2])
gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
