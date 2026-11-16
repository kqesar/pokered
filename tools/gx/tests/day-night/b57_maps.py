"""B5.7: which maps follow the time of day. At night, each map is entered through a warp
rewritten in RAM (the debug ROM, GBC palette style): the town / route tileset (OVERWORLD),
Viridian Forest (FOREST) and the Indigo Plateau (PLATEAU) are tinted; houses, shops,
Pokémon Centers, gyms, gates, caves, the Pokémon Tower, the ships, the mansion, the lobby of
the Plateau and the museum keep the day colours (tint off, buffers = the palette data). At
day nothing is tinted anywhere, and a map entered at night with the clock stale is right at
once (the load refreshes the time)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
from tint import *

gx = GX("b57_maps")
gx.boot_debug()
gx.encounters = False
P = Pal(gx)
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


# (map, tileset, tinted at night)
MAPS = [
    ("PALLET_TOWN", "OVERWORLD", 1), ("VIRIDIAN_CITY", "OVERWORLD", 1), ("CERULEAN_CITY", "OVERWORLD", 1),
    ("ROUTE_1", "OVERWORLD", 1), ("ROUTE_22", "OVERWORLD", 1), ("LAVENDER_TOWN", "OVERWORLD", 1),
    ("CELADON_CITY", "OVERWORLD", 1), ("ROUTE_23", "PLATEAU", 1), ("INDIGO_PLATEAU", "PLATEAU", 1),
    ("VIRIDIAN_FOREST", "FOREST", 1),
    ("REDS_HOUSE_1F", "REDS_HOUSE_1", 0), ("VIRIDIAN_POKECENTER", "POKECENTER", 0), ("VIRIDIAN_MART", "MART", 0),
    ("PEWTER_GYM", "GYM", 0), ("BLUES_HOUSE", "HOUSE", 0), ("VIRIDIAN_FOREST_NORTH_GATE", "FOREST_GATE", 0),
    ("ROUTE_2_GATE", "GATE", 0), ("MT_MOON_1F", "CAVERN", 0), ("ROCK_TUNNEL_1F", "CAVERN", 0),
    ("POKEMON_TOWER_1F", "CEMETERY", 0), ("VERMILION_DOCK", "SHIP_PORT", 0), ("SS_ANNE_1F", "SHIP", 0),
    ("POKEMON_MANSION_1F", "MANSION", 0), ("INDIGO_PLATEAU_LOBBY", "MART", 0), ("MUSEUM_1F", "MUSEUM", 0),
    ("SILPH_CO_1F", "FACILITY", 0), ("CELADON_MANSION_1F", "MANSION", 0), ("OAKS_LAB", "LAB", 0),
]
# (the tileset of a few of them is whatever the header says: read it back)


import io


def enter(dest):
    """Back to the saved Pallet Town, then through warp 1 of the town rewritten to lead to
    warp 1 of `dest`."""
    START.seek(0)
    gx.pb.load_state(START)
    gx.tick(4)
    if dest == "PALLET_TOWN":
        return True
    x, y = gx.warp_door(0, dest, 1)
    gx.walk_to(x, y)
    gx.tick(120)
    return gx.cur_map() == C(dest)


go_time(gx, 22)
START = io.BytesIO()
gx.pb.save_state(START)
tilesets = {}
for dest, tileset, tinted in MAPS:
    if not enter(dest):
        check(f"{dest}: reached", False, gx.cur_map())
        continue
    tilesets[dest] = gx.r8("wCurMapTileset")
    real = gx.r8("wCurMapTileset")
    names = {C(n): n for n in ("OVERWORLD", "PLATEAU", "FOREST")}
    kind = names.get(real, f"tileset {real}")
    check(f"{dest} ({kind}): {'tinted' if P.tint_on() else 'day colours'} at night",
          P.tint_on() == tinted, (P.tint_on(), kind))
    if tinted:
        check(f"{dest}: buffers = the formula, text palette untouched",
              P.bg() == P.expect_bg(FILTERS[NITE]) and P.spr() == P.expect_spr(FILTERS[NITE]))
    elif gx.pb.memory[0xFF47] == 0xE4:
        check(f"{dest}: buffers = the palette data", P.bg() == P.bg_data() and P.spr() == P.spr_data())
    gx.snap(f"{dest.lower()}")
check("the tileset of every tinted map is OVERWORLD, PLATEAU or FOREST; none of the others is",
      all((tilesets[d] in (C("OVERWORLD"), C("PLATEAU"), C("FOREST"))) == bool(t) for d, _, t in MAPS if d in tilesets),
      {d: tilesets[d] for d, _, t in MAPS if d in tilesets and (tilesets[d] in (0, 3, 23)) != bool(t)})

# the same maps at day: nothing tinted
START.seek(0)
gx.pb.load_state(START)
go_time(gx, 12)
START = io.BytesIO()
gx.pb.save_state(START)
bad = []
for dest, tileset, tinted in MAPS[:12]:
    if enter(dest) and P.tint_on():
        bad.append(dest)
check("at 12:30: no map is tinted", not bad, bad or "12 maps")

# the clock moved while indoors: the street is right when the player comes out (no fade)
enter("REDS_HOUSE_1F")
gx.tick(60)
check("indoors at 12:30: day colours", P.tint_on() == 0 and gx.cur_map() == C("REDS_HOUSE_1F"))
gx.set_rtc(0, 21, 10)
gx.tick(120)
check("indoors the evening comes: still day colours, the new period noted at once (no fade later)",
      P.tint_on() == 0 and gx.r8("wTimeOfDay") == NITE and gx.r8("wCurTimeOfDay") == NITE,
      (P.tint_on(), gx.r8("wTimeOfDay"), gx.r8("wCurTimeOfDay")))
ey, ex = gx.r8("wWarpEntries", 0), gx.r8("wWarpEntries", 1)
gx.step("up")
gx.settle(stable=10)
gx.walk_to(ex, ey)
gx.tick(2)
seen = set()
for _ in range(150):
    gx.tick()
    if gx.cur_map() == 0 and P.tint_on():
        seen.add(tuple(P.tint_tables()))
check("out in the night: the night's tables, and only those (no fade)", seen == {tuple(tables(FILTERS[NITE]))}, len(seen))

# a stale clock at load: wTimeOfDay / wCurTimeOfDay of a save made at 12:00, the game started at 22:30
go_time(gx, 22)
gx.w8("wTimeOfDay", DAY)
gx.w8("wCurTimeOfDay", DAY)
gx.call("RunDefaultPaletteCommand")
gx.tick(10)
check("stale day in RAM, 22:30 on the clock: the palette command refreshes the time and tints the night at once",
      gx.r8("wTimeOfDay") == NITE and gx.r8("wCurTimeOfDay") == NITE and P.tint_on() == 1
      and P.tint_tables() == tables(FILTERS[NITE]) and P.bg() == P.expect_bg(FILTERS[NITE]),
      (gx.r8("wTimeOfDay"), gx.r8("wCurTimeOfDay"), P.tint_on()))

gx.close()
print("ALL OK" if ok else "FAILURES")
