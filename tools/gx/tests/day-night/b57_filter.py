"""B5.7: the time-of-day colour filter, RED palette style (the GBC style has Crystal's rows since 10.6b,
b106b_crystal_nights.py), in Pallet Town (debug ROM).
The filter in ROM equals the formula (TintFilters, the 9 fade rows), the model keeps
every value in 0-31, night is darker and bluer than the day and the morning warmer
(white 31,31,31 -> 16,15,25 at night), and the game does what the formula says: at day
the palette buffers are the palette data (no tint), at morning and at night each BG
palette 0-6 and each object palette is the formula applied to the data, BG palette 7
(text) is the data itself, the data is not touched, W2_TintTables are the formula's
tables, and no tint is pending once the screen is drawn."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
from tint import *

gx = GX("b57_filter")
gx.boot_debug()
gx.encounters = False
P = Pal(gx)
ok = True
set_palette_style(gx, 1)  # RED: the filter reaches every palette


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def rom(label, n):
    bank, addr = gx.sym[label]
    return [gx.pb.memory[bank, addr + i] for i in range(n)]


# ---- the model itself
check("period numbers (MORN_F 0, DAY_F 1, NITE_F 2)", gx.const("MORN_F", "DAY_F", "NITE_F") == [MORN, DAY, NITE])
check("day filter is the identity", all(channel(v, 32, 0) == v for v in range(32)))
for tod, p in FILTERS.items():
    t = tables(p)
    check(f"{NAMES[tod]}: every table value is 0-31", all(0 <= x <= 31 for x in t), (min(t), max(t)))
    check(f"{NAMES[tod]}: tables never decrease with the input",
          all(t[i] <= t[i + 1] for base in (0, 32, 64) for i in range(base, base + 31)))
white = pack(31, 31, 31)
check("night: white 31,31,31 -> 16,15,25 (pokecrystal's night white is 15,14,24)",
      split(tint(white, FILTERS[NITE])) == (16, 15, 25), split(tint(white, FILTERS[NITE])))
check("night: black stays almost black, with a little blue", split(tint(0, FILTERS[NITE])) == (0, 0, 5))
check("night: mid grey 21 -> 11,10,18 (pokecrystal: 11,11,19)", split(tint(pack(21, 21, 21), FILTERS[NITE])) == (11, 10, 18),
      split(tint(pack(21, 21, 21), FILTERS[NITE])))
check("night is darker than the day for any colour (but the blue lift of a black)", all(
    luminance(tint(pack(r, g, b), FILTERS[NITE])) <= luminance(pack(r, g, b)) + 0.6
    for r in range(0, 32, 5) for g in range(0, 32, 5) for b in range(0, 32, 5)))
check("night: blue is the strongest channel of a grey, red and green are half", all(
    (lambda r, g, b: b > r and b > g and r <= v and g <= v * 0.55 + 1)(*split(tint(pack(v, v, v), FILTERS[NITE])))
    for v in range(8, 32, 3)))
check("morning: warm (red >= green >= blue on white) and never darker than 80 %",
      (lambda r, g, b: r >= g >= b and b >= 25)(*split(tint(white, FILTERS[MORN]))), split(tint(white, FILTERS[MORN])))
check("morning: only the blue (and a little green) is lowered, red is untouched",
      all(split(tint(pack(v, v, v), FILTERS[MORN]))[0] == v for v in range(32)))
check("every blend of two filters stays in 0-31 on every input", all(
    max(tables(blend(FILTERS[a], FILTERS[b], s))) <= 31 for a in FILTERS for b in FILTERS for s in range(9)))
check("blend step 0 is the first filter, step 8 the second",
      all(blend(FILTERS[a], FILTERS[b], 0) == FILTERS[a] and blend(FILTERS[a], FILTERS[b], 8) == FILTERS[b]
          for a in FILTERS for b in FILTERS))
def monotonic(src, dst):
    seq = [blend(FILTERS[src], FILTERS[dst], i) for i in range(9)]
    return all(all((x2 - x1) * (FILTERS[dst][j] - FILTERS[src][j]) >= 0 for j, (x1, x2) in enumerate(zip(a, b)))
               for a, b in zip(seq, seq[1:]))


check("a fade moves every parameter steadily from the first filter to the second",
      all(monotonic(s, d) for s in FILTERS for d in FILTERS))

# ---- the ROM carries exactly that
for tod, p in FILTERS.items():
    check(f"ROM TintFilters[{NAMES[tod]}] = {p}", rom("TintFilters", 18)[6 * tod:6 * tod + 6] == list(p),
          rom("TintFilters", 18)[6 * tod:6 * tod + 6])
bank, rows = gx.sym["TintFadeRows"]
m = gx.pb.memory
bad = []
for src in FILTERS:
    for dst in FILTERS:
        ptr = m[bank, rows + 2 * (3 * src + dst)] | m[bank, rows + 2 * (3 * src + dst) + 1] << 8
        got = [m[bank, ptr + i] for i in range(7 * 6)]
        want = [x for s in range(1, 8) for x in blend(FILTERS[src], FILTERS[dst], s)]
        if got != want:
            bad.append((src, dst))
check("ROM TintFadeRows: 9 pairs x 7 steps = the formula", not bad, bad or "all 9")

# ---- the game
gx.encounters = False
data0 = None
for hour, tod in ((12, DAY), (7, MORN), (22, NITE), (12, DAY)):
    go_time(gx, hour)
    name = NAMES[tod]
    check(f"{hour}:30 is {name}", gx.r8("wTimeOfDay") == tod and gx.r8("wCurTimeOfDay") == tod,
          (gx.r8("wTimeOfDay"), gx.r8("wCurTimeOfDay")))
    check(f"{name}: tint {'off' if tod == DAY else 'on'}", P.tint_on() == (0 if tod == DAY else 1), P.tint_on())
    check(f"{name}: tables are the formula's" if tod != DAY else "day: tables are the identity or unused",
          P.tint_tables() == tables(FILTERS[tod]) or tod == DAY, P.tint_tables()[:8])
    bg, spr = P.bg(), P.spr()
    exp_bg, exp_spr = P.expect_bg(FILTERS[tod]), P.expect_spr(FILTERS[tod])
    check(f"{name}: 32 BG colours = formula on the data (palette 7 = data)", bg == exp_bg,
          [i for i in range(32) if bg[i] != exp_bg[i]])
    check(f"{name}: 32 object colours = formula on the data", spr == exp_spr, [i for i in range(32) if spr[i] != exp_spr[i]])
    check(f"{name}: BG palette 7 (text) is the data", bg[28:] == P.bg_data()[28:], [hex(w) for w in bg[28:]])
    if tod == DAY:
        check("day: buffers = data (no tint)", bg == P.bg_data() and spr == P.spr_data())
        if data0 is None:
            data0 = (P.bg_data(), P.spr_data())
        else:
            check("day again: the data is what it was at the first day", (P.bg_data(), P.spr_data()) == data0)
    else:
        check(f"{name}: the data is the day's (the filter never writes it)", (P.bg_data(), P.spr_data()) == data0)
        check(f"{name}: BG palettes 0-6 changed, so did the objects",
              bg[:28] != P.bg_data()[:28] and spr != P.spr_data())
    check(f"{name}: no refresh left pending", not P.pending(), P.pending())
    gx.snap(name)

# ---- brightness on screen
lum = {}
for hour, tod in ((12, DAY), (7, MORN), (22, NITE)):
    go_time(gx, hour)
    lum[tod] = P.screen_luma()
check("on screen: night < morning < day", lum[NITE] < lum[MORN] < lum[DAY], {NAMES[k]: round(v, 1) for k, v in lum.items()})
check("on screen: night is at most 60 % of the day", lum[NITE] < 0.6 * lum[DAY], round(lum[NITE] / lum[DAY], 2))
check("on screen: morning is at least 85 % of the day", lum[MORN] > 0.85 * lum[DAY], round(lum[MORN] / lum[DAY], 2))

gx.close()
print("ALL OK" if ok else "FAILURES")
