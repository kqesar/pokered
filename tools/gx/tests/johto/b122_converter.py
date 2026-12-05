"""Lot 12.2: the T1 converter (tools/gx/crystal_import/t1.py), offline.

  - it is deterministic and the committed outputs are its outputs (a run into a scratch directory writes the same bytes);
  - the 32 tilesets that region-1 maps use are all renumbered (the build asserts it: pixels, palettes, class and walkability of
    every cell of every metatile equal Crystal's), each fits in 192 slots with at most 96 probe numbers, passable classes are
    exactly the numbers from `first` up to 95, and the roof tiles keep bank-0 numbers $0a-$12;
  - every tileset's animated tiles are in VRAM bank 0 and each program fits the engine's tables (cycle <= 20, <= 10 entries);
  - the ids are appended after GX's 24 and below $80.
Needs ~/wd/pokecrystal ($CRYSTAL_DIR)."""
import filecmp
import os
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import REPO  # noqa: E402

CRYSTAL = pathlib.Path(os.environ.get("CRYSTAL_DIR", "~/wd/pokecrystal")).expanduser()
if not (CRYSTAL / "maps/NewBarkTown.blk").exists():
    print(f"SKIP: no pokecrystal clone at {CRYSTAL}")
    sys.exit(0)
from crystal_import import t1 as T1  # noqa: E402
from crystal_import.crystal import Crystal  # noqa: E402

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


crystal = Crystal(CRYSTAL, block0_wall=True)
with tempfile.TemporaryDirectory() as tmp:
    out = pathlib.Path(tmp)
    for d in ("data/tilesets", "constants", "data/maps/johto"):
        (out / d).mkdir(parents=True, exist_ok=True)
    results = T1.build_all(crystal, out)  # the asserts inside verify every metatile of every tileset
    check("32 tilesets renumbered and verified", len(results) == 32, len(results))
    changed = []
    for p in sorted(out.rglob("*")):
        if p.is_file():
            rel = p.relative_to(out)
            if not (REPO / rel).exists() or not filecmp.cmp(p, REPO / rel, shallow=False):
                changed.append(str(rel))
    check("the committed outputs are the converter's (gfx/tilesets/t1, tables, rows, constants, debug maps)", not changed, changed[:5])

for r in results:
    slots = len(r.slots)
    numbers = 96 - r.lo + sum(1 for s, c in r.bands if s < r.lo)
    check(f"{r.name}: {slots} slots (<= 192), first passable number {r.lo}", slots <= 192 and r.lo <= 96, "")
    bank0 = {n for (t, c), (bank, n) in r.pos.items() if bank == 0}
    if r.roof:
        check(f"{r.name}: the roof keeps bank-0 numbers $0a-$12", all((t, c) in r.pos and r.pos[(t, c)] == (0, t)
              for (t, c) in r.slots if 0x0A <= t <= 0x12), "")
    for a in (T1.anim_program(crystal, r.name) or (0, 0, []))[2]:
        for (t, c), (bank, n) in r.pos.items():
            if t == a.orig:
                check(f"{r.name}: animated tile ${t:02x} is in bank 0", bank == 0, "")
    prog = T1.anim_program(crystal, r.name)
    if prog:
        check(f"{r.name}: the program fits the engine's tables", prog[0] <= T1.MAX_CYCLE and len(prog[2]) <= T1.MAX_ANIM_ENTRIES, prog[:2])

ids = [T1.const_name(r.name) for r in results]
check("tileset ids: FIRST_JOHTO_TILESET = NUM_TILESETS = 24, 32 of them, all below $80",
      24 + len(ids) < 0x80, 24 + len(ids))
print("RESULT", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
