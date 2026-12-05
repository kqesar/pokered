# T1 renderer, as built (Lot 12.2)

Johto's tilesets stay in Crystal's own 192-tile format (96 tiles in VRAM bank 0, 96 in VRAM bank 1, both at `$9000`;
metatile ids `$00-$5f` and `$80-$df`), so every Johto map is drawn like Crystal's. This page says how the engine draws them,
walks on them and animates them, and why. Spike 10.5e (`f6370595`, `docs/t1-spike.md` on that branch) measured the idea; 12.2
is the production code. The converter is `tools/gx/crystal_import/t1.py`; the engine is `engine/overworld/johto_t1.asm`,
`color/refreshmaps.asm`, `color/vblank.asm`.

## What a T1 map is

A tileset id of `FIRST_JOHTO_TILESET` (= `NUM_TILESETS` = 24) or more is T1; every other id is drawn exactly as before.
`wTileMap` keeps VRAM tile **numbers** (the id with bit 7 cleared); the CGB attribute of each cell (palette | VRAM bank 1 as
bit 3) is in an **attribute map** in WRAM bank 2 (`W2_T1AttrMap`, `$d083`, 360 B, the hole nothing else uses). Every path that
writes the BG map takes the attribute from it instead of looking the tile number up in `W2_TilesetPaletteMap`, because a bank-1
tile and the bank-0 tile with the same number (and the font at `$80-$ff`) cannot be told apart by number.

```mermaid
flowchart TB
    BLK["Crystal .blk + renumbered metatiles"] -->|"LoadCurrentMapView<br>HOOK_T1_MAPVIEW"| TM["wTileMap (WRAM0): id & $7f"]
    BLK -->|"same pass, attribute table of the tileset"| AM["W2_T1AttrMap (WRAM 2, 360 B)"]
    AM --> LOAD["LoadMapVramAndColorsT1 (LCD off)"]
    STEP["a step: CopyToRedrawRowOrColumnSrcTiles /<br>ScheduleColumnRedrawHelper (HOOK_T1_ROW / COLUMN)"] --> SRC["W2_T1AttrSrc, 40 B"]
    SRC --> DRAW["DrawMapRow / DrawMapColumn (VBlank): plain copy"]
    TM --> TXT["text box: CopyScreenTileBufferToVRAM<br>HOOK_T1_SCREEN: 20x18 grid, text cells (tile >= $60) palette 7"]
    AM --> TXT
    TXT --> WIN["WindowTransferBgRowsAndColorsT1 (VBlank): copy, no lookup"]
    AM --> PRE["menus over the map: RefreshWindowPalettesPreVBlank .t1Palettes"]
```

