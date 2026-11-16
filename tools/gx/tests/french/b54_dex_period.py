"""B5.4: every Pokédex entry ends with exactly one period, as in the official French game.
The official French texts carry their final period (the `dex` macro no longer adds one), and the GX
entries got theirs. Data level: all 193 entries (151 + Steelix in dex_text.asm, 41 in
dex_text_gx.asm) end with one "." and none with "..". Screens: the last page of Rhydon, Mew,
Crobat, Steelix, Munchlax, Lickilicky and Sylveon is rendered and has a single final period."""
import re, sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO
from check_text import width
from gx_dex import EXTRA

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


# ---------------------------------------------------------------- data level
text = "".join((REPO / f"data/pokemon/{f}").read_text(encoding="utf-8") for f in ("dex_text.asm", "dex_text_gx.asm"))
entries = {m.group(1): m.group(2) for m in re.finditer(r"_(\w+)DexEntry::\n((?:[^_\n][^\n]*\n|\n)*?\tdex)\n", text)}
last = {k: re.findall(r'\t(?:text|next|line|cont|page|para) "([^"]*)"', b)[-1] for k, b in entries.items()}
check("193 entries found (151 + 42 GX)", len(entries) == 193, len(entries))
check("every entry ends with a period", not [k for k, l in last.items() if not l.endswith(".")],
      [k for k, l in last.items() if not l.endswith(".")])
check("no entry ends with two periods", not [k for k, l in last.items() if l.endswith("..")],
      [k for k, l in last.items() if l.endswith("..")])
check("the last line, period included, fits 18 tiles", not [k for k, l in last.items() if width(l) > 18],
      [(k, l) for k, l in last.items() if width(l) > 18])
macro = (REPO / "macros/scripts/text.asm").read_text(encoding="utf-8")
check("the dex macro adds no period", re.search(r'MACRO dex\n\tdb "@@"', macro) is not None)

# ---------------------------------------------------------------- screens
gx = GX("b54_dex_period")
gx.boot_debug()
gx.encounters = False
MENU = "HandleMenuInput"
gx.watch(MENU, "ShowPokedexDataInternal")
for i in range(25):
    gx.w8("wPokedexOwned", 0xFF, i)
    gx.w8("wPokedexSeen", 0xFF, i)
order = [c for c, _ in EXTRA]


def rows():
    return [gx.screen_text(0, r, 20) for r in range(18)]


def open_entry(dex):
    gx.start_menu("POKéDEX")
    assert gx.until_called(MENU, None, max_frames=900)
    gx.tick(20)
    pages, row = divmod(dex - 1, 7)
    for _ in range(pages):
        gx.press("right", after=8)
    for _ in range(row):
        gx.press("down", after=8)
    gx.press("a")
    assert gx.until_called(MENU, None)
    gx.press("a")                                       # INFO
    assert gx.until_called("ShowPokedexDataInternal", None)
    gx.tick(240)


SAMPLES = {"BULBASAUR": 1, "RHYDON": 112, "MEW": 151}
SAMPLES.update({sp: 152 + order.index(sp) for sp in ("STEELIX", "CROBAT", "MUNCHLAX", "LICKILICKY", "SYLVEON")})
for sp, dex in SAMPLES.items():
    gx.caption = f"{sp}: last page"
    open_entry(dex)
    gx.press("a", after=10)
    gx.tick(150)
    gx.snap(sp.lower())
    screen = [r.rstrip() for r in rows()]
    body = [r.strip("? ") for r in screen[9:] if r.strip(" ?")]
    check(f"{sp}: no '..' on the screen", not any(".." in r for r in screen), screen)
    check(f"{sp}: the text ends with one period", bool(body) and body[-1].endswith(".") and not body[-1].endswith(".."), body[-3:])
    gx.press("b", after=30)
    gx.press("b", after=30)
    gx.settle()
print("ALL OK" if ok else "FAILURES")
