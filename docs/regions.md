# Regions: the region byte and the gateway warps (Lot 10.5b spike)

Status: a **spike in the debug ROM only**. The release ROM is byte-identical to the one before this step (SHA-1
`ee6f57a4ff884dee3784e0b3170fbf4048966de3`): every region instruction is under `IF DEF(_DEBUG)`. The design decision
(one region byte, gateway warps) is in [johto-engine-plan.md](johto-engine-plan.md) section 3.2; this page says how the
spike implements it, what it measured, and what Lot 12 must make region-aware.

## The idea

pokered identifies a map by one byte, `wCurMap`, and about 80 tables are indexed by it. Johto needs 218 more maps, which
do not fit in the 29 free ids. So:

- `wCurRegion` (saved, Main Data, 0 in every existing save) says **which table set** a map id is read in:
  `1` = Johto, **any other value** = Kanto (a corrupted byte can only mean Kanto, whose tables are the safe ones).
- Region 1's ids are **dense from 0** and alias Kanto's on purpose: `NEW_BARK_TOWN` and `PALLET_TOWN` are both `0`.
  The spike wants the audit hazard visible, not hidden by a convenient numbering.
- A warp whose destination map is `GATEWAY` (`$FE`) names a **gateway** in its destination-warp byte: an index into
  `RegionGateways` (region, map id, 0-based warp). `LAST_MAP` (`$FF`) keeps its meaning inside a region.
- The byte only ever changes **inside a warp** (the gateway hook, a special warp, the CONTINUE guard), never before it:
  the old map's script and texts are read through the tables of the byte, so flipping it while standing on a map makes
  the engine run that map's script from the other region's bank. The test found this the hard way (WRAM filled with `$39`).

```mermaid
flowchart TD
    W["WarpFound2<br/>hWarpDestinationMap = $FE, wDestinationWarpID = g"] --> H["HOOK_REGION_GATEWAY<br/>RegionGateways[g] = (region', map', warp')"]
    H --> S["wCurRegion = region'<br/>hWarpDestinationMap = map'<br/>wDestinationWarpID = warp'<br/>wFollowerMap = $FF"]
    S --> E["EnterMap: LoadMapHeader"]
    E --> B["SwitchToMapRomBank<br/>HOOK_REGION_BANK"]
    E --> P["header pointer<br/>HOOK_REGION_HEADER"]
    E --> M["song<br/>HOOK_REGION_SONG"]
    E --> T["LoadTilesetHeader<br/>HOOK_REGION_TILESET"]
    T --> C["colours: bit 7 of the tileset id<br/>(in a register only),<br/>roof index + FIRST_INDOOR_MAP"]
```

## What the spike builds (all debug ROM)

| Piece | Where | How |
|---|---|---|
| Region 1 ids | `constants/johto_map_constants.asm` (constants only, 0 bytes, in the release too) | `NEW_BARK_TOWN`, `ELMS_LAB`, `PLAYERS_HOUSE_1F`, `PLAYERS_HOUSE_2F`, `R1_FIRST_INDOOR_MAP`, `NUM_R1_MAPS`, `GATEWAY`, `GATEWAY_TO_*` |
| Tables by id | `engine/overworld/region.asm` | `Region1MapBanks`, `Region1MapHeaders`, `Region1MapSongs`, `RegionGateways`; read by direct indexing (no search): `SwitchToMapRomBank` runs on every text and script frame |
| Hooks | `rst $30` (`gxhook`), 2 B a site, any bank | `HOOK_REGION_BANK/HEADER/SONG/GATEWAY/TILESET`, ids in the Johto block `$E0-$EF`, debug only |
| Tilesets | `gfx/tilesets.asm`, `data/tilesets/tileset_headers.asm`, `home.asm` | the converter's 4 subsets; rows in `Region1TilesetRows` next to `Tilesets` (the hook returns `hl`, the **caller's bank** is mapped again when the copy reads it: a table in the hook's own bank is read as garbage); passable lists in ROM0 (read with plain loads) |
| Maps | `data/maps/johto/` | headers, objects (warps, signs, one NPC), blocks, French texts; one bank, `"Region 1 Maps"` |
| Colours | `color/loadpalettes.asm`, `color/data/roofpalettes.asm` | see "The colour pipeline" |
| Blackout and special warps | `PrepareForSpecialWarp` | resets `wCurRegion` to 0 |
| CONTINUE | `engine/overworld/saved_map.asm` | the guard and the tileset row read the saved region's tables |
| Test hub | `data/maps/objects/Route22Gate.asm` | warps 11 and 12 (the east door placeholders) go to `GATEWAY_TO_NEW_BARK`; New Bark's west edge goes back to `GATEWAY_TO_HUB` |

