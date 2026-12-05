"""Reader for the pokecrystal data the converter needs (read-only).

All geometry is Crystal's: 4x4-tile metatiles (16 bytes), 4 collision bytes per metatile (one per 2x2-tile
quadrant: top-left, top-right, bottom-left, bottom-right), 192 tile graphics per tileset (96 in VRAM bank 0 behind
tile ids $00-$5F, 96 in bank 1 behind $80-$DF), one palette name per tile.
"""
import re
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image

ROOF_TILE = 0x0A  # LoadMapGroupRoof copies a 3x3-tile roof over tiles $0a-$12
ROOF_LENGTH = 9
BORDER = 3  # MAP_CONNECTION_PADDING_WIDTH

PALETTE_NAMES = ("GRAY", "RED", "GREEN", "WATER", "YELLOW", "BROWN", "ROOF", "TEXT")


@dataclass
class Tileset:
    name: str  # file stem, e.g. "johto"
    tiles: list  # 192 tiles, each a tuple of 64 palette indexes 0-3
    metatiles: list  # list of 16-tuples of Crystal tile ids
    coll: list  # list of 4-tuples of COLL_* values
    palmap: list  # 192 entries (bank, palette name)

    def tile_index(self, tile_id):
        """png/palette-map index behind a metatile tile id."""
        if tile_id < 0x60:
            return tile_id
        if 0x80 <= tile_id < 0xE0:
            return tile_id - 0x80 + 0x60
        raise ValueError(f"tile id ${tile_id:02x} outside the two 96-tile halves")


@dataclass
class CrystalMap:
    name: str
    const: str
    width: int
    height: int
    blocks: bytes
    tileset: str  # e.g. "johto"
    border: int
    connections: list = field(default_factory=list)  # (direction, map name, offset)
    environment: str = "TOWN"  # TOWN, ROUTE, INDOOR, CAVE, ENVIRONMENT_5, GATE or DUNGEON
    group: int = 0  # map group (roof, outdoor sprites)
    changeblocks: list = field(default_factory=list)  # (x, y, block) written by the map's scripts
    changeblocks_unresolved: int = 0  # changeblock lines whose block is not a literal

    def block(self, x, y):
        return self.blocks[y * self.width + x]