| Piece | Where | Note |
|---|---|---|
| tiles | `JohtoT1Tiles` (`HOOK_T1_TILES`, end of `LoadTilesetTilePatternData`, LCD off) | the second half of the graphics (`wTilesetGfxPtr + $600`) to VRAM bank 1 `$9000`, and the map's roof over bank-0 numbers `$0a-$12`. Menus, battles and evolutions reload bank 0 only and leave bank 1 alone |
| tileset rows | `Tilesets` after `Plateau`, `johto_tileset` macro (`data/tilesets/johto_t1_rows.asm`) | ids appended after GX's 24 (`TILESET_R1_*`); same 12-byte row, so `LoadTilesetHeader` needs no hook; debug ROM until Lot 14 |
| attribute table | `JohtoT1Attr_*` in the bank of the T1 code, 256 B, page-aligned | `JohtoT1Tileset` (end of `LoadTilesetHeader`) sets `W2_T1Active` and the table's page; the view loop does `ld a, [bc]` |
| palettes | `JohtoT1LoadPalettes` (end of `LoadTilesetPalette`) | since 12.6 Crystal's rows by the map's environment and period over palettes 0-6, special tileset palettes, the roof pair of the day or the night in palette 6: [johto-town-map.md](johto-town-map.md#palettes-by-environment-and-period-126) (12.2 had one day set per tileset) |
| roofs | `JohtoT1MapRoofs` (map id, roof + 1, colour group) | a sparse list for the debug maps; the roof nibble of header v2's `Region1MapAttributes` replaces it when 12.4 lands |

## The tile renumbering (collision)

pokered decides a step from the tile at the bottom-left of the cell ahead (the "probe"); Crystal stores a class per 2x2
quadrant. The converter gives every (graphic, probe class) pair its own slot and orders the VRAM numbers (0-95, shared by both
banks) by class: impassable classes first, **passable classes as a suffix up to 95**. The consequences:

- **No collision hook.** `wTilesetCollisionPtr` is `JohtoPassableIdentity + (first - 80)`: a window on one 17-byte list
  `80, 81, ... 95, $ff` in ROM0. Every reader of the pointer (7 sites in 5 files) scans it like any list. The plan said "one
  hook"; zero were needed. Cost: 17 B of ROM0 for 32 tilesets (first passable numbers are 83-93; the converter asserts `>= 80`).
- **Classes are bands.** `JohtoT1Bands_*` lists (first number, Crystal `COLL_*` value) per tileset; `JohtoT1TileClass`
  (farcall; `a` = tile number, returns `a` = class) answers for the current tileset. Ledges use it now; grass, surf, cut and
  headbutt trees, pits and ice will in Lots 14-15.
- All 32 tilesets that region-1 maps use fit in 192 slots (worst: `lab`, 189) with at most 96 probe numbers. The converter
  asserts, for every metatile of every tileset, Crystal's pixels, palette, class and walkability (`verify`).
- Walkability was checked on every cell of the six debug maps (10,000+ cells): 0 differ from Crystal's.

## Connections between tilesets

`HOOK_T1_RELOAD` (after `LoadTileBlockMap` in `CheckMapConnections`): a crossing between `johto` and `johto_modern` (Route
33/32, Goldenrod/Route 35) loads the new tiles and redraws the view with the LCD off for 3 frames; a crossing inside one tileset
redraws the view two rows a frame with the screen on (`RedrawMapView`, the cut tree's routine), because the cells beyond the
3-block strip still show the old map. Two facts found on the way:
- `hPreviousTileset` shares its HRAM byte with scratch variables (a `UNION`), so it is valid only inside `LoadMapHeader`;
  the reload compares with `W2_T1VramTileset` (the tileset whose tiles are in VRAM).
- Region 1 always places the player when a tileset loads (10.5b's rule for two maps that share a tileset); a connection is not a
  warp, so `.loadNewMap` sets `wDestinationWarpID = $ff` (a stale warp id teleported the player). Outside Johto nothing changes.

## Animated tiles

Crystal runs a program of 11-19 frames per tileset (water `$14`, flower `$03`, whirlpools, fountain, lava, tower pillars, cave
and ice-path scrolling). The converter resolves each into **8 frames per animated tile indexed by a timer** (scrolls
simulated), one entry per slot, each entry at its own frame of the cycle. At `JohtoT1Tileset` the program (a 52-byte image) is
copied to `W2_T1Anim*` (`$d990-$d9c4`); `JohtoT1AnimateStep` (colour bank, in `GbcVBlankHook`, `hTileAnimations =
TILEANIM_T1`) reads the schedule with plain loads (about 55 M-cycles when idle), and only when a tile is due calls the ROM0
helper `JohtoT1CopyFrame`, which switches to the frames' bank, copies 16 bytes and switches back. A frame that already spent
most of VBlank (`rLY >= 152`, a text box's rows) skips its tile and tries again next cycle. Not done: Crystal's water-palette
and cave-entrance palette cycling (not built in 12.6), the forest trees' Celebi event (Lot 16).

## Budget (measured, `tools/gx/vblank_meter.py`, T-cycles; VBlank = 9,120)

| Frame | Headroom |
|---|---:|
| Kanto walking, 30 / 60 fps (this build, base 1187be86) | 2,520 / 1,816 (base 2,592 / 1,812) |
| Route 33, 32, Goldenrod walking, 30 and 60 fps | 1,604 |
| text box over a T1 map (3 frames of 6 rows, precomputed attributes) | 803 (Kanto's own text box: 479) |

Kanto's cost: +32 T-cycles in each of `DrawMapRow/Column`, `WindowTransferBgRowsAndColors` and +40 in `GbcVBlankHook` (the
`W2_T1Active` and `hTileAnimations` tests); every BG screen of the Kanto session is cell-for-cell identical to the base.
Room: ROM0 -56 B (1,362 to 1,306: 17 identity, the 6 hook sites, `JohtoT1CopyFrame`, 5 B at `.loadNewMap`); bank `$2C` lost
`Move Names` (moved to a floating bank, `layout.link`) because the colour bank overflowed by 477 B; the T1 section is 15.8 KB
of one bank (tables + code + frames) with 600 B to spare; WRAM bank 2 `$d083-$d1f0`, `$d960-$d987`, `$d990-$d9c4`.

## Tests (`tools/gx/tests/johto/`)

*Since 12.4 the six debug maps are the converted ones: `b122_connections` and `b122_render` were re-pointed at them at the Lot 13 integration (arrival cells rewritten with `Region.set_arrival`, see johto-converter.md); `b122_collision`, `b122_anim` and `b122_converter` pass on the real maps.*


`b122_render` (VRAM read-back on arrival, 30/60 fps walking, text box, START menu, Pokédex, party, bag, town map, wild battle,
evolution, hatch, VBlank meter), `b122_connections` (every crossing both ways, frame by frame, contact sheets in
`~/Images/pokemon-gx-tests/t1-renderer/`), `b122_collision` (every cell, the class routine, ledges), `b122_anim`,
`b122_converter` (all 32 tilesets, determinism), `b122_kanto_parity` (needs a build of the base commit, `GX_BASE_ROM_DIR`).

## Not built in 12.2 (and why)

Ice sliding, pit falls, waterfall and whirlpool movement were built in 12.2b ([johto-field-moves.md](johto-field-moves.md)); what is left is
headbutt trees and Rock Smash rocks (the wild encounters of Lot 14) and the field-move scripts of Cut, Surf, Strength and Flash (Lot 15).
Only ledges had debug maps in 12.2: the converted maps of 12.4 let 12.2b test the rest on real cells.