### Choices a future reader will want explained

- **Tileset ids keep their GX values** (`OVERWORLD` 0, `LAB` 20, `HOUSE` 8, `REDS_HOUSE_2` 4). Only the `Tilesets` row, the
  palette map, the roof, the door tiles, the ledges and "always place the player" become region-aware. Renumbering
  tilesets would touch every `map_header` of Kanto.
- **Region 1 always places the player.** `LoadTilesetHeader` skips the placement when the tileset equals the previous one
  (pokered assumes a warp changes the tileset) unless it is in `DungeonTilesets`. Johto's maps share tilesets across
  warps (house 1F to 1F), so region 1 behaves like a dungeon tileset.
- **Warps in region 1** use `ExtraWarpCheck` function 1 (the edge of the map) and two region-1 lists instead of Kanto's
  `DoorTileIDPointers` and `WarpTileIDPointers`: **door tiles** (Crystal class `$71`: New Bark's `$1d`) and **warp tiles**
  (class `$7a`, the staircases: `$2f` in the house, `$2c` in the room). The split matters: a warp from a *door* makes the
  player walk one step down afterwards (`PlayerStepOutFromDoor`, collision checks skipped), which would push him through
  whatever stands below a staircase. A warp tile warps at once and leaves the player where he lands, like Kanto's stairs.
  (The review of 10.5b found the first version, which had the stairs in the door list.)
- **Collision lists in ROM0.** `wTilesetCollisionPtr` is read with plain loads, so the lists cannot sit in a bank. The
  converter's `_coll.asm` now wraps the class table in `IF !DEF(NO_COLL_CLASS)`: the ROM0 section defines it, a bank does not.
- **Ledges off in region 1.** `LedgeTiles` holds Kanto tile ids; the `OVERWORLD` tileset id would match Johto tiles that
  look nothing like ledges. Johto's ledges are Lot 12.2.
- **Follower.** `wFollowerMap` is the map id the follower's cell refers to; the same id in two regions is not the same
  map, so the gateway writes `$FF` and the follower snaps onto the player (test: Pallet Town to New Bark Town, both `0`).
- **Music.** Crystal's two songs (`Music_NewBarkTown`, `Music_ElmsLab`) are appended after `NUM_MUSIC_SONGS` in the debug
  ROM. Save-stable ids append, never insert: a region-1 song id never changes the id of a Kanto song.

### The colour pipeline (the hard part)

`LoadTilesetPalette` and `LoadTownPalette` read `wCurMapTileset` and `wCurMap` in WRAM bank 1 inside a window, then map
WRAM bank 2. `wCurRegion` cannot be read in bank 2, and the one free HRAM byte, `hColorHackTmp`, is clobbered by the
VBlank sprite colouring. The spike encodes the region where the code already looks:

- **bit 7 of the tileset id, in a register inside `LoadTilesetPalette` only** (never stored: in `wCurMapTileset` bit 7 is
  `BIT_NO_PREVIOUS_MAP`, and storing the region there would break CONTINUE) chooses `Region1MapPaletteAssignments` (the
  converter's four per-tile palette maps), masked off before `MapPaletteSets` is indexed;
- **the roof index** is `FIRST_INDOOR_MAP + map id` in region 1: `RoofPalettes` gets Crystal's New Bark pair appended
  after Kanto's `ROUTE_25` row.

Not covered: `GetClassicOverworldPalette` (the RED / YELLOW palette styles, `color/color.asm:757`) and the town-map
palette (`color/color.asm:772`, `cp NUM_CITY_MAPS`) still read `wCurMap` as a Kanto id.

## Save, CONTINUE, blackout

- **Save.** `wCurRegion` is in Main Data (10.1b): nothing to do. The saved map id is only meaningful together with it.
  `SavedMapGuard` normalises any value other than 1 to 0, so a save with 2 or `$FF` cannot change meaning when a region 2
  exists.
- **CONTINUE.** `SavedMapGuard` looks the saved id up in the saved region's tables (`RegionMapHeader`, a `farcall`:
  **the argument goes in `d`, the bank comes back in `e`**, because the farcall clobbers `a`, `b`, `c` and `hl` on the way
  in). An id the region does not have, or a Kanto-only id read in region 1, is *lost*: the guard resets the region to 0
  and sends the player to `wLastBlackoutMap`, then `REDS_HOUSE_2F`. `SavedMapPlace` takes the tileset row from the region.
- **Blackout, Fly, Escape Rope, Teleport, new game.** `PrepareForSpecialWarp` sets `wCurRegion = 0` first: the player
  goes to **Kanto's last heal point**. `wLastBlackoutMap` has no region byte yet, so a Johto Pokémon Center cannot be a heal
  point; v6 adds one together with the Johto centers (Lot 12). Decision recorded for the user: until then, a blackout in
  Johto sends the player to Kanto, which is the only behaviour that cannot load a Kanto map through Johto's tables.

Build-time guards: `region.asm` asserts that each pointer handed back by a hook or a farcall (`Region1TilesetRows`,
`Region1DoorTileIDPointers`, `Region1WarpTileIDPointers`, `Region1MapSpriteSets`, `Region1MapPaletteAssignments`) is in the
bank of the code that reads it; `gateway_warp` asserts the gateway id exists. At run time a gateway index the table does
not have leaves by `LAST_MAP` (a legal map) instead of entering map `$FE`, and `SavedMapPlace` takes Kanto's tileset row
when region 1 has no such tileset, as `RegionTilesetHook` does.

## Measured (debug ROM; the release has no region code)

| Resource | Cost |
|---|---|
| ROM0 | **14 B of code** (4 `gxhook` sites: 8 B; `ExtraWarpCheck`: 6 B) + 17 B of passable lists (3 to 4 B a tileset). 369 B free before, 338 after; the release keeps 400. Floor is 300 |
| ROM0, for 10.6 | the region switch itself is 2 B a hook site plus the lists; the sites are the readers in the table below that run in ROM0 (the spike needed 4 plus `ExtraWarpCheck`). The passable lists are the only per-tileset growth in ROM0 (3 to 4 B each, 4 + 3 + 4 + 2 here). An estimate for the whole of Johto is not made here: the audit of the 82 readers (Lot 12.1) decides the number of sites |
| WRAM | 0 new bytes (`wCurRegion` exists since 10.1b; `wFollowerMap` is reused) |
| ROMX | `"Region"` section 231 B (hooks 204 B, tables 27 B); maps 565 B in one bank; tilesets 4,352 B; palette maps 4 x 96 B + 48 B table + 4 B roof; tileset rows 48 B |
| Per map (header + objects + texts + blocks) | New Bark Town 298 B, Elm's Lab 165 B, house 1F 63 B, room 2F 38 B (texts dominate; the town has 3) |
| Per tileset (GFX + blockset) | New Bark 1,072 B, lab 1,296 B, house 992 B, room 992 B |
| Banks | 3 floating ROMX sections; the pinned tileset banks `$19-$1B` are untouched (32, 1 and 0 B of room) |
| Time | the gateway warp takes 34 frames away from the overworld loop, back 33; an ordinary Kanto door 33. **The region switch costs 0 to 1 frame**; the tileset swap is the same work as any Kanto tileset change |

## What broke, and what Lot 12 must make region-aware

`wCurMap` has 82 readers in 36 files outside the map scripts. The spike met these tables and assumptions:

| Consumer | Indexed by | Spike | Lot 12 |
|---|---|---|---|
| `MapHeaderBanks`, `MapHeaderPointers` (ROM0, 678 B for 226 maps) | map id | hooked (bank, header) | the region tables must be in ROMX; `SwitchToMapRomBank` needs direct indexing |
| Songs (`data/maps/songs.asm`) | map id | hooked | per-region table |
| `Tilesets` row | tileset id | hooked | region rows; the id space can stay GX's |
| Door tiles, warp tiles, ledges, grass | tileset id | region-1 door and warp lists, ledges switched off | per-region (or per-tileset) lists, Johto ledges; a staircase or ladder is a warp tile, never a door tile |
| `MapSpriteSets`, `InitOutsideMapSprites` | map id, `< FIRST_INDOOR_MAP` = outdoor | region 1 table, own first indoor id | per-region sets |
| `WildDataPointers` | map id | region 1 has none | per-region pointers |
| `ToggleableObjectMapPointers`, `MarkTownVisitedAndLoadToggleableObjects` | map id | skipped in region 1 | Johto uses event flags, not toggles |
| `HiddenEventMaps`, `CheckForHiddenEvent` | map id | skipped in region 1 | Johto uses `bg_event` |
| `wTownVisitedFlag`, `wFlyLocationsList`, town map entries | map id `< NUM_CITY_MAPS` | untouched (a Johto town marks nothing) | region-aware fly list and town map (Lot 12.5) |
| `wLastBlackoutMap`, `wLastMap`, `wWarpedFromWhichMap` | map id | `wLastBlackoutMap` stays Kanto's | region byte (v6); `wLastMap` and the others are only valid inside one region, a gateway leaves them stale |
| `main_menu.asm` `cp HALL_OF_FAME` on CONTINUE | map id | not exercised (no region-1 id is `$76`) | a Johto id `$76` with Hall of Fame teams would warp to Pallet Town; read the region |
| `WarpFound2` `cp ROCK_TUNNEL_1F` | map id | not exercised | a Johto id `$52` would get the dark palette offset |
| `LoadTilesetPalette` `CELADON_MART_ROOF` / `CELADON_MART_1F` patches | map id | not exercised | would patch Johto maps with the same ids |
| `color/sprites.asm` `INDIGO_PLATEAU_LOBBY` object palettes and `BILLS_HOUSE` brown NPCs | map id | not exercised | same aliasing |
| `wLastMap` after `SavedMapGuard .lost` falls back to `REDS_HOUSE_2F` (indoor) | map id | not handled | a stale Johto `wLastMap` is read by that house's `LAST_MAP` exit: reset it on the fallback |
| Pokédex area data, trades, marts, Safari Zone, Cycling Road, follower and day/night "outdoor" rules | map id | not exercised | the audit of the 82 readers: add a region check wherever the code can run in Johto |
| `GetClassicOverworldPalette`, town-map palette | map id | not handled | region-aware |
| `RoofPalettes` | map id (`< FIRST_INDOOR_MAP`) | `+ FIRST_INDOOR_MAP` | a per-region roof table, not a shared array |
| `hColorHackTmp` (HRAM) | - | unsafe as scratch (VBlank clobbers it) | do not use as a region cache |

Two engine behaviours were assumptions that only the spike could show: a **hook that returns a pointer** must return one
into the caller's bank, and a **`farcall` argument** cannot travel in `bc`, `a` or `hl`.

## Tests

`tools/gx/tests/johto/b105b_region.py` (debug ROM, 60 checks): gateway in and out (region, map, tileset, bank, blocks,
song, position, follower), the id alias (Pallet Town to New Bark Town), region bytes 2 and `$FF` read as Kanto, the lab,
the house and its stairs, texts (a villager, signs, the aide), blackout, START > SAVE and CONTINUE with `wCurRegion = 1`,
the guard (an id region 1 does not have, one past the table, a Kanto-only id; a region-1 map the save names is kept; a
region byte of 2 is normalised to 0), the stairs staying put with no input,
and the **scripted walk**: all 608 cells of the four maps are compared with Crystal's class of the same quadrant (0
differ; the 8 cells of the player's room under the bed and the poster belong to the scripted layer, not the `.blk`) and
every one of the 326 reachable walkable cells is walked to. Screenshots go to `~/Images/pokemon-gx-tests/johto/`.
`GX.boot_main_menu()` redirects the debug ROM's boot (which jumps to the debug new game) to `MainMenu`, so a debug
ROM can CONTINUE; `GX.const()` assembles with `-D _DEBUG` for a debug ROM.
