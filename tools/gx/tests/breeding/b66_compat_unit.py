"""B6.6: compatibility of the two Day Care mons (unit). CheckBreedmonCompatibility is run for every pair of
57 species (the 8 egg groups, genderless, male-only, female-only, Ditto, the Undiscovered, the babies) in 7
variants (different DVs and trainer IDs, the same ones, the same gender, inbred DVs, the order swapped) by a
small loop assembled here and run in WRAM (17 000 calls through gx.call would take too long), against a
Python model of Crystal's rules that reads the egg groups and genders of the ROM (tools/gx/breeding_tools.py):

  - an Undiscovered mon never breeds; two Dittos never; a Ditto breeds with any other mon, genderless
    or not; otherwise the two share an egg group AND have opposite genders (a genderless mon, or the same
    gender, never);
  - the Defense DV and the lower 3 bits of the Special DV the same: 255, no egg (inbred);
  - else 254 for the same species, 128 for two species, minus 77 when both come from the same trainer;
  - the chance per draw those values give: 80, 40, 30, 10 out of 256."""
import subprocess, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import breeding_tools as B

gx = GX("b66_compat_unit", video=False, feature="breeding")
gx.boot_debug()
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


rom = B.Rom(gx)
SPECIES = """BULBASAUR CHARMANDER SQUIRTLE CATERPIE PIDGEY PIDGEOTTO RATTATA PIKACHU NIDORAN_F NIDORAN_M NIDORINA NIDOQUEEN
CLEFAIRY VULPIX JIGGLYPUFF ZUBAT ODDISH PARAS MEOWTH PSYDUCK MANKEY POLIWAG ABRA MACHOP BELLSPROUT TENTACOOL GEODUDE
SLOWPOKE MAGNEMITE FARFETCHD SEEL GRIMER SHELLDER GASTLY ONIX VOLTORB HITMONLEE CHANSEY KANGASKHAN HORSEA STARYU
MR_MIME TAUROS MAGIKARP DITTO EEVEE PORYGON AERODACTYL SNORLAX ARTICUNO MEWTWO MEW DRATINI PICHU TYROGUE HAPPINY
EXEGGCUTE""".split()
SPECIES = [gx.const(n) for n in SPECIES]
A, B2, A2, B3 = (0x00, 0x00), (0xFF, 0xFF), (0x01, 0x01), (0xF0, 0xF0)
# (dvs of mon 1, dvs of mon 2, id 1, id 2)
VARIANTS = {
    "opposite DVs, different trainers": (A, B2, 0x1111, 0x2222),
    "opposite DVs, same trainer": (A, B2, 0x1111, 0x1111),
    "same gender, other DVs": (A, A2, 0x1111, 0x2222),
    "same DVs": (A, A, 0x1111, 0x2222),
    "inbred (Defense and Special alike), opposite genders": (A, B3, 0x1111, 0x2222),
    "swapped order, different trainers": (B2, A, 0x2222, 0x1111),
    "swapped order, same trainer": (B2, A, 0x1111, 0x1111),
}

# ---------------------------------------------------------------- the loop, run in WRAM
bank, addr = gx.sym["CheckBreedmonCompatibility"]
rombank = gx.sym["hLoadedROMBank"][1] & 0xFF
BASE = gx.addr("wOverworldMap")
CODE, OUT, TABLE = BASE, BASE + 0x80, BASE + 0xC0
PER = 50
BM = gx.const("BM_SIZE")  # a parent in the scratch: species word, DVs, trainer ID, the 4 low bytes of the moves and their high bits (13c: 11 bytes)
SCRATCH = gx.addr("wEnemyMon")
src = gx.work / "loop.asm"
src.write_text(f"""
SECTION "t", ROM0[0]
Start:
	ldh a, [{0xff00 | rombank}]
	push af
	ld a, {bank}
	ldh [{0xff00 | rombank}], a
	ld [$2000], a
	ld hl, {TABLE}
	ld de, {OUT}
	ld b, {PER}
.loop
	push bc
	push de
	ld de, {SCRATCH}
	ld c, {2 * BM}
.copy
	ld a, [hli]
	ld [de], a
	inc de
	dec c
	jr nz, .copy
	push hl
	call {addr}
	pop hl
	pop de
	ld [de], a
	inc de
	pop bc
	dec b
	jr nz, .loop
	pop af
	ldh [{0xff00 | rombank}], a
	ld [$2000], a
	ret
""")
subprocess.run(["rgbasm", "-o", str(gx.work / "loop.o"), str(src)], check=True)
subprocess.run(["rgblink", "-x", "-o", str(gx.work / "loop.bin"), str(gx.work / "loop.o")], check=True)
code = (gx.work / "loop.bin").read_bytes().rstrip(b"\0")
assert len(code) < 0x80
for i, b in enumerate(code):
    gx.pb.memory[CODE + i] = b
gx.sym["CompatLoop"] = (0, CODE)


def image(a, b):
    """The scratch image of a trial: species word, DVs (2), trainer ID (2), 4 moves and their high bits for each parent."""
    return bytes([a[0], 0, *a[1], a[2] >> 8, a[2] & 255, 0, 0, 0, 0, 0]) + bytes([b[0], 0, *b[1], b[2] >> 8, b[2] & 255, 0, 0, 0, 0, 0])


trials = []
for vname, (d1, d2, i1, i2) in VARIANTS.items():
    for s1 in SPECIES:
        for s2 in SPECIES:
            trials.append((vname, (s1, d1, i1), (s2, d2, i2)))
