# Crystal map converter (Lot 10.5a)

`tools/gx/crystal_import/` turns pokecrystal's maps and tilesets into the format of GX's pokered map engine
("T2" in [johto-engine-plan.md §3.3](johto-engine-plan.md#33-tilesets-crystal-format-t1-or-pokered-format-plus-a-converter-t2)).
It reads the read-only clone `~/wd/pokecrystal` and writes plain sources that are reviewed and committed; the build
never runs it and does not need the clone. Johto data and tiles are credited to
[pret/pokecrystal](https://github.com/pret/pokecrystal) (README credits).

v0 covers New Bark Town (with the 3-block strips of Route 29 on the west and Route 27 on the east), Elm's Lab, and
both floors of the player's house (the 2F room with the two decoration blocks a new game shows). Nothing is reachable
in the release ROM: only the debug ROM includes the outputs, through the region switch of 10.5b ([regions.md](regions.md)).
A report-only run over all 388 Crystal maps writes `maps/johto/all_maps_report.json` (input for 10.6 and 12.4).

```sh
cd tools/gx && python3 -m crystal_import          # rewrites gfx/tilesets/johto/ and maps/johto/, prints the report
GX_WORKDIR=/var/tmp/gx/x python3 tests/johto/b105a_converter.py       # tool tests, no emulator
CRYSTAL_ROM_DIR=/var/tmp/gx/rom GX_WORKDIR=/var/tmp/gx/x python3 tests/johto/b105a_crystal_capture.py   # optional: real Crystal
```

## Pipeline

```mermaid
flowchart LR
    BLK["maps/*.blk<br>+ attributes (border block, connections)"] --> BUF["block buffer<br>(w+6) x (h+6)<br>border, map, 3-block strips"]
    BUF --> USED["blocks used"]
    META["tileset metatiles, collision,<br>palette map, 192-tile png,<br>roof (map group)"] --> USED
    USED --> G["distinct graphics<br>(pixels, palette name)"]
    G --> S["tile slots: one per graphic,<br>+1 per extra hard collision class"]
    S --> PIN["pin water $14, flower $03"]
    PIN --> OUT["png (-> .2bpp), .bst,<br>collision .asm, palmap .asm,<br>.blk + edge files, manifest.json"]
```

The unit is a **job** (`jobs.py`): one tileset subset plus the maps drawn with it, and for each map which neighbours'
strips must be drawable. Connection strips are read with the *current* map's tileset in Crystal and in pokered
alike, so a neighbour's edge blocks must be in the subset. A job can also carry a **scripted layer**: blocks that a
map script or callback writes into the map at runtime (`Job.scripted`, listed per map in `manifest.json`), and
`extra_blocks` for a catalogue the player can place. The `.blk` stays what the engine loads; the scripted blocks are
in the subset so the tiles exist, and the reference render applies them as Crystal's live block map does. Map
files come from `data/maps/blocks.asm` (436 labels share 302 `.blk` files), and the `changeblock` lines of a map's
script are collected as `CrystalMap.changeblocks` (79 literal blocks in 22 maps; one macro line, the Goldenrod
underground switch rooms, is counted as unresolved, not guessed).

## Format mapping

| | Crystal | GX (pokered) | Converter |
|---|---|---|---|
| Block | metatile: 4x4 tiles, 16 B | block: 4x4 tiles, 16 B (`.bst`) | same shape: ids renumbered, blocks that became identical merged |
| Tiles per tileset | 192: ids `$00-$5F` (VRAM0) and `$80-$DF` (VRAM1, palette bank) | at most 96 (`$60-$7F` is the text box, `$80-$FF` the font) | the tiles of the used blocks only, VRAM bank folded away |
| Map | `.blk`, one byte per block, border block in the header | `.blk` + border block in the object header | `.blk` with new ids; border id in `manifest.json` |
| Connection | `connection dir, map, offset`: 3 blocks of the neighbour's edge | same, in `LoadMapHeader` | `<Map>_<dir>_<Neighbour>.blk` (3 columns x rows, or 3 rows) + offset in the manifest |
| Roof | `LoadMapGroupRoof` overwrites tiles `$0a-$12` per map group | per-map roof colours (`RoofPalettes`) | the map group's roof tiles are baked into the tileset; the roof colour pair (`roofs.pal`, day) is written as `<Label>Roof` |
| Animation | water `$14`, flower `$03` (outdoor tilesets) | `TILEANIM_WATER_FLOWER` rewrites the same two tiles | both keep their ID (pins), so the hook works unchanged |
| Collision | 4 bytes per block: one class per 2x2 quadrant | per-tile lists: passable, grass, counters, warps, ledges | see below |
| Palette | per tile: bank + palette name | per tile: palette number (`W2_TilesetPaletteMap`, 96 bytes read) | see below |

## Palette mapping

Crystal's eight tile palettes (`GRAY RED GREEN WATER YELLOW BROWN ROOF TEXT`) are the ones GX's `PAL_BG_*`
constants already name, in the same order (GX's colour engine is derived from pokecrystal's). The mapping is
therefore **by name**: `<name>_palmap.asm` is one `tilepal 0, ...` line per 8 tiles, in the format of
`color/tilesets/*.asm`, padded to the `$60` entries the loader always reads. The *colours* come from GX's palette
set for the tileset, not from Crystal: each job names the set to load (`OVERWORLD` for New Bark, `LAB`, `HOUSE`,
`REDS_HOUSE_2`). Only the roof pair is Crystal's, because roofs differ per town in both games.

**Colours differ in one place.** Crystal does not use one palette set everywhere: `LoadMapPals` picks the rows of
`bg_tiles.pal` through the map's *environment* (`data/maps/environment_colors.asm`: TOWN and ROUTE are outdoor,
INDOOR, CAVE, ENVIRONMENT_5, GATE and DUNGEON have their own rows) and the time of day. The converter's reference
(`Crystal.bg_palettes(environment, time)`, `render.reference_palettes`) follows that, and the in-game test compares
the whole `W2_BgPaletteData` with it. Result with GX's sets, outdoor New Bark: identical for the 7 colour palettes
(only the text palette slot differs: GX's text box, not Crystal's). Indoor (`LAB`, `HOUSE`, `REDS_HOUSE_2`): GX's
`INDOOR_BROWN` and `INDOOR_GREEN` have colour 0 `(30,28,26)` (a cream), Crystal's indoor rows have `(26,24,17)` (tan) and
`(18,24,9)` (green). The converted tiles that use BROWN (lab and house walls and floors) therefore look lighter than
in Crystal; the shapes and palette numbers are equal. This is a **palette-mapping decision for 10.6**, not hidden:
(a) keep GX's indoor sets (Kanto-looking interiors, no work), or (b) a per-region palette set (a `JOHTO_INDOOR` set
copied from Crystal's indoor rows, 2 palette rows), which makes Johto interiors match Crystal. The lab's slot 7 is
GX's `PC_POKEBALL_PAL` (Crystal's PC palette is the text one) and the roof pair is Crystal's. The documented
differences are pinned in `b105a_johto_render.py` (retired in 12.4 with the T2 maps; `EXPECTED_PALETTE_DIFFS`, `EXPECTED_ALL_DIFFS`).

## Collision

A pokered step is 2x2 tiles, and the engine asks whether the **bottom-left tile** of the square ahead is in a list.
Crystal stores a class per quadrant. The converter takes, for each quadrant of each used block, the tile at the
probe cell (row 1 or 3, column 0 or 2) and requires that tile's slot to carry the quadrant's class.

Two quadrants **conflict** when the same graphic is a probe tile with classes the engine must tell apart. The
converter gives that graphic one slot per class (a duplicated tile): this is the "conflict", its price is one
tile. Classes are grouped first:

| Group | Crystal classes | Conflict with another group |
|---|---|---|
| WALK | `FLOOR`, `DOOR*`, `STAIRCASE*`, `CAVE*`, `LADDER`, `WARP_PANEL` | no inside the group ("soft"): Crystal finds the warp by the *coordinates* of a warp event after seeing these classes, so they are hints on plain walking and share one slot; the class table keeps the hint |
| WALL | `WALL` | yes ("hard") |
| everything else | `TALL_GRASS`, `LONG_GRASS`, `WATER`, `COUNTER`, `BOOKSHELF`, `PC`, `TV`..., ledges (`HOP_*`), one-way walls (`*_WALL`), `CUT_TREE`, `HEADBUTT_TREE`, `ICE`, `WHIRLPOOL`, `WATERFALL`, `PIT`... | yes: each is its own group |
| warp carpets | `WARP_CARPET_DOWN`, `_LEFT`, `_RIGHT`, `_UP` | yes: **each direction is its own group**. The direction is what the engine needs (the carpet tells which way the player must face to warp); a graphic shared by two directions gets two slots (Violet City: one tile as `_LEFT` and `_RIGHT`) |

**Ledges and one-way walls are not walkable.** Crystal's permission table calls `HOP_*` (`$a0-$a7`) and `*_WALL`
(`$b0-$b7`) LAND and enforces the direction in `GetMovementPermissions`. pokered's ledge jump needs the ledge tile to
be *not* in the passable list (it is found in the ledge table by tile pair), so these classes are never listed in
`_Coll`; each direction has its own slot and its class byte in `_CollClass`, and `<name>_coll.asm` lists them as
"ledge (direction in the class)" and "one-way wall" for 10.5b / 12.2 to turn into the ledge table (tile pair
facing/standing/tile) and a hook for the one-way walls. Directional buoys are treated the same way. Route 29's ledges
are the real test: its ledge graphic is probed with 7 groups (the five `HOP_*`, floor, wall), costing 6 extra
slots.

Output per subset (`<name>_coll.asm`):
- `<Label>_Coll`: the passable list, in the `coll_tiles` format of `data/tilesets/collision_tile_ids.asm` (every tile
  whose class is `LAND` in Crystal's `CollisionPermissionTable`, not `TALK`, and not a ledge or one-way wall);
- the special tiles as comments (grass, counters, water, ledges, cut trees, other hard classes): the hooks of Lots
  12-15 read them;
- `<Label>_CollClass`: the Crystal class byte of each tile's probe use (`$ff` when no probe cell uses it), one byte
  per tile. Optional at runtime: the engine only needs it for the classes pokered has no list for (ice, whirlpool,
  waterfall, pit, ladder, headbutt tree, Rock Smash).

Not expressible by a per-tile list **and not duplicable**: none found in v0. A coordinate override table (plan §3.4)
stays unneeded until a subset overflows 96 tiles because of duplicates.

**Scripted walk, go/no-go: done in 10.5b (GO).** The debug ROM loads the four subsets through the region switch and
`tests/johto/b105b_region.py` (retired in 12.4: [b124_walk](johto-converter.md#tests) does it on all 224 maps) compared, on all 608 cells of the four maps, the game's own collision test (the tile in the
passable list at the cell's bottom-left tile) with Crystal's class of the same quadrant: 0 cells differ (the 8 cells under
the room's bed and poster are the scripted layer, not in the `.blk`). It then walks to every one of the 326 walkable cells
connected to the arrival cell. Ledge jumping is not exercised: none of the four maps has a ledge, and the spike turns
`LedgeTiles` off in region 1 (Lot 12.2).

## Limits and what is not done

- **Tile budget.** 96 tiles including roof and strip tiles; the report counts `tiles_over_budget` and `tiles_with_gaps`
  (only when pinned ids leave holes: a subset of fewer than 21 tiles would). Past 96, nothing is truncated: the job
  reports the overflow so the clustering (plan §3.3, 7 outdoor clusters) can split.
- **Roof and animation.** The roof is baked per map group; the flower frames are pokered's, so the flower tile
  animates with Kanto's flower graphic (a per-tileset frame table is Lot 12.2).
- **T1 output** (Crystal's 192-tile format) is not written: 10.5e's spike builds its own New Bark.
- **Clusters.** A subset is built for given maps. Choosing which maps share a blockset (the plan's 7 clusters) is
  Lot 12.2; the `VARIANTS` list in `jobs.py` measures a few combinations for it.
- **Water animation.** The animated water tile `$14` is Crystal's graphic in the subset, but pokered's
  `TILEANIM_WATER_FLOWER` frames are Kanto's, so water and flowers animate with Kanto's frames (a per-tileset
  frame table is 12.2). A pinned tile that must be duplicated for collision (`pinned_duplicates_that_will_not_animate`
  in the manifest) does not animate in its second slot.
- **No flip deduplication.** Tiles are distinct by pixels, not up to flip: pokered blocks cannot flip a tile, and
  Crystal's tilesets have no flip bit in their attributes (the real-Crystal capture test checks none is set).
- **Strip consistency.** The edge file holds the neighbour's blocks renumbered for *this* subset. When Route 29 is
  converted for real, it must be in a subset that shares New Bark's block ids (same cluster), or the engine will read
  the strip with the wrong ids.
- **Edge renumbering.** The edge files and the tileset swap when a map crosses into another subset are the engine's
  job (10.5b); the converter only writes the blocks for the current subset.
- No events, scripts, warps, text or wild data (12.4). Maps: the four jobs above are emitted; every other map is only
  *measured* by the report-only run.

## All maps (report only)

`python3 -m crystal_import` also builds every one of the 388 maps alone (every connection strip, its map group's roof,
its `changeblock` blocks) and writes the cost to `maps/johto/all_maps_report.json` (no `.png` or `.bst` is written).
Each map is built or its error is listed: 388 built, 0 failed. Over 96 tiles (the 12.4 budget list; Ecruteak was 124
without the roof, 125 with it):

| Map | Tiles | Over |
|---|---:|---:|
| Pokecom Center Admin Office Mobile (Mobile-only) | 181 | 85 |
| Ecruteak City | 125 | 29 |
| Battle Tower Outside | 123 | 27 |
| Lance's Room (98 without its 4 `changeblock`s) | 106 | 10 |
| Ice Path 1F | 99 | 3 |
| National Park (and the Bug Contest copy) | 99 | 3 |

Within 8 of the limit: Ice Path B1F 95, Ruins of Alph Ho-Oh word room 95, Radio Tower 2F 94, Fuchsia City 93, Goldenrod
Game Corner 93, Ruins of Alph Omanyte word room 93, Aerodactyl and Kabuto word rooms 92, Goldenrod City 90, Ice Path B2F
Blackthorn side 90, Olivine City 89, Cerulean City 88, Vermilion City 88. 283 maps have at least one hard conflict
(810 duplicate slots in all), usually the headbutt-tree or ledge tile of the outdoor tilesets.

## Checks

| Test | What it proves |
|---|---|
| `tests/johto/b105a_converter.py` | tile counts and bytes pinned, every quadrant's class against Crystal's, conflicts priced, ledges and one-way walls out of the passable list (Route 29), carpet directions (Violet City), the formats (`.bst`, `.blk`, both edge files, png to `.2bpp` by the Makefile rule), the `.asm` outputs assemble, converted render equals the reference render, deterministic output, the committed files are current, the all-maps report (over-budget list, `changeblock`s, shared `.blk`) |
| `tests/johto/b105a_johto_render.py` | the debug ROM loads each subset into VRAM and WRAM and runs its own `LoadCurrentMapView` and `SetPal_Overworld`: all pixels and palette numbers of 10 screens equal the reference render, and the palette RAM equals Crystal's environment rows except the documented differences. Contact sheet (game, Crystal, in Crystal's own colours) in `~/Images/pokemon-gx-tests/johto/` |
| `tests/johto/b105a_crystal_capture.py` (optional, `$CRYSTAL_ROM_DIR`) | the reference renderer against a *real* pokecrystal: 9 spots in PyBoy, BG layer and palette RAM read back; pixels and palette numbers equal, no flip or priority bit, palette RAM equals the environment rows. Skips without a built ROM |

The two always-run tests share `crystal_import.render.crystal_grid`, which reads pokecrystal's metatiles, 192-tile png,
palette map and roof directly: they prove the game equals *the reference*. That the reference equals *real Crystal* is
what the capture test proves (build the ROM from a copy of the clone in `/var/tmp`, never in `~/wd/pokecrystal`); it
found, in this version, that an earlier reference used the outdoor palette rows for the interiors. Animated tiles
(`$03`, `$14`) are skipped there because their frame depends on the tick.
