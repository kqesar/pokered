"""Lot 12.6: Johto's palettes by environment and period (docs/t1-renderer.md "Palettes", docs/johto-town-map.md), on the DEBUG ROM.

Crystal's LoadMapPals as the reference, read from pokecrystal's own data (bg_tiles.pal, environment_colors.asm, the special tileset
palettes, roofs.pal, the map attributes of maps.asm), not from the converter's output: for a set of maps (a town, a route, a house, a
lab, a tower, a cave, the ice path, the radio tower, Ilex Forest, which is PALETTE_NITE) at morning, day and night, BG palettes 0-6
(what the loaders write: W2_BgPaletteData) equal the rows Crystal picks for the map's environment, the period its palette mode gives
(the clock for PALETTE_AUTO) and the special palette of its tileset; the roof of a map is the day pair, or the night pair at night.
Also: Kanto's day, morning and night palettes are what they were (the same 7 palettes as the Kanto loaders, region 0), the palettes
come back when the hour changes while standing in a Johto town (the fade of 10.6b follows Johto's maps), and a Johto house stays
at its day palettes at night (Crystal's indoor rows: the same for morning and day, the night rows only for PALETTE_NITE)."""
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from harness import GX  # noqa: E402
from region_tools import Region  # noqa: E402
from tint import Pal  # noqa: E402
from crystal_import.crystal import Crystal  # noqa: E402

CRYSTAL = pathlib.Path("~/wd/pokecrystal").expanduser()
if not (CRYSTAL / "gfx/tilesets/bg_tiles.pal").exists():
    print("SKIP: no pokecrystal clone")
    sys.exit(0)
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


cr = Crystal(CRYSTAL, block0_wall=True)
ROWS = cr.bg_rows()
rgb = lambda c: c[0] | c[1] << 5 | c[2] << 10  # noqa: E731


def special(file):
    out = []
    for line in (CRYSTAL / "gfx/tilesets" / file).read_text().splitlines():
        m = re.match(r"\s*RGB\s+(\d+),\s*(\d+),\s*(\d+)", line)
        if m:
            out.append(rgb(tuple(int(v) for v in m.groups())))
    return out


SPECIAL = {"house": special("house.pal"), "radio_tower": special("radio_tower.pal"), "ice_path": special("ice_path.pal")}
# the map attributes of maps.asm: name -> (tileset, environment, palette mode)
ATTR = {}
for line in (CRYSTAL / "data/maps/maps.asm").read_text().splitlines():
    m = re.match(r"\s*map (\w+), TILESET_(\w+), (\w+), \w+, .+?, \w+, PALETTE_(\w+)", line)
    if m:
        ATTR[m.group(1)] = (m.group(2).lower(), m.group(3), m.group(4))
CLASS = {"TOWN": "TOWN", "ROUTE": "TOWN", "INDOOR": "INDOOR", "GATE": "INDOOR", "CAVE": "CAVE", "DUNGEON": "CAVE", "ENVIRONMENT_5": "ENVIRONMENT_5"}
PERIOD = {"MORN": 0, "DAY": 1, "NITE": 2, "DARK": 3}


def expected(crystal_name, clock):
    """Crystal's seven BG palettes (28 words) of a map at a clock period ('MORN', 'DAY', 'NITE')."""
    ts, env, mode = ATTR[crystal_name]
    period = PERIOD[clock if mode == "AUTO" else mode]
    idx = cr.environment_rows(CLASS[env])[period]
    out = [rgb(c) for i in idx[:7] for c in ROWS[i]]
    if ts in SPECIAL and not (ts == "ice_path" and env == "INDOOR"):
        out = SPECIAL[ts][:28]
    return out, period


def roof_pair(crystal_name, period):
    """colours 1 and 2 of palette 6 for a map with a roof (night pair from NITE on), or None."""
    roof = cr.roof_of(crystal_name)
    if not roof or ATTR[crystal_name][1] not in ("TOWN", "ROUTE"):
        return None
    pairs = cr.roof_colors(f"; group {cr.map(crystal_name).group} ")  # (day pair, night pair), RGB 0-31
    pair = pairs[1] if period >= 2 else pairs[0]
    return [rgb(pair[0]), rgb(pair[1])]


gx = GX("b126_palettes", feature="johto-12-5-6")
R = Region(gx)
R.boot()
pal = Pal(gx)
C = gx.const
R.enter_johto()

MAPS = [("CHERRYGROVE_CITY", "CherrygroveCity"), ("ROUTE_29", "Route29"), ("ECRUTEAK_CITY", "EcruteakCity"), ("OLIVINE_CITY", "OlivineCity"),
        ("ELMS_HOUSE", "ElmsHouse"), ("SPROUT_TOWER_1F", "SproutTower1F"), ("UNION_CAVE_1F", "UnionCave1F"),
        ("ICE_PATH_1F", "IcePath1F"), ("RADIO_TOWER_1F", "RadioTower1F"), ("ILEX_FOREST", "IlexForest"),
        ("DARK_CAVE_VIOLET_ENTRANCE", "DarkCaveVioletEntrance"), ("GOLDENROD_DEPT_STORE_1F", "GoldenrodDeptStore1F")]
