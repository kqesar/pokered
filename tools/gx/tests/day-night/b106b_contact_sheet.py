"""10.6b: the night contact sheets. Twelve Kanto / New Bark places at morning, day and night in GX (GBC colour style, no follower), and,
when a built Crystal is at $CRYSTAL_DIR (default /var/tmp/gx/crystal, a throw-away copy of ~/wd/pokecrystal, see tools/gx/crystal_shots.py),
the same place in real Crystal at the same period on the right. Sheets in ~/Images/pokemon-gx-tests/day-night/: b106b_contact_sheet.png and
b106b_contact_sheet_more.png (morning / day / night, GX and Crystal), b106b_night_zoom.png and b106b_night_zoom_more.png (night only, 3x, GX
beside Crystal), b106b_day_zoom.png (the same by day), all LOOKED AT before a release (risk 8 of the engine study). Checks: the GX captures differ by period in brightness order,
each night shows lit windows and doors lit by their glass pane only (no strip beside them); the RED / YELLOW night captures of Pallet Town are unchanged by
10.6b (the filter)."""
import os, subprocess, sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO
from tint import *
from PIL import Image, ImageDraw

gx = GX("b106b_contact_sheet")
gx.boot_debug()
gx.encounters = False
gx.set_bit("wOptions3", gx.const("BIT_FOLLOWER_OFF"), True)
P = Pal(gx)
ok = True
HOURS = ((MORN, 7), (DAY, 12), (NITE, 22))
OUT = gx.out_dir


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


# (title, how GX gets there, Crystal group, number, x, y): the same town, the Poke Center or its neighbour in view.
# a map name = a fly warp to the town; ("warp", map, warp id) = a script warp onto that warp; "johto" = the gateway to New Bark Town (debug ROM)
PLACES = [("Pallet Town", "PALLET_TOWN", 13, 2, 10, 6), ("Viridian City", "VIRIDIAN_CITY", 23, 3, 20, 14),
          ("Celadon City", "CELADON_CITY", 21, 4, 12, 12), ("Lavender Town", "LAVENDER_TOWN", 18, 4, 6, 6),
          ("Vermilion City", "VERMILION_CITY", 12, 3, 20, 12), ("Cerulean City", "CERULEAN_CITY", 7, 17, 20, 12)]
MORE = [("Pewter City", "PEWTER_CITY", 14, 2, 13, 27), ("Saffron City", "SAFFRON_CITY", 25, 2, 9, 31),
        ("Fuchsia City", "FUCHSIA_CITY", 17, 5, 19, 29), ("Cinnabar Island", "CINNABAR_ISLAND", 6, 8, 11, 13),
        ("Route 22", ("warp", "ROUTE_22", 0), 23, 2, 13, 7), ("New Bark Town", "johto", 24, 4, 10, 6)]
BIT_WARP = gx.const("BIT_WARP_FROM_CUR_SCRIPT")
DOOR_TILES = (0x0B, 0x0C)  # the upper half of the door in the OVERWORLD tileset: only its glass pane is lit
PANE_PIXELS = {0x0B: 10, 0x0C: 4}  # pixels of colour 0 (lit at night) in each: the pane
WINDOW_TILE = 0x0A  # the window glass
YELLOW_PAL = 4  # the lit-window row of the overworld palette set
LIT = rgb(pack(30, 30, 11))  # the lit colour on the screen


def key_of(how):
    return how if isinstance(how, str) else how[1]


def warp(map_id, warp_id):
    gx.w8("hWarpDestinationMap", map_id)
    gx.w8("wDestinationWarpID", warp_id)
    gx.set_bit("wStatusFlags3", BIT_WARP)
    gx.wait_until(lambda: not gx.r8("wStatusFlags3") & 1 << BIT_WARP, 900)
    gx.wait_until(lambda: gx.cur_map() == map_id, 900)
    gx.wait_ready(extra=40)
    gx.tick(60)


def go(how):
    if how == "johto":
        warp(gx.const("GATEWAY"), gx.const("GATEWAY_TO_ROUTE_26"))  # (since 12.4 the gateway leads to Route 26: New Bark Town is a script warp away)
        warp(gx.const("NEW_BARK_TOWN"), 0)
    elif isinstance(how, tuple):
        warp(gx.const(how[1]), how[2])
    else:
        gx.fly_to(how)
    gx.settle(stable=10)


