"""Crystal collision classes, grouped by what a pokered per-tile list can tell apart.

pokered asks one question per 2x2-tile step: which tile ID sits at the bottom-left of the square ahead (a "probe"
tile), and is that ID in the tileset's lists (passable, grass, counter, warp, ledge, bookshelf...)? Crystal stores one
class per 2x2 quadrant of a metatile instead. Two quadrants conflict when their probe tiles are the *same graphic*
but their classes differ: the converter then needs two tile slots for that graphic.

Not every difference is a conflict. Crystal looks up a warp event by coordinates after it sees a door, stair, cave
or ladder class, so those classes are hints on top of plain walking: they share one slot with FLOOR ("soft"). Every
other class changes what the engine does (wall, water, grass, counter, ledge, one-way wall, cut tree, ice...) or says
which way to go (each warp carpet direction, each ledge direction): "hard", one slot per class.

Ledges (HOP_*), one-way walls (*_WALL, but not WALL) and directional buoys are LAND in Crystal's permission table
(GetMovementPermissions enforces the direction). pokered's ledge jump needs the ledge tile to be *not* passable,
so these classes stay out of the passable list; the class table keeps their direction for the engine hooks.
"""
import re

WALK = "WALK"  # FLOOR plus the warp hints
WALL = "WALL"
_WARP_PREFIXES = ("WARP_PANEL", "WARP_77", "WARP_7F", "DOOR", "STAIRCASE", "CAVE", "LADDER")
_GARBAGE_WALK = ("01", "03", "04")  # unused rows of the tilesets (e.g. johto tile 0)
PROBE_CELLS = (4, 6, 12, 14)  # tile (row 1|3, column 0|2) of a metatile: the bottom-left tile of each quadrant


class Permissions:
    """CollisionPermissionTable: what each COLL_* value allows."""

    def __init__(self, crystal):
        text = (crystal.root / "data/collision/collision_permissions.asm").read_text()
        perms = []
        for line in text.splitlines():
            m = re.match(r"\s*db (LAND_TILE|WATER_TILE|WALL_TILE)( \| TALK)?\s*;", line)
            if m:
                perms.append((m.group(1).split("_")[0].lower(), bool(m.group(2))))
        self.table = perms
        self.crystal = crystal

    def kind(self, value):
        """('land'|'water'|'wall', talk) for a COLL_* value."""
        return self.table[value]

    def group(self, value):
        name = self.crystal.coll_name(value)
        if name == "FLOOR" or name in _GARBAGE_WALK or name.startswith(_WARP_PREFIXES):
            return WALK
        return name

    def is_hint(self, value):
        name = self.crystal.coll_name(value)
        return name != "FLOOR" and self.group(value) == WALK

    def directional(self, value):
        """Ledges, one-way walls and directional buoys: LAND for Crystal, never in a pokered passable list."""
        name = self.crystal.coll_name(value)
        return name.startswith(("HOP_", "UP_BUOY", "DOWN_BUOY", "LEFT_BUOY", "RIGHT_BUOY")) or (
            name.endswith("_WALL") and name != "WALL")

    def passable(self, value):
        kind, talk = self.kind(value)
        return kind == "land" and not talk and not self.directional(value)
