"""T2 subset builder: a Crystal tileset cut down to the tiles and blocks a set of maps uses, in pokered's format.

Pipeline (docs/crystal-import.md):
  1. blocks used = every block of the chosen maps, their border block and the 3-block strips of the chosen neighbours;
  2. tile graphics = the distinct (pixels, palette name) pairs those blocks draw, the roof of the map group baked in;
  3. one tile slot per graphic, plus one more per extra *hard* collision class its probe cells need (a conflict);
  4. animated tiles (water $14, flower $03) keep their ID, so pokered's TILEANIM_WATER_FLOWER hook works unchanged;
  5. blocks are renumbered (identical blocks merged), maps rewritten with the new ids.
"""
from dataclasses import dataclass, field

from .collision import PROBE_CELLS, WALK, Permissions
from .crystal import ROOF_LENGTH, ROOF_TILE
from .overworld import build_buffer

MAX_TILES = 96  # tile ids $60-$7F belong to the text box graphics, $80-$FF to the font
BLANK = (tuple([0] * 64), "GRAY")


@dataclass
class Job:
    name: str  # output stem
    label: str  # asm label prefix
    tileset: str  # Crystal tileset (file stem)
    maps: list  # [(Crystal map name, [(direction, neighbour)])]
    palset: str  # GX palette set to load with it
    roof: str = None  # roofs/<roof>.png baked over tiles $0a-$12
    roof_group: str = None  # roofs.pal comment of that roof's colours
    pins: dict = field(default_factory=dict)  # Crystal tile index -> subset tile id
    # blocks a script or callback writes into a map at runtime (decorations, changeblock): (map, bx, by, Crystal
    # block). The .blk stays what the engine loads; the blocks are in the subset and listed in the manifest.
    scripted: list = field(default_factory=list)
    extra_blocks: list = field(default_factory=list)  # blocks to be able to draw that no map holds (catalogue)


@dataclass
class Subset:
    job: Job
    tiles: list  # slot -> (pixels, palette name)
    slot_class: list  # slot -> primary COLL_* value, or None when no probe cell uses the slot
    slot_group: list
    blocks: list  # new block id -> 16 slot ids
    block_map: dict  # Crystal block id -> new block id
    maps: dict  # map name -> {"width", "height", "blocks": bytes, "border": new id, "strips": [...]}
    report: dict


def baked_tiles(crystal, job):
    """The Crystal tile graphics with the map group's roof written over tiles $0a-$12."""
    ts = crystal.tileset(job.tileset)
    tiles = list(ts.tiles)
    if job.roof:
        roof = crystal.roof_tiles(job.roof)
        assert len(roof) == ROOF_LENGTH
        for i, t in enumerate(roof):
            tiles[ROOF_TILE + i] = t
    return tiles