def bg_cells():
    """(tile id, palette, screen x, screen y in pixels) of the 20 x 18 background cells on screen."""
    m = gx.pb.memory
    base = 0x9C00 if m[0xFF40] & 8 else 0x9800
    scy, scx = m[0xFF42], m[0xFF43]
    out = []
    for ty in range(18):
        for tx in range(20):
            a = base + (((scy >> 3) + ty) & 31) * 32 + (((scx >> 3) + tx) & 31)
            out.append((m[0, a], m[1, a] & 7, tx * 8 - (scx & 7), ty * 8 - (scy & 7)))
    return out


gx_img = {}


def capture(title, how):
    key = key_of(how)
    go(how)
    lumas = {}
    for tod, hour in HOURS:
        go_time(gx, hour, ticks=100)
        gx.tick(10)
        gx_img[(key, tod)] = gx.pb.screen.image.convert("RGB").copy()
        lumas[tod] = P.screen_luma()
    cells = bg_cells()
    if how != "johto":
        # a door is lit by its glass pane only: the pane is 10 + 4 pixels of colour 0 in tiles $0b and $0c, the frame's highlight (colour 1)
        # stays dim; a door in view is on the lit-window row, and no door cell shows more lit pixels than its pane has
        night = gx_img[(key, NITE)]
        doors = [(t, pal, x, y) for t, pal, x, y in cells if t in DOOR_TILES]
        lit = [(t, sum(night.getpixel((x + i, y + j)) == LIT for i in range(8) for j in range(8) if 0 <= x + i < 160 and 0 <= y + j < 144))
               for t, _, x, y in doors]
        check(f"{title}: doors on the lit-window row, lit by their pane only (no strip beside them)",
              all(pal == YELLOW_PAL for _, pal, _, _ in doors) and all(n <= PANE_PIXELS[t] for t, n in lit) and (bool(doors) or how[0] == "warp"), lit)
    if how == "johto":
        # 12.6 gave Johto Crystal's own period palettes (docs/t1-renderer.md): New Bark Town is captured for the sheet, the night is darker
        # than the day by a wide margin and the morning is close to the day (measured 99 / 185 / 188 on the screen's mean luma)
        check(f"{title}: Johto draws Crystal's periods (night darker, morning near the day)", lumas[NITE] < lumas[DAY] - 30 and abs(lumas[MORN] - lumas[DAY]) < 20,
              {NAMES[k]: round(v) for k, v in lumas.items()})
        return
    check(f"{title}: night < morning <= day on screen", lumas[NITE] < lumas[MORN] <= lumas[DAY] + 0.01, {NAMES[k]: round(v) for k, v in lumas.items()})
    # Route 22 shows no building with windows
    if any(c[0] == WINDOW_TILE for c in cells):
        check(f"{title}: lit windows at night", rgb(pack(30, 30, 11)) in {c for _, c in gx_img[(key, NITE)].getcolors(1 << 16)})

for title, how, *_ in PLACES + MORE:
    if how != "johto":
        capture(title, how)

# RED and YELLOW at night keep the filter: the capture is the formula applied to the day's, whatever 10.6b did
go("PALLET_TOWN")
for style, sname in ((1, "RED"), (2, "YELLOW")):
    go_time(gx, 22)
    set_palette_style(gx, style)
    check(f"{sname} at night: still the computed filter (palette set 0, buffers = the formula)", gx.pb.memory[2, gx.const("W2_PeriodRows")] == 0 and
          P.bg() == P.expect_bg(FILTERS[NITE]))
    gx_img[("PALLET_TOWN", sname)] = gx.pb.screen.image.convert("RGB").copy()
    set_palette_style(gx, 0)
capture(*[p[:2] for p in MORE if p[1] == "johto"][0])  # last: New Bark Town leaves the Kanto region
gx.close()

crystal = pathlib.Path(os.environ.get("CRYSTAL_DIR", "/var/tmp/gx/crystal"))
cry = pathlib.Path(os.environ.get("GX_WORKDIR", "/var/tmp")) / "b106b_crystal_shots"
have_crystal = (crystal / "pokecrystal.gbc").exists()
if have_crystal:
    subprocess.run([sys.executable, str(REPO / "tools/gx/crystal_shots.py"), str(cry)] +
                   [f"{t.split()[0].lower()}:{g}:{n}:{x}:{y}" for t, _, g, n, x, y in PLACES + MORE],
                   env={**os.environ, "CRYSTAL_DIR": str(crystal)}, check=True, capture_output=True)