bad, byvar, hist = [], {}, {}
for start in range(0, len(trials), PER):
    chunk = trials[start:start + PER]
    data = b"".join(image(a, b) for _, a, b in chunk)
    data += bytes(2 * BM * (PER - len(chunk)))
    for i, v in enumerate(data):
        gx.pb.memory[TABLE + i] = v
    gx.call("CompatLoop")
    for i, (vname, a, b) in enumerate(chunk):
        got, want = gx.pb.memory[OUT + i], rom.compat(a, b)
        hist[want] = hist.get(want, 0) + 1
        byvar[vname] = byvar.get(vname, 0) + 1
        if got != want:
            bad.append((vname, gx.species.get(a[0]), gx.species.get(b[0]), got, want))
check(f"{len(trials)} trials ({len(SPECIES)} x {len(SPECIES)} species x {len(VARIANTS)} variants) = the model", not bad, bad[:6])
check("the matrix has every kind of answer", set(hist) == {0, 255, 254, 128, 177, 51}, sorted(hist.items()))
print("answers:", sorted(hist.items()))

# ---------------------------------------------------------------- named cases, one run each (the same loop)
def one(a, b):
    for i, v in enumerate(image(a, b)):
        gx.pb.memory[TABLE + i] = v
    gx.call("CompatLoop")
    return gx.pb.memory[OUT]


S = gx.const
male, female = (0xFF, 0xFF), (0x00, 0x00)
check("PIDGEY x PIDGEY, opposite sexes, two trainers: 254", one((S("PIDGEY"), male, 1), (S("PIDGEY"), female, 2)) == 254)
check("PIDGEY x PIDGEY, the same trainer: 254 - 77 = 177", one((S("PIDGEY"), male, 7), (S("PIDGEY"), female, 7)) == 177)
check("PIDGEY x RATTATA (Flying / Field): no common group, 0", one((S("PIDGEY"), male, 1), (S("RATTATA"), female, 2)) == 0)
check("PIDGEY x PIDGEOTTO (the same group, two species): 128", one((S("PIDGEY"), male, 1), (S("PIDGEOTTO"), female, 2)) == 128)
check("PIDGEY x PIDGEOTTO, the same trainer: 128 - 77 = 51", one((S("PIDGEY"), male, 3), (S("PIDGEOTTO"), female, 3)) == 51)
check("two males: 0", one((S("PIDGEY"), male, 1), (S("PIDGEY"), (0xFE, 0xFE), 2)) == 0)
check("two females: 0", one((S("PIDGEY"), female, 1), (S("PIDGEY"), (0x01, 0x01), 2)) == 0)
check("a female x a male with the same Defense and Special: 255 (inbred)", one((S("PIDGEY"), female, 1), (S("PIDGEY"), (0xF0, 0xF0), 2)) == 255)
other = (0x23, 0x45)   # Defense 3, Special 5: not alike
check("DITTO x PIDGEY (either order, either sex): 128", all(
    one(a, b) == 128 for a, b in (((S("DITTO"), other, 1), (S("PIDGEY"), male, 2)), ((S("PIDGEY"), female, 1), (S("DITTO"), other, 2)),
                                  ((S("DITTO"), other, 1), (S("PIDGEY"), female, 2)))))
check("DITTO x MAGNEMITE (genderless): 128", one((S("DITTO"), other, 1), (S("MAGNEMITE"), male, 2)) == 128)
check("DITTO x PIDGEY with the same Defense and Special: 255 (inbred)", one((S("DITTO"), male, 1), (S("PIDGEY"), male, 2)) == 255)
check("DITTO x DITTO: 0", one((S("DITTO"), male, 1), (S("DITTO"), female, 2)) == 0)
check("DITTO x MEW (Undiscovered): 0", one((S("DITTO"), male, 1), (S("MEW"), female, 2)) == 0)
check("MAGNEMITE x MAGNEMITE (genderless): 0", one((S("MAGNEMITE"), male, 1), (S("MAGNEMITE"), female, 2)) == 0)
check("NIDORAN_F x NIDORAN_M (Monster / Field): 128", one((S("NIDORAN_F"), female, 1), (S("NIDORAN_M"), male, 2)) == 128)
check("NIDORINA x NIDORAN_M (Nidorina cannot breed): 0", one((S("NIDORINA"), female, 1), (S("NIDORAN_M"), male, 2)) == 0)
check("PICHU x PIKACHU (a baby cannot breed): 0", one((S("PICHU"), male, 1), (S("PIKACHU"), female, 2)) == 0)
check("CHANSEY x TAUROS (female only x male only, the same group? Fairy / Field): " + str(one((S("CHANSEY"), female, 1), (S("TAUROS"), male, 2))),
      one((S("CHANSEY"), female, 1), (S("TAUROS"), male, 2)) == rom.compat((S("CHANSEY"), female, 1), (S("TAUROS"), male, 2)))
check("CHANSEY x CHANSEY (all females): 0", one((S("CHANSEY"), female, 1), (S("CHANSEY"), (0xFF, 0xFF), 2)) == 0)

# ---------------------------------------------------------------- the odds those values give
check("chance per draw by compatibility: 254 -> 80, 177 -> 40, 128 -> 30, 51 -> 10 (out of 256)",
      [rom.chance(c) for c in (254, 177, 128, 51)] == [80, 40, 30, 10], [rom.chance(c) for c in (254, 177, 128, 51)])
gx.close()
print("ALL OK" if ok else "FAILURES")
raise SystemExit(0 if ok else 1)
