"""Johto map header v2 (docs/johto-map-header-v2.md, Lot 12.0): the Crystal maps measured against the v2 layout, and
any map written out in it. REPORT ONLY: nothing is written to the repository and the build never runs this; the
12.4 converter is what will emit the real sources.

  python3 -m crystal_import.header_v2 [--pokecrystal DIR] [--json OUT] [--emit MAP ...] [--check]   (run from tools/gx/)

  (no flag)   the survey over the region-1 maps (region1_maps: 224) and the byte budget, v2 against Crystal, as JSON
  --emit M    map M of pokecrystal written out in the v2 source layout, with the size of each part
  --check     the limits the spec relies on, over every region-1 map; exit 1 if one fails

What is measured comes from the read-only clone of pokecrystal (maps/*.asm, data/maps, data/sprites, data/events,
constants) and from this repository's own constants (event flags, sprites, through rgbasm, as johto_budget.py does).
"""
import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "tools/gx"))
from johto_budget import johto_maps, rgbasm_constants  # noqa: E402

from .crystal import Crystal  # noqa: E402
from .scripts import tokens  # noqa: E402

# ---------------------------------------------------------------------------------------------- the v2 layout
# Sizes in bytes; every number here is a row of a table of the spec.
HEADER_FIXED = 10          # tileset, height, width, blocks, events, script, connections (pokered's wCurMapHeader)
CONNECTION = 11            # pokered's connection struct: map, strip pointer, WRAM pointer, length, width, y, x, window
OBJECT_POINTER = 2
OBJ_DATA_FIXED = 4         # border block, warp count, sign count (0 in region 1), object count
WARP = 4                   # y, x, warp - 1, map
WARP_TO = 4                # pokered's def_warps_to entry (event displacement), one per warp
OBJECT = 6                 # pokered's entry: picture, y + 4, x + 4, movement byte 1, movement byte 2, object number
EVENTS_FIXED = 6           # scene slot, and the count byte of the five lists
OBJECT_EXT = 8             # script, event flag, palette | type, radius, sight or time mask, movement kind
SCENE_SCRIPT = 2
CALLBACK = 3
COORD_EVENT = 5            # scene, y, x, script
BG_EVENT = 5               # y, x, kind, script
REGION_ROW = 8             # Region1MapBanks 1, Region1MapHeaders 2, Region1MapSongs 1, Region1MapAttributes 4

MAX_WARPS = 32             # MAX_WARP_EVENTS: wWarpEntries is in the saved Main Data, it cannot grow
MAX_OBJECTS = 15           # 16 sprite state structs, the player is the first
NPC_WALK_SLOTS = 9         # VRAM bank 0: slots 2-10 (slot 1 is the player)
NPC_STILL_SLOTS = 2        # VRAM bank 0: tiles $78 and $7c
BANK1_WALK_SLOTS = 8       # VRAM bank 1, bank 0's layout mirrored: slots 3-10 (tiles 0-23 are the follower's)
BANK1_STILL_SLOTS = 4      # VRAM bank 1: tiles $78, $7c, $f8, $fc (slots 1-2's walking halves add 6 more)
SCENE_SLOTS = 56           # Johto block, offset 1 (save-v6-plan.md)

# Crystal's sizes, for the comparison
CR_MAP_ENTRY, CR_ATTRIBUTES, CR_CONNECTION = 9, 12, 12
CR_WARP, CR_COORD, CR_BG, CR_OBJECT, CR_SCENE, CR_CALLBACK = 5, 8, 5, 13, 4, 3
CR_EVENTS_FIXED = 2 + 4    # the filler word of MapEvents and its four count bytes
CR_SCRIPTS_FIXED = 2       # the two count bytes of MapScripts

# Crystal movement functions and their pokered movement bytes (byte 1, byte 2) in region 1
MOVEMENT = {
    "SPRITEMOVEDATA_STILL": ("STAY", "NONE"),
    "SPRITEMOVEDATA_STANDING_DOWN": ("STAY", "DOWN"),
    "SPRITEMOVEDATA_STANDING_UP": ("STAY", "UP"),
    "SPRITEMOVEDATA_STANDING_LEFT": ("STAY", "LEFT"),
    "SPRITEMOVEDATA_STANDING_RIGHT": ("STAY", "RIGHT"),
    "SPRITEMOVEDATA_SPINRANDOM_SLOW": ("STAY", "ANY_DIR"),
    "SPRITEMOVEDATA_SPINRANDOM_FAST": ("STAY", "ANY_DIR"),
    "SPRITEMOVEDATA_SPINCLOCKWISE": ("STAY", "ANY_DIR"),
    "SPRITEMOVEDATA_SPINCOUNTERCLOCKWISE": ("STAY", "ANY_DIR"),
    "SPRITEMOVEDATA_WANDER": ("WALK", "ANY_DIR"),
    "SPRITEMOVEDATA_SWIM_WANDER": ("WALK", "ANY_DIR"),
    "SPRITEMOVEDATA_WALK_UP_DOWN": ("WALK", "UP_DOWN"),
    "SPRITEMOVEDATA_WALK_LEFT_RIGHT": ("WALK", "LEFT_RIGHT"),
    "SPRITEMOVEDATA_POKEMON": ("STAY", "NONE"),
    "SPRITEMOVEDATA_STRENGTH_BOULDER": ("STAY", "BOULDER_MOVEMENT_BYTE_2"),
    "SPRITEMOVEDATA_SMASHABLE_ROCK": ("STAY", "NONE"),
    "SPRITEMOVEDATA_SUDOWOODO": ("STAY", "NONE"),
    "SPRITEMOVEDATA_BIGDOLL": ("STAY", "NONE"),
}
# kinds pokered's two bytes only approximate: 12.3 reads the Crystal kind byte of the extension for them
APPROXIMATED = {"SPRITEMOVEDATA_SPINRANDOM_FAST", "SPRITEMOVEDATA_SPINCLOCKWISE", "SPRITEMOVEDATA_SPINCOUNTERCLOCKWISE",
                "SPRITEMOVEDATA_SWIM_WANDER", "SPRITEMOVEDATA_POKEMON", "SPRITEMOVEDATA_SUDOWOODO",
                "SPRITEMOVEDATA_BIGDOLL", "SPRITEMOVEDATA_SMASHABLE_ROCK"}