else:
    print("no built Crystal at", crystal, ": the sheets have GX only")

S, PAD, LEFT, TOP = 2, 6, 120, 28
W, H = 160 * S, 144 * S
TAG = {MORN: "morn", DAY: "day", NITE: "nite"}


def crystal_img(title, tod):
    # "Route 22" and "New Bark Town" also start with a word the other places share: use the first word of the title, as crystal_shots names them
    return Image.open(cry / f"{title.split()[0].lower()}_{TAG[tod]}.png").convert("RGB")


def sheet_of(places, name):
    """Morning, day, night of GX, then of Crystal, one row per place."""
    cols = 6 if have_crystal else 3
    sheet = Image.new("RGB", (LEFT + cols * (W + PAD) + 12, TOP + len(places) * (H + PAD) + 20), (24, 24, 32))
    d = ImageDraw.Draw(sheet)
    heads = [f"GX {NAMES[t]}" for t, _ in HOURS] + ([f"Crystal {NAMES[t]}" for t, _ in HOURS] if have_crystal else [])
    for c, h in enumerate(heads):
        d.text((LEFT + c * (W + PAD) + 4, 8), h, fill=(240, 240, 240))
    for r, (title, how, *_) in enumerate(places):
        y = TOP + r * (H + PAD)
        d.text((6, y + H // 2 - 6), title, fill=(240, 240, 240))
        for c, (tod, _) in enumerate(HOURS):
            sheet.paste(gx_img[(key_of(how), tod)].resize((W, H), Image.NEAREST), (LEFT + c * (W + PAD), y))
            if have_crystal:
                sheet.paste(crystal_img(title, tod).resize((W, H), Image.NEAREST), (LEFT + (c + 3) * (W + PAD), y))
    d.text((6, TOP + len(places) * (H + PAD) + 4), "10.6b: morning 07:30, day 12:30, night 22:30. Crystal: real pokecrystal at the same hour (its own maps and tiles).", fill=(200, 200, 200))
    sheet.save(OUT / name)
    print("contact sheet:", OUT / name, sheet.size)


def zoom_of(places, name, z=3, tod=NITE):
    """One period (night by default), 3x, GX beside Crystal, two places per row: the sheet to look at every tile on."""
    w, h = 160 * z, 144 * z
    per = 2 if have_crystal else 1
    sheet = Image.new("RGB", (2 * per * (w + PAD), (len(places) + 1) // 2 * (h + PAD + 14)), (24, 24, 32))
    d = ImageDraw.Draw(sheet)
    for i, (title, how, *_) in enumerate(places):
        r, c = divmod(i, 2)
        x, y = c * per * (w + PAD), r * (h + PAD + 14)
        d.text((x + 4, y + 1), f"{title}: GX {NAMES[tod]}" + (f"  |  Crystal {NAMES[tod]}" if have_crystal else ""), fill=(240, 240, 240))
        sheet.paste(gx_img[(key_of(how), tod)].resize((w, h), Image.NEAREST), (x, y + 14))
        if have_crystal:
            sheet.paste(crystal_img(title, tod).resize((w, h), Image.NEAREST), (x + w + PAD, y + 14))
    sheet.save(OUT / name)
    print("zoomed night sheet:", OUT / name, sheet.size)


sheet_of(PLACES, "b106b_contact_sheet.png")
sheet_of(MORE, "b106b_contact_sheet_more.png")
zoom_of(PLACES, "b106b_night_zoom.png")
zoom_of(MORE, "b106b_night_zoom_more.png")
zoom_of(PLACES + MORE, "b106b_day_zoom.png", tod=DAY)  # the day check: doors and windows as before
# the filtered styles, side by side (Pallet Town at night)
small = Image.new("RGB", (3 * (W + PAD), H + 20), (24, 24, 32))
for i, key in enumerate((NITE, "RED", "YELLOW")):
    small.paste(gx_img[("PALLET_TOWN", key)].resize((W, H), Image.NEAREST), (i * (W + PAD), 20))
    ImageDraw.Draw(small).text((i * (W + PAD) + 4, 4), {NITE: "GBC (Crystal)", "RED": "RED (filter)", "YELLOW": "YELLOW (filter)"}[key], fill=(240, 240, 240))
small.save(OUT / "b106b_styles_night.png")
print("ALL OK" if ok else "FAILURES")
