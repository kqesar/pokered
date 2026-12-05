# The converter T1-R: the 224 Johto maps (Lot 12.4)

`tools/gx/crystal_import/r1*.py` turns pokecrystal's region-1 maps into GX sources: headers and object data in the v2 layout
([johto-map-header-v2.md](johto-map-header-v2.md)), the events block, the scripts (through the VM of
[script-vm.md](script-vm.md)), the official French text, the trainers, the wild Pokémon, the marts, the fruit trees and the event
allocation. It reads the read-only clones `~/wd/pokecrystal` and `~/wd/pokecrystal-mobile-fra` and writes plain sources that are
committed; the build never runs it. **Everything lands in the debug ROM; the release ROM is byte-identical** (a test pins it).
The tilesets themselves are 12.2's ([t1-renderer.md](t1-renderer.md), `crystal_import/t1.py`): a map names its tileset
(`TILESET_R1_*`) and keeps Crystal's `.blk` byte for byte, so the per-tile collision renumbering, the roofs and the animated
tiles are not redone here.

```sh
cd tools/gx && python3 -m crystal_import.r1        # rewrites every file below; prints the counts and the unknown names
GX_WORKDIR=/var/tmp/gx/x python3 tools/gx/tests/johto/b124_converter.py          # tool tests (rebuilds both ROMs)
GX_WORKDIR=/var/tmp/gx/x GX_VIDEO=0 python3 tools/gx/tests/johto/b124_walk.py    # the game: every cell, random walk
GX_WORKDIR=/var/tmp/gx/x GX_VIDEO=0 python3 tools/gx/tests/johto/b124_scripts.py # converted scripts and French text
```

## What is written

| Module | Writes |
|---|---|
| `r1.py` | `data/maps/johto/r1/<Map>.asm` (224), `maps/johto/r1/<Map>.blk` (224), `data/maps/johto/r1_maps.inc` (the region tables as macros: banks, headers, songs, attributes, outdoor sprite sets, gateways), `r1_includes.asm`, `constants/johto_r1_maps.asm` (ids), `constants/johto_r1_consts.asm` (gateways, scene slots and ids, landmarks, fishing groups), `data/maps/johto/t1_roofs.asm` |
| `r1_emit.py` | the above tables, `constants/johto_event_constants.asm` from `data/johto/event_allocation.json`, `macros/scripts/johto_stubs.asm` |
| `r1_story.py` | the hand-written patches of `data/johto/story/<Map>.asm` applied to the generated maps, and the story events' bits from the top of the free list ([johto-story.md](johto-story.md), Lot 14b) |
| `r1_script.py`, `r1_source.py`, `r1_text.py` | the line-by-line rules, the file splitter, the French text and its re-wrapping |
| `r1_names.py` | `constants/johto_aliases.asm`: the ONE table of Crystal names GX does not define |
| `r1_trainers.py` | `constants/johto_trainer_constants.asm`, `data/trainers/johto_parties.inc` and the hook lines of `data/trainers/parties.asm`; `r1_extra_parties.py` holds the hand-written parties it appends after Crystal's (Lot 16a) |
| `r1_tables.py` | `data/johto/marts.asm`, `fruit_trees.asm`, `initial_events.asm`, `constants/johto_mart_constants.asm`, `johto_fruittree_constants.asm` |
| `r1_wild.py` | `data/wild/johto_wild.asm` (wild rows, fishing groups, tree and rock sets: read by the engine of [johto-wild-engine.md](johto-wild-engine.md)) |
| `r1_sprites.py` | `gfx/sprites/johto/*.png`, `data/sprites/johto_gfx.asm`, `constants/johto_sprite_constants.asm`, `data/maps/johto/r1_sprite_lists.asm` (lists, sheets, palettes, slots, variable-sprite defaults) |
| `r1_townmap.py` (run on its own: `python3 -m crystal_import.r1_townmap`) | Johto town map graphics, `landmarks.asm`, `town_map_palettes.asm`, `fly_points.asm`, the trainer card art ([johto-town-map.md](johto-town-map.md), Lot 12.5) |

