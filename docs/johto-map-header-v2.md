# Johto map header v2 (Lot 12.0 spec)

Status: **spec for Lot 12**, written at step 12.0 (2026-12-04) on `lot11-int`. No ROM change. It fixes what the 12.4 converter
emits for every Johto (region 1) map and what the 12.1-12.3 engine reads. It follows the 10.6 decision (option E: GX engine
plus Crystal's map layer, [johto-engine-plan.md](johto-engine-plan.md#106-gono-go-decided-2026-12-03)): T1 tilesets, the script VM
of 10.5c ([script-vm.md](script-vm.md)), the region layer of 10.5b ([regions.md](regions.md)) and save v6
([save-v6-plan.md](save-v6-plan.md)). Every number below is measured by `tools/gx/crystal_import/header_v2.py` on pokecrystal
`96e5274` and this tree (§19); `--check` proves the limits again on every run. A number changes only through a recorded
deviation in a Lot 12 step's "as built" notes.

Readers: 12.1 (regions, CONTINUE), 12.2 (T1 renderer, collision), 12.3 (VM, events, sprites), 12.4 (converter), 12.5
(town map, Fly), 12.6 (palettes). §17 lists what each one builds from this page.

## Summary

- **Region 1 has 224 maps**: johto_budget's rule (223) minus Crystal's Victory Road Gate (GX's Route 22 hub plays its part
  since 10.2), plus the Route 40 gate and Battle Tower Outside (drawn, without the Tower challenge: user decision 10.6).
- **The header and the object data keep pokered's exact layout.** `LoadMapHeader` parses a Johto map with the loop it
  already has, into the WRAM tables it already has (`wCurMapHeader`, `wWarpEntries`, the sprite state, `wMapSpriteData`).
  That costs **0 B of WRAM0 and 0 B of ROM0** for parsing, and keeps the CONTINUE refresh of 10.2 working byte for byte.
- **What pokered lacks lives in an events block** that the header's text-pointer field points to: an 8-byte extension per
  object (script, event flag, palette, type, radius, sight or time, movement kind), scene scripts, callbacks, coord events
  and bg events, in Crystal's own layouts without their filler bytes.
- **Objects are shown by event flag, the way Crystal does it**: evaluated at map load after the `OBJECTS` callback, then
  changed only by `appear` / `disappear`. 44 flag writes in Crystal's Johto scripts rely on that timing (§7.3).
- **Per-object runtime state goes to spare bytes of the saved sprite state**, never to new WRAM.
- **Event flags**: the maps reference 926; GX has 2,003 free bits outside every reset window. A committed allocation
  maps Crystal's names to GX bits, append-only. Scenes: 52 maps use 52 of the 56 scene bytes of the Johto block.
- **Sprites**: a list per map (its own pictures, plus its neighbours' for a map with connections) and one VRAM slot per
  picture for the whole region, in VRAM banks 0 and 1. The need is 14 walking and 5 still slots; the capacity is 17 and 6.
- **Cost**: 30.3 KiB of headers, object data, events and region tables for the 224 maps, plus 1.1 KiB of sprite lists,
  slots and gateways, against 27.4 KiB for Crystal's own structures: **+3.9 KiB**, taken from the 209 KiB central margin (§15).

## 1. Constraints that shape the format

| Constraint (measured) | Consequence in v2 |
|---|---|
| `wWarpEntries` holds 32 warps and sits in the saved Main Data, so it cannot grow | at most 32 warps a map. Crystal's maximum is 33 (Ecruteak Gym); one of them can never fire and is dropped (§5.1) |
| `wSignCoords` / `wSignTextIDs` hold 16 signs (Main Data) | bg events are **not** copied there; the A-press check reads them from ROM. Crystal has up to 31 (Goldenrod Game Corner) |
| 16 sprite state structs, the player is the first | at most 15 objects. Crystal's maximum is 15 (Goldenrod City), all 15 with an event flag |
| WRAM0 has 4 B free; the transient blocks have 8 B (`wGXScriptSpare`) and 12 B (W1 reserve) left ([save-v6-plan.md](save-v6-plan.md#transient-allocation)) | no new WRAM table. Per-object state uses the 5 spare bytes of each sprite state struct; the scene byte is cached in `wGXScriptScene`, which exists |
| ROM0 is the scarce bank (1,362 B free after 11.4 (c)) | reuse HOME's loops; every region-1 branch is a `gxhook` (2 B) into ROMX |
| Saves store map ids, event bits, sprite ids of objects and scene bytes by index | every id below is **append-only** once 14.0 ships; the converter assigns all 224 map ids and the event bits at 12.4, even for maps released in Lots 15-16 |
| The build never reads the reference repositories | the converter's output is committed source (as 10.5a); hand fixes survive a re-run because the converter is not part of the build |

**Why not Crystal's format as it is.** Crystal loads a map into its own object engine: 13 object structs of 40 bytes, a saved
copy of the map's 16 objects (`wMapObjects`, 256 B) and saved scene and variable-sprite bytes. GX's movement, collision,
follower, 60 fps scrolling, trainer engage and CONTINUE refresh all run on pokered's sprite state and WRAM tables; carrying
Crystal's engine beside them would need about 0.8 KiB of WRAM that does not exist and a second copy of every one of those
features. Keeping
pokered's layout for what both games have, and Crystal's layout for what only Crystal has, makes the converter a re-emitter of
Crystal's lines and leaves the save at v6.

## 2. Overview

The header, the object data and the blocks are pokered's. The events block is the bridge to Crystal's event model, and the
scripts it names are VM bytecode in the map's own bank.

```mermaid
flowchart LR
    subgraph RT["Region 1 tables (ROMX, one bank), indexed by region-1 map id"]
        BK["Region1MapBanks 1 B"]
        HP["Region1MapHeaders 2 B"]
        SG["Region1MapSongs 1 B"]
        AT["Region1MapAttributes 4 B:<br/>palette mode and environment, landmark,<br/>roof and fishing group, sprite list"]
    end
    subgraph MB["the map's bank: everything the map reads with SwitchToMapRomBank"]
        HD["Map_h: pokered header, 10 B<br/>+ 11 B per connection + object pointer<br/>(copied to wCurMapHeader)"]
        BL["Map_Blocks: Crystal's .blk"]
        OD["Map_Object: pokered layout<br/>border, warps, 0 signs, objects 6 B, warps_to"]
        EV["Map_Events<br/>scene slot, object extensions 8 B,<br/>scene scripts, callbacks,<br/>coord events, bg events"]
        SC["VM scripts, johto_trainer headers,<br/>itemball, hiddenitem, conditional_event,<br/>movement, French texts"]
    end
    HP --> HD
    BK --> MB
    HD -->|"+3 blocks"| BL
    HD -->|"+5 events (Kanto: text pointers)"| EV
    HD -->|"object pointer"| OD
    OD -.-|"object n = extension n"| EV
    EV -->|"dw script"| SC
    EV -->|"scene slot"| JB["SRAM Johto block, offset 1:<br/>one scene byte per map with scenes"]
    EV -->|"event flag"| EF["wEventFlags: Johto bits"]
    AT -->|"sprite list index"| SL["Region1SpriteLists +<br/>Region1SpriteSlots"]
```

A map load in region 1, and where Crystal's setup points land in GX's existing sequence (Crystal's `MapSetupScript_*`,
`data/maps/setup_scripts.asm`):

```mermaid
sequenceDiagram
    participant L as LoadMapData / LoadMapHeader (HOME)
    participant R as region-1 hooks (ROMX)
    participant V as script VM (synchronous mode)
    L->>L: SavedMapStash (CONTINUE only): guard through the region tables
    L->>R: header copied to wCurMapHeader, connections copied
    R->>R: scene cache: wGXScriptScene = Johto block scene byte (play copy)
    R->>R: new map only: clear the 8 "until map reload" event bits
    R->>V: NEWMAP callback (warp, connection, Fly: not CONTINUE, not after a battle)
    L->>L: object data parsed as pokered does (skipped after a battle)
    R->>V: OBJECTS callback (when the objects were parsed)
    R->>R: object pass: extensions to sprite state, visibility from flags, variable sprites, trainer class to wMapSpriteExtraData
    L->>L: SavedMapPlace (CONTINUE): keep the cell, restore the saved NPC state if the objects match
    L->>L: LoadTilesetHeader, wild data, song
    L->>R: InitMapSprites: the map's sprite list, region-wide slots
    L->>L: LoadTileBlockMap
    R->>V: TILES callback (after every LoadTileBlockMap: warp, connection, CONTINUE, after a battle)
    R->>V: CMDQUEUE callback (new map and CONTINUE)
    R->>R: coord-event memory = the arrival cell (a connection clears it instead)
```

## 3. Map identity and the region tables

### 3.1 The region-1 map list

`region1_maps()` in the tool is the rule: johto_budget's 223 (Johto landmarks without the Battle Tower; Routes 26-28,
Tohjo Falls and the Victory Road Gate; the five Elite Four rooms; not the mobile room), **minus `VictoryRoadGate`**,
**plus `Route40BattleTowerGate` and `BattleTowerOutside`** = **224 maps**. Earlier counts in the plan (218, 223) are older
rules; budgets in this page use 224.

| Environment (Crystal) | TOWN | ROUTE | INDOOR | CAVE | DUNGEON | GATE |
|---|---:|---:|---:|---:|---:|---:|
| Maps | 12 | 27 | 101 | 33 | 39 | 12 |

### 3.2 Map ids

- Dense from 0, **outdoor maps first** (TOWN and ROUTE: 39), then the rest in Crystal's map-group order. `R1_FIRST_INDOOR_MAP`
  = 39 keeps the `cp FIRST_INDOOR_MAP` idiom working in region-aware code. `NUM_R1_MAPS` = 224; `GATEWAY` is `$FE`.
  `LAST_MAP` is never used by a Johto warp (Crystal always names the map).
- Ids alias Kanto's on purpose (10.5b): `NEW_BARK_TOWN` and `PALLET_TOWN` are both 0. Code that reads `wCurMap` must know
  the region (12.1's audit of the 82 readers).
- The 10.5b debug ids (four maps) are replaced; no released save holds them.
- **Save-stable from 14.0.** The converter writes all 224 `map_const` lines at 12.4 (`constants/johto_map_constants.asm`),
  with their sizes; a later map is appended.

### 3.3 Region tables

In one ROMX bank (`"Region 1 Tables"`), read by the `rst $30` hooks of 10.5b by direct indexing (`SwitchToMapRomBank`
runs on every text and script frame: no search). Every table is checked with `table_width` / `assert_table_length NUM_R1_MAPS`.

| Table | Bytes a map | Content |
|---|---:|---|
| `Region1MapBanks` | 1 | the bank of the map's header, blocks, object data, events, scripts and texts |
| `Region1MapHeaders` | 2 | `<Map>_h` |
| `Region1MapSongs` | 1 | GX music id (bits 0-6; Johto's 32 songs are appended to GX's ids, which stay below `$80`); **bit 7** = Crystal's `RADIO_TOWER_MUSIC` (5 maps play the Rocket theme while the Radio Tower is taken over) |
| `Region1MapAttributes` | 4 | below |
| `Region1SpriteLists` | variable | the deduplicated lists of §10 (176 lists, 935 B with their count bytes) |
| `Region1SpriteSlots` | 1 a sprite id | the VRAM slot of each picture (§10) |
| `RegionGateways` | 3 a gateway | region, map, warp index (§11) |

`Region1MapAttributes`, 4 bytes:

| Byte | Bits | Content | Read by |
|---|---|---|---|
| +0 | 0-2 | environment: Crystal's `TOWN` 1 … `DUNGEON` 7 | outdoor tests (bike, Fly, Dig, Escape Rope, the follower's outdoor rules), palette rows (12.6) |
| +0 | 3 | reserved (0) | |
| +0 | 4-6 | palette mode: Crystal's `PALETTE_AUTO` 0, `DAY` 1, `NITE` 2, `MORN` 3, `DARK` 4 (Flash) | 12.6, Flash |
| +0 | 7 | the follower takes object palette 7, not 6, on this map (Q5) | follower palette |
| +1 | 0-7 | landmark: Crystal's `LANDMARK_*` (51 distinct) | town map, Fly, a map name sign (12.5) |
| +2 | 4-7 | roof: 0 = none, else Crystal's `ROOF_*` + 1 (5 roofs; Crystal stores it per map group) | T1 roof tiles `$0a-$12` (12.2), roof colours (12.6) |
| +2 | 0-3 | fishing group: Crystal's `FISHGROUP_*` (0-13) | fishing (Lot 14 wild data) |
| +3 | 0-7 | sprite list index | `InitMapSprites` (§10) |

Wild data pointers (2 B a map, by time of day) are Lot 14's and are counted in its budget, not here.

### 3.4 Tileset ids: appended, not aliased

Johto's 32 tilesets get **ids after GX's 24** (`FIRST_JOHTO_TILESET` = `NUM_TILESETS`; ids stay below `$80` because bit 7 of
`wCurMapTileset` is `BIT_NO_PREVIOUS_MAP`). Unlike map ids, there is room for both, and it removes a whole class of
aliasing: the 43 references to `wCurMapTileset` in 21 files compare it with Kanto constants (`cp CAVERN`, `cp POKECENTER`,
`DungeonTilesets`, the ledge and door lists), and none of them can match a Johto id. It also retires 10.5b's trick of
carrying the region in bit 7 of the tileset id inside `LoadTilesetPalette`: an id at or above `FIRST_JOHTO_TILESET` is Johto.
The T1 rows (two 96-tile halves, metatiles, attribute table, passable range, animation) are 12.2's table, indexed by
`id - FIRST_JOHTO_TILESET`.

## 4. The header, byte by byte

`johto_map_header Name, MAP_ID, TILESET` emits pokered's `map_header` layout; pokered's `connection` and `end_map_header`
are used unchanged. The fixed part is what `LoadMapHeader` copies into `wCurMapHeader` (10 B) and what CONTINUE compares.

| Offset | Size | Kanto meaning | Region-1 meaning |
|---:|---:|---|---|
| +0 | 1 | tileset id | Johto tileset id (§3.4) |
| +1 | 1 | height in blocks | Crystal's |
| +2 | 1 | width in blocks | Crystal's |
| +3 | 2 | blocks (map bank) | Crystal's `.blk`, byte for byte (T1 metatile ids) |
| +5 | 2 | text pointer table | **`<Map>_Events`** (§6). `PrintPredefTextID` swaps this field for its own table and restores it, so the region-1 talk branch must skip when `BIT_TEXT_PREDEF` is set |
| +7 | 2 | map script (asm, run every overworld iteration) | the bank's one-byte `ret` stub, or a map's own asm when 12.4 needs an escape hatch. The VM tick (waiting script, scene script, coord events) runs from the `RunMapScript` hook of 10.5c, before it |
| +9 | 1 | connections: `NORTH`/`SOUTH`/`WEST`/`EAST` bits | same |
| +10 | 11 each | connection structs: map, strip pointer, WRAM pointer, length, width, y, x, window | same, with region-1 map ids. Crystal's are 12 B (group and number); the macro computes the same strip from the sizes |
| then | 2 | object data pointer | same |

Size: 12 + 11 × connections (34 B for New Bark, 45 B for Ecruteak). No connection crosses regions: Johto's only links to
Kanto are warps (§11). A connection reads the neighbour's blocks in the neighbour's bank (`LoadTileBlockMap` switches per
connection), so maps need not share a bank.

**Bank packing.** A map's header, blocks, object data, events, scripts, movement and texts share its bank, as in Kanto:
`writetext` takes a near pointer. Crystal shares 9 `.blk` files between region-1 maps (the house is used 30 times, the
Pokémon Center 11); the converter includes a shared file once per bank that uses it (at most 1.7 KiB if every copy landed
in a different bank).

## 5. Object data (pokered layout)

```
<Map>_Object:
    db border_block            ; Crystal's border metatile
    def_warp_events            ; count, then 4 B a warp: y, x, warp - 1, map
    def_bg_events              ; always 0 in region 1 (bg events live in the events block)
    def_object_events          ; count, then 6 B an object
    def_warps_to <MAP_ID>      ; pokered's arrival table: 4 B a warp
```

Size: 4 + 8 × warps + 6 × objects.

### 5.1 Warps

`warp_event x, y, MAP, n` is pokered's macro; its argument order is already Crystal's. Crystal's 813 warps become 795:

| Case | Warps | v2 |
|---|---:|---|
| destination in region 1 | 790 | `warp_event`, region-1 map id |
| destination in Kanto | 5 | `gateway_warp x, y, GATEWAY_TO_*` (§11) |
| `POKECENTER_2F` (the link rooms upstairs) | 11 | dropped (Q3) |
| `SAFFRON_MAGNET_TRAIN_STATION`, `FAST_SHIP_1F` | 2 + 1 | dropped (Q4) |
| `BATTLE_TOWER_1F` (decided: no Tower challenge) | 2 | dropped |
| `POKECOM_CENTER_ADMIN_OFFICE_MOBILE` (decided: out) | 1 | dropped |
| a dead warp in a map over 32 | 1 | dropped: Ecruteak Gym's warp 8 at (6, 7) stands on a floor cell, so Crystal's `CheckWarpCollision` never fires it, the map has no `TILES` callback that could change the cell, and no warp names it. The 25 warps after it move down by one; nothing names them (the pits name warp 3). The converter renumbers references in general and fails if a map still has more than 32 |

Which warp tile class fires a warp is 12.2's (the 10.5b split between door tiles and warp tiles): measured over the 813,
`WARP_CARPET_*` 328, `LADDER` 141, `DOOR` 117, `PIT` 69, `CAVE` 41, `STAIRCASE` 32, `WARP_PANEL` 17, and 68 on cells that never
fire (`FLOOR` 48, `WALL` 15, `ICE` 4, `UP_WALL` 1: arrival points, or cells a `changeblock` turns into a hole, as in Burned
Tower 1F).

**`def_warps_to` is kept** (4 B a warp, 3.1 KiB for Johto). Dropping it needs a hook in HOME's
`LoadDestinationWarpPosition` that computes the displacement from `wWarpEntries`; see O1.

### 5.2 Objects

`johto_object_event` takes **Crystal's 13 arguments in Crystal's order** (the converter renames the macro and maps the
constants), emits pokered's 6-byte entry, and records the rest for `def_object_extensions` (§6), the way pokered's
`def_warps_to` replays the warps.

| Byte | Content |
|---:|---|
| +0 | picture: a GX sprite id (Johto's are appended to GX's; §10), or a variable sprite id (§7.9) |
| +1 | y + 4 |
| +2 | x + 4 |
| +3 | movement byte 1: `WALK` or `STAY`, from the table below |
| +4 | movement byte 2: a direction, `ANY_DIR`, `UP_DOWN`, `LEFT_RIGHT`, `NONE` or `BOULDER_MOVEMENT_BYTE_2` |
| +5 | object number 1-15 (pokered's "text id"). The `TRAINER` and `ITEM` bits are **never** set in region 1: pokered would read 1-2 more bytes; the type is in the extension |

Crystal's movement functions, as used by the 986 Johto objects:

| Crystal | Objects | Byte 1, byte 2 | Exact? |
|---|---:|---|---|
| `STILL` | 208 | `STAY`, `NONE` | yes |
| `STANDING_DOWN` / `UP` / `LEFT` / `RIGHT` | 192 / 107 / 93 / 90 | `STAY`, the direction | yes |
| `SPINRANDOM_SLOW` | 56 | `STAY`, `ANY_DIR` | yes (pokered's random turner) |
| `WANDER` | 48 | `WALK`, `ANY_DIR` | with the radius (§7.6) |
| `WALK_LEFT_RIGHT` / `WALK_UP_DOWN` | 46 / 24 | `WALK`, `LEFT_RIGHT` / `UP_DOWN` | with the radius |
| `STRENGTH_BOULDER` | 20 | `STAY`, `BOULDER_MOVEMENT_BYTE_2` | yes: pokered's Strength boulder |
| `SPINRANDOM_FAST`, `SPINCLOCKWISE`, `SPINCOUNTERCLOCKWISE`, `POKEMON`, `SMASHABLE_ROCK`, `SWIM_WANDER`, `SUDOWOODO`, `BIGDOLL` | 42, 7, 6, 29, 15, 1, 1, 1 | approximated (`STAY` + `ANY_DIR` or `NONE`; `WALK` for the swimmer) | **102 objects**: 12.3 reads the Crystal kind kept in the extension for the timing, the turn order, the bobbing of a Pokémon, and the swimmer's water |

## 6. The events block, byte by byte

```
<Map>_Events:
    johto_scene_slot SLOT              ; +0: index of this map's scene byte, $ff = none
    def_object_extensions              ; +1: count (= the object count, asserted), then 8 B an object
    def_scene_scripts                  ; count, then 2 B a scene: dw script (0 = nothing to run)
    def_callbacks                      ; count, then 3 B: db MAPCALLBACK_*, dw script
    def_coord_events                   ; count, then 5 B: db scene, y, x; dw script
    def_johto_bg_events                ; count, then 5 B: db y, x, BGEVENT_*; dw script
```

Size: 6 + 8 × objects + 2 × scenes + 3 × callbacks + 5 × coord events + 5 × bg events. The lists are read rarely (map load,
a new cell, an A press), so skipping the earlier lists to reach one is cheaper than a table of offsets.

| List | Entry | Crystal's entry | Why it changed |
|---|---|---|---|
| object extension | 8 B (§7.1) | the last 7 B of a 13-B `object_event` | + the movement kind byte; hours become one byte |
| scene script | `dw script`, 0 = none | `dw script, dw 0` (4 B) | filler dropped; 89 of the 113 scene scripts are a bare `end`, so 0 skips the VM entirely |
| callback | `db type`, `dw script` | the same 3 B | lifted |
| coord event | `db scene, y, x`, `dw script` | `db scene, y, x, 0`, `dw script, 0` (8 B) | fillers dropped |
| bg event | `db y, x, kind`, `dw script` | the same 5 B | lifted |

The names `def_scene_scripts`, `scene_script`, `def_callbacks`, `callback`, `def_coord_events` and `coord_event` are Crystal's
and free in GX. `bg_event` and `trainer` are pokered macros with another meaning, hence `johto_bg_event` and `johto_trainer`.

## 7. Objects

### 7.1 The extension (8 B, in object order)

| Byte | Content | From Crystal |
|---:|---|---|
| +0 | `dw` script, map bank; 0 = talking does nothing (Crystal's shared `ObjectEvent`) | `\12` |
| +2 | `dw` visibility flag: a GX event index (§12), `$FFFF` = always shown | `\13`, -1 |
| +4 | `dn` palette, type: high nibble 0 = the picture's own palette, 8-15 = `PAL_NPC_RED` … `ROCK`; low nibble `OBJECTTYPE_SCRIPT` 0, `ITEMBALL` 1, `TRAINER` 2 | `dn \9, \10` (types 3-6 are unused in Johto) |
| +5 | `dn` radius y, radius x | `dn \6, \5` |
| +6 | trainer: sight range (0-5 measured); other objects: time-of-day mask (`MORN` 1, `DAY` 2, `NITE` 4; 0 = always) | `\11`; `\7`/`\8` |
| +7 | Crystal's `SPRITEMOVEDATA_*` id | `\4` |

Measured: 610 script objects, 218 trainers, 158 item balls; 472 objects override the palette (`RED` 158, `BLUE` 141, `GREEN`
115, `BROWN` 55, `EMOTE` 3); 5 objects have a time of day, all as a mask (Mom in the house ×3, two in the Game Corner): no
Johto object uses an hour window, so v2 has none (the macro asserts it).

### 7.2 Types

- **Script.** The VM runs the script when the player talks to the object.
- **Item ball.** The script pointer names `itemball ITEM, QUANTITY` (2 B, lifted; 158). Talking runs the standard item-ball
  script (Crystal's `FindItemInBallScript`): give, then `disappear`, which sets the object's flag. pokered's `ITEM` path is not
  used: it hides objects through toggles, which Johto does not have.
- **Trainer.** The script pointer names a `johto_trainer` header, Crystal's 12-byte layout with GX's class format of 11.2:

  | Bytes | Content |
  |---:|---|
  | 2 | beaten flag: GX event index |
  | 1 | trainer class (1-254, [trainers.md](trainers.md)) |
  | 1 | party number (1-based, in `parties.asm` order) |
  | 2 + 2 + 2 | seen text, win text, loss text (0 = none) |
  | 2 | script after the battle (Crystal's `\7`) |

  217 of the 218 trainer objects point at a header directly; one shares a label the survey does not resolve (12.4 checks it
  by hand). The object pass copies class and party into `wMapSpriteExtraData`, bit 7 of the party clear, so 11.2's
  `EngageMapTrainer` / `InitBattleEnemyParameters` work unchanged; the sight check is Crystal's model (each visible trainer
  whose beaten flag is clear looks along its facing, sight range from +6). A Pokémon fought in Johto (Sudowoodo, the Red
  Gyarados, Lapras, Snorlax, the beasts) is a script object whose script runs `loadwildmon` with a species word, so 11.2's
  `object_event_mon` byte limit does not apply.

### 7.3 Visibility

An object is **hidden while its flag is set**. The flag is read **at map load, after the `OBJECTS` callback**, and the result is
stored in the object's sprite state (§7.7). After that only `appear` (clear the flag, show) and `disappear` (set the flag, hide)
change it. That is Crystal's model (`LoadMapObjects` runs the callback, then `LoadObjectMasks`), and the scripts depend on it:
44 times a Johto script writes the flag of an object of its own map without `appear` / `disappear` of that object in the same
block (29 in `OBJECTS` callbacks, which prepare the load; 15 in scripts, e.g. the Slowpoke Well grunt who sets
`EVENT_SLOWPOKE_WELL_SLOWPOKES` while the Slowpoke are on screen: they stay until the map is reloaded). A live test of the flag
on every frame would make them vanish at once.

Implementation for 12.3: `IsObjectHidden` (called per sprite from `CheckSpriteAvailability`) returns the stored bit in region 1
instead of walking `wToggleableObjectList`. One hook covers drawing, movement, collision and talking, because they all go
through it.

### 7.4 Time of day

The mask is applied with the visibility, at load. The period comes from GX's clock ([day-night.md](day-night.md)): Crystal's
morning, day and night boundaries.

### 7.5 Palette

GX's object palette slots are in Crystal's order already (`SPR_PAL_*` in `color/sprites.asm`): orange/red 0, blue 1, green 2,
brown 3, purple/pink 4, emote 5, tree 6, rock 7. A non-zero palette nibble overrides `SpritePaletteAssignments[picture]` in
`ColorOverworldSprite`.

**The clash.** GX gave object palette 6 to the follower. Crystal's `TREE` palette (the fruit tree's own, 30 objects on 17
maps) needs it. On all 17 maps the rock palette 7 and the pink palette 4 are unused, so the recommended fix is the attribute
bit +0.7: on those maps the follower takes palette 7 (Q5).

### 7.6 Radius and movement kinds

Crystal bounds a walking object by its radius (measured: up to 3 × 3; 119 objects use one). pokered has no radius (its
displacement check is a known bug). 12.3 enforces `|displacement - 8| <= radius` per axis in `CanWalkOntoTile` for region 1,
reading the radius from the sprite state. The 102 approximated kinds of §5.2 read the kind byte.

### 7.7 Runtime state: the spare bytes of the sprite state

pokered's `spritestatedata2` has 5 unused bytes per sprite (`$01`, `$0a`-`$0c`, `$0f`: `ds` in `macros/ram.asm`, and no GX
source names them; 12.3 re-checks the raw `add $n` offsets of the sprite code before it writes them). The sprite state is part
of the save (`sSpriteData`), so this state survives a save, and costs no WRAM.

| Byte | Content |
|---|---|
| `SPRITESTATEDATA2_01` | radius (`dn y, x`) |
| `SPRITESTATEDATA2_0A` | bit 7 hidden; bits 4-5 type; bits 0-3 palette nibble |
| `SPRITESTATEDATA2_0B` | Crystal movement kind |
| `SPRITESTATEDATA2_0C`, `_0F` | reserved for 12.3 |

`LoadMapHeader` zeroes the 15 structs before it parses objects, so a Kanto map always has 0 there; the object pass writes
them after the parse. The script, the flag and the sight range stay in ROM: the VM and the sight check read them from the
events block with the map's bank mapped.

### 7.8 Talking

The A press keeps GX's order, with Johto's sources: **object, then bg event, then the follower, then a field move** (Cut, Surf,
Strength, and from 12.2 Headbutt, Whirlpool, Waterfall; Rock Smash rocks are objects). In region 1 the talk branch comes
before `DisplayTextID` turns the sprite: Crystal objects face the player only when the script says `faceplayer` (229 times in
Johto) or `jumptextfaceplayer`. A hidden item already found (`BGEVENT_ITEM` with its flag set) does nothing and lets the A
press fall through, as in Crystal.

### 7.9 Variable sprites

Crystal keeps 16 saved bytes of variable sprites (`wVariableSprites`). Johto uses three, plus the player's room decorations:

| Variable | Objects | Pictures | Set by |
|---|---:|---|---|
| `SPRITE_AZALEA_ROCKET` | 3 (Azalea) | Rocket, then the rival | `variablesprite` in Slowpoke Well B1F, after `EVENT_CLEARED_SLOWPOKE_WELL` |
| `SPRITE_OLIVINE_RIVAL` | 8 (Olivine, Routes 40-41) | the rival, then a swimmer | Olivine City's scripts |
| `SPRITE_WEIRD_TREE` | 3 (Routes 36-37) | Sudowoodo, then a twin | Route 36's scripts |
| `SPRITE_CONSOLE`, `DOLL_1`, `DOLL_2`, `BIG_DOLL` | 4 (player's room) | the decorations | Q6 |

v2 saves none of them. A variable sprite id stays in the object's picture byte (`$f0` and up, outside GX's ids) after the
parse. The converter writes an `OBJECTS` callback that picks the picture from the event its setter implies (Azalea:
`EVENT_CLEARED_SLOWPOKE_WELL`; Olivine and Route 36 likewise): `variablesprite VAR, SPRITE`, legal only in that callback,
rewrites the picture of every object of the map that carries `VAR`. The object pass then gives any variable left the first
picture of its row in a small defaults table (Crystal's initializer). Every candidate picture is in the map's sprite list. The
result is the picture Crystal shows, recomputed at each load instead of saved.

### 7.10 The follower

GX's follower is not a map object ([follower.md](follower.md)), and v2 keeps it that way:

- It never fires a coord event, a warp or a trainer's sight; it does not block objects, and objects do not block it.
- `applymovement PLAYER` keeps it trailing (10.5c). Crystal's `follow` / `stopfollow` (17 pairs) make an NPC walk behind the
  player: the follower snaps onto the player first (`FollowerSnapToPlayer`, as 10.3's scenes do) and comes back after
  `stopfollow`, so the NPC takes its place instead of overlapping it.
- A gateway forgets it (`wFollowerMap = $FF`, 10.5b), so it snaps across regions.
- Talking to it (`FollowerTalkScript`) works in region 1 after objects and bg events (§7.8).
- Its palette: §7.5. No Johto map uses `SPRITEMOVEDATA_FOLLOWING`.

## 8. Coord events and bg events

**Coord events** (94; up to 30 in Rocket Base B1F) are read from ROM when the player's cell changes. One fires when **a step
ends on its cell** (walking, or crossing a connection), the map's scene equals its scene byte, and no script runs. It does
not fire on arrival by a warp, on CONTINUE, after a battle, or twice without a step: that is Crystal's `EnterMap` (events are
disabled after every setup except a connection) and `MapEvents` (disabled again after one check per step). GX implements it
with 10.5c's memory of the last cell (`wGXScriptCoordMap/X/Y`): every map setup sets it to the arrival cell, a connection
clears it. This replaces 10.5c's "once per cell" approximation on arrival, which would fire an event under a player who
arrives on it.

**Bg events** (497; up to 31 in the Game Corner) are read from ROM on an A press. Kinds, kept with Crystal's values:

| Kind | Count | Behaviour |
|---|---:|---|
| `BGEVENT_READ` | 392 | any facing |
| `BGEVENT_UP` / `RIGHT` / `LEFT` / `DOWN` | 32 / 6 / 3 / 1 | only when the player faces that way |
| `BGEVENT_ITEM` | 58 | the script names `hiddenitem ITEM, FLAG` (`dw` flag, `db` item); nothing once the flag is set. Replaces Kanto's hidden events |
| `BGEVENT_IFSET` / `IFNOTSET` | 1 / 4 | the script names `conditional_event FLAG, script` |
| `BGEVENT_COPY` | 0 | not supported |

## 9. Scenes and callbacks

### 9.1 Scenes

- 52 maps have scene scripts (113 in all, at most 6 in Elm's Lab). Each gets a **scene slot**: an index into the 56 scene bytes
  of the Johto block (offset 1, [save-v6-plan.md](save-v6-plan.md)), assigned by the converter, append-only (4 spare).
- At every map setup the current map's byte is copied from the block's play copy to `wGXScriptScene` (the spike's byte, kept for
  this), so the per-frame reads never touch SRAM. `setscene` writes both; `setmapscene MAP, n` is converted to the target's slot
  and writes the play copy (and the cache when it is the current map); `checkscene` reads the cache. A save writes the saved
  copy as for every block.
- Each overworld iteration with no script running, the scene script of the current scene runs when the scene is below the
  count and the pointer is not 0 (Crystal's `RunSceneScript`). Only 24 are not a bare `end`: 20 `sdefer`, 2 `special`, 2
  `checkevent`. `sdefer` becomes "run this script once the frame's events are done" (12.3).

### 9.2 Callbacks

Callbacks run **synchronously**: to `endcallback`, no text, no wait, no yield. The commands found in the 78 Johto callbacks are
flags and events (`checkevent`, `setevent`, `clearevent`, `checkflag`, `setflag`), `appear` / `disappear` (111), `changeblock`
(41), `moveobject` (12), `setscene` / `setmapscene`, `readvar`, `checktime`, `checkitem`, `special`, `writecmdqueue` and the
branches; the converter rejects anything else in a callback.

| Type | Maps | Crystal runs it | GX region 1 runs it |
|---|---:|---|---|
| `MAPCALLBACK_NEWMAP` | 22 | `HandleNewMap`: warp, connection, Fly, Teleport, not CONTINUE, not after a battle | after the header copy, the scene cache and the clear of the 8 "until map reload" bits (Crystal's order), before the objects |
| `MAPCALLBACK_OBJECTS` | 31 | `LoadMapObjects`: before the object masks | after the parse, before the object pass; **also on CONTINUE** (Crystal skips it there because the objects come from its save): GX restores the saved NPC state after it when the objects match, and the callbacks only derive state from events, so running them again changes nothing |
| `MAPCALLBACK_TILES` | 23 | `LoadBlockData`: every rebuild of the block map | after every `LoadTileBlockMap`: warp, connection, CONTINUE, after a battle. `changeblock` writes `wOverworldMap` |
| `MAPCALLBACK_CMDQUEUE` | 2 | `HandleNewMap` and CONTINUE | same: Ice Path B1F and Blackthorn Gym 2F register their stone tables (boulders into holes); the falls are ordinary scripts run later |
| `MAPCALLBACK_SPRITES` | 0 | | dropped |

## 10. Sprite lists and the VRAM budget

**Measured.** Johto's objects use 89 pictures (30 have a GX sprite of the same name; 14 are Crystal's Pokémon overworld
sprites, 9 are 4-tile still sprites). Per map: at most **8 walking** and **5 still** pictures. With its connected neighbours,
a map needs at most **12 walking and 5 still**, and 16 maps go over what VRAM bank 0 holds. (The plan's "9 per outdoor map,
15 with neighbours" counts both kinds together on outdoor maps: Route 34 and Route 35 measure exactly that.)

**Why neighbours count.** pokered never loads sprite tiles at a connection: its outdoor sprite sets cover a map and its
neighbours, so the NPCs right across the edge are drawable on the first frame. Crystal does the same with 23-entry lists per
map group in both VRAM banks. Johto's neighbourhoods do not fit bank 0's 9 NPC walking slots and 2 still slots.

**VRAM budget.**

| Area | Walking (24 tiles) | Still (4 tiles) |
|---|---:|---:|
| Bank 0 `$8000-$8fff`, pokered's layout (slot 1 is the player; the font overwrites the walking half during text, as today) | 9 | 2 |
| Bank 1 `$8180-$8fff`, the same layout (tiles 0-23 are the follower's; the other `rVBK` users, in `color/` and the evolution screen, write the BG attribute maps; 12.3 proves it with VRAM read-backs as 10.5e did for `$9000`) | 8 | 4 (+6 in the unused walking halves of slots 1-2) |
| **Capacity** | **17** | **6** |

**The model.**
- `Region1SpriteLists[list]`: `db n, picture × n`. A map's list is its own pictures, plus its neighbours' own pictures when it
  has connections; variable sprites contribute every picture they can take. 176 distinct lists, **935 B**.
- `Region1SpriteSlots[picture]`: one slot for each picture, for the whole region (bit 7 = VRAM bank, bits 0-6 = slot). The
  converter colours the pictures so that two pictures of one list never share a slot: **14 walking and 5 still slots** are
  enough (greedy colouring, stills placed in still slots first), within the capacity.
- A warp loads the new list with the LCD off, as today. A connection loads nothing the new map's own objects need (they are in
  the old list, at the slots they keep); the pictures of the new neighbours are copied in the background with HBlank DMA, the
  way `FollowerViews` are ([follower.md](follower.md)). If a player crosses two connections faster than that, the missing
  pictures of the map he enters are copied before its first frame (a short wait instead of garbage).
- The OAM attribute's bank bit comes from the slot (CGB, the follower already uses bank-1 tiles).
- A still picture may take a walking slot: 4 maps need more than 2 stills (Burned Tower B1F 5, Tin Tower 1F 3, Route 42 3,
  Slowpoke Well B1F 3), all with free walking slots. It is drawn with frame 0 only (`STAY`, `NONE` never turns).
- New sprite ids are appended after GX's last (save-stable): GX ends at `$51`, the 59 Johto pictures without a GX sprite of the
  same name take it to about `$8c`. `LoadMapSpriteTilePatterns` computes `(id - 1) * 4` in 8 bits with one carry, which is right
  up to `$80` only: 12.3 widens it. Johto's still pictures need a second range next to `FIRST_STILL_SPRITE` /
  `NUM_STILL_SPRITES`. Crystal's 14 Pokémon sprites are built from the follower views, which are 24-tile front/back/side
  sheets of every species already.

## 11. Gateways

`RegionGateways` keeps 10.5b's 3-byte entries (region, map, 0-based warp index). The converter writes a `gateway_warp` for each
Johto warp whose destination is not a region-1 map and has a GX counterpart:

| Gateway | From | Lands on |
|---|---|---|
| `GATEWAY_TO_HUB_EAST` | Route 26, warp 1 (Crystal: `VICTORY_ROAD_GATE`, 3) | `ROUTE_22_GATE` warp 11 (the east door, [route22-hub.md](route22-hub.md)) |
| `GATEWAY_TO_ROUTE_26` | `ROUTE_22_GATE` warps 11-12 | Route 26, warp 1 |
| `GATEWAY_TO_HUB_WEST` | Route 28, warp 2 (`VICTORY_ROAD_GATE`, 7) | `ROUTE_22_GATE` warp 9 (west door) |
| `GATEWAY_TO_ROUTE_28` | `ROUTE_22_GATE` warps 9-10 | Route 28, warp 2 |
| `GATEWAY_TO_INDIGO_LOBBY` | Will's Room, warp 1 (`INDIGO_PLATEAU_POKECENTER_1F`, 4) | a door of GX's lobby (Lot 16) |
| `GATEWAY_TO_WILLS_ROOM` | that door | Will's Room, warp 1 |
| `GATEWAY_TO_HALL_OF_FAME` | Lance's Room, warps 3-4 (`HALL_OF_FAME`, 1-2) | GX's `HALL_OF_FAME` (Lot 16 decides the ceremony) |

The two debug gateways of 10.5b (`GATEWAY_TO_NEW_BARK`, `GATEWAY_TO_HUB`) retire with Route 26. Gateway ids only live in
`wWarpEntries`, which CONTINUE reloads from ROM, so they are not save data; they are appended anyway. The Magnet Train and the
S.S. Aqua are Q4.

## 12. Flags

### 12.1 Event flags

**Need.** The 224 maps reference **926** `EVENT_*` names; Crystal's engine data that Johto lifts (standard scripts, the
initializer below) and the story engine flags turned into events (§12.2) bring it to about 970-990.

**Room.** `wEventFlags` has 2,560 bits; 526 are named, 31 more lie in windows that a script clears or sets as a range
(`INDIGO_PLATEAU_EVENTS_START..END`, `EVENT_1B8..EVENT_1BF` kept out to be safe, every `SetEventRange` span): **2,003 free
bits**, 178 of them in whole free bytes. The 2,034 "free" of the plan counted the window bits too.

**Allocation** (12.4, `constants/johto_event_constants.asm`, generated from a committed JSON that only grows):
1. Crystal's 8 `EVENT_TEMPORARY_UNTIL_MAP_RELOAD_*` (used by 9 maps) take one whole free byte, so the `NEWMAP` point can clear
   them with one store, as Crystal's `ResetMapBufferEventFlags` does.
2. The rest take free bits in ascending order, in Crystal's numbering order (related flags stay near each other).
3. Explicit values (`DEF EVENT_X EQU $nnn`), never `const_next`, so no later edit moves one. Every bit must be unnamed in the 9.0
   and 10.0 constants (a test as `b103b_stable_ids` does); the v6 step zeroes that tail (save-v6-plan.md, I5), so old saves start
   with every Johto flag clear.
4. Crystal's names are kept, except the 4 that GX already uses with another meaning: `EVENT_BEAT_ELITE_FOUR`,
   `EVENT_GOT_BICYCLE`, `EVENT_GOT_ITEMFINDER`, `EVENT_MET_BILL` become `EVENT_JOHTO_*`.

A dry run of these rules fits with about 1,000 bits to spare (`--emit` prints the bit each listed flag would get).

**Initial events.** Crystal's new game runs `InitializeEventsScript`: 125 `setevent` (104 of them Johto flags: objects that
start hidden, such as `EVENT_RIVAL_CHERRYGROVE_CITY`), 2 `setflag`, 9 `variablesprite`. GX saves predate Johto, so the
converter lifts the Johto part into `JohtoInitializeEvents`, run once when `EVENT_JOHTO_EVENTS_INIT` is clear: at the first map
setup in region 1, whatever the save's age. The marker is appended after `EVENT_GIOVANNI_LEFT_GYM`, the pattern of 10.3's
`EVENT_APPENDED_TOGGLES_INIT`. The variable sprites need no entry (§7.9).

### 12.2 Engine flags

The VM's `setflag` / `clearflag` / `checkflag` take an id into `JohtoEngineFlags`, Crystal's `engine_flag` table format (`dwb`
address, mask) with GX addresses; an address in `$a000-$bfff` is the Johto block's play copy in SRAM bank 1, and the accessor
opens SRAM for it. The 92 engine flags the maps use:

| Class | Flags | v2 home |
|---|---:|---|
| Johto badges | 8 | `wJohtoBadges` (W4, frozen in v6) |
| Fly points | 12 | Johto block offset 57 (32 bits) |
| Daily and weekly (Kurt's balls, the Union Cave Lapras, Buena, the swarms, the sale, the move tutor…) | 15 | Johto block offset 85 (64 bits), cleared with GX's own daily flags ([happiness.md](happiness.md#daily-flags)) |
| Phone, radio, Pokégear (rematches, gifts by phone, the cards, the lucky number) | 39 | **parked**: read as clear, set does nothing (Q7 names the few the story checks) |
| Story state in Crystal's status bytes (`ROCKETS_IN_RADIO_TOWER`, `ROCKETS_IN_MAHOGANY`, `REACHED_GOLDENROD`, `BUG_CONTEST_TIMER`, `BIKE_SHOP_CALL_ENABLED`, `ROCKET_SIGNAL_ON_CH20`, `POKEDEX`, `UNOWN_DEX`, `MOBILE_SYSTEM`) | 9 | event flags, except `POKEDEX` (GX's own state: always owned in Johto) and `MOBILE_SYSTEM` (clear) |
| Unown (4), Celebi's `FOREST_IS_RESTLESS` (1) | 5 | event flags; their content is D3's open part |
| Route 34 Day Care (decided: out) | 3 | clear |
| `PLAYER_IS_FEMALE` | 1 | clear |

## 13. CONTINUE: the saved-map refresh and the guard in region 1

The 10.2 refresh ([save-v5.md](save-v5.md#rom-derived-fields-refreshed-on-load)) works on v2 without a new mechanism, because
the header and the object data have pokered's shape:

- **Guard** (`SavedMapGuard`): the region byte is normalised (1 or 0), a region-1 id is looked up through
  `Region1MapBanks`/`Headers` (10.5b's `RegionMapHeader`), the header is copied into the 56-byte scratch (`MAP_HEADER_MAX` = 10 +
  4 × 11 + 2 fits v2 exactly), and the warp count is read behind the object pointer. A lost map goes to
  (`wLastBlackoutRegion`, `wLastBlackoutMap`) through that region's tables (v6, 12.1), then to `REDS_HOUSE_2F`, and resets
  `wLastMap`.
- **Place** (`SavedMapPlace`): a header equal to the saved one keeps the cell; otherwise the size and the walkable test decide.
  The walkable test must use region 1's passable range (12.2's hook), not a ROM0 list.
- **NPCs**: since 11.2 the restore compares `wNumSprites`, `wMapSpriteData` (movement byte 2 and the object number) and the
  pictures, then copies the whole saved sprite state back. In region 1 that brings back the v2 runtime bytes too (hidden bit,
  radius, type, palette, kind), so the visibility of the saved game wins, and it agrees with the flags because `appear` and
  `disappear` write both. The comparison runs **after** the object pass, so a variable sprite is already resolved on both sides.
  When the objects do not match (a later build changed the map), they come from ROM, flags and callbacks, as on a new entry.
- **Scenes and scripts**: the scene cache is reloaded from the Johto block; the VM state is transient and zero, so no script
  resumes (scripts set their events before they yield, [script-vm.md](script-vm.md#save-and-lock)); the coord-event memory is
  the player's cell, so nothing fires under him.

## 14. Crystal's constructs and what v2 does with them

| Crystal | v2 | |
|---|---|---|
| `map` row (`data/maps/maps.asm`): tileset, environment, landmark, music, palette, fishing group | `Region1MapAttributes`, `Region1MapSongs`, header +0 | converted |
| `map` row: phone service flag | — | dropped (phone parked) |
| Map groups and `MapGroupPointers` | dense region-1 ids | converted |
| `MapGroupRoofs` | roof nibble per map | converted |
| `map_attributes`: border, size, blocks | object data +0, header +1-+4 | lifted (`.blk` byte for byte) |
| `map_attributes`: scripts bank, `MapScripts` / `MapEvents` | map bank, header +5 events | converted |
| `connection` (12 B) | pokered's (11 B), region-1 ids | converted |
| `def_scene_scripts` / `scene_script` (4 B) | 2 B, 0 = `end` | converted |
| scene variables in saved WRAM (`data/maps/scenes.asm`) | Johto block scene bytes + `wGXScriptScene` | converted |
| `def_callbacks` / `callback` | same 3 B | lifted; `SPRITES` dropped (unused) |
| `def_warp_events` / `warp_event` (5 B) | pokered's 4 B + 4 B arrival entry | converted; gateways, closed and dead warps (§5.1) |
| `def_coord_events` / `coord_event` (8 B) | 5 B | converted |
| `def_bg_events` / `bg_event` (5 B) | `johto_bg_event`, same 5 B | lifted; not in pokered's sign table |
| `object_event` (13 B) | 6 B pokered + 8 B extension | converted |
| `SPRITEMOVEDATA_*` | pokered bytes + kind byte | converted (102 approximated objects keep the kind) |
| hours `\7`, `\8` | time-of-day mask | converted; hour windows dropped (unused) |
| `OBJECTTYPE_3`-`_6` | — | dropped (unused) |
| `trainer` (12 B) | `johto_trainer` (12 B): class and party of 11.2 | converted |
| `itemball`, `hiddenitem`, `conditional_event` | same bytes, GX item ids and event indices | lifted |
| `cmdqueue`, `stonetable` | same | lifted (2 maps) |
| `elevfloor` | the elevator's own floor list (I1, [save-v6-plan.md](save-v6-plan.md#items-i1-and-the-machine-ids)) | converted (12.3) |
| `EVENT_*` numbering | allocated GX bits | converted (§12.1) |
| `ENGINE_*` | `JohtoEngineFlags` | converted or parked (§12.2) |
| `InitializeEventsScript` | `JohtoInitializeEvents` behind a marker | converted |
| `wVariableSprites` (saved) | derived at load | dropped as data (§7.9) |
| `OutdoorSprites` (23 per group) | per-map lists + region-wide slots | converted (§10) |
| Crystal's object structs and saved `wMapObjects` | pokered's sprite state, saved | dropped (GX's sprite engine stays) |
| pokered's text pointers, toggles, hidden events, `def_trainers` | — | not used in region 1 |

## 15. Budget

Measured on the 224 maps (bytes), against Crystal's own structures for the same maps:

| Part | v2 | Crystal | Why |
|---|---:|---:|---|
| Headers and connections | 3,414 | 5,496 (map row 9 + attributes 12 + 12 per connection) | no bank bytes, no group bytes |
| Object data (warps, arrival table, objects) | 13,172 | | 4 + 4 B a warp (Crystal 5), 6 B an object |
| Events block | 12,647 | 22,598 (`MapEvents` + `MapScripts`) | object extensions 8 B; fillers dropped |
| Region tables (8 B a map) | 1,792 | | Crystal keeps these in its map rows |
| **Map structures** | **31,025** | **28,094** | **+2,931 B**, of which the arrival table is 3,180 B (O1) |
| Sprite lists | 935 | (outdoor sprite lists per group) | |
| Sprite slots, gateways | about 160 | | |
| **Total** | **about 32,120 B (31.4 KiB)** | **28,094 B (27.4 KiB)** | **about +3.9 KiB** |

Per map: 138.5 B of map structures on average (Crystal 125.4 B). Trainer headers (12 B × 218), item balls, hidden items and
conditional events keep Crystal's sizes and belong to the script budget. `johto_budget.json` projects Johto from Crystal's
measured events (20.8 KiB at 10.0), so v2 adds about 3.9 KiB to it: the central margin recorded at 11.0, **209.0 KiB**, becomes
about 205 KiB (worst case 90.4 to about 86.5 KiB). The engine code of 12.1-12.3 is the plan's own Lot 12 line.

## 16. Validation: three maps written out

The tool writes any Crystal map in the v2 layout (`--emit`); the three below are its output, unedited. Each exercises different
parts of the format, and all three fit every limit (`--check` covers all 224 maps).

| | New Bark Town | Azalea Town | Ecruteak City |
|---|---|---|---|
| Tileset, connections | `johto`, 2 | `johto_modern`, 2 (a tileset change at both edges: 12.2) | `johto` (125 tiles, the T1 case), 3 |
| Warps | 4 | 8 | 15 (the most of any map but Ecruteak Gym) |
| Objects | 3: a slow spinner, a walker with a palette, the rival behind a flag | 12: 3 variable sprites, 4 still Slowpoke, a fruit tree (palette clash, §7.5), Kurt | 7: three wanderers with a radius |
| Scenes, coord events | 2 scenes, both `end` (0); 2 coord events in scene 0 | 3 scenes, all `end`; 3 coord events in scenes 1 and 2 | none |
| Callbacks | `NEWMAP`: fly point (engine flag), `clearevent` | `NEWMAP`: fly point | `NEWMAP`: fly point |
| Bg events | 4 `READ` | 8 `READ`, 1 hidden item | 7 `READ`, 1 hidden item |
| Sprite list (own) | 3 walking | 6 walking + 2 still (the rival and the Rocket are both candidates) | 4 walking |
| v2 / Crystal bytes | 163 / 159 | 353 / 333 | 324 / 274 |

New Bark Town:

```asm
; NewBarkTown: Johto map header v2 (docs/johto-map-header-v2.md), written out by crystal_import.header_v2 from pokecrystal
; region tables: Region1MapBanks / Headers / Songs (MUSIC_NEW_BARK_TOWN) / Attributes (TOWN | PALETTE_AUTO, LANDMARK_NEW_BARK_TOWN, roof | FISHGROUP_OCEAN, sprite list) = 8 B
	johto_map_header NewBarkTown, NEW_BARK_TOWN, TILESET_R1_JOHTO
	connection west, Route29, ROUTE_29, 0
	connection east, Route27, ROUTE_27, 0
	end_map_header
; 34 B: 10 fixed + 11 x 2 connections + 2 object pointer

NewBarkTown_Object:
	db $05 ; border block (a T1 metatile id)

	def_warp_events
	warp_event  6,  3, ELMS_LAB, 1
	warp_event 13,  5, PLAYERS_HOUSE_1F, 1
	warp_event  3, 11, PLAYERS_NEIGHBORS_HOUSE, 1
	warp_event 11, 13, ELMS_HOUSE, 1

	def_bg_events ; region 1: always 0 (the bg events are in the events block)

	def_object_events
	johto_object_event  6,  8, SPRITE_TEACHER, SPRITEMOVEDATA_SPINRANDOM_SLOW, 1, 0, -1, -1, 0, OBJECTTYPE_SCRIPT, 0, NewBarkTownTeacherScript, -1
		; 1: NEWBARKTOWN_TEACHER; pokered bytes STAY, ANY_DIR
	johto_object_event 12,  9, SPRITE_FISHER, SPRITEMOVEDATA_WALK_UP_DOWN, 0, 1, -1, -1, PAL_NPC_GREEN, OBJECTTYPE_SCRIPT, 0, NewBarkTownFisherScript, -1
		; 2: NEWBARKTOWN_FISHER; pokered bytes WALK, UP_DOWN
	johto_object_event  3,  2, SPRITE_RIVAL, SPRITEMOVEDATA_STANDING_RIGHT, 0, 0, -1, -1, 0, OBJECTTYPE_SCRIPT, 0, NewBarkTownRivalScript, EVENT_RIVAL_NEW_BARK_TOWN
		; 3: NEWBARKTOWN_RIVAL; pokered bytes STAY, RIGHT; flag = GX bit $339 (dry run)

	def_warps_to NEW_BARK_TOWN
; 54 B: 4 fixed + (4 + 4) x 4 warps + 6 x 3 objects

NewBarkTown_Events:
	johto_scene_slot SCENE_SLOT_NEW_BARK_TOWN
	def_object_extensions ; 8 B x 3, replayed from the johto_object_event lines

	def_scene_scripts
	scene_script 0, SCENE_NEWBARKTOWN_TEACHER_STOPS_YOU ; NewBarkTownNoop1Scene is `end`: nothing to run
	scene_script 0, SCENE_NEWBARKTOWN_NOOP ; NewBarkTownNoop2Scene is `end`: nothing to run

	def_callbacks
	callback MAPCALLBACK_NEWMAP, NewBarkTownFlypointCallback ; setflag / clearevent / endcallback

	def_coord_events
	coord_event  1,  8, SCENE_NEWBARKTOWN_TEACHER_STOPS_YOU, NewBarkTown_TeacherStopsYouScene1
	coord_event  1,  9, SCENE_NEWBARKTOWN_TEACHER_STOPS_YOU, NewBarkTown_TeacherStopsYouScene2

	def_johto_bg_events
	johto_bg_event  8,  8, BGEVENT_READ, NewBarkTownSign
	johto_bg_event 11,  5, BGEVENT_READ, NewBarkTownPlayersHouseSign
	johto_bg_event  3,  3, BGEVENT_READ, NewBarkTownElmsLabSign
	johto_bg_event  9, 13, BGEVENT_READ, NewBarkTownElmsHouseSign
; 67 B: 6 fixed + 8 x 3 extensions + 2 x 2 scenes + 3 x 1 callbacks + 5 x 2 coord + 5 x 4 bg
; sprite list (own pictures): SPRITE_FISHER, SPRITE_RIVAL, SPRITE_TEACHER
; total v2 163 B (header 34, object data 54, events 67, region row 8); Crystal 159 B (map entry + attributes 45, MapScripts + MapEvents 114)
```

What the listing shows, byte by byte: the teacher is extension `NewBarkTownTeacherScript`, `$FFFF`, `$00` (own palette,
script), `$01` (radius x 1), `$00`, `SPINRANDOM_SLOW`; the fisher's palette nibble is `PAL_NPC_GREEN` (`$a`); the rival is hidden
once `EVENT_RIVAL_NEW_BARK_TOWN` is set (Mr. Pokémon's house sets it: he stands at the lab window until then, on a fresh
flag). The two coord events
fire only while the scene is `SCENE_NEWBARKTOWN_TEACHER_STOPS_YOU` (0, the value of a fresh Johto block); Elm's Lab moves it on.

<details>
<summary>Azalea Town (12 objects, variable sprites, a hidden item)</summary>

```asm
; AzaleaTown: Johto map header v2 (docs/johto-map-header-v2.md), written out by crystal_import.header_v2 from pokecrystal
; region tables: Region1MapBanks / Headers / Songs (MUSIC_AZALEA_TOWN) / Attributes (TOWN | PALETTE_AUTO, LANDMARK_AZALEA_TOWN, roof | FISHGROUP_SHORE, sprite list) = 8 B
	johto_map_header AzaleaTown, AZALEA_TOWN, TILESET_R1_JOHTO_MODERN
	connection west, Route34, ROUTE_34, -18
	connection east, Route33, ROUTE_33, 0
	end_map_header
; 34 B: 10 fixed + 11 x 2 connections + 2 object pointer

AzaleaTown_Object:
	db $05 ; border block (a T1 metatile id)

	def_warp_events
	warp_event 15,  9, AZALEA_POKECENTER_1F, 1
	warp_event 21, 13, CHARCOAL_KILN, 1
	warp_event 21,  5, AZALEA_MART, 2
	warp_event  9,  5, KURTS_HOUSE, 1
	warp_event 10, 15, AZALEA_GYM, 1
	warp_event 31,  7, SLOWPOKE_WELL_B1F, 1
	warp_event  2, 10, ILEX_FOREST_AZALEA_GATE, 3
	warp_event  2, 11, ILEX_FOREST_AZALEA_GATE, 4

	def_bg_events ; region 1: always 0 (the bg events are in the events block)

	def_object_events
	johto_object_event 31,  9, SPRITE_AZALEA_ROCKET, SPRITEMOVEDATA_STANDING_DOWN, 0, 0, -1, -1, 0, OBJECTTYPE_SCRIPT, 0, AzaleaTownRocket1Script, EVENT_AZALEA_TOWN_SLOWPOKETAIL_ROCKET
		; 1: AZALEATOWN_AZALEA_ROCKET1; pokered bytes STAY, DOWN; flag = GX bit $385 (dry run); variable sprite: SPRITE_ROCKET or SPRITE_RIVAL
	johto_object_event 21,  9, SPRITE_GRAMPS, SPRITEMOVEDATA_WANDER, 1, 2, -1, -1, 0, OBJECTTYPE_SCRIPT, 0, AzaleaTownGrampsScript, -1
		; 2: AZALEATOWN_GRAMPS; pokered bytes WALK, ANY_DIR
	johto_object_event 15, 13, SPRITE_TEACHER, SPRITEMOVEDATA_WALK_UP_DOWN, 0, 2, -1, -1, PAL_NPC_BLUE, OBJECTTYPE_SCRIPT, 0, AzaleaTownTeacherScript, -1
		; 3: AZALEATOWN_TEACHER; pokered bytes WALK, UP_DOWN
	johto_object_event  7,  9, SPRITE_YOUNGSTER, SPRITEMOVEDATA_WALK_LEFT_RIGHT, 1, 0, -1, -1, PAL_NPC_GREEN, OBJECTTYPE_SCRIPT, 0, AzaleaTownYoungsterScript, -1
		; 4: AZALEATOWN_YOUNGSTER; pokered bytes WALK, LEFT_RIGHT
	johto_object_event  8, 17, SPRITE_SLOWPOKE, SPRITEMOVEDATA_STILL, 0, 0, -1, -1, 0, OBJECTTYPE_SCRIPT, 0, AzaleaTownSlowpokeScript, EVENT_AZALEA_TOWN_SLOWPOKES
		; 5: AZALEATOWN_SLOWPOKE1; pokered bytes STAY, NONE; flag = GX bit $384 (dry run)
	johto_object_event 18,  9, SPRITE_SLOWPOKE, SPRITEMOVEDATA_STILL, 0, 0, -1, -1, 0, OBJECTTYPE_SCRIPT, 0, AzaleaTownSlowpokeScript, EVENT_AZALEA_TOWN_SLOWPOKES
		; 6: AZALEATOWN_SLOWPOKE2; pokered bytes STAY, NONE; flag = GX bit $384 (dry run)
	johto_object_event 29,  9, SPRITE_SLOWPOKE, SPRITEMOVEDATA_STILL, 0, 0, -1, -1, 0, OBJECTTYPE_SCRIPT, 0, AzaleaTownSlowpokeScript, EVENT_AZALEA_TOWN_SLOWPOKES
		; 7: AZALEATOWN_SLOWPOKE3; pokered bytes STAY, NONE; flag = GX bit $384 (dry run)
	johto_object_event 15, 15, SPRITE_SLOWPOKE, SPRITEMOVEDATA_STILL, 0, 0, -1, -1, 0, OBJECTTYPE_SCRIPT, 0, AzaleaTownSlowpokeScript, EVENT_AZALEA_TOWN_SLOWPOKES
		; 8: AZALEATOWN_SLOWPOKE4; pokered bytes STAY, NONE; flag = GX bit $384 (dry run)
	johto_object_event  8,  2, SPRITE_FRUIT_TREE, SPRITEMOVEDATA_STILL, 0, 0, -1, -1, 0, OBJECTTYPE_SCRIPT, 0, WhiteApricornTree, -1
		; 9: AZALEATOWN_FRUIT_TREE; pokered bytes STAY, NONE
	johto_object_event 11, 10, SPRITE_AZALEA_ROCKET, SPRITEMOVEDATA_STANDING_LEFT, 0, 0, -1, -1, 0, OBJECTTYPE_SCRIPT, 0, ObjectEvent, EVENT_RIVAL_AZALEA_TOWN
		; 10: AZALEATOWN_RIVAL; pokered bytes STAY, LEFT; flag = GX bit $33B (dry run); variable sprite: SPRITE_ROCKET or SPRITE_RIVAL
	johto_object_event 10, 16, SPRITE_AZALEA_ROCKET, SPRITEMOVEDATA_STANDING_DOWN, 0, 0, -1, -1, 0, OBJECTTYPE_SCRIPT, 0, AzaleaTownRocket2Script, EVENT_SLOWPOKE_WELL_ROCKETS
		; 11: AZALEATOWN_AZALEA_ROCKET3; pokered bytes STAY, DOWN; flag = GX bit $387 (dry run); variable sprite: SPRITE_ROCKET or SPRITE_RIVAL
	johto_object_event  6,  5, SPRITE_KURT_OUTSIDE, SPRITEMOVEDATA_STANDING_LEFT, 0, 0, -1, -1, 0, OBJECTTYPE_SCRIPT, 0, AzaleaTownKurtScript, EVENT_AZALEA_TOWN_KURT
		; 12: AZALEATOWN_KURT_OUTSIDE; pokered bytes STAY, LEFT; flag = GX bit $40F (dry run)

	def_warps_to AZALEA_TOWN
; 140 B: 4 fixed + (4 + 4) x 8 warps + 6 x 12 objects

AzaleaTown_Events:
	johto_scene_slot SCENE_SLOT_AZALEA_TOWN
	def_object_extensions ; 8 B x 12, replayed from the johto_object_event lines

	def_scene_scripts
	scene_script 0, SCENE_AZALEATOWN_NOOP ; AzaleaTownNoop1Scene is `end`: nothing to run
	scene_script 0, SCENE_AZALEATOWN_RIVAL_BATTLE ; AzaleaTownNoop2Scene is `end`: nothing to run
	scene_script 0, SCENE_AZALEATOWN_KURT_RETURNS_GS_BALL ; AzaleaTownNoop3Scene is `end`: nothing to run

	def_callbacks
	callback MAPCALLBACK_NEWMAP, AzaleaTownFlypointCallback ; setflag / endcallback

	def_coord_events
	coord_event  5, 10, SCENE_AZALEATOWN_RIVAL_BATTLE, AzaleaTownRivalBattleScene1
	coord_event  5, 11, SCENE_AZALEATOWN_RIVAL_BATTLE, AzaleaTownRivalBattleScene2
	coord_event  9,  6, SCENE_AZALEATOWN_KURT_RETURNS_GS_BALL, AzaleaTownCelebiScene

	def_johto_bg_events
	johto_bg_event 19,  9, BGEVENT_READ, AzaleaTownSign
	johto_bg_event 10,  9, BGEVENT_READ, KurtsHouseSign
	johto_bg_event 14, 15, BGEVENT_READ, AzaleaGymSign
	johto_bg_event 29,  7, BGEVENT_READ, SlowpokeWellSign
	johto_bg_event 19, 13, BGEVENT_READ, CharcoalKilnSign
	johto_bg_event 16,  9, BGEVENT_READ, AzaleaTownPokecenterSign
	johto_bg_event 22,  5, BGEVENT_READ, AzaleaTownMartSign
	johto_bg_event  3,  9, BGEVENT_READ, AzaleaTownIlextForestSign
	johto_bg_event 31,  6, BGEVENT_ITEM, AzaleaTownHiddenFullHeal ; hiddenitem FULL_HEAL, EVENT_AZALEA_TOWN_HIDDEN_FULL_HEAL
; 171 B: 6 fixed + 8 x 12 extensions + 2 x 3 scenes + 3 x 1 callbacks + 5 x 3 coord + 5 x 9 bg
; sprite list (own pictures): SPRITE_FRUIT_TREE, SPRITE_GRAMPS, SPRITE_KURT_OUTSIDE, SPRITE_RIVAL, SPRITE_ROCKET, SPRITE_SLOWPOKE, SPRITE_TEACHER, SPRITE_YOUNGSTER
; total v2 353 B (header 34, object data 140, events 171, region row 8); Crystal 333 B (map entry + attributes 45, MapScripts + MapEvents 288)
```

</details>

<details>
<summary>Ecruteak City (15 warps, 3 connections, no scenes)</summary>

```asm
; EcruteakCity: Johto map header v2 (docs/johto-map-header-v2.md), written out by crystal_import.header_v2 from pokecrystal
; region tables: Region1MapBanks / Headers / Songs (MUSIC_ECRUTEAK_CITY) / Attributes (TOWN | PALETTE_AUTO, LANDMARK_ECRUTEAK_CITY, roof | FISHGROUP_POND, sprite list) = 8 B
	johto_map_header EcruteakCity, ECRUTEAK_CITY, TILESET_R1_JOHTO
	connection south, Route37, ROUTE_37, 5
	connection west, Route38, ROUTE_38, 5
	connection east, Route42, ROUTE_42, 9
	end_map_header
; 45 B: 10 fixed + 11 x 3 connections + 2 object pointer

EcruteakCity_Object:
	db $05 ; border block (a T1 metatile id)

	def_warp_events
	warp_event 35, 26, ROUTE_42_ECRUTEAK_GATE, 1
	warp_event 35, 27, ROUTE_42_ECRUTEAK_GATE, 2
	warp_event 18, 11, ECRUTEAK_TIN_TOWER_ENTRANCE, 1
	warp_event 20,  2, WISE_TRIOS_ROOM, 1
	warp_event 20,  3, WISE_TRIOS_ROOM, 2
	warp_event 23, 27, ECRUTEAK_POKECENTER_1F, 1
	warp_event  5, 21, ECRUTEAK_LUGIA_SPEECH_HOUSE, 1
	warp_event 23, 21, DANCE_THEATER, 1
	warp_event 29, 21, ECRUTEAK_MART, 2
	warp_event  6, 27, ECRUTEAK_GYM, 1
	warp_event 13, 27, ECRUTEAK_ITEMFINDER_HOUSE, 1
	warp_event 37,  7, TIN_TOWER_1F, 1
	warp_event  5,  5, BURNED_TOWER_1F, 1
	warp_event  0, 18, ROUTE_38_ECRUTEAK_GATE, 3
	warp_event  0, 19, ROUTE_38_ECRUTEAK_GATE, 4

	def_bg_events ; region 1: always 0 (the bg events are in the events block)

	def_object_events
	johto_object_event 18, 15, SPRITE_GRAMPS, SPRITEMOVEDATA_WANDER, 1, 1, -1, -1, 0, OBJECTTYPE_SCRIPT, 0, EcruteakCityGramps1Script, -1
		; 1: ECRUTEAKCITY_GRAMPS1; pokered bytes WALK, ANY_DIR
	johto_object_event 20, 21, SPRITE_GRAMPS, SPRITEMOVEDATA_SPINRANDOM_SLOW, 0, 0, -1, -1, 0, OBJECTTYPE_SCRIPT, 0, EcruteakCityGramps2Script, -1
		; 2: ECRUTEAKCITY_GRAMPS2; pokered bytes STAY, ANY_DIR
	johto_object_event 21, 29, SPRITE_LASS, SPRITEMOVEDATA_WALK_LEFT_RIGHT, 2, 0, -1, -1, PAL_NPC_BLUE, OBJECTTYPE_SCRIPT, 0, EcruteakCityLass1Script, -1
		; 3: ECRUTEAKCITY_LASS1; pokered bytes WALK, LEFT_RIGHT
	johto_object_event  3,  9, SPRITE_LASS, SPRITEMOVEDATA_STANDING_UP, 0, 0, -1, -1, 0, OBJECTTYPE_SCRIPT, 0, EcruteakCityLass2Script, -1
		; 4: ECRUTEAKCITY_LASS2; pokered bytes STAY, UP
	johto_object_event  9, 22, SPRITE_FISHER, SPRITEMOVEDATA_WALK_LEFT_RIGHT, 1, 0, -1, -1, PAL_NPC_GREEN, OBJECTTYPE_SCRIPT, 0, EcruteakCityFisherScript, -1
		; 5: ECRUTEAKCITY_FISHER; pokered bytes WALK, LEFT_RIGHT
	johto_object_event 10, 14, SPRITE_YOUNGSTER, SPRITEMOVEDATA_WANDER, 1, 1, -1, -1, PAL_NPC_RED, OBJECTTYPE_SCRIPT, 0, EcruteakCityYoungsterScript, -1
		; 6: ECRUTEAKCITY_YOUNGSTER; pokered bytes WALK, ANY_DIR
	johto_object_event  3,  7, SPRITE_GRAMPS, SPRITEMOVEDATA_WANDER, 1, 1, -1, -1, PAL_NPC_GREEN, OBJECTTYPE_SCRIPT, 0, EcruteakCityGramps3Script, EVENT_ECRUTEAK_CITY_GRAMPS
		; 7: ECRUTEAKCITY_GRAMPS3; pokered bytes WALK, ANY_DIR; flag = GX bit $41A (dry run)

	def_warps_to ECRUTEAK_CITY
; 166 B: 4 fixed + (4 + 4) x 15 warps + 6 x 7 objects

EcruteakCity_Events:
	johto_scene_slot NO_SCENES
	def_object_extensions ; 8 B x 7, replayed from the johto_object_event lines

	def_scene_scripts

	def_callbacks
	callback MAPCALLBACK_NEWMAP, EcruteakCityFlypointCallback ; setflag / endcallback

	def_coord_events

	def_johto_bg_events
	johto_bg_event 15, 21, BGEVENT_READ, EcruteakCitySign
	johto_bg_event 38, 10, BGEVENT_READ, TinTowerSign
	johto_bg_event  8, 28, BGEVENT_READ, EcruteakGymSign
	johto_bg_event 21, 21, BGEVENT_READ, EcruteakDanceTheaterSign
	johto_bg_event  2, 10, BGEVENT_READ, BurnedTowerSign
	johto_bg_event 24, 27, BGEVENT_READ, EcruteakCityPokecenterSign
	johto_bg_event 30, 21, BGEVENT_READ, EcruteakCityMartSign
	johto_bg_event 23, 14, BGEVENT_ITEM, EcruteakCityHiddenHyperPotion ; hiddenitem HYPER_POTION, EVENT_ECRUTEAK_CITY_HIDDEN_HYPER_POTION
; 105 B: 6 fixed + 8 x 7 extensions + 2 x 0 scenes + 3 x 1 callbacks + 5 x 0 coord + 5 x 8 bg
; sprite list (own pictures): SPRITE_FISHER, SPRITE_GRAMPS, SPRITE_LASS, SPRITE_YOUNGSTER
; total v2 324 B (header 45, object data 166, events 105, region row 8); Crystal 274 B (map entry + attributes 57, MapScripts + MapEvents 217)
```

</details>

Beyond the three, `--emit EcruteakGym` shows the dead warp dropped (33 to 32), and `--check` proves for all 224 maps: at most 15
objects and 32 warps, 52 scene maps within 56 slots, every movement function mapped, no hour window, every own list within 9
walking pictures, every picture given a slot, the event allocation fitting, and a whole free byte for the 8 temporary flags.

## 17. What each Lot 12 step builds from this page

| Step | From this spec |
|---|---|
| 12.1 regions | the region tables of §3.3 (ROMX), `R1_FIRST_INDOOR_MAP`, the guard and blackout through `wLastBlackoutRegion` (§13), the gateways of §11, the audit of the `wCurMap` readers; the tileset id space of §3.4 makes the `wCurMapTileset` readers safe without a region check |
| 12.2 T1 | Johto tileset ids and rows (§3.4), the roof nibble, the warp tile classes (§5.1), the passable range used by `SavedMapPlace` |
| 12.3 VM and events | the events block (§6), the object pass and runtime bytes (§7), `IsObjectHidden` in region 1, the talk branch, trainer sight, item balls, the scene cache, the callbacks at the points of §2, coord-event timing (§8), `JohtoEngineFlags`, `JohtoInitializeEvents`, the sprite lists and bank-1 slots (§10), the follower rules (§7.10) |
| 12.4 converter | everything emitted: the 224 ids, the macros of §4-§6, the event allocation and renames (§12.1), dropped and gateway warps, variable-sprite callbacks, sprite lists and slots, `johto_trainer` headers with 11.2 classes |
| 12.5 badges, Fly | landmarks (attributes +1), fly points (Johto block 57) |
| 12.6 palettes | environment and palette mode (attributes +0), roofs, the follower's palette bit |

## 18. Open questions

| # | Question | Recommendation |
|---|---|---|
| Q1 | The 8-byte extension could drop to 7 (sight and kind share a byte) | keep 8: 986 B, and the kind byte lets 12.3 refine movements without a re-conversion |
| Q2 | Connection reloads in the background (§10) vs a short pause at every crossing whose list changes | background copy with a synchronous fallback; measure the pause on BGB and mGBA in 12.3 before choosing |
| Q3 | Johto Pokémon Centers have stairs to Crystal's 2F link rooms; GX's Cable Club is the counter attendant (pokered) | keep the stairs and add one region-1 `POKECENTER_2F` with GX's attendants (Lot 14); until then the warp is dropped and the stairs are a wall |
| Q4 | Magnet Train (Goldenrod) and S.S. Aqua (Olivine): Crystal's routes to its own Kanto | not in the story scope; the attendants refuse (a text), no gateway. Revisit after Lot 16 |
| Q5 | Fruit trees need Crystal's `TREE` object palette 6, which the follower holds | the attribute bit +0.7 moves the follower to palette 7 on the 17 maps with a `TREE` object (rock and pink are free on all of them); 12.6 |
| Q6 | The player's room decorations (4 variable sprites) need Crystal's decoration system | out: the console and dolls are hidden; the bed and poster blocks stay (10.5a) |
| Q7 | Parked phone flags that the story reads (`POKEGEAR`, `MAP_CARD`, `PHONE_CARD`, the `*_READY_FOR_REMATCH` checks of the phone trainers) | 12.4 lists every `checkflag` of a parked flag and picks per site: "clear" for rematches and gifts, "set" for the Pokégear and the map card so no story branch dead-ends |
| Q8 | 15 Johto item balls hold a TM or HM (Crystal's numbering: TM02 is Headbutt there, Razor Wind in GX), and no Johto TM exists in GX | decide with Lot 14's item list: replace each with the move's tutor or another item; the converter flags them |
| Q9 | Crystal's map name sign on entering an outdoor map | the landmark byte supports it; a 12.5 feature or none |
| O1 | Drop `def_warps_to` in region 1 (3.1 KiB) | not now: it needs a hook in HOME's `LoadDestinationWarpPosition` and touches arrival on every warp; take it if the margin ever needs it |

## 19. Reproduce

```sh
cd tools/gx
python3 -m crystal_import.header_v2                    # the survey (JSON on stdout; --json FILE to save it)
python3 -m crystal_import.header_v2 --check            # the limits; exit 1 on a failure
python3 -m crystal_import.header_v2 --emit NewBarkTown AzaleaTown EcruteakCity   # the listings of §16
```

It reads `~/wd/pokecrystal` (`--pokecrystal DIR`) and this tree's constants through rgbasm, writes nothing, and runs in under a
second. `tools/gx/tests/johto/b120_header_v2.py` runs `--check` and pins the numbers of this page (skips without the clone).
Johto's data is credited to [pret/pokecrystal](https://github.com/pret/pokecrystal) (README credits, since 10.5a).

## 20. As built in 12.3

12.3 reads this layout as specified ([script-vm.md](script-vm.md#lot-123-the-full-vm-and-the-events-of-a-johto-map-as-built)), with these recorded differences:
the scene bytes are read through the Johto block's **planned** play copy (`GXJOHTO_PLAY`, 11.6 has not landed); the engine's tick of a region-1 map waits until
the load hook says the header of `wCurMap` is loaded (`wCurMap` changes at the start of a warp); 13 event bits are named by GX itself (the 8 "until map
reload" events in byte 319, `EVENT_JOHTO_EVENTS_INIT` and the four `EVENT_JOHTO_*`), so §12.1's counts were 1,990 free bits and 176 whole free bytes (1,983 and 175 once Yellow appended 7 events);
the sprite lists and bank-1 VRAM slots of §10 were not built in 12.3 (Lot 14s built them); `johto_trainer` headers keep Crystal's after-battle script as a script pointer
(`scripttalkafter`). The macros of §4-§8 exist (`macros/scripts/johto_maps.asm`) and the debug maps `GxjTestA` / `GxjTestB` use all of them.

## 21. As built in 12.4

The converter writes this layout for all 224 maps ([johto-converter.md](johto-converter.md)). Differences from the spec: each map is a ROMX section of its own
(the `Region1NoScript` stub is a stub per map, the optional 4th argument of `johto_map_header`); the 12.2 and 12.3 debug maps became ids 224 and 225; the
event allocation is `data/johto/event_allocation.json` (914 names); scene slots are 52; one arrival-only warp (Kurt's house); the sprite lists and the region-wide
slots are loaded since Lot 14s ([johto-sprites.md](johto-sprites.md): the bank-1 slots are as specified, the loader copies with the screen on instead of HBlank DMA); Route 26's and Route 28's gateways are `GATEWAY_TO_HUB_EAST` / `_WEST`, the hub's doors `GATEWAY_TO_ROUTE_26` / `_28`.
