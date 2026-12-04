"""Reads the wild data (data/wild/grass_water.asm, data/wild/maps/*.asm) for the tests
(tests/day-night/b58_*.py): per map constant, the three grass rates and tables and the
water block, as written in the sources. Also reaches grass on Route 1 in the game."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PERIODS = ("morning", "day", "night")


def _blocks():
    """{label: text} of every WildMons record in data/wild/maps/*.asm."""
    out = {}
    for f in sorted((ROOT / "data/wild/maps").glob("*.asm")):
        parts = re.split(r"^(\w+WildMons):\n", f.read_text(), flags=re.M)
        for i in range(1, len(parts), 2):
            out[parts[i]] = parts[i + 1]
    return out


def parse_record(body):
    """-> dict(rates=[m, d, n], grass=[[(lv, sp)] * 10 for each period] ([] if none),
    water_rate, water=[(lv, sp)])."""
    g = re.search(r"def_grass_wildmons ([^;\n]*)", body)
    rates = [int(x) for x in g.group(1).replace(" ", "").split(",")]
    gtext = body[g.end():body.index("end_grass_wildmons")]
    flat = [(int(a), b) for a, b in re.findall(r"^\tdb +(\d+), (\w+)", gtext, re.M)]
    grass = [flat[i * 10:(i + 1) * 10] for i in range(3)] if flat else []
    w = re.search(r"def_water_wildmons (\d+)", body)
    wtext = body[w.end():body.index("end_water_wildmons")]
    water = [(int(a), b) for a, b in re.findall(r"^\tdb +(\d+), (\w+)", wtext, re.M)]
    return {"rates": rates, "grass": grass, "flat": len(flat), "water_rate": int(w.group(1)), "water": water}


def wild_maps():
    """{map constant: record} for every map of WildDataPointers (the table is in map id
    order, as map_constants.asm; several maps share one record: the sea routes, none)."""
    blocks = {k: parse_record(v) for k, v in _blocks().items()}
    names = re.findall(r"^\tmap_const (\w+),", (ROOT / "constants/map_constants.asm").read_text(), re.M)
    text = (ROOT / "data/wild/grass_water.asm").read_text()
    labels = re.findall(r"^\tdw (\w+WildMons)\b", text, re.M)
    labels = ["NothingWildMons" if label == "UnusedMap0BWildMons" else label for label in labels]  # (the debug ROM's 256+ map, 11.4 f)
    assert len(labels) <= len(names)
    return {names[i]: blocks[label] for i, label in enumerate(labels)}


def species_constants():
    return set(re.findall(r"^\tconst (\w+)", (ROOT / "constants/pokemon_constants.asm").read_text(), re.M))


def go_to_route1_grass(gx):
    """From the debug start: fly to Viridian City, walk south into Route 1 and onto
    a grass cell. Encounters stay off while walking (gx.encounters)."""
    gx.encounters = False
    gx.fly_to("VIRIDIAN_CITY")
    gx.settle()
    bottom = 2 * gx.r8("wCurMapHeight") - 1
    grid = gx._walk_grid()
    exits = sorted(x for (x, y), free in grid.items() if y == bottom and free)
    gx.walk_to(exits[len(exits) // 2], bottom - 1)
    gx.step("down")
    gx.step("down")
    gx.tick(8)
    assert gx.cur_map() == gx.const("ROUTE_1"), gx.cur_map()
    grass = gx.r8("wGrassTile")
    tiles, grid = gx.map_tiles(), gx._walk_grid()
    patch = sorted((c for c, t in tiles.items() if t == grass and grid.get(c)
                    and tiles.get((c[0], c[1] + 1)) == grass and grid.get((c[0], c[1] + 1))),
                   key=lambda c: abs(c[0] - gx.pos()[0]) + abs(c[1] - gx.pos()[1]))
    assert gx.walk_to(*patch[0])
    gx.tick(20)
    return patch[0]


def loaded_table(gx):
    """(rate, [(level, species name)] * 10) in wGrassRate / wGrassMons."""
    return gx.r8("wGrassRate"), [(gx.r8("wGrassMons", 2 * i), gx.species.get(gx.r8("wGrassMons", 2 * i + 1)))
                                 for i in range(10)]
