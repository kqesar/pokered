"""Report-only run over every Crystal map: what each map costs as a T2 subset of its own (input for 10.6 and 12.4).

Each map is built alone, with every connection strip, the roof of its map group (johto, johto_modern and
battle_tower_outside only) and the blocks its scripts write with `changeblock` (counted, listed apart). Nothing
is written but the report; a map that cannot be built is listed with its error, and the run goes on.
"""
from .subset import MAX_TILES, Job, build_subset

NEAR_LIMIT = 88  # tiles: within 8 of the budget


def survey(crystal):
    maps, errors = {}, {}
    for name in crystal.map_names():
        try:
            m = crystal.map(name)
            scripted = [(name, x, y, b) for x, y, b in m.changeblocks]
            job = Job(name, name, m.tileset, [(name, None)], "", roof=crystal.roof_of(name), scripted=scripted)
            r = build_subset(crystal, job).report
        except Exception as e:  # report and go on: 12.4 fixes what shows up here
            errors[name] = f"{type(e).__name__}: {e}"
            continue
        entry = {"tileset": m.tileset, "tiles": r["tiles"], "graphics": r["graphics"],
                 "hard_conflicts": len(r["conflicts_hard"]), "duplicated_for_collision": r["duplicated_for_collision"],
                 "over_budget": r["tiles_over_budget"], "strips": len(m.connections)}
        if scripted:
            entry["changeblock_tiles"] = r["tiles"] - r["tiles_without_scripted"]
            entry["tiles_without_changeblock"] = r["tiles_without_scripted"]
        if m.changeblocks_unresolved:
            entry["changeblock_lines_not_counted"] = m.changeblocks_unresolved
        maps[name] = entry
    over = sorted(((n, e["tiles"]) for n, e in maps.items() if e["tiles"] > MAX_TILES), key=lambda x: (-x[1], x[0]))
    near = sorted(((n, e["tiles"]) for n, e in maps.items() if NEAR_LIMIT <= e["tiles"] <= MAX_TILES),
                  key=lambda x: (-x[1], x[0]))
    return {
        "note": "each map alone, every strip, group roof, changeblock blocks; report only",
        "tile_budget": MAX_TILES,
        "maps_built": len(maps),
        "maps_failed": len(errors),
        "over_budget": [{"map": n, "tiles": t, "over": t - MAX_TILES} for n, t in over],
        "near_limit": [{"map": n, "tiles": t} for n, t in near],
        "errors": errors,
        "maps": maps,
    }