SHEET_MAPS = ("CHERRYGROVE_CITY", "ECRUTEAK_CITY", "OLIVINE_CITY", "ELMS_HOUSE", "SPROUT_TOWER_1F", "ILEX_FOREST")  # the contact sheet
HOURS = (("MORN", 7), ("DAY", 12), ("NITE", 22))
rows_checked = 0
SHEET = {}
for clock, hour in HOURS:
    gx.set_rtc(1, hour, 0)
    gx.tick(30)
    for const, cname in MAPS:
        R.goto(C(const), 0)
        gx.tick(40)
        want, period = expected(cname, clock)
        got = pal.bg_data()[:28]
        roof = roof_pair(cname, period)
        if roof:
            want[25:27] = roof
        rows_checked += 1
        if const in SHEET_MAPS:
            SHEET[(const, clock)] = gx.pb.screen.image.convert("RGB").copy()
        check(f"{const} at {clock}: BG palettes 0-6 = Crystal's ({ATTR[cname][1]}, PALETTE_{ATTR[cname][2]}, {ATTR[cname][0]}"
              f"{', roof' if roof else ''})", got == want,
              "" if got == want else [(i, hex(g), hex(w)) for i, (g, w) in enumerate(zip(got, want)) if g != w][:6])
print(f"MEASURE rows checked = {rows_checked}")
from PIL import Image  # noqa: E402
out = pathlib.Path.home() / "Images/pokemon-gx-tests/johto-12-5-6"
out.mkdir(parents=True, exist_ok=True)
sheet = Image.new("RGB", (160 * 2 * 3, 144 * 2 * len(SHEET_MAPS)))
for r, const in enumerate(SHEET_MAPS):
    for c, (clock, _) in enumerate(HOURS):
        sheet.paste(SHEET[(const, clock)].resize((320, 288), Image.NEAREST), (c * 320, r * 288))
sheet.save(out / "b126_palettes_sheet.png")

# the palette of a house is NOT the outdoor one at night (Crystal: PALETTE_DAY indoors): a spot check the other way round
gx.set_rtc(1, 22, 0)
gx.tick(30)
R.goto(C("ELMS_HOUSE"), 0)
gx.tick(40)
day_house = expected("ElmsHouse", "DAY")[0]
check("a house at night keeps the day rows (PALETTE_DAY)", pal.bg_data()[:28] == day_house)

# standing in a town when the hour changes: the fade of 10.6b follows the Johto map (a Johto map with PALETTE_AUTO is tinted)
gx.set_rtc(1, 12, 0)
gx.tick(30)
R.goto(C("CHERRYGROVE_CITY"), 0)
gx.tick(60)
day = pal.bg_data()[:28]
gx.set_rtc(1, 22, 0)
for _ in range(12):
    gx.tick(40)  # (the fade is 32 frames: it has ended after the first 40)
want, _ = expected("CherrygroveCity", "NITE")
roof = roof_pair("CherrygroveCity", 2)
if roof:
    want[25:27] = roof
check("Cherrygrove at 12:00, then the clock reaches 22:00: the palettes fade to Crystal's night rows", pal.bg_data()[:28] == want,
      [(i, hex(g), hex(w)) for i, (g, w) in enumerate(zip(pal.bg_data()[:28], want)) if g != w][:6])

# Kanto is unchanged: Pallet Town at day, morning, night = the 10.6b rows (the period tables of color/data)
for clock, hour in HOURS:
    gx.set_rtc(1, hour, 0)
    gx.tick(30)
    R.goto(C("ROUTE_26"), 0)  # (a map of region 1 first: the Kanto town below is entered through the gateway of the hub)
    gx.w8("hWarpDestinationMap", C("GATEWAY"))
    gx.w8("wDestinationWarpID", C("GATEWAY_TO_HUB_EAST"))
    gx.set_bit("wStatusFlags3", R.BIT_WARP)
    gx.wait_until(lambda: gx.r8("wCurRegion") == 0 and gx.cur_map() == R.HUB, 900)
    gx.wait_ready(extra=40)
    R.goto(C("PALLET_TOWN"), 0, region=0)
    gx.tick(60)
    want = pal.target_bg_data({"MORN": 0, "DAY": 1, "NITE": 2}[clock])
    got = pal.bg_data()
    check(f"Pallet Town at {clock}: Kanto's palettes are the loaders' (unchanged)", got[:28] == want[:28],
          [(i, hex(g), hex(w)) for i, (g, w) in enumerate(zip(got[:28], want[:28])) if g != w][:6])
    R.enter_johto()

gx.close()
sys.exit(0 if ok else 1)
