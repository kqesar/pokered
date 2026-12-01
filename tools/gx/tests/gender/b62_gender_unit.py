"""B6.2: gender rule (unit). GetGender for every species x the 256 (Attack DV, Speed DV)
pairs against a Python model of Crystal's rule, run by a small loop assembled here and run
in WRAM (49 000 calls would take half an hour through gx.call):

  - female if (Attack DV << 4 | Speed DV) <= the species' threshold; genderless at $FF;
    GENDER_F0 always male, GENDER_F100 always female (whatever the DVs);
  - an index that is not a species gives GENDER_UNKNOWN (no mark);
  - GetGender and GetGenderRatio keep bc, de and hl;
  - PlaceGenderChar draws the male $ef and female $f5 glyphs, nothing for a genderless mon.
"""
import subprocess, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO

gx = GX("b62_gender_unit", video=False)
gx.boot_debug()
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


rom = (REPO / "pokered_debug.gbc").read_bytes()   # the symbols are the debug ROM's: the release ROM can lay a floating section out differently


def off(label, add=0):
    bank, addr = gx.sym[label]
    return bank * 0x4000 + (addr - 0x4000 if bank else addr) + add


NUM_IDX = gx.const("NUM_POKEMON_INDEXES")
N = gx.const("NUM_POKEMON")
F0, F100, UNKNOWN = gx.const("GENDER_F0", "GENDER_F100", "GENDER_UNKNOWN")
UNKNOWN &= 0xFF
thresholds = [rom[off("BaseGender", n)] for n in range(N)]
dex_of = {i: rom[off("PokedexOrder", i - 1)] for i in range(1, NUM_IDX + 1)}
check("thresholds are Crystal's set", set(thresholds) == {F0, 0x1F, 0x3F, 0x7F, 0xBF, F100, UNKNOWN},
      sorted(set(thresholds)))


def model(idx, atk, spd):
    """0 female, 1 male, 2 genderless"""
    dex = dex_of.get(idx, 0)
    if not dex:
        return 2
    t = thresholds[dex - 1]
    if t == UNKNOWN:
        return 2
    if t == F0:
        return 1
    if t == F100:
        return 0
    return 0 if (atk << 4 | spd) <= t else 1


# ---------------------------------------------------------------- the loop, run in WRAM
bank, addr = gx.sym["GetGender"]
CODE = gx.addr("wOverworldMap") + 0x200
DV = gx.addr("wOverworldMap") + 0x1f0
SPECIES = gx.addr("wOverworldMap") + 0x1f2
OUT = gx.addr("wOverworldMap") + 0x300
src = gx.work / "loop.asm"
src.write_text(f"""
SECTION "t", ROM0[0]
Start:
	ldh a, [{0xff00 | (gx.sym['hLoadedROMBank'][1] & 0xff)}]
	push af ; the caller's ROM bank, put back before the ret
	ld a, {bank}
	ldh [{0xff00 | (gx.sym['hLoadedROMBank'][1] & 0xff)}], a
	ld [$2000], a
	ld de, {OUT}
	ld c, 0
.loop
	ld a, c
	and $f0
	ld [{DV}], a
	ld a, c
	swap a
	and $f0
	ld [{DV + 1}], a
	ld a, [{SPECIES}]
	ld hl, {DV}
	push bc
	push de
	call {addr}
	pop de
	pop bc
	ld a, 2
	jr c, .store
	ld a, 1
	jr nz, .store
	xor a
.store
	ld [de], a
	inc de
	inc c
	jr nz, .loop
	pop af
	ldh [{0xff00 | (gx.sym['hLoadedROMBank'][1] & 0xff)}], a
	ld [$2000], a
	ret
""")
subprocess.run(["rgbasm", "-o", str(gx.work / "loop.o"), str(src)], check=True)
subprocess.run(["rgblink", "-x", "-o", str(gx.work / "loop.bin"), str(gx.work / "loop.o")], check=True)
code = (gx.work / "loop.bin").read_bytes().rstrip(b"\0")
for i, b in enumerate(code):
    gx.pb.memory[CODE + i] = b