```mermaid
flowchart LR
    CR["pokecrystal maps/*.asm,<br/>data/, constants/"] --> SPLIT["r1_source: sections<br/>(header, scripts, events)"]
    FR["pokecrystal-mobile-fra<br/>texts by label"] --> TXT["r1_text: official French,<br/>bottom lines re-wrapped to 17"]
    SPLIT --> RULES["r1_script: line rules<br/>(warps, scenes, trainers, specials,<br/>movements, constants)"]
    TXT --> RULES
    RULES --> MAP["<Map>.asm: header v2, object data,<br/>events block, scripts, texts"]
    SPLIT --> TAB["tables: ids, banks, songs,<br/>attributes, gateways, roofs"]
    RULES --> NAMES["r1_names: one alias table<br/>(sprites, songs, items, species, moves ...)"]
    CR --> TR["r1_trainers, r1_wild,<br/>r1_tables (marts, trees, events)"]
    MAP --> ROM["debug ROM: one section a map,<br/>one bank a map"]
    TAB --> ROM
    NAMES --> ROM
    TR --> ROM
```

## One map, one section, one bank

Crystal's maps of a group share a bank, so a script may name a text of its neighbour. Here every map is a ROMX section of its own
(`SECTION "R1 <Map>"`, floating): its header, blocks, object data, events block, scripts, movements and texts must be near
pointers of one bank (`Region1MapBanks[map]`). The converter checks it (`b124_converter`: a map's source names only its own labels)
and **imports** what it finds: two blocks (the Bug-Catching Contest explanation in Route 36's gate, which Crystal shares with
Route 35's gate, and one Unown text of the Kabuto chamber) are copied into the map that names them under `<label>_in_<Map>`. A
label that a Kanto source already defines (`BrunosRoom`, `LancesRoom`, `MoveDeleter`, `DAYCARE_GRANNY`) is prefixed `R1` / `R1_`
in the converted map (map ids too: `R1_BRUNOS_ROOM`). The 224 map ids are dense, outdoor maps first (39), as the spec says; the
two debug maps follow (224, 225) and the Route 22 hub's doors are `GATEWAY_TO_ROUTE_26` / `GATEWAY_TO_ROUTE_28` in the debug ROM.

## The line rules

The VM keeps Crystal's names and argument orders, so a script is copied as it is and the rules are the exceptions:

| Crystal | Converted |
|---|---|
| `special X` | `special SPECIAL_X` (snake case) when the VM has it, else `special SPECIAL_NOP` and the report |
| `setmapscene MAP, n` / `checkmapscene MAP` | the scene **slot** of the map; a map without scenes or outside region 1 is a comment and the report |
| `warp MAP, x, y` / `warpfacing` | `warp ID, -1, i`: the warp of the destination that stands on (x, y); Kurt's house has none there, so the converter appends one **arrival-only** warp (the only map) |
| `trainer` / `loadtrainer` / `gettrainername` | `johto_trainer ... R1CLASS_C, R1PARTY_C_ID` (the class and party number, see Trainers) |
| movement commands the VM has not (`jump_step`, `slow_jump_step`, `fix_facing`, `step_sleep`, `teleport_*` ...) | a plain step, or dropped (the VM ignores a pause) |
| a command the VM lacks | kept under its own name; `macros/scripts/johto_stubs.asm` gives it a no-op byte (`db gxs_nop0`); every use is in the report |
| `INCLUDE "data/text/unused_*.asm"` | a comment (an unused text file) |
| `object_event ... ObjectEvent` | script `0`: Crystal's shared "says nothing" script |
| event names | allocated (below); the four GX also uses are `EVENT_JOHTO_*` (12.3) |
| Crystal's WRAM variables read by `readmem` / `writemem` (`wChadFightCount` ...) | bytes of the Johto block's play copy in SRAM (the rematch records, offset 109, and the spare area 141-143) |

`MACRO`, `for`, `endr` lines of a map that has them (Goldenrod's underground switch rooms) pass through. A `.local` label stays
local; a label followed by a comment is a label.

## The story patches (Lots 14a and 14b, one mechanism)

GX's story edits (a champion of Kanto arriving, Jessie and James in the Slowpoke Well, Silver's lines) are not hand edits of the output: they
are patch files, `data/johto/story/<Map>.asm`, applied by `r1_story.py` after the line rules (`;! replace-block`, `append`, `sub`,
`drop`, `coord-events`, the anchors of 14b), so a rerun of the converter reproduces them and a Crystal change that loses their target stops the run. `<RIVAL>`
is the fixed name `SILVER` in every converted text. Details: [johto-story.md](johto-story.md) "Unified story patches" and the 14a content [johto-story-a.md](johto-story-a.md).

## Text

The text of a block is the official French one, **found by label** in pokecrystal-mobile-fra (its maps are structurally the same
files, 25 labels have no French counterpart there, all unused or Pokécom Center or phone: they keep Crystal's English, listed in
the converter's report). Two edits: Crystal's `<PLAY_G>` is the player's name (`<PLAYER>`), and `&`, which the charmap lacks, is
"et".

**Width.** Crystal draws its arrow on the border row; GX's text engine draws it in the last column of the bottom row, so a bottom
line before a button wait must fit 17 tiles (`check_text.py`). The French text often fills 18. A paragraph with such a line is
**re-wrapped** (`r1_text.py`): 444 paragraphs in 385 blocks; all other paragraphs keep the official breaks. A hyphen that ends a
line is taken as soft (the word is joined and wrapped again) unless its head is a French compound (`peut-` `être`); a word with an
inner hyphen too long for a line is cut after a hyphen. `check_text` also learned `{d:CONSTANT}` (three digits). Result: 224 files,
0 lines too wide.

## Names: one table

The converted maps keep Crystal's names. `r1_names.py` finds every identifier the sources use that nothing defines, and writes it
into `constants/johto_aliases.asm` behind `IF !DEF(name)`: a species is a Kanto species of the same type (until Lot 13a: it now defines the 94 real
ones, so only what GX still lacks gets a placeholder), a move is a Kanto move of the same type, a picture (until Lot 14s, now Crystal's own) is the nearest GX
sprite, a song is a GX song, an item is `POTION` (TMs and HMs too: spec Q8), the phone, Mail, Unown, decoration and contest
constants are small numbers, an unknown `VAR_*` is past `NUM_GX_VARS` (read 0, write ignored). When a real constant lands the
placeholder drops out and no map changes; rerun the converter to drop it from the file. The "is it defined" probe assembles `includes.asm` without
the alias file, so a constant the alias file used to define counts as defined once the real one exists. After 13a: 466 -> 354 aliases (the 68 species and 47 moves the maps use resolved to the real ids; the 4 new items are not
named by any map); Crystal's spellings `FARFETCH_D`, `MR__MIME`, `FAINT_ATTACK` alias GX's
`FARFETCHD`, `MR_MIME`, `FEINT_ATTACK`. What remains is placeholder: 15 items and the 35 machines (Lot 14i made 28 items real and mapped 13 to the closest GX item: [johto-items.md](johto-items.md)), the sprites, songs and sound effects, and the small constants.

## Events

926 names are referenced; 914 are allocated (`data/johto/event_allocation.json`, explicit values, append only; the 8 "until map
reload" events and the 12.3 ones keep theirs): bits 1 to 1,120 of the free ones, none named by GX, none in a reset window, none
the debug ROM's. `JohtoInitialEvents` is Crystal's `InitializeEventsScript` for the Johto names (105 events).

## Trainers

Since Lot 14t every Crystal class region 1 uses is a **class of its own** (`J_<name>`, ids `$32` and up, 53 classes) with Crystal's picture,
palette, official French name, prize money and AI row, and the 332 parties that scripts name are in a list per class
(`data/trainers/johto_parties.asm`, the 11.2 format plus `PARTY_MOVES_HI` for moves of 256 and above). `R1CLASS_<crystal>` is the class,
`R1PARTY_<crystal>_<id>` the party's position in its list, asserted by the build. The 12.4 mapping onto Kanto classes (and the party numbers
counted after Kanto's) is gone; the Kanto classes and parties are untouched. Everything is in [johto-trainers.md](johto-trainers.md).

## Wild Pokémon

77 maps (grass by period, water) in the 11.4 f format: Crystal's 7 grass slots (30, 30, 20, 10, 5, 4, 1 %) and 3 water slots (60, 30, 10 %,
`data/wild/probabilities.asm`; the first version of the converter had 70 / 20 / 10) become GX's 10 by giving each Crystal slot the GX slots
whose chances add up to its own (to within two 256ths). Lot 14w added the fishing groups, the tree sets and the Rock Smash set, and the
engine side: [johto-wild-engine.md](johto-wild-engine.md). Swarms, roaming Pokémon and the Contest are not converted.

## Sprites

**Lot 14s replaced the 12.4 stop-gap** ([johto-sprites.md](johto-sprites.md)). Every object names its own Crystal picture (`SPRITE_R1_<NAME>`, 83
pictures appended after GX's last id, the sheets lifted from pokecrystal's `gfx/sprites` and, for Pokemon, from GX's follower views), the
converter writes the 176 per-map lists, the sheet, palette and slot tables and the INCBINs (`r1_sprites.py`), and a loader hook loads them into
both VRAM banks. The 65 redraws and the outdoor sprite sets are gone (`r1_sprite_sets` no longer exists; the two debug maps keep pokered's loader
through list `$ff`). The map attributes' byte +3 is the list index; byte 0 bit 7 (`R1_FOLLOWER_PAL7`) is now set for the 17 maps with fruit trees.

## Deviations and findings

1. **What the real maps showed that the six debug maps could not** (all debug ROM only, each found by a test on real maps):
   Crystal's `GetCoordTileCollision` answers "wall" for **block id 0** whatever the tileset's table says (the border of most maps, the void
   inside some): `Crystal(block0_wall=True)` applies it in the T1 pipeline (the renumbering, the reference, the tests), without it the player
   walked out of a gate. The **door and warp tiles** of the 32 tilesets (`data/tilesets/johto_t1_warps.asm`, from the class bands: `DOOR` is a
   door tile, `LADDER`, `STAIRCASE`, `CAVE`, `WARP_PANEL`, `PIT` are warp tiles) feed `Region1DoorTileIDPointers` /
   `Region1WarpTileIDPointers`: until now only the T2 hand maps had lists, so no door of a T1 map fired. The **counter tiles** (the first three
   numbers of the `COUNTER` band) are in the tileset rows, or a nurse cannot be talked to over her counter. An NPC that starts off screen had no
   screen position when `CheckSpriteAvailability` read the tile under it, and a T1 map hid it for good: the position is computed first
   (`movement.asm`, one `call`). The scripted walk leaves out the cells a script's `changeblock` rewrites (the scripted layer).
2. **Engine fixes the 224 ids needed.** `RegionHeaderHook` doubled the id in 8 bits (ids past 127 read garbage headers);
   `LoadTilesetHeader` computed `tileset * 12` with one carry (Johto's tileset ids reach 55, so `* 12` passes 511). Both are fixed in
   the debug ROM only (the second under `IF DEF(_DEBUG)`: the release stays byte-identical).
3. **`GXRegion` no longer tells "no events block"**: the 12.2 T1 debug maps (Kanto-style headers) are replaced by converted maps, so
   every region-1 map has an events block and a stub of its own bank (`johto_map_header` takes the stub as an optional 4th
   argument; the two debug maps keep `Region1NoScript`).
4. **The 12.2 debug maps are gone**: New Bark Town, Elm's lab, the player's house (T2, 12.1's `b105*` content) and Routes 32-35,
   Azalea, Goldenrod (T1, no events) are converted maps now, the tests that named their old content were updated or retired.
5. **Trainer classes were placeholders until 14t** (above), **species and moves are real since 13a / 13c; items, songs, sprites are aliases** (above), **TMs and HMs are
   `POTION`**: 15 item balls and the Game Corner prizes are listed by the spec's Q8.
6. ~~Wild data has no engine yet~~ (Lot 14w built it: [johto-wild-engine.md](johto-wild-engine.md)); ~~sprite lists and slots have no loader~~ (Lot 14s: [johto-sprites.md](johto-sprites.md)).
7. **Debug event bits** (`EVENT_GXJ_*`, `EVENT_GXVM_*`) are excluded from the allocation; 12.3's debug aliases for five Crystal event
   names, their scenes and objects were renamed `GXVMT_*` (the 10.5c ported scripts keep working).
8. **Gateways**: the hub's doors lead to Routes 26 and 28 (the debug ROM), Route 26 and 28 lead back, Will's Room and Lance's Room
   name GX's Indigo lobby and Hall of Fame (Lot 16 places the doors); the scripts' `warp HALL_OF_FAME` is reported.

## What is not converted (the report)

**Since Lot 14v** ([script-vm.md](script-vm.md) "Lot 14v") the 242 uses of 91 kinds 12.4 stubbed are down to **12 stubbed uses of 4 kinds**, **6
unsupported lines** and **74 parked special uses of 48 kinds** (`tools/gx/tests/johto/b14v_stubs.py` prints the list per map and fails if a
Lot 14 map keeps a stub):

- stubbed (a no-op byte from `macros/scripts/johto_stubs.asm`): `stonetable` (7), `writecmdqueue` (2) and `cmdqueue` (2) in Ice Path B1F and the
  Blackthorn Gym 2F (the boulder and the stone tables: Lot 16), `credits` (1, Silver Cave). **No Lot 14 map has one.**
- unsupported (a comment): `warp` out of region 1 (3: the Hall of Fame, the S.S. Aqua, the Player's House 2F) and `setmapscene` into a map without scenes (3).
- parked (`special SPECIAL_PARKED`, the var is 0): the features GX has not got, listed in `PARKED_SPECIALS` of `r1_script.py` (the Bug-Catching Contest, the
  Game Corner games, the Unown puzzles, the Magnet Train, Kurt's Apricorns, the Move Tutor, the haircuts, Shuckle ... ). Phone, radio, mobile and Pokegear
  are parked by decision.

Real now (rules of the converter): `follow` / `stopfollow`, the menu headers, `trade`, `giveegg`, `elevator`, `pokepic`, `catchtutorial`, `checkpoke`,
`verbosegiveitemvar`, `_2dmenu`, and 11 `special`s. What the converter does differently:

- **Menus in French.** A menu header and its data (`db MENU_BACKUP_TILES` up to the last string) are replaced as a whole by the same block of
  pokecrystal-mobile-fra (`r1_source.menu_runs`, `FrenchText.with_menus`): the strings, the coordinates and the item counts are the official ones.
- **Crystal's real small constants.** `r1_names` takes the value of a Crystal constant (`HAVE_*`, `NPC_TRADE_*`, `MOVETUTOR_*`, `PHONE_*` ...) from
  pokecrystal's `constants/` before it numbers a placeholder (the placeholder `HAVE_LESS = 0` made every purchase fail: Crystal's `checkmoney` answers
  0 more, 1 exact, 2 less).
- **`setval SPECIES` is `setspecies SPECIES`**: a Johto species is 256 and above.
- **`elevfloor`** takes GX's warp number (the renumbering of 12.4 applied: Crystal's warp 4 of the Dept. Store 1F is 3 here), and the two exit warps of
  an elevator (`warp_event x, y, MAP, -1` in Crystal) are kept with a placeholder destination that `elevator` rewrites.
- **`next`** (a Pokemon Mail text macro) is data, not a command.

## Space

Measured with `tools/gx/bank_space.py pokered_debug.map` against the base (`e4c785dd`), 2 MB MBC3 unchanged (the layout of
[ezflash-goomba.md](ezflash-goomba.md) holds: nothing is added to the release ROM):

| | Base | 12.4 |
|---|---:|---:|
| Release ROM, ROM0 free | 572 B | 572 B (byte-identical, SHA-1 `3743fdb5...`) |
| Release ROM, floating ROMX free | 951,699 B | 951,699 B |
| Debug ROM, ROM0 free | 410 B | 410 B (no ROM0 code) |
| Debug ROM, floating ROMX free | 782,891 B | **520,877 B (508.7 KiB)** |

The converted maps are 229 sections and 262,963 B (the 224 maps 250 KB: structures 31 KB as the spec says, scripts and texts the rest; the
wild data, sprite lists and the two debug maps the remainder). Empty banks left in the debug ROM: 25 (`$61-$78`, `$7b`). `make check`:
`johto_budget` central margin 194.9 KiB (205 before the spec's +3.9 KiB and the converted scripts), worst case 76.3 KiB.

## Tests

`tools/gx/tests/johto/`: `b124_converter` (determinism and "the committed files are current", the counts, the warps, one map one bank,
the event allocation against GX's constants, the region tables, both ROMs build, the release holds no map, `check_text`, the report),
`b124_walk` (every cell of every map: the engine's collision against Crystal's class; a random walk on a sample: no crash, no
void), `b124_scripts` (the sign, the teacher's coord event and scene, the nurse, Elm's lab: official French text on screen).

The 12.1 to 12.3 tests that named the old debug maps were re-pointed (`region_tools.Region.enter_johto` goes through Route 26 and a script warp,
Elm's lab stands in for no map: `Region.LAB` is Elm's house, which has no scene and no fly warp). Retired: `b105b_region` and
`b105a_johto_render` (the T2 hand maps are gone). **Re-pointed at the integration (Lot 13 merge)**: `b122_connections` and `b122_render` run again on the converted
Route 32-35, Azalea and Goldenrod. `Region.set_arrival(map, x, y, warp, const)` rewrites the arrival cell in both copies the engine
has (the warp entry and the arrival table that follows the objects, 4 B a warp: block pointer, y, x; the first version patched only the
warp entry, which `LoadDestinationWarpPosition` does not read). Setup fixes: the 60 fps step press is 6 frames (3 sometimes only turned
the sprite), the render test stands south of a real sign (`SIGN_CELL`) and parks the NPCs for the lag-frame measurement (their per-frame
cost lags a 60 fps walk on any map: Kanto's Saffron City too). One finding stays: Goldenrod (14 coord and bg events) has 1-2 lag frames
in a 44-step walk, on two cells ((19, 19), (20, 19): the first frame of a step); the test allows 2 there and 0 on the other maps.
`b123_world`'s flaky STAY-facing checks were the ones lot11-int pinned (the STAY delay of the two turned objects): 17 runs, 12 of them at
once, no failure.