# Johto <-> Kanto: a Johto warp to one of these maps becomes a gateway warp (the GX map and warp it lands on)
GATEWAY_TARGETS = {
    ("VICTORY_ROAD_GATE", 3): ("ROUTE_22_GATE", 11, "the hub's east door, warps 11-12 (route22-hub.md)"),
    ("VICTORY_ROAD_GATE", 7): ("ROUTE_22_GATE", 9, "the hub's west door, warps 9-10"),
    ("INDIGO_PLATEAU_POKECENTER_1F", 4): ("INDIGO_PLATEAU_LOBBY", None, "a door of the GX lobby, placed in Lot 16"),
    ("HALL_OF_FAME", 1): ("HALL_OF_FAME", 1, "GX's Hall of Fame"),
    ("HALL_OF_FAME", 2): ("HALL_OF_FAME", 2, "GX's Hall of Fame"),
}
# Johto warps to maps that region 1 does not have and that no gateway serves (the spec says why for each)
CLOSED_TARGETS = {
    "POKECOM_CENTER_ADMIN_OFFICE_MOBILE": "mobile only: out (decided)",
    "BATTLE_TOWER_1F": "no Tower challenge (decided): the door is closed",
    "POKECENTER_2F": "open question Q3 (GX's Cable Club is at the counter)",
    "SAFFRON_MAGNET_TRAIN_STATION": "open question Q4 (no Crystal Kanto in GX)",
    "FAST_SHIP_1F": "open question Q4",
}


# Crystal classes on which a warp_event never fires (CheckWarpTile): such a warp is an arrival point only
NOT_A_WARP_TILE = {"FLOOR", "WALL", "ICE", "UP_WALL"}


def region1_maps(root):
    """Region 1's maps: johto_budget's Johto rule (223), minus the Victory Road Gate (GX's Route 22 hub, a Kanto map,
    plays its part since 10.2), plus the Route 40 gate and Battle Tower Outside (the user's 10.6 decision: drawn,
    without the Tower challenge; their landmark is the Battle Tower, which the budget rule leaves out)."""
    names = [n for n, _ in johto_maps(root) if n != "VictoryRoadGate"]
    return names + ["Route40BattleTowerGate", "BattleTowerOutside"]


@dataclass
class Obj:
    x: int
    y: int
    sprite: str
    move: str
    rx: int
    ry: int
    h1: str
    h2: str
    pal: str
    type: str
    sight: int
    script: str
    flag: str


@dataclass
class MapEv:
    name: str
    const: str
    attrs: dict
    objects: list = field(default_factory=list)
    obj_consts: list = field(default_factory=list)
    warps: list = field(default_factory=list)      # (x, y, map, warp)
    coords: list = field(default_factory=list)     # (x, y, scene, script)
    bgs: list = field(default_factory=list)        # (x, y, kind, script)
    scenes: list = field(default_factory=list)     # (script, scene const or None)
    callbacks: list = field(default_factory=list)  # (type, script)
    blocks: dict = field(default_factory=dict)     # global label -> [(token, args)]
    connections: list = field(default_factory=list)
    border: int = 0


def _args(text):
    return [a.strip() for a in text.split(";")[0].split(",")]


def _num(s):
    s = s.strip()
    if s.startswith("$"):
        return int(s[1:], 16)
    return int(s)