class Crystal:
    def __init__(self, root, block0_wall=False):
        """block0_wall: Crystal's GetCoordTileCollision answers "wall" for block id 0 whatever the tileset's table says (the border of
        most maps and the void inside some are block 0). The T1 pipeline (Lot 12.4) sets it; the T2 outputs of 10.5a do not."""
        self.block0_wall = block0_wall
        self.root = Path(root).expanduser()
        if not (self.root / "maps" / "NewBarkTown.blk").exists():
            raise FileNotFoundError(f"{self.root} is not a pokecrystal clone")
        self._coll_values = self._parse_coll_constants()
        self._dims = self._parse_dims()
        self._attrs = self._parse_attributes()
        self._map_tilesets = self._parse_map_tilesets()
        self._blk_files = self._parse_blocks()
        self._groups = self._parse_groups()
        self._roof_of_group = self._parse_roofs()
        self._tilesets = {}
        self._maps = {}

    # -- constants
    def _parse_coll_constants(self):
        values = {}
        for line in (self.root / "constants/collision_constants.asm").read_text().splitlines():
            m = re.match(r"DEF COLL_(\w+)\s+EQU \$([0-9a-fA-F]+)", line)
            if m:
                values[m.group(1)] = int(m.group(2), 16)
        return values

    def coll_name(self, value):
        for name, v in self._coll_values.items():
            if v == value:
                return name
        return f"{value:02X}"

    def _parse_dims(self):
        dims = {}
        for line in (self.root / "constants/map_constants.asm").read_text().splitlines():
            m = re.match(r"\s*map_const (\w+),\s*(\d+),\s*(\d+)", line)
            if m:
                dims[m.group(1)] = (int(m.group(2)), int(m.group(3)))
        return dims

    def _parse_attributes(self):
        attrs, cur = {}, None
        for line in (self.root / "data/maps/attributes.asm").read_text().splitlines():
            m = re.match(r"\s*map_attributes (\w+), (\w+), \$([0-9a-fA-F]+)", line)
            if m:
                cur = m.group(1)
                attrs[cur] = {"const": m.group(2), "border": int(m.group(3), 16), "conn": []}
                continue
            m = re.match(r"\s*connection (\w+), (\w+), (\w+), (-?\d+)", line)
            if m and cur:
                attrs[cur]["conn"].append((m.group(1), m.group(2), int(m.group(4))))
        return attrs

    def _parse_map_tilesets(self):
        out = self._map_environments = {}
        tilesets = {}
        for line in (self.root / "data/maps/maps.asm").read_text().splitlines():
            m = re.match(r"\s*map (\w+), TILESET_(\w+), (\w+),", line)
            if m:
                tilesets[m.group(1)] = m.group(2).lower()
                out[m.group(1)] = m.group(3)
        return tilesets

    def _parse_blocks(self):
        """data/maps/blocks.asm: map name -> .blk path (stacked labels share one file: 436 labels, 302 files)."""
        files, labels = {}, []
        for line in (self.root / "data/maps/blocks.asm").read_text().splitlines():
            m = re.match(r"(\w+)_Blocks:", line)
            if m:
                labels.append(m.group(1))
                continue
            m = re.match(r'\s*INCBIN "(maps/[^"]+\.blk)"', line)
            if m:
                for name in labels:
                    files[name] = m.group(1)
                labels = []
        return files

    def _parse_groups(self):
        """map constant -> map group number (`newgroup` counts from 1)."""
        groups, group = {}, 0
        for line in (self.root / "constants/map_constants.asm").read_text().splitlines():
            if re.match(r"\s*newgroup ", line):
                group += 1
            m = re.match(r"\s*map_const (\w+),", line)
            if m:
                groups[m.group(1)] = group
        return groups

    def _parse_roofs(self):
        """map group -> roof png stem (data/maps/roofs.asm MapGroupRoofs); only some tilesets use it."""
        text = (self.root / "data/maps/roofs.asm").read_text()
        names = re.findall(r'INCBIN "gfx/tilesets/roofs/(\w+)\.2bpp"', text)
        consts = re.findall(r"const (ROOF_\w+)", text)
        table = text.split("MapGroupRoofs:")[1].split("Roofs:")[0]
        out = {}
        for i, m in enumerate(re.finditer(r"db (-1|ROOF_\w+)", table)):
            out[i] = None if m.group(1) == "-1" else names[consts.index(m.group(1))]
        return out

    ROOF_TILESETS = ("johto", "johto_modern", "battle_tower_outside")

    def roof_of(self, name):
        """The roof png stem that LoadMapGroupRoof writes over tiles $0a-$12 for this map, or None."""
        m = self.map(name)
        return self._roof_of_group.get(m.group) if m.tileset in self.ROOF_TILESETS else None

    def tileset_order(self):
        """Tileset names in the order of constants/tileset_constants.asm (Crystal's TILESET_* ids from 1)."""
        text = (self.root / "constants/tileset_constants.asm").read_text()
        return [m.lower() for m in re.findall(r"const TILESET_(\w+)", text)]

    def map_names(self):
        return list(self._attrs)

    # -- maps
    def map(self, name):
        if name not in self._maps:
            a = self._attrs[name]
            w, h = self._dims[a["const"]]
            if name not in self._blk_files:
                raise KeyError(f"{name}: no INCBIN in data/maps/blocks.asm")
            data = (self.root / self._blk_files[name]).read_bytes()
            if len(data) != w * h:
                raise ValueError(f"{name}: {self._blk_files[name]} has {len(data)} bytes, expected {w}x{h}")
            cb, unresolved = self._changeblocks(name)
            self._maps[name] = CrystalMap(name, a["const"], w, h, data, self._map_tilesets[name],
                                          a["border"], list(a["conn"]), self._map_environments[name],
                                          self._groups[a["const"]], cb, unresolved)
        return self._maps[name]

    def _changeblocks(self, name):
        """`changeblock x, y, block` lines of the map's script (tile coordinates, 2 per block)."""
        path = self.root / "maps" / f"{name}.asm"
        found, unresolved = [], 0
        if path.exists():
            for line in path.read_text().splitlines():
                if not re.match(r"\s*changeblock\b", line):
                    continue
                m = re.match(r"\s*changeblock\s+(\d+),\s*(\d+),\s*(.+?)\s*(;.*)?$", line)
                v = m.group(3).strip() if m else ""
                if m and v.startswith("$"):
                    found.append((int(m.group(1)) // 2, int(m.group(2)) // 2, int(v[1:], 16)))
                else:
                    unresolved += 1
        return found, unresolved

    # -- tilesets
    def tileset(self, name):
        if name not in self._tilesets:
            self._tilesets[name] = self._load_tileset(name)
        return self._tilesets[name]

    def _load_tileset(self, name):
        r = self.root
        tiles = png_tiles(Image.open(r / f"gfx/tilesets/{name}.png").convert("L"))
        meta = (r / f"data/tilesets/{name}_metatiles.bin").read_bytes()
        metatiles = [tuple(meta[i:i + 16]) for i in range(0, len(meta), 16)]
        coll = []
        for line in (r / f"data/tilesets/{name}_collision.asm").read_text().splitlines():
            m = re.match(r"\s*tilecoll (.+?)\s*(;.*)?$", line)
            if m:
                coll.append(tuple(self._coll_values[x.strip()] for x in m.group(1).split(",")))
        if len(coll) < len(metatiles):
            raise ValueError(f"{name}: {len(metatiles)} metatiles, {len(coll)} collision rows")
        coll = coll[:len(metatiles)]  # forest: 64 collision rows for 40 metatiles (the rest is never read)
        if self.block0_wall:
            coll[0] = (self._coll_values["WALL"],) * 4
        pals = []
        for line in (r / f"gfx/tilesets/{name}_palette_map.asm").read_text().splitlines():
            m = re.match(r"\s*tilepal (\d), (.+?)\s*(;.*)?$", line)
            if m:
                bank = int(m.group(1))
                pals += [(bank, p.strip()) for p in m.group(2).split(",")]
        pals += [(0, "GRAY")] * (len(tiles) - len(pals))  # unused tail of a palette map
        return Tileset(name, tiles, metatiles, coll, pals[:len(tiles)])

    def roof_tiles(self, roof):
        return png_tiles(Image.open(self.root / f"gfx/tilesets/roofs/{roof}.png").convert("L"))

    def roof_colors(self, group_comment):
        """[(day pair), (night pair)] of RGB 0-31 triples from roofs.pal for a '; group N (<name>)' entry."""
        lines = (self.root / "gfx/tilesets/roofs.pal").read_text().splitlines()
        for i, line in enumerate(lines):
            if group_comment in line:
                pairs = []
                for nxt in lines[i + 1:i + 3]:
                    nums = [int(x) for x in re.findall(r"\d+", nxt.split(";")[0])]
                    pairs.append((tuple(nums[0:3]), tuple(nums[3:6])))
                return pairs
        raise KeyError(group_comment)

    def bg_rows(self):
        """The 42 rows (4 RGB 0-31 colours each) of gfx/tilesets/bg_tiles.pal, indexed like TilesetBGPalette."""
        rows = []
        for line in (self.root / "gfx/tilesets/bg_tiles.pal").read_text().splitlines():
            if line.strip().startswith("RGB"):
                nums = [int(x) for x in re.findall(r"\d+", line.split(";")[0])]
                rows.append([tuple(nums[i:i + 3]) for i in range(0, 12, 3)])
        return rows

    def environment_rows(self, environment):
        """Row indexes of the 4 times of day (morn, day, nite, dark) x 8 palettes for an environment: what
        LoadMapPals reads through EnvironmentColorsPointers (data/maps/environment_colors.asm)."""
        text = (self.root / "data/maps/environment_colors.asm").read_text()
        head, body = text.split("; Valid indices")
        envs = re.findall(r"dw (\.\w+)\s*;\s*(\w+)", head)
        label = {const: lab for lab, const in envs}[environment]
        block = body.split(label + ":")[1]
        rows = []
        for line in block.splitlines()[1:]:
            m = re.match(r"\s*db (.+?)\s*;", line)
            if not m:
                break
            rows.append([int(x.strip().lstrip("$"), 16) for x in m.group(1).split(",")])
        return rows

    def bg_palettes(self, environment, time="day"):
        """The 8 tile palettes {name: 4 colours} Crystal loads for a map of this environment at this time of day."""
        rows = self.bg_rows()
        idx = self.environment_rows(environment)[("morn", "day", "nite", "dark").index(time)]
        return {n: rows[i] for n, i in zip(PALETTE_NAMES, idx)}


def png_tiles(img, width=None):
    """Split a 2-bit grayscale png (255 lightest) into tiles of 64 palette indexes (0 lightest), row-major."""
    w, h = img.size
    px = img.load()
    level = {255: 0, 170: 1, 85: 2, 0: 3}
    tiles = []
    for ty in range(h // 8):
        for tx in range(w // 8):
            tiles.append(tuple(level[px[tx * 8 + x, ty * 8 + y]] for y in range(8) for x in range(8)))
    return tiles
