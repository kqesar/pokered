"""The in-memory block map of a map: border block, map blocks and 3-block connection strips.

Crystal (data/maps/attributes.asm `connection`) and pokered both keep (width + 6) x (height + 6) blocks, fill them
with the border block, copy the map into the middle and copy 3 blocks of each connected neighbour's edge into the
padding. The strip is read with the *current* map's blockset, so a neighbour's edge blocks belong to the current
tileset subset. This module reproduces that placement for a chosen set of neighbours.
"""
from .crystal import BORDER


def build_buffer(crystal, name, neighbours=None):
    """Return (rows, strip_cells, edges): rows[y][x] block ids of the (h+6) x (w+6) buffer, strip_cells the set of
    (x, y) that came from a neighbour, edges the copied blocks per connection as
    {"direction", "map", "offset", "rows": [[ids]]} in the neighbour's orientation (3 columns wide for west/east, 3 rows high
    for north/south). `neighbours` is a list of (direction, map name) to include (None: all)."""
    m = crystal.map(name)
    w, h = m.width, m.height
    buf = [[m.border] * (w + 2 * BORDER) for _ in range(h + 2 * BORDER)]
    for y in range(h):
        for x in range(w):
            buf[y + BORDER][x + BORDER] = m.block(x, y)
    strips, edges = set(), []
    for direction, other, offset in m.connections:
        if neighbours is not None and (direction, other) not in neighbours:
            continue
        n = crystal.map(other)
        tgt = offset + BORDER
        src = 0
        if tgt < 0:
            src, tgt = -tgt, 0
        edge = {"direction": direction, "map": other, "offset": offset, "rows": []}
        edges.append(edge)
        if direction in ("west", "east"):
            length = min(h + BORDER - offset, n.height) - src
            edge["rows"] = [[] for _ in range(length)]
            for i in range(length):
                for k in range(BORDER):
                    sx = n.width - BORDER + k if direction == "west" else k
                    dx = k if direction == "west" else w + BORDER + k
                    dy = tgt + i
                    edge["rows"][i].append(n.block(sx, src + i))
                    if dy < h + 2 * BORDER:
                        buf[dy][dx] = n.block(sx, src + i)
                        strips.add((dx, dy))
        else:
            length = min(w + BORDER - offset, n.width) - src
            edge["rows"] = [[] for _ in range(BORDER)]
            for i in range(length):
                for k in range(BORDER):
                    sy = n.height - BORDER + k if direction == "north" else k
                    dy = k if direction == "north" else h + BORDER + k
                    dx = tgt + i
                    edge["rows"][k].append(n.block(src + i, sy))
                    if dx < w + 2 * BORDER:
                        buf[dy][dx] = n.block(src + i, sy)
                        strips.add((dx, dy))
    return buf, strips, edges
