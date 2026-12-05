# Johto sprites: lists, slots and the two VRAM banks (Lot 14s)

Every object of a Johto map shows its own Crystal picture. This replaces the 12.4 stop-gap (each outdoor map took the pokered sprite set
that held most of its pictures and 65 objects were drawn with another picture). Debug ROM only, like the rest of region 1: the release
ROM is byte-identical (`b124_converter` pins its SHA-1).

## Why pokered's sprite sets cannot do it

pokered loads an outdoor map's NPC pictures from a **set** of 9 walking and 2 still pictures, and an indoor map's from its own objects.
Johto's maps need up to 8 walking and 5 still pictures each, and **12 walking with their neighbours**: pokered never loads sprites at a
connection, so the NPCs across the edge must already be in VRAM when the player crosses. Appending sets to the table was tried in 12.4 and
does not fit (bank 5 has 34 bytes of room). So Johto has **lists** (a picture list per map) and **region-wide slots** (a picture always
sits in the same VRAM slot), loaded by one hook.

```mermaid
flowchart LR
    CONV["converter r1_sprites.py<br/>Crystal sheets, lists, slot colouring"] --> DATA["data/maps/johto/r1_sprite_lists.asm<br/>lists, sheets, palettes, slots, var defaults"]
    CONV --> GFX["gfx/sprites/johto/*.png (83 sheets)"]
    MAP["a map load (warp, CONTINUE, battle return)<br/>or a connection"] -->|"HOOK_R1_SPRITES<br/>top of InitMapSprites"| LD["Region1InitMapSprites"]
    DATA --> LD
    LD -->|"pictures of the list not in VRAM<br/>Region1VRAMCopy: STAT-safe, bank 0 or 1"| VRAM["VRAM bank 0 and bank 1<br/>$8000-$8fff"]
    LD -->|"per object: slot, palette, bank"| ST["sprite state 2:<br/>IMAGEBASEOFFSET, ATTR"]
    ST --> OAM["PrepareOAMData: tile base from the nybble<br/>ColorOverworldSprite: copies ATTR"]
```

## The pictures

83 pictures, ids `$53-$a5` (`SPRITE_R1_<NAME>`, `constants/johto_sprite_constants.asm`), appended after GX's last one (`$52`): a save keeps
picture ids, and Kanto's own pictures keep theirs. Even where GX has a sprite of the same name (30 of the 89 Crystal names) Johto uses
Crystal's drawing, so Johto looks like Crystal and Kanto like GX; the sheets that duplicate a GX name cost about 11 KB of ROM (the 83
sheets are 29 KB in the sections `R1 Sprite Sheets n`).

| Source | Pictures | How |
|---|---|---|
| Crystal `gfx/sprites/<name>.png` 16x96 | walking sprites | copied as it is: 12 tiles standing, 12 walking, the order pokered's loader expects |
| 16x48 or 16x32 "standing" sheets (Will, Karen, Nurse, Kurt outside, Sudowoodo ...) | | the walking half repeats the standing half |
| 4-tile still pictures (Boulder, Rock, Poke Ball, Fruit Tree, the legendary beasts, Slowpoke) | 9 | the first 16x16 frame |
| Pokemon pictures (Crystal draws the party icon) | 10 | GX's follower views (front, back, side with two frames) reordered into the 24 tiles. Ho-Oh and Lugia have no view yet: Crystal's own `bird` sheet |
| `SPRITE_DAY_CARE_MON_1/2` | | Crystal's MONSTER (the species-dependent picture is the Day Care's, Lot 16) |
| the player's room decorations (`CONSOLE`, `DOLL_1/2`, `BIG_DOLL`) | | a Poke Ball: their objects are hidden until a decoration is chosen (their picture is a variable sprite) |

Object palettes come from Crystal's `OverworldSprites` table (`Region1SpritePals`, `SPR_PAL_*` are in Crystal's order already); a Pokemon
picture has a hand-picked colour. An object whose own palette nibble is non-zero (`PAL_NPC_*`, 8-15) replaces it, as Crystal does.

