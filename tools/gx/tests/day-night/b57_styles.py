"""B5.7, 10.6b: the 3 COLOR PALETTE styles (GBC: Crystal's rows; RED and YELLOW: the filter) (GBC tile-based, RED and YELLOW, which
copy one palette to all 8 BG and 8 object palettes) in Pallet Town, at morning, day and
night: palette buffers = the formula on the style's data, BG palette 7 (the text box)
untouched, the data identical whatever the hour, night darker on screen, and a style
change made at night keeps the night (the options menu reruns the palette command)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
from tint import *

gx = GX("b57_styles")
gx.boot_debug()
gx.encounters = False
P = Pal(gx)
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


data = {}
lum = {}
for style, sname in enumerate(CLASSIC):
    for hour, tod in ((12, DAY), (7, MORN), (22, NITE)):
        go_time(gx, hour)
        set_palette_style(gx, style)
        label = f"{sname} {NAMES[tod]}"
        check(f"{label}: option read back", gx.r8("wOptions2") >> 2 & 3 == style, gx.r8("wOptions2"))
        check(f"{label}: wCurTimeOfDay = wTimeOfDay = {tod}", gx.r8("wCurTimeOfDay") == gx.r8("wTimeOfDay") == tod)
        bg, spr = P.bg(), P.spr()
        check(f"{label}: BG buffer = formula on the data", bg == P.expect_bg(FILTERS[tod]),
              [i for i in range(32) if bg[i] != P.expect_bg(FILTERS[tod])[i]])
        check(f"{label}: object buffer = formula on the data", spr == P.expect_spr(FILTERS[tod]),
              [i for i in range(32) if spr[i] != P.expect_spr(FILTERS[tod])[i]])
        check(f"{label}: BG palette 7 (text) untouched", bg[28:] == P.bg_data()[28:])
        check(f"{label}: tint {'off' if tod == DAY else 'on'}", P.tint_on() == (0 if tod == DAY else 1))
        data.setdefault(style, []).append((P.bg_data(), P.spr_data()))
        lum[(style, tod)] = P.screen_luma()
        gx.snap(f"{sname.lower()}_{NAMES[tod]}")
    if style:
        check(f"{sname}: the data is the same at every hour (the filter never writes it)",
              data[style][0] == data[style][1] == data[style][2])
    else:
        check("GBC: the data is Crystal's rows of the period, the text palette and the day's are untouched",
              all(data[0][i][0][28:] == data[0][0][0][28:] for i in range(3)) and
              data[0][0][0][:28] != data[0][2][0][:28] and data[0][0][0][:28] != data[0][1][0][:28])
    check(f"{sname}: on screen night < morning <= day",
          lum[(style, NITE)] < lum[(style, MORN)] <= lum[(style, DAY)] + 0.01,
          {NAMES[t]: round(lum[(style, t)], 1) for t in (DAY, MORN, NITE)})
    if style:
        d = P.bg_data()
        check(f"{sname}: the style copies one palette to all 8 BG palettes (so text = map colours)",
              all(d[4 * i:4 * i + 4] == d[:4] for i in range(8)), [hex(w) for w in d[:4]])

# a style change made while it is night
go_time(gx, 22)
for style in (1, 2, 0):
    set_palette_style(gx, style)
    check(f"night, style change to {CLASSIC[style]}: still tinted with the night's tables",
          P.tint_on() == 1 and P.tint_tables() == tables(FILTERS[NITE]) and P.bg() == P.expect_bg(FILTERS[NITE]))
# and the other way: the style kept, the hour changes
set_palette_style(gx, 2)
go_time(gx, 12)
check("YELLOW at night then day: back to the data", P.tint_on() == 0 and P.bg() == P.bg_data())

gx.close()
print("ALL OK" if ok else "FAILURES")