def build_subset(crystal, job):
    perms = Permissions(crystal)
    ts = crystal.tileset(job.tileset)
    tiles = baked_tiles(crystal, job)

    # 1. blocks used, and the buffers (kept for the map outputs)
    buffers, used = {}, set()
    for name, neighbours in job.maps:
        buf, strips, edges = build_buffer(crystal, name, neighbours)
        buffers[name] = (buf, strips, edges)
        used |= {b for row in buf for b in row}
        used |= {b for e in edges for row in e["rows"] for b in row}
    used |= {b for _, _, _, b in job.scripted} | set(job.extra_blocks)
    used = sorted(used)
    warnings = []
    for name, _ in job.maps:  # Crystal draws any buffer block 0 as the border block: fine only when they agree
        m = crystal.map(name)
        if m.border != 0 and 0 in m.blocks:
            warnings.append(f"{name}: block 0 inside the map with border ${m.border:02x}")

    # 2-3. graphics and collision classes
    def gkey(tile_id):
        i = ts.tile_index(tile_id)
        return (tiles[i], ts.palmap[i][1]), i

    graphic_first = {}  # graphic -> lowest Crystal tile index
    groups = {}  # graphic -> {group: set of COLL values}
    for b in used:
        for cell, tile_id in enumerate(ts.metatiles[b]):
            g, i = gkey(tile_id)
            graphic_first[g] = min(i, graphic_first.get(g, i))
            groups.setdefault(g, {})
            if cell in PROBE_CELLS:
                value = ts.coll[b][PROBE_CELLS.index(cell)]
                groups[g].setdefault(perms.group(value), set()).add(value)

    slots = []  # (graphic, group or None)
    conflicts_hard, conflicts_soft = [], []
    for g in sorted(graphic_first, key=lambda k: (graphic_first[k], k[1])):
        by_group = groups[g]
        if not by_group:
            slots.append((g, None))
            continue
        order = sorted(by_group)
        if len(order) > 1:
            conflicts_hard.append({"tile": graphic_first[g], "groups": order})
        for grp in order:
            slots.append((g, grp))
            if len(by_group[grp]) > 1:
                conflicts_soft.append({"tile": graphic_first[g], "group": grp,
                                       "classes": sorted(crystal.coll_name(v) for v in by_group[grp])})

    # 4. slot ids: pinned graphics keep their ID, the rest fill the gaps in Crystal order
    pinned = {}
    for crystal_index, new_id in job.pins.items():
        g = (tiles[crystal_index], ts.palmap[crystal_index][1])
        for n, (sg, _) in enumerate(slots):
            if sg == g:
                pinned[n] = new_id
                break
    free_ids = iter(i for i in range(MAX_TILES * 2) if i not in pinned.values())
    slot_id = {}
    for n in range(len(slots)):
        slot_id[n] = pinned[n] if n in pinned else None
    for n in range(len(slots)):
        if slot_id[n] is None:
            slot_id[n] = next(free_ids)
    size = max(slot_id.values()) + 1
    gaps = size - len(slots)
    out_tiles = [BLANK] * size
    out_class = [None] * size
    out_group = [None] * size
    slot_of = {}  # (graphic, group) -> id; group None for non-probe graphics
    first_slot_of = {}  # graphic -> id used by cells that are not probes
    for n, (g, grp) in enumerate(slots):
        sid = slot_id[n]
        out_tiles[sid] = g
        out_group[sid] = grp
        slot_of[(g, grp)] = sid
        first_slot_of.setdefault(g, sid)
    for (g, grp), sid in slot_of.items():
        if grp is None:
            continue
        values = sorted(groups[g][grp])
        hints = [v for v in values if perms.is_hint(v)]
        out_class[sid] = hints[0] if hints else values[0]

    # 5. blocks
    new_blocks, block_map = [], {}
    index_of = {}
    for b in used:
        cells = []
        for cell, tile_id in enumerate(ts.metatiles[b]):
            g, _ = gkey(tile_id)
            if cell in PROBE_CELLS:
                grp = perms.group(ts.coll[b][PROBE_CELLS.index(cell)])
                cells.append(slot_of[(g, grp)])
            else:
                cells.append(first_slot_of[g])
        cells = tuple(cells)
        if cells not in index_of:
            index_of[cells] = len(new_blocks)
            new_blocks.append(cells)
        block_map[b] = index_of[cells]

    pinned_graphics = {slots[n][0] for n in pinned}
    pinned_duplicates = sum(1 for n, (g, grp) in enumerate(slots) if g in pinned_graphics and n not in pinned
                            and grp is not None)
    if out_tiles[-1] == BLANK:
        warnings.append("the last tile slot is blank: tools/gfx --trim-whitespace would drop it")
    maps = {}
    for name, _ in job.maps:
        m = crystal.map(name)
        maps[name] = {
            "scripted": [{"x": bx, "y": by, "block": block_map[b]} for n, bx, by, b in job.scripted if n == name],
            "width": m.width, "height": m.height,
            "blocks": bytes(block_map[v] for v in m.blocks),
            "border": block_map[m.border],
            "buffer": [[block_map[v] for v in row] for row in buffers[name][0]],
            "strips": sorted(buffers[name][1]),
            "edges": [{"direction": e["direction"], "map": e["map"], "offset": e["offset"],
                       "rows": [[block_map[v] for v in row] for row in e["rows"]]} for e in buffers[name][2]],
        }

    report = {
        "tileset": job.tileset,
        "blocks_used": len(used),
        "blocks_after_merge": len(new_blocks),
        "graphics": len(graphic_first),
        "tiles": size,
        "tiles_with_gaps": gaps,
        "tiles_over_budget": max(0, size - MAX_TILES),
        "conflicts_hard": conflicts_hard,
        "conflicts_soft": conflicts_soft,
        "duplicated_for_collision": len(slots) - len(graphic_first),
        "pinned": {str(k): v for k, v in sorted(job.pins.items())
                   if any(pinned.get(n) == v for n in pinned)},
        "pinned_duplicates_that_will_not_animate": pinned_duplicates,
        "scripted_blocks": sorted({block_map[b] for _, _, _, b in job.scripted}),
        "warnings": warnings,
    }
    if job.scripted or job.extra_blocks:  # what the scripted blocks cost on top of the raw maps
        report["tiles_without_scripted"] = build_subset(
            crystal, Job(job.name, job.label, job.tileset, job.maps, job.palset, job.roof, job.roof_group,
                         job.pins)).report["tiles"]
    return Subset(job, out_tiles, out_class, out_group, new_blocks, block_map, maps, report)

