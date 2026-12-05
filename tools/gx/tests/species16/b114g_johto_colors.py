"""11.4 (g): MonColorsJohto filled from the Johto import's staging palettes (docs/mon-colors.md "Wiring the Johto species").
No emulator. data/pokemon/mon_colors_johto.asm (made by tools/gx/gen_mon_colors_johto.py) holds one row per new species in id order:
  - 94 rows, each equal to the staging row of the same species (`git show <ref>:data/pokemon/johto_staging/palettes.asm`, REF = $GX_JOHTO_STAGING
    or d4348e8f; skipped for that comparison when the ref is not in this clone), in the order of the staging constants, every channel 0-31;
  - the comments say the id: row k is $0101 + k, and the Pokédex number FIRST_NEW_DEX + k is the index of the same species in the follower
    palette staging table;
  - assembled with the real RGB macro, it is 94 * 8 = 752 bytes, and color/mon_colors.asm includes it exactly when NUM_NEW_SPECIES ==
    NUM_JOHTO_STAGED_COLORS (94), so that the release and the debug ROM (0 and 3 species) are unchanged by it;
  - the table length, ids with no species: none (the 94 ids are consecutive, no low byte is $00, $C5 (EGG) or $FF: the largest is $015E)."""
import os
import re
import subprocess
import sys
import pathlib
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[4]
REF = os.environ.get("GX_JOHTO_STAGING", "d4348e8f")
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


text = (REPO / "data/pokemon/mon_colors_johto.asm").read_text()
rows = re.findall(r"^\s*RGB\s+((?:\d+,\s*){11}\d+)\s*; \$([0-9A-F]{4}) (\w+)", text, re.M)
vals = [[int(v) for v in r[0].split(",")] for r in rows]
check("94 rows", len(rows) == 94, len(rows))
check("every channel 0-31", all(0 <= x <= 31 for v in vals for x in v))
check("row k is the id $0101 + k", [int(r[1], 16) for r in rows] == [0x101 + k for k in range(len(rows))])
check("the largest id is $015E: no low byte is $00, $C5 or $FF", int(rows[-1][1], 16) == 0x15E and all((int(r[1], 16) & 0xFF) not in (0, 0xC5, 0xFF) for r in rows))
check("the species are distinct", len({r[2] for r in rows}) == 94)

try:
    staged = subprocess.run(["git", "show", f"{REF}:data/pokemon/johto_staging/palettes.asm"], cwd=REPO, check=True, capture_output=True, text=True).stdout
    consts = subprocess.run(["git", "show", f"{REF}:data/pokemon/johto_staging/constants.asm"], cwd=REPO, check=True, capture_output=True, text=True).stdout
except subprocess.CalledProcessError:
    staged = consts = None
    print(f"SKIP the comparison with the staging branch: {REF} is not in this clone")
if staged:
    srows = re.findall(r"^\s*RGB\s+((?:\d+,\s*){11}\d+)\s*; (\w+)", staged, re.M)
    names = re.findall(r"^\s*const (\w+)\s", consts, re.M)
    check("the staging palettes and constants list the same species in the same order", [n for _, n in srows] == names)
    check("every row equals the staging row, species by species", [(r[2], v) for r, v in zip(rows, vals)] == [(n, [int(x) for x in s.split(",")]) for s, n in srows])
    # Crystal's own species keep Crystal's palette: Chikorita's normal light colour is the one of pokecrystal's front.png
    check("CHIKORITA is the first row", rows[0][2] == "CHIKORITA" and vals[0][:3] == [21, 23, 12], (rows[0][2], vals[0][:3]))

# assembled with the real RGB macro: 8 bytes a row
with tempfile.TemporaryDirectory(dir=os.environ.get("GX_WORKDIR")) as d:
    d = pathlib.Path(d)
    src = d / "t.asm"
    src.write_text(f'DEF B_COLOR_RED EQU 0\nDEF B_COLOR_GREEN EQU 5\nDEF B_COLOR_BLUE EQU 10\nINCLUDE "macros/gfx.asm"\nSECTION "t", ROM0\nINCLUDE "{REPO}/data/pokemon/mon_colors_johto.asm"\n')
    r = subprocess.run(["rgbasm", "-I", str(REPO), "-o", str(d / "t.o"), str(src)], capture_output=True, text=True)
    check("the file assembles", r.returncode == 0, r.stderr[:300])
    if r.returncode == 0:
        subprocess.run(["rgblink", "-o", str(d / "t.gb"), str(d / "t.o")], check=True, capture_output=True)
        data = (d / "t.gb").read_bytes()
        n = 94 * 8
        want = b"".join((v[i] | v[i + 1] << 5 | v[i + 2] << 10).to_bytes(2, "little") for v in vals for i in (0, 3, 6, 9))
        check("752 bytes: 8 per species, every colour as 15 bits, in order", data[:n] == want and len(want) == n, (data[:4].hex(), len(want)))

mc = (REPO / "color/mon_colors.asm").read_text()
check("color/mon_colors.asm includes the file (Lot 13a: always, the 94 real species; the debug ROM's test rows follow it)", re.search(r"NUM_JOHTO_SPECIES == NUM_JOHTO_STAGED_COLORS.*?INCLUDE \"data/pokemon/mon_colors_johto.asm\".*?IF DEF\(_DEBUG\)", mc, re.S))
pc = (REPO / "constants/palette_constants.asm").read_text()
check("NUM_JOHTO_STAGED_COLORS is 94", re.search(r"DEF NUM_JOHTO_STAGED_COLORS EQU 94", pc))
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