class Corpus:
    def __init__(self, root):
        self.root = Path(root).expanduser()
        self.crystal = Crystal(self.root, block0_wall=True)
        self.johto = region1_maps(self.root)
        self.johto_set = set(self.johto)
        self.map_rows = self._map_rows()
        self.const_of = {n: self.crystal._attrs[n]["const"] for n in self.johto}
        self.name_of_const = {a["const"]: n for n, a in self.crystal._attrs.items()}
        self.sprite_kind = self._sprite_kinds()
        self.events_order = self._ordered_consts("constants/event_flags.asm", "EVENT_")
        self.engine_location = self._engine_locations()
        self._maps = {}

    # -- tables of pokecrystal
    def _map_rows(self):
        rows = {}
        pat = re.compile(r"\s*map (\w+), TILESET_(\w+), (\w+), (LANDMARK_\w+), ([^,]+), (\w+), (PALETTE_\w+), "
                         r"(FISHGROUP_\w+)")
        for line in (self.root / "data/maps/maps.asm").read_text().splitlines():
            m = pat.match(line)
            if m:
                rows[m.group(1)] = dict(zip(("tileset", "environment", "landmark", "music", "no_phone", "palette",
                                             "fishgroup"), m.groups()[1:]))
        return rows

    def _ordered_consts(self, path, prefix):
        """Constant -> value for a const_def / const_next / const_skip file."""
        out, v = {}, 0
        for line in (self.root / path).read_text().splitlines():
            line = line.split(";")[0]
            m = re.match(r"\s*const_def(?:\s+(\S+))?", line)
            if m:
                v = _num(m.group(1)) if m.group(1) else 0
                continue
            m = re.match(r"\s*const_next\s+(\S+)", line)
            if m:
                v = _num(m.group(1))
                continue
            m = re.match(r"\s*const_skip(?:\s+(\S+))?", line)
            if m:
                v += _num(m.group(1)) if m.group(1) else 1
                continue
            m = re.match(rf"\s*const ({prefix}\w+)", line)
            if m:
                out[m.group(1)] = v
                v += 1
        return out

    def _sprite_kinds(self):
        consts = self._ordered_consts("constants/sprite_constants.asm", "SPRITE_")
        kinds, i = {}, 1
        for line in (self.root / "data/sprites/sprites.asm").read_text().splitlines():
            m = re.match(r"\s*overworld_sprite \w+, \d+, (\w+),", line)
            if m:
                kinds[i] = {"WALKING_SPRITE": "walk", "STANDING_SPRITE": "stand", "STILL_SPRITE": "still"}[m.group(1)]
                i += 1
        out = {}
        for name, v in consts.items():
            out[name] = "var" if v >= 0xF0 else "mon" if v >= 0x80 else kinds.get(v, "walk")
        return out

    def _engine_locations(self):
        names = list(self._ordered_consts("constants/engine_flags.asm", "ENGINE_"))
        locs = re.findall(r"^\s*engine_flag (w\w+)", (self.root / "data/events/engine_flags.asm").read_text(), re.M)
        return dict(zip(names, locs))

    # -- one map file
    def map(self, name):
        if name in self._maps:
            return self._maps[name]
        cm = self.crystal.map(name)
        m = MapEv(name, cm.const, self.map_rows[name], connections=list(cm.connections), border=cm.border)
        path = self.root / "maps" / f"{name}.asm"
        section = None
        in_consts = False
        for raw in path.read_text().splitlines():
            line = raw.split(";")[0].rstrip()
            s = line.strip()
            if s == "object_const_def":
                in_consts = True
                continue
            if in_consts:
                cm_ = re.match(r"const (\w+)", s)
                if cm_:
                    m.obj_consts.append(cm_.group(1))
                    continue
                in_consts = False
            if re.match(r"\w+_MapScripts:", s):
                section = "scripts"
            elif re.match(r"\w+_MapEvents:", s):
                section = "events"
            elif re.match(r"\w+:", s) and section == "scripts":
                section = None
            word = s.split(None, 1)
            if not word:
                continue
            head, rest = word[0], (word[1] if len(word) > 1 else "")
            a = _args(rest)
            if section == "scripts" and head == "scene_script":
                m.scenes.append((a[0], a[1] if len(a) > 1 else None))
            elif section == "scripts" and head == "callback":
                m.callbacks.append((a[0], a[1]))
            elif section == "events" and head == "warp_event":
                m.warps.append((_num(a[0]), _num(a[1]), a[2], _num(a[3])))
            elif section == "events" and head == "coord_event":
                m.coords.append((_num(a[0]), _num(a[1]), a[2], a[3]))
            elif section == "events" and head == "bg_event":
                m.bgs.append((_num(a[0]), _num(a[1]), a[2], a[3]))
            elif section == "events" and head == "object_event":
                m.objects.append(Obj(_num(a[0]), _num(a[1]), a[2], a[3], _num(a[4]), _num(a[5]), a[6], a[7], a[8],
                                     a[9], _num(a[10]), a[11], a[12]))
        for label, tok, args in tokens(path):
            m.blocks.setdefault(label, []).append((tok, args))
        self._maps[name] = m
        return m

    def first(self, m, label):
        cmds = m.blocks.get(label)
        return cmds[0] if cmds else (None, "")


# ---------------------------------------------------------------------------------------------- v2 rules

def v2_warps(c, m):
    """The warps of a map in v2. Warps to a closed target are dropped. A map over MAX_WARPS (only Ecruteak Gym, 33)
    also loses its dead warps: a warp Crystal can never fire (on a floor or wall cell, CheckWarpCollision; the map has
    no TILES callback that could turn the cell into a warp tile) that no warp names as its destination. Returns
    (warps kept, warps dropped as dead); the converter renumbers the references to the warps after a dropped one."""
    warps = [w for w in m.warps if w[2] not in CLOSED_TARGETS]
    if len(warps) <= MAX_WARPS:
        return warps, []
    if any(t == "MAPCALLBACK_TILES" for t, _ in m.callbacks):
        raise ValueError(f"{m.name}: over {MAX_WARPS} warps and a TILES callback: the dead warps cannot be proved")
    named = {dw for n in c.johto for x, y, dm, dw in c.map(n).warps if dm == m.const}
    dead = [w for i, w in enumerate(warps, 1)
            if coll_class(c, m, w[0], w[1]) in NOT_A_WARP_TILE and i not in named]
    kept = [w for w in warps if w not in dead]
    if len(kept) > MAX_WARPS:
        raise ValueError(f"{m.name}: {len(kept)} live warps, over {MAX_WARPS}")
    return kept, dead


