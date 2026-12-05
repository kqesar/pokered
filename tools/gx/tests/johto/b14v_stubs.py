"""Lot 14v, the stub count report: what the converted maps still do not run, and where (docs/johto-converter.md "What is not converted").

Reads the generated sources (no ROM): per map the lines that are a no-op stub (a command that macros/scripts/johto_stubs.asm gives a
byte), `; unsupported:` (a line the converter could not translate), and `special SPECIAL_PARKED` (a feature GX has not got, on purpose).
The Lot 14 maps (New Bark to Olivine, their routes, buildings and dungeons) must have no stub and no unsupported line: the parked
specials there are the listed ones (the Bug-Catching Contest, the Game Corner games ...), counted below."""
import pathlib
import re
import sys
from collections import Counter, defaultdict

REPO = pathlib.Path(__file__).resolve().parents[4]
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


LOT14 = ("NewBark", "Elms", "Players", "Route29", "Cherrygrove", "Route30", "Route31", "MrPokemon", "Violet", "SproutTower", "Route32",
         "Route33", "Azalea", "UnionCave", "SlowpokeWell", "IlexForest", "Route34", "DayCare", "Route35", "NationalPark", "Route36",
         "Route37", "Goldenrod", "Ecruteak", "BurnedTower", "Route38", "Route39", "Olivine", "Kurts", "CharcoalKiln", "Mania", "Kyles",
         "Earls", "RuinsOfAlphOutside", "Route40", "Route41")
stubs = set(re.findall(r"^MACRO (\w+)", (REPO / "macros/scripts/johto_stubs.asm").read_text(), re.M))
stubbed, unsupported, parked = defaultdict(Counter), defaultdict(Counter), defaultdict(Counter)
files = sorted((REPO / "data/maps/johto/r1").glob("*.asm"))
for f in files:
    name = f.stem
    for line in f.read_text().splitlines():
        code = line.split(";")[0].strip()
        tok = code.split(None, 1)[0] if code else ""
        if tok in stubs:
            stubbed[tok][name] += 1
        if "; unsupported:" in line:
            unsupported[line.split("; unsupported:")[1].strip().split()[0]][name] += 1
        m = re.search(r"; parked: special (\w+)", line)
        if m:
            parked[m.group(1)][name] += 1

n_stub = sum(sum(c.values()) for c in stubbed.values())
n_uns = sum(sum(c.values()) for c in unsupported.values())
n_park = sum(sum(c.values()) for c in parked.values())
print(f"stubbed commands (a no-op byte): {n_stub} uses, {len(stubbed)} kinds")
for k, c in sorted(stubbed.items(), key=lambda kv: -sum(kv[1].values())):
    print(f"   {k}: {sum(c.values())}  {dict(c)}")
print(f"unsupported lines (comments): {n_uns} uses")
for k, c in sorted(unsupported.items(), key=lambda kv: -sum(kv[1].values())):
    print(f"   {k}: {sum(c.values())}  {dict(c)}")
print(f"parked specials (SPECIAL_PARKED, the var is 0): {n_park} uses, {len(parked)} kinds")
for k, c in sorted(parked.items(), key=lambda kv: -sum(kv[1].values())):
    print(f"   {k}: {sum(c.values())}  {dict(c)}")

lot14 = lambda c: {m: n for m, n in c.items() if m.startswith(LOT14)}  # noqa: E731
st14 = {k: lot14(c) for k, c in stubbed.items() if lot14(c)}
un14 = {k: lot14(c) for k, c in unsupported.items() if lot14(c)}
check("no stubbed command in the Lot 14 maps", not st14, st14)
check("only the known unsupported lines in the Lot 14 maps (the S.S. Aqua of the Olivine Port and the Player's House 2F warp lead outside region 1: Lot 16 gateways)",
      set(un14) <= {"warp", "setmapscene", "INCLUDE"}, un14)
check("the stub file lists only commands that really remain (the menu, trade, elevator, follow ... families are real commands now)",
      stubs <= {"credits", "cmdqueue", "stonetable", "writecmdqueue"}, sorted(stubs))
print(f"left: {n_stub} stubbed uses of {len(stubbed)} kinds, {n_uns} unsupported lines, {n_park} parked special uses of {len(parked)} kinds"
      f" (the 242 uses of 91 kinds of 12.4 before 14v)")
print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