## Lists and slots

`Region1SpriteLists`: per distinct list `db n, picture * n`, **176 lists**; a map's list is its own pictures plus its connected
neighbours' own (`header_v2.sprite_lists`), the index is byte +3 of `Region1MapAttributes`; `$ff` (the two debug maps) keeps pokered's
loader. Variable sprites contribute every picture they can take.

`Region1SpriteSlots[picture - FIRST_R1_SPRITE]`: one byte, bit 7 = VRAM bank, bits 0-3 = the **nybble** of the image index. The
converter colours the pictures greedily so two pictures of a list never share a slot (`colour_slots`): 14 walking and 5 still slots are
enough for the whole region.

| Bank | Walking nybbles | Still nybbles | VRAM |
|---|---|---|---|
| 0 | 1-9 (0 is the player) | `$a` `$b` | standing half `$8000 + n * $c0`, walking half `$8800 + n * $c0`; stills `$8780`, `$87c0` |
| 1 | 2-9 (tiles 0-23 are the follower's) | `$a` `$b` `$c` `$d` | tiles `$18` up; stills `$8780`, `$87c0` and, past the last walking half, `$8f80`, `$8fc0` |

Capacity 17 walking and 6 still. Bank 1 is free of the font: a text box overwrites only the walking half of bank 0.

## The engine

| Piece | Where | Notes |
|---|---|---|
| `HOOK_R1_SPRITES` (`$f6`, debug) | top of `InitMapSprites` (bank 5: 3 B, release 0 B) | carry = region 1 with a list: handled |
| `Region1InitMapSprites`, `Region1LoadPicture`, tables | `engine/overworld/johto_sprites.asm`, section `Region 1 Sprites` | the loader and the data share one bank, so every table is a plain load |
| `Region1VRAMCopy` | `home.asm`, section `Region 1 ROM0` (34 B) | copies `c` bytes from `a:hl` to VRAM bank `b`, writing only when STAT says VRAM is open, interrupts off (as `FarCopyToVRAMBank1`): works with the LCD on or off, so there is no `DisableLCD` at a connection |
| image index nybbles `$c`, `$d` | `PrepareOAMData` (debug branch) | tile bases `$f8`, `$fc` |
| OAM attribute | `ColorOverworldSprite` (debug) | an object with id >= `FIRST_R1_SPRITE` copies `SPRITESTATEDATA2_ATTR` (palette, bit 3 = bank 1) |
| `wSpriteSetID` | `FIRST_R1_SET_ID` (`$40`) + the list index | Kanto's set ids are below `$40`: coming from Kanto (or a menu, battle, `LoadMapData` which zeroes it) forces a full load |
| scratch | `wSpriteSet + 0..3` | pokered's own set array, unused in region 1; the HRAM temps of the old loader share a union with `hROMBankTemp` |

Three cases, one routine:
1. **Map load / return from a menu or battle** (`wSpriteSetID` below `$40`): every picture of the list is copied, then each object gets its slot
   (`SPRITESTATEDATA2_IMAGEBASEOFFSET = nybble + 1`, which `dec / swap` turns back into the nybble) and its attribute.
2. **Connection** (the old list's pictures are in VRAM): only the pictures the old list did not hold are copied; the objects of the new
   map always find theirs, because they are in the old list by construction. The copy runs with the screen on, interrupts off, a few
   scanlines per picture (a picture is 384 bytes, about 0.25 frame); the 12.2 tileset reload of Route 33/34 and Goldenrod is the only
   other place that costs frames at a connection.
3. **After a text box** (`wFontLoaded` set): the walking halves of bank 0 again; nothing else, bank 1 was never touched.

A variable sprite no script has set keeps its `$f0+` id until the loader replaces it by Crystal's initial picture
(`Region1VarSpriteDefaults`: Sudowoodo, the rival, the Rocket, a Poke Ball for the decorations).

## The follower and palette 6

GX gave object palette 6 to the follower; Crystal's fruit trees (palette `TREE`, 30 objects on 17 maps) need it. The converter flags
the 17 maps (`R1_FOLLOWER_PAL7`, bit 7 of attribute byte 0: any object whose picture has the tree palette) and `GXMapLoadedHook` copies
the flag to `BIT_FOLLOWER_PAL7` of `wFollowerFlags` (cleared in Kanto and on every other map). The follower's OAM attribute, its palette
load (`LoadFollowerPalette`) and the tint masks and fade rows of `color/time_of_day.asm` then use palette 7 instead of 6. Rock palette
7 is unused on those maps (measured by the 12.0 survey).

## Not done, and measured

- **HBlank DMA in the background** (the spec's plan for a connection's new neighbours): the copy blocks for about a quarter of a frame per
  picture with interrupts off, and only for pictures the old list did not hold. A real crossing copies a handful of pictures at most
  (the test counts them); that stays below the cost of the 12.2 tileset reload at Route 33/34 and Goldenrod.
- **Species-dependent pictures** (Day Care mons, the player's decorations, Ho-Oh and Lugia): placeholders as above, Lot 16.
- Kanto and the release ROM: untouched (`b124_converter` pins the release SHA-1).

## Story pictures

The story patches (`data/johto/story/`, Lots 14a and 14b) may need a picture Crystal's maps do not have: Jessie, James and Meowth of the
Slowpoke Well, Yellow of the Burned Tower and the Lighthouse. `r1_sprites.STORY_PICS` adds them to the map's list as `SPRITE_R1_JESSIE`, `_JAMES`, `_MEOWTH`, `_YELLOW` (ids after Crystal's 83), drawn
from GX's own sheets (`gfx/sprites/<name>.png`, 16x96); a patch names them with the `R1` prefix, like every converted object.

## The 60 fps lag frame (found and fixed in the 14w integration)

`b122_render` asserts 0 lag frames for the Route 32 walk at 60 fps. It used to flip with the sub-frame phase at which a map load ended
(a debug-only `nop` pair in `GXSetFieldTickFlag` hid it). Measured cause, with a hook profile of the stall: the first iteration of every
step is heavy (`UpdateSprites` about 40k cycles, the first `AdvancePlayerSprite` about 65k for the row / column redraw, 100-130k cycles
in all on Route 32 and Goldenrod, a frame is 140,448), so its `DelayFrame` call lands within one `DelayFrameHook` (about 10k cycles of
`PrepareOAMData`) of the VBlank. HAX's `DelayFrameHook` set `hVBlankOccurred` at its END, so a VBlank that arrived while the hook ran
cleared a flag that was not yet set, the hook then set it, and `DelayFrame` slept one whole extra frame (the VBlank "entered 72 cycles
late" was the hook's own tail). The flag is now set at the START of the hook, as pokered sets it before its `halt`, and `DelayFrame`
tests it before halting (home.asm, home/vblank.asm, same size): the VBlank of the hook is the frame waited for. Route 32, Route 33 and
Goldenrod now show 0 lag frames; Goldenrod's old allowance of 2 is gone. What stays: the heavy first iteration (100-130k of 140k cycles)
leaves a margin of 10-40k; a new per-step cost on a Johto map must be measured against it.

## Tests (`tools/gx/tests/johto/`)

`b14s_sprites`: VRAM read-back of both banks for 14 real maps (every picture of the list against its sheet in the ROM; every object's slot,
palette and bank), a real connection (only the missing pictures are copied), a text box (the font takes the walking halves of bank 0,
bank 1 and the standing halves stay; the close restores them), `ReloadMapSpriteTilePatterns`, the follower palette flag on tree maps and
back in Kanto. `b14s_contact`: the contact sheet of 12 maps (`~/Images/pokemon-gx-tests/johto-sprites/contact_sheet.png`).
`b124_converter` checks that no object names a Kanto picture.