def coll_class(c, m, x, y):
    """Crystal's collision class of the quadrant at step cell (x, y)."""
    cm = c.crystal.map(m.name)
    ts = c.crystal.tileset(cm.tileset)
    return c.crystal.coll_name(ts.coll[cm.block(x // 2, y // 2)][(y % 2) * 2 + (x % 2)])


def time_mask(o):
    """Crystal's hour fields -> v2 time-of-day mask (0 = always). Hour windows are not used by any Johto map."""
    if o.h1 == "-1" and o.h2 in ("-1", "0"):
        return "0"
    if o.h1 == "-1":
        return o.h2
    if o.h1 == o.h2:
        return "0"
    raise ValueError(f"hour window {o.h1}-{o.h2}: not in v2 (no Johto map uses one)")


def object_sprites(c, m):
    """The pictures a map needs in VRAM: its objects' sprites, a variable sprite replaced by the ones it can take."""
    out = set()
    for o in m.objects:
        if c.sprite_kind.get(o.sprite) == "var":
            out |= set(VAR_SPRITES.get(o.sprite, ()))
        else:
            out.add(o.sprite)
    return out


# the pictures each variable sprite of a Johto map can take (Crystal's InitializeEventsScript and the variablesprite
# lines of the Johto maps; the player's room decorations are open question Q6)
VAR_SPRITES = {
    "SPRITE_WEIRD_TREE": ("SPRITE_SUDOWOODO", "SPRITE_TWIN"),
    "SPRITE_OLIVINE_RIVAL": ("SPRITE_RIVAL", "SPRITE_SWIMMER_GUY"),
    "SPRITE_AZALEA_ROCKET": ("SPRITE_ROCKET", "SPRITE_RIVAL"),
    "SPRITE_CONSOLE": ("SPRITE_CONSOLE",),
    "SPRITE_DOLL_1": ("SPRITE_DOLL_1",),
    "SPRITE_DOLL_2": ("SPRITE_DOLL_2",),
    "SPRITE_BIG_DOLL": ("SPRITE_BIG_DOLL",),
}


def is_still(c, sprite):
    return c.sprite_kind.get(sprite, "walk") == "still"


def sprite_lists(c):
    """Per map: own pictures, and own + connected neighbours' (the list a map with connections keeps loaded)."""
    own = {n: object_sprites(c, c.map(n)) for n in c.johto}
    hood = {}
    for n in c.johto:
        u = set(own[n])
        for _, nb, _ in c.map(n).connections:
            u |= own.get(nb, set())
        hood[n] = u
    return own, hood


def colour_slots(c, lists):
    """Greedy colouring of the pictures: two pictures that share a list get different VRAM slots, so a picture keeps
    one slot region-wide and a connection never moves a loaded picture. Stills take still slots first."""
    conflict = defaultdict(set)
    for pics in lists:
        for p in pics:
            conflict[p] |= pics - {p}
    order = sorted(conflict, key=lambda p: (-len(conflict[p]), p))
    walk_cap, still_cap = NPC_WALK_SLOTS + BANK1_WALK_SLOTS, NPC_STILL_SLOTS + BANK1_STILL_SLOTS
    slot = {}
    for p in order:
        used = {slot[q] for q in conflict[p] if q in slot}
        pool = ([("S", i) for i in range(still_cap)] if is_still(c, p) else []) + [("W", i) for i in range(walk_cap)]
        free = [s for s in pool if s not in used]
        slot[p] = free[0] if free else ("X", 0)
    return slot


def sizes(c, m):
    """Bytes of the v2 parts of one map, and of Crystal's equivalent."""
    warps, _ = v2_warps(c, m)
    nobj, ncon = len(m.objects), len(m.connections)
    v2 = {
        "header": HEADER_FIXED + CONNECTION * ncon + OBJECT_POINTER,
        "object_data": OBJ_DATA_FIXED + (WARP + WARP_TO) * len(warps) + OBJECT * nobj,
        "events": EVENTS_FIXED + OBJECT_EXT * nobj + SCENE_SCRIPT * len(m.scenes) + CALLBACK * len(m.callbacks)
        + COORD_EVENT * len(m.coords) + BG_EVENT * len(m.bgs),
        "region_row": REGION_ROW,
    }
    cr = {
        "header": CR_MAP_ENTRY + CR_ATTRIBUTES + CR_CONNECTION * ncon,
        "events": CR_EVENTS_FIXED + CR_WARP * len(m.warps) + CR_COORD * len(m.coords) + CR_BG * len(m.bgs)
        + CR_OBJECT * nobj + CR_SCRIPTS_FIXED + CR_SCENE * len(m.scenes) + CR_CALLBACK * len(m.callbacks),
    }
    return v2, cr


# ---------------------------------------------------------------------------------------------- GX side

def gx_events(root=REPO):
    """Free event bits of this build: unnamed, outside every window a script clears or sets as a range."""
    consts = rgbasm_constants(root)
    n = consts["NUM_EVENTS"]
    # the converter's own allocation (data/johto/event_allocation.json, constants/johto_event_constants.asm) is not GX's: the dry run
    # reads the state without it, so it keeps giving the numbers the converter allocated (Lot 12.4)
    alloc_path = root / "data/johto/event_allocation.json"
    mine = set(json.loads(alloc_path.read_text())) if alloc_path.exists() else set()
    consts = {k: v for k, v in consts.items() if k not in mine}
    named = {v for k, v in consts.items() if k.startswith("EVENT_") and 0 <= v < n}
    windows = set(range(consts["INDIGO_PLATEAU_EVENTS_START"], consts["INDIGO_PLATEAU_EVENTS_END"] + 1))
    windows |= set(range(0x1B8, 0x1C0))  # EVENT_1B8..EVENT_1BF: a list in CeladonCity.asm, kept out to be safe
    for path in list((root / "scripts").glob("*.asm")) + list((root / "engine").rglob("*.asm")):
        for a, b in re.findall(r"(?:Reset|Set)EventRange\s+(\w+),\s*(\w+)", path.read_text(errors="replace")):
            if a in consts and b in consts:
                windows |= set(range(consts[a], consts[b] + 1))
    free = sorted(set(range(n)) - named - windows)
    whole = [b for b in range(n // 8) if all(8 * b + i in free for i in range(8))]
    return {"num_events": n, "named": len(named), "windows": len(windows - named), "free": free, "free_bytes": whole,
            "names": {k for k in consts if k.startswith("EVENT_")},
            # 12.3 named Crystal's 8 "until map reload" events itself, in the last whole free byte (constants/johto_object_constants.asm)
            "preassigned": {k: v for k, v in consts.items() if k.startswith("EVENT_TEMPORARY_UNTIL_MAP_RELOAD")}}


def gx_sprite_names(root=REPO):
    return set(re.findall(r"^\s*const (SPRITE_\w+)", (root / "constants/sprite_constants.asm").read_text(), re.M))


def johto_events(c):
    refs = set()
    for n in c.johto:
        refs |= set(re.findall(r"\bEVENT_\w+", (c.root / "maps" / f"{n}.asm").read_text()))
    init = re.search(r"InitializeEventsScript:(.*?)endcallback", (c.root / "engine/events/std_scripts.asm").read_text(),
                     re.S).group(1)
    init_set = set(re.findall(r"setevent (EVENT_\w+)", init))
    return refs, init_set


def allocate(c, gx, events):
    """Dry run of the allocator: the 8 'until map reload' flags in one free byte, then Crystal's order, ascending."""
    pre = gx.get("preassigned", {})
    temp = sorted(e for e in events if e.startswith("EVENT_TEMPORARY_UNTIL_MAP_RELOAD"))
    rest = sorted((e for e in events if e not in temp and e not in gx["names"]), key=lambda e: (c.events_order.get(e, 1 << 16), e))
    out, free = {}, list(gx["free"])
    if temp and all(e in pre for e in temp):
        for e in temp:  # named by GX (12.3): they keep their bits
            out[e] = pre[e]
    elif temp:
        byte = gx["free_bytes"][-1]
        for i, e in enumerate(temp):
            out[e] = 8 * byte + i
        free = [b for b in free if b // 8 != byte]
    for e, bit in zip(rest, free):
        out[e] = bit
    return out, len(rest) <= len(free)


def engine_class(c, flag):
    loc = c.engine_location.get(flag, "?")
    if loc == "wJohtoBadges":
        return "badge: wJohtoBadges bit"
    if loc == "wKantoBadges":
        return "badge: wObtainedBadges bit"
    if loc == "wVisitedSpawns":
        return "fly point: Johto block offset 57"
    if loc in ("wDailyFlags1", "wDailyFlags2", "wWeeklyFlags", "wSwarmFlags"):
        return "daily or weekly: Johto block offset 85"
    if loc in ("wDailyRematchFlags", "wDailyPhoneItemFlags", "wDailyPhoneTimeOfDayFlags", "wLuckyNumberShowFlag",
               "wPokegearFlags"):
        return "phone, radio, Pokegear: parked (reads as clear)"
    if loc in ("wDayCareMan", "wDayCareLady"):
        return "Route 34 Day Care: out"
    return f"other ({loc}): an event flag or a GX state, per flag"


# ---------------------------------------------------------------------------------------------- report

def survey(c, gx=None):
    gx = gx or gx_events()
    r = {"maps": len(c.johto)}
    cnt = Counter()
    maxima = {}
    movement, types, pals, bgkinds, cbtypes = Counter(), Counter(), Counter(), Counter(), Counter()
    tod, scene_maps, live_scenes, sight, radius = 0, 0, 0, Counter(), Counter()
    gateways, closed, tm_balls, flagged_max = [], Counter(), [], (0, "")
    trainers = itemballs = hidden = 0
    v2_tot, cr_tot = Counter(), Counter()
    cb_cmds, warp_classes, late_flags, dead_warps = Counter(), Counter(), Counter(), []
    for n in c.johto:
        m = c.map(n)
        warps, dead = v2_warps(c, m)
        dead_warps += [(n, w) for w in dead]
        for key, val in (("objects", len(m.objects)), ("warps", len(m.warps)), ("warps_v2", len(warps)),
                         ("coord_events", len(m.coords)), ("bg_events", len(m.bgs)),
                         ("scene_scripts", len(m.scenes)), ("callbacks", len(m.callbacks)),
                         ("connections", len(m.connections))):
            cnt[key] += val
            if val > maxima.get(key, (-1, ""))[0]:
                maxima[key] = (val, n)
        fl = sum(1 for o in m.objects if o.flag != "-1")
        if fl > flagged_max[0]:
            flagged_max = (fl, n)
        for o in m.objects:
            movement[o.move] += 1
            types[o.type] += 1
            pals[o.pal] += 1
            if time_mask(o) != "0":
                tod += 1
            if o.type == "OBJECTTYPE_TRAINER":
                sight[o.sight] += 1
                trainers += 1
            if o.move in ("SPRITEMOVEDATA_WANDER", "SPRITEMOVEDATA_WALK_UP_DOWN", "SPRITEMOVEDATA_WALK_LEFT_RIGHT",
                          "SPRITEMOVEDATA_SWIM_WANDER"):
                radius[(o.ry, o.rx)] += 1
            if o.type == "OBJECTTYPE_ITEMBALL":
                itemballs += 1
                tok, args = c.first(m, o.script)
                if tok == "itemball" and re.match(r"(TM|HM)_", args.strip()):
                    tm_balls.append((n, args.strip()))
        for x, y, kind, script in m.bgs:
            bgkinds[kind] += 1
            if kind == "BGEVENT_ITEM":
                hidden += 1
        for t, script in m.callbacks:
            cbtypes[t] += 1
            for tok, _ in m.blocks.get(script, []):
                cb_cmds[tok] += 1
        if m.scenes:
            scene_maps += 1
            live_scenes += sum(1 for s, _ in m.scenes if c.first(m, s)[0] not in ("end", None))
        for x, y, dmap, dwarp in m.warps:
            if dmap in CLOSED_TARGETS:
                closed[dmap] += 1
            elif dmap in c.name_of_const and c.name_of_const[dmap] not in c.johto_set:
                gateways.append((n, dmap, dwarp, (dmap, dwarp) in GATEWAY_TARGETS))
        for x, y, dmap, dwarp in m.warps:
            warp_classes[coll_class(c, m, x, y)] += 1
        # a visible object's flag written on its own map, without appear / disappear of that object in the block:
        # Crystal shows the change at the next map load only (callbacks: before the objects are loaded)
        flags = {o.flag: i for i, o in enumerate(m.objects) if o.flag != "-1"}
        cb_labels = {s for _, s in m.callbacks}
        for label, cmds in m.blocks.items():
            for tok, a in cmds:
                if tok in ("setevent", "clearevent") and a.strip() in flags:
                    i = flags[a.strip()]
                    const = m.obj_consts[i] if i < len(m.obj_consts) else None
                    if not any(t in ("appear", "disappear") and b.strip() == const for t, b in cmds):
                        late_flags["callback" if label in cb_labels else "script"] += 1
        v2, cr = sizes(c, m)
        v2_tot.update(v2)
        cr_tot.update(cr)
    own, hood = sprite_lists(c)
    walk = lambda s: sum(1 for p in s if not is_still(c, p))  # noqa: E731
    still = lambda s: sum(1 for p in s if is_still(c, p))  # noqa: E731
    over_bank0 = lambda s: walk(s) > NPC_WALK_SLOTS or still(s) > NPC_STILL_SLOTS  # noqa: E731
    slot = colour_slots(c, [frozenset(s) for s in hood.values()])
    walk_slots = sorted({s for p, s in slot.items() if s[0] == "W"})
    still_slots = sorted({s for p, s in slot.items() if s[0] == "S"})
    gx_names = gx_sprite_names()
    pictures = set().union(*own.values())
    refs, init_set = johto_events(c)
    johto_init = {e for e in init_set if e in refs}
    alloc, fits = allocate(c, gx, refs)
    engine = set()
    for n in c.johto:
        engine |= set(re.findall(r"\bENGINE_\w+", (c.root / "maps" / f"{n}.asm").read_text()))
    eclass = Counter(engine_class(c, e).split(":")[0] for e in engine)
    lists_own = {frozenset(s) for s in own.values()}
    list_bytes = sum(1 + len(s) for s in {frozenset(s) for s in hood.values()})
    r.update(
        totals=dict(cnt), maxima={k: list(v) for k, v in maxima.items()}, flagged_objects_max=list(flagged_max),
        movement=movement.most_common(), movement_approximated=sum(movement[k] for k in APPROXIMATED),
        object_types=dict(types), palettes=dict(pals), time_of_day_objects=tod,
        trainer_sight=dict(sorted(sight.items())), radius=[[f"{ry},{rx}", k] for (ry, rx), k in sorted(radius.items())],
        trainers=trainers, itemballs=itemballs, hidden_items=hidden, machine_itemballs=tm_balls,
        bg_kinds=dict(bgkinds), callback_types=dict(cbtypes), callback_commands=cb_cmds.most_common(),
        scene_maps=scene_maps, scene_scripts_not_end=live_scenes,
        warp_classes=warp_classes.most_common(), visibility_flags_written_without_appear=dict(late_flags),
        gateways=gateways, closed_warps=dict(closed), dead_warps=dead_warps,
        sprites={
            "pictures": len(pictures), "in_gx_by_name": len(pictures & gx_names),
            "own_walk_max": max(walk(s) for s in own.values()),
            "own_still_max": max(still(s) for s in own.values()),
            "own_over_bank0": sorted(n for n, s in own.items() if over_bank0(s)),
            "hood_walk_max": max(walk(s) for s in hood.values()),
            "hood_still_max": max(still(s) for s in hood.values()),
            "hood_over_bank0": sum(1 for s in hood.values() if over_bank0(s)),
            "distinct_own_lists": len(lists_own), "distinct_lists": len({frozenset(s) for s in hood.values()}),
            "list_bytes": list_bytes,
            "colouring": {"walk_slots": len(walk_slots), "still_slots": len(still_slots),
                          "unplaced": sorted(p for p, s in slot.items() if s[0] == "X")},
            "kinds": dict(Counter(c.sprite_kind.get(p, "?") for p in pictures)),
        },
        events={
            "referenced_by_maps": len(refs), "initialize_events_johto": len(johto_init),
            "temporary_until_reload": sorted(e for e in refs if e.startswith("EVENT_TEMPORARY")),
            "temp_preassigned": all(e in gx.get("preassigned", {}) for e in refs if e.startswith("EVENT_TEMPORARY")),
            "gx_num_events": gx["num_events"], "gx_named": gx["named"], "gx_window_bits": gx["windows"],
            "gx_free": len(gx["free"]), "gx_free_whole_bytes": len(gx["free_bytes"]), "allocation_fits": fits,
            "name_clashes_with_gx": sorted(e for e in refs & gx["names"] if e not in gx.get("preassigned", {})),
            "dry_run_last_bit": max(alloc.values()) if alloc else None,
        },
        engine_flags={"referenced": len(engine), "by_class": dict(eclass)},
        bytes={"v2": dict(v2_tot), "crystal": dict(cr_tot),
               "v2_total": sum(v2_tot.values()), "crystal_total": sum(cr_tot.values()),
               "sprite_lists": list_bytes},
    )
    return r


# ---------------------------------------------------------------------------------------------- the v2 listing

def emit(c, name, gx=None):
    gx = gx or gx_events()
    m = c.map(name)
    refs, _ = johto_events(c)
    alloc, _ = allocate(c, gx, refs)
    v2, cr = sizes(c, m)
    warps, dead = v2_warps(c, m)
    a = m.attrs
    out = [f"; {name}: Johto map header v2 (docs/johto-map-header-v2.md), written out by "
           f"crystal_import.header_v2 from pokecrystal",
           f"; region tables: Region1MapBanks / Headers / Songs ({a['music']}) / Attributes "
           f"({a['environment']} | {a['palette']}, {a['landmark']}, roof | {a['fishgroup']}, sprite list) "
           f"= {REGION_ROW} B",
           f"\tjohto_map_header {name}, {m.const}, TILESET_R1_{a['tileset']}"]
    for d, nb, off in m.connections:
        out.append(f"\tconnection {d}, {nb}, {c.const_of.get(nb, nb)}, {off}")
    out.append("\tend_map_header")
    out.append(f"; {v2['header']} B: 10 fixed + {CONNECTION} x {len(m.connections)} connections + 2 object pointer")
    out += ["", f"{name}_Object:", f"\tdb ${m.border:02x} ; border block (a T1 metatile id)", "", "\tdef_warp_events"]
    for x, y, dmap, dwarp in m.warps:
        if dmap in CLOSED_TARGETS:
            out.append(f"\t; warp_event {x:2d}, {y:2d}, {dmap}, {dwarp} dropped: {CLOSED_TARGETS[dmap]}")
        elif (x, y, dmap, dwarp) in dead:
            out.append(f"\t; warp_event {x:2d}, {y:2d}, {dmap}, {dwarp} dropped: dead in Crystal "
                       f"({coll_class(c, m, x, y)} cell, named by no warp)")
        elif dmap in c.name_of_const and c.name_of_const[dmap] not in c.johto_set:
            gx_map, gx_warp, why = GATEWAY_TARGETS[(dmap, dwarp)]
            out.append(f"\tgateway_warp {x:2d}, {y:2d}, GATEWAY_TO_{gx_map} ; Crystal: {dmap}, {dwarp} -> {why}")
        else:
            out.append(f"\twarp_event {x:2d}, {y:2d}, {dmap}, {dwarp}")
    out += ["", "\tdef_bg_events ; region 1: always 0 (the bg events are in the events block)", "",
            "\tdef_object_events"]
    for i, o in enumerate(m.objects):
        b1, b2 = MOVEMENT[o.move]
        const = m.obj_consts[i] if i < len(m.obj_consts) else f"#{i + 1}"
        out.append(f"\tjohto_object_event {o.x:2d}, {o.y:2d}, {o.sprite}, {o.move}, {o.rx}, {o.ry}, {o.h1}, {o.h2}, "
                   f"{o.pal}, {o.type}, {o.sight}, {o.script}, {o.flag}")
        notes = [f"{i + 1}: {const}", f"pokered bytes {b1}, {b2}"]
        if o.flag != "-1":
            notes.append(f"flag = GX bit ${alloc[o.flag]:03X} (dry run)")
        if c.sprite_kind.get(o.sprite) == "var":
            notes.append(f"variable sprite: {' or '.join(VAR_SPRITES[o.sprite])}")
        tok, args = c.first(m, o.script)
        if tok in ("trainer", "itemball"):
            notes.append(f"{o.script}: {'johto_trainer' if tok == 'trainer' else tok} {args.strip()}")
        out.append(f"\t\t; {'; '.join(notes)}")
    out += ["", f"\tdef_warps_to {m.const}",
            f"; {v2['object_data']} B: 4 fixed + ({WARP} + {WARP_TO}) x {len(warps)} warps + {OBJECT} x "
            f"{len(m.objects)} objects", "", f"{name}_Events:",
            f"\tjohto_scene_slot {'SCENE_SLOT_' + m.const if m.scenes else 'NO_SCENES'}",
            f"\tdef_object_extensions ; {OBJECT_EXT} B x {len(m.objects)}, replayed from the johto_object_event lines"]
    out += ["", "\tdef_scene_scripts"]
    for script, scene in m.scenes:
        tok = c.first(m, script)[0]
        target = "0" if tok == "end" else script
        note = f" ; {script} is `end`: nothing to run" if tok == "end" else ""
        out.append(f"\tscene_script {target}, {scene or '(unnamed)'}{note}")
    out += ["", "\tdef_callbacks"]
    for t, script in m.callbacks:
        cmds = " / ".join(tok for tok, _ in m.blocks.get(script, []))
        out.append(f"\tcallback {t}, {script} ; {cmds}")
    out += ["", "\tdef_coord_events"]
    for x, y, scene, script in m.coords:
        out.append(f"\tcoord_event {x:2d}, {y:2d}, {scene}, {script}")
    out += ["", "\tdef_johto_bg_events"]
    for x, y, kind, script in m.bgs:
        tok, args = c.first(m, script)
        note = f" ; {tok} {args.strip()}" if tok in ("hiddenitem", "conditional_event") else ""
        out.append(f"\tjohto_bg_event {x:2d}, {y:2d}, {kind}, {script}{note}")
    out.append(f"; {v2['events']} B: 6 fixed + {OBJECT_EXT} x {len(m.objects)} extensions + {SCENE_SCRIPT} x "
               f"{len(m.scenes)} scenes + {CALLBACK} x {len(m.callbacks)} callbacks + {COORD_EVENT} x "
               f"{len(m.coords)} coord + {BG_EVENT} x {len(m.bgs)} bg")
    sprites = sorted(object_sprites(c, m))
    out.append(f"; sprite list (own pictures): {', '.join(sprites)}")
    total = sum(v2.values())
    out.append(f"; total v2 {total} B (header {v2['header']}, object data {v2['object_data']}, events "
               f"{v2['events']}, region row {v2['region_row']}); Crystal {sum(cr.values())} B "
               f"(map entry + attributes {cr['header']}, MapScripts + MapEvents {cr['events']})")
    return "\n".join(out), v2, cr


def check(c, r):
    """The limits the spec relies on. Returns the list of failures."""
    fails = []
    mx = r["maxima"]
    if mx["objects"][0] > MAX_OBJECTS:
        fails.append(f"objects {mx['objects']} > {MAX_OBJECTS}")
    if mx["warps_v2"][0] > MAX_WARPS:
        fails.append(f"warps {mx['warps_v2']} > {MAX_WARPS}")
    if r["scene_maps"] > SCENE_SLOTS:
        fails.append(f"{r['scene_maps']} maps with scenes > {SCENE_SLOTS} slots")
    s = r["sprites"]
    if s["own_walk_max"] > NPC_WALK_SLOTS:
        fails.append(f"a map's own walking pictures {s['own_walk_max']} > {NPC_WALK_SLOTS}")
    if s["colouring"]["unplaced"]:
        fails.append(f"pictures without a VRAM slot: {s['colouring']['unplaced']}")
    if not r["events"]["allocation_fits"]:
        fails.append("the Johto event flags do not fit the free bits")
    if r["events"]["temporary_until_reload"] and not r["events"]["gx_free_whole_bytes"] and not r["events"].get("temp_preassigned"):
        fails.append("no whole free byte for the 8 'until map reload' flags")
    for n in c.johto:
        for o in c.map(n).objects:
            if o.move not in MOVEMENT:
                fails.append(f"{n}: movement {o.move} has no v2 mapping")
            try:
                time_mask(o)
            except ValueError as e:
                fails.append(f"{n}: {e}")
    return fails


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pokecrystal", default="~/wd/pokecrystal")
    ap.add_argument("--json")
    ap.add_argument("--emit", nargs="*", default=[])
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    c = Corpus(args.pokecrystal)
    gx = gx_events()
    if args.emit:
        for name in args.emit:
            print(emit(c, name, gx)[0])
            print()
        return 0
    r = survey(c, gx)
    if args.json:
        Path(args.json).write_text(json.dumps(r, indent=1), encoding="utf-8")
    if args.check:
        fails = check(c, r)
        for f in fails:
            print("FAIL", f)
        print(f"header v2 check: {len(fails)} failure(s) over {r['maps']} maps")
        return 1 if fails else 0
    print(json.dumps(r, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