gx.sym["GenderLoop"] = (0, CODE)

wrong = []
for idx in range(0, 256):
    gx.pb.memory[SPECIES] = idx
    gx.call("GenderLoop")
    got = [gx.pb.memory[OUT + p] for p in range(256)]
    want = [model(idx, p >> 4, p & 15) for p in range(256)]
    if got != want:
        wrong.append((idx, next(p for p in range(256) if got[p] != want[p])))
check("GetGender: 256 indexes x 256 (Attack DV, Speed DV) pairs = model", not wrong, wrong[:5])

# a few well-known cases, written out
known = {"BULBASAUR": (0x1F, "12.5% female"), "CHANSEY": (F100, "all female"), "TAUROS": (F0, "all male"),
         "MEWTWO": (UNKNOWN, "genderless"), "MAGNEMITE": (UNKNOWN, "genderless"), "PIKACHU": (0x7F, "50%")}
for sp, (t, why) in known.items():
    dex = dex_of[gx.const(sp)]
    check(f"{sp}: threshold {t:#04x} ({why})", thresholds[dex - 1] == t, hex(thresholds[dex - 1]))

# ---------------------------------------------------------------- registers and glyphs
for sp, atk, spd, want in (("BULBASAUR", 1, 15, "female"), ("BULBASAUR", 2, 0, "male"), ("MEWTWO", 5, 5, "none"),
                           ("CHANSEY", 15, 15, "female"), ("TAUROS", 0, 0, "male")):
    gx.w8("wBuffer", atk << 4 | 5)
    gx.w8("wBuffer", spd << 4 | 5, 1)
    regs = {"A": gx.const(sp), "HL": gx.addr("wBuffer"), "B": 0x12, "C": 0x34, "D": 0x56, "E": 0x78}
    r = gx.call("GetGender", regs)
    kind = "none" if r["F"] & 0x10 else ("female" if r["F"] & 0x80 else "male")
    check(f"{sp} ({atk}, {spd}) is {want}", kind == want, f"F={r['F']:#04x}")
    check(f"{sp}: bc, de, hl kept", (r["B"] << 8 | r["C"], r["D"] << 8 | r["E"], r["HL"]) == (0x1234, 0x5678, gx.addr("wBuffer")),
          r)
r = gx.call("GetGenderRatio", {"A": gx.const("BULBASAUR"), "B": 0x12, "C": 0x34, "D": 0x56, "E": 0x78, "HL": 0x9abc})
check("GetGenderRatio: BULBASAUR 12.5% and registers kept", (r["A"], r["B"] << 8 | r["C"], r["D"] << 8 | r["E"], r["HL"]) == (0x1F, 0x1234, 0x5678, 0x9abc), r)
for bad in (0, 0xff, 0xc8):
    r = gx.call("GetGenderRatio", {"A": bad})
    check(f"GetGenderRatio: index {bad:#04x} is no species -> genderless", r["A"] == UNKNOWN, r["A"])

tile = gx.addr("wTileMap")
for sp, atk, spd, want in (("BULBASAUR", 1, 15, 0xF5), ("BULBASAUR", 2, 0, 0xEF), ("MEWTWO", 5, 5, 0x7F)):
    gx.w8("wBuffer", atk << 4 | 5)
    gx.w8("wBuffer", spd << 4 | 5, 1)
    gx.pb.memory[tile + 5] = 0x7F
    gx.call("PlaceGenderChar", {"A": gx.const(sp), "HL": gx.addr("wBuffer"), "D": (tile + 5) >> 8, "E": (tile + 5) & 0xff})
    check(f"PlaceGenderChar {sp} ({atk}, {spd})", gx.pb.memory[tile + 5] == want, hex(gx.pb.memory[tile + 5]))

gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
