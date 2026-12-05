"""Lot 12.4: the files of the converter other than the maps themselves (constants, region tables, event allocation, stubs)."""
import json
import re
from collections import OrderedDict
from pathlib import Path

from . import r1_story
from .header_v2 import allocate, gx_events, johto_events
from .r1 import ENV, HEADER, PAL, own_files  # noqa: F401

GATEWAYS = ["GATEWAY_TO_ROUTE_26", "GATEWAY_TO_ROUTE_28", "GATEWAY_TO_HUB_EAST", "GATEWAY_TO_HUB_WEST",
            "GATEWAY_TO_INDIGO_LOBBY", "GATEWAY_TO_WILLS_ROOM", "GATEWAY_TO_HALL_OF_FAME"]


def write(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def emit_constants(r):
    """constants/johto_r1_maps.asm: map ids (outdoor first), scene slots and ids, gateways, landmarks, fishing groups."""
    c = r.c
    M = [HEADER, "; Region 1's maps, in the order of docs/johto-map-header-v2.md 3.2 (outdoor maps first). Constants only: no byte in any ROM.",
         "\tconst_def"]
    first = r.first_indoor()
    for i, n in enumerate(r.names):
        if i == first:
            M.append("DEF R1_FIRST_INDOOR_MAP EQU const_value")
        cm = c.crystal.map(n)
        M.append(f"\tmap_const {r.const[n]}, {cm.width}, {cm.height} ; ${i:02x}")
    write(r.out / "constants/johto_r1_maps.asm", "\n".join(M) + "\n")
    L = [HEADER, "; Region 1's gateways, scene slots and scene ids, and Crystal's landmark and fishing group values (constants only).", ""]
    L += ["; gateways, in the order of RegionGateways (engine/overworld/region.asm): the destination warp of a gateway warp_event is the index + 1",
          "\tconst_def"]
    L += [f"\tconst {g}" for g in GATEWAYS]
    L += ["DEF NUM_GATEWAYS EQU const_value", ""]
    # scenes
    L += ["; scene slots: one byte of the Johto block (offset 1) for each map with scene scripts; append only", "\tconst_def"]
    for n in r.names:
        if n in r.slots:
            L.append(f"\tconst SCENE_SLOT_{r.const[n]}")
    L += ["DEF NUM_SCENE_SLOTS EQU const_value", "DEF SCENE_ALWAYS EQU -1", ""]
    seen = set()
    L.append("; scene ids: the index of the scene script inside its map")
    for n in r.names:
        for i, scene in enumerate(r.raw[n].scene_order):
            if scene and scene not in seen:
                seen.add(scene)
                L.append(f"DEF {scene} EQU {i}")
    L.append("")
    lm, v = OrderedDict(), 0
    for line in (c.root / "constants/landmark_constants.asm").read_text().splitlines():
        if "const_def $7f" in line:
            break
        m = re.match(r"\s*const (LANDMARK_\w+)", line)
        if m:
            lm[m.group(1)] = v
            v += 1
    L.append("; Crystal's landmarks (byte +1 of Region1MapAttributes)")
    for k, v in lm.items():
        L.append(f"DEF {k} EQU {v}")
    fish = OrderedDict()
    for n in r.names:
        fish[c.map(n).attrs["fishgroup"]] = 1
    fg = c._ordered_consts("constants/map_data_constants.asm", "FISHGROUP_")
    L += ["", "; Crystal's fishing groups (nibble of byte +2)"]
    for k, v in fg.items():
        L.append(f"DEF {k} EQU {v}")
    write(r.out / "constants/johto_r1_consts.asm", "\n".join(L) + "\n")


def emit_inc(r):
    """data/maps/johto/r1_maps.inc: the tables and the includes as macros, one line each in the files that own them."""
    c = r.c
    names = r.names
    inc = [HEADER, "; The 224 maps of region 1 (Lot 12.4): the region tables and the includes as macros.", ""]
    inc += ["MACRO r1_banks"] + [f"\tdb BANK({r.pref[n]}_h)" for n in names] + ["ENDM", ""]
    inc += ["MACRO r1_headers"] + [f"\tdw {r.pref[n]}_h" for n in names] + ["ENDM", ""]
    songs = []
    for n in names:
        mus = c.map(n).attrs["music"].strip()
        if "RADIO_TOWER_MUSIC" in mus:
            mus = "(" + mus.replace("RADIO_TOWER_MUSIC", "$80") + ")"
        songs.append(f"\tdb {mus} ; {r.const[n]}")
    inc += ["MACRO r1_songs"] + songs + ["ENDM", ""]
    attrs = []
    stems = re.findall(r'INCBIN "gfx/tilesets/roofs/(\w+)\.2bpp"', (c.root / "data/maps/roofs.asm").read_text())
    for n in names:
        m = c.map(n)
        a = m.attrs
        roof = c.crystal.roof_of(n)
        # the follower takes object palette 7 on a map with an object that uses palette 6 (a picture whose own palette is the tree's,
        # Crystal's fruit tree, or an object that says PAL_NPC_TREE): Q5 of docs/johto-map-header-v2.md
        r7 = 1 if any(o.pal == "PAL_NPC_TREE" or (o.pal in ("0", "PAL_NPC_NONE") or o.pal.endswith("_NONE") or o.pal == "0")
                      and r.sprite_name(o.sprite) in r.spr.tree_names for o in m.objects) else 0
        attrs.append(f"\tregion1_map {ENV[a['environment']]}, {PAL[a['palette']]}, {r7}, {a['landmark']}, "
                     f"{stems.index(roof) + 1 if roof else 0}, {a['fishgroup']}, {r.sprite_list.get(n, 0)} ; {r.const[n]}")
    inc += ["MACRO r1_attributes"] + attrs + ["ENDM", ""]
    write(r.out / "data/maps/johto/r1_includes.asm", "\n".join([HEADER] + [f'INCLUDE "data/maps/johto/r1/{n}.asm"' for n in names]) + "\n")
    gates = []
    for g in GATEWAYS:
        if g in ("GATEWAY_TO_ROUTE_26", "GATEWAY_TO_ROUTE_28"):
            mapname, idx = r.gate_targets[g]
            gates.append(f"\tdb REGION_JOHTO, {r.const[mapname]}, {idx - 1} ; {g}")
        elif g in ("GATEWAY_TO_HUB_EAST", "GATEWAY_TO_HUB_WEST"):
            gates.append(f"\tdb REGION_KANTO, ROUTE_22_GATE, {10 if g.endswith('EAST') else 8} ; {g}")
        elif g == "GATEWAY_TO_INDIGO_LOBBY":
            gates.append("\tdb REGION_KANTO, INDIGO_PLATEAU_LOBBY, 2 ; GATEWAY_TO_INDIGO_LOBBY: the lobby's League door, its warp 3 (Lot 16a)")
        elif g == "GATEWAY_TO_WILLS_ROOM":
            gates.append(f"\tdb REGION_JOHTO, {r.const['WillsRoom']}, 0 ; GATEWAY_TO_WILLS_ROOM (the lobby's League door, once the player has the eight badges of Johto: Lot 16a)")
        else:
            gates.append("\tdb REGION_KANTO, HALL_OF_FAME, 0 ; GATEWAY_TO_HALL_OF_FAME (Kanto's Hall of Fame inducts the Johto League too: Lot 16a)")
    inc += ["MACRO r1_gateways"] + gates + ["ENDM", ""]
    write(r.out / "data/maps/johto/r1_maps.inc", "\n".join(inc))


def emit_roofs(r):
    c = r.c
    stems = re.findall(r'INCBIN "gfx/tilesets/roofs/(\w+)\.2bpp"', (c.root / "data/maps/roofs.asm").read_text())
    L = [HEADER, "; The roof of each region-1 map: map id, Crystal's roof + 1, map group (index into JohtoT1RoofColours). Ends with $ff.",
         "JohtoT1MapRoofs:"]
    for n in r.names:
        roof = c.crystal.roof_of(n)
        if roof:
            L.append(f"\tdb {r.const[n]}, {stems.index(roof) + 1}, {c.crystal.map(n).group} ; {n}: {roof}")
    L.append("\tdb $ff")
    write(r.out / "data/maps/johto/t1_roofs.asm", "\n".join(L) + "\n")


def emit_events(r, refs):
    """constants/johto_event_constants.asm from data/johto/event_allocation.json (append only)."""
    c = r.c
    path = r.out / "data/johto/event_allocation.json"
    alloc = json.loads(path.read_text()) if path.exists() else {}
    gx = gx_events(r.out)
    taken = set(alloc.values())
    # the debug ROM's own events (EVENT_GXVM_*, EVENT_GXJ_*, constants/gx_script_constants.asm) are not in the release constants
    debug = set(range(308 * 8, 310 * 8)) | set(range(gx["num_events"] - 16, gx["num_events"]))
    free = [b for b in gx["free"] if b not in taken and b not in debug]
    gx_names = {n for n in gx["names"] if n not in alloc}
    new_all = sorted((e for e in refs if e not in alloc and e not in gx_names),
                     key=lambda e: (c.events_order.get(e, 1 << 16), e))
    # Lot 14b: the names only a story patch uses (data/johto/story/) take the free bits from the top, so a lane that allocates from the
    # bottom never meets them (docs/johto-story.md)
    story = r1_story.story_event_names(r.out)
    # Lot 16: a name that only a Kanto script uses (EVENT_MOM_JADIELLE_NEWS, EVENT_GOT_CHEN_LETTER: docs/johto-chen-letter.md) is named in a story
    # patch's comment so that it gets a bit here, from the top, like the others; the converted maps do not reference it
    new_all += sorted(e for e in story if e not in alloc and e not in gx_names and e not in new_all and e not in c.events_order and e not in refs)
    mine = [e for e in new_all if e in story and e not in c.events_order]
    new = [e for e in new_all if e not in mine]
    if len(new) + len(mine) > len(free):
        raise SystemExit(f"{len(new) + len(mine)} new event names for {len(free)} free bits")
    for e, bit in zip(new, free):
        alloc[e] = bit
    for e, bit in zip(mine, reversed(free)):
        alloc[e] = bit
    write(path, json.dumps(OrderedDict(sorted(alloc.items(), key=lambda kv: kv[1])), indent=0) + "\n")
    L = [HEADER, "; Crystal's event names, allocated onto GX's free event bits (docs/johto-map-header-v2.md 12.1). Explicit values, append only:",
         "; data/johto/event_allocation.json. Every bit is unnamed in the 9.0 constants and outside every reset window."]
    for e, bit in sorted(alloc.items(), key=lambda kv: kv[1]):
        L.append(f"DEF {e} EQU ${bit:03x}")
    write(r.out / "constants/johto_event_constants.asm", "\n".join(L) + "\n")
    return alloc


def emit_stubs(r, macros_defined):
    L = [HEADER, "; Crystal script commands the VM does not have (docs/script-vm.md, 'Not in the VM'): each is a no-op byte so a converted map",
         "; still runs. The converter lists every use per map in docs/johto-converter.md; Lots 14-16 give them their feature.", ""]
    for cmd in sorted(r.report.unsupported):
        if not re.fullmatch(r"[A-Za-z_]\w*", cmd) or cmd in macros_defined:
            continue
        L += [f"MACRO {cmd}", "\tdb gxs_nop0", "ENDM", ""]
    write(r.out / "macros/scripts/johto_stubs.asm", "\n".join(L))
