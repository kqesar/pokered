# Follower Pokémon

The lead party Pokémon walks one cell behind the player, like Pikachu in Yellow or
every Pokémon in HeartGold / SoulSilver. **Options → page 4 → POKéMON SUIVEUR:
OUI / NON** (`wOptions3` bit 1, ON by default: the bit means OFF).

## Behaviour

| Situation | Follower |
|-----------|----------|
| Walking (30 or 60 fps, running with B) | one cell behind, on the cell the player just left, moving with the player's step |
| Facing | the direction of its last step: its back view going up ([below](#back-view-b68)), else its icon, mirrored to the right after a horizontal step |
| Animation | the icon's second frame (its bounce) in the second half of each step; once a second while standing |
| A in front of it (turn with a short tap, as in Gen 1) | its cry, then a remark by its happiness (six tiers, "MEWTWO est / ravi de marcher / avec toi!" at 200-249; [happiness.md](happiness.md#tiers)) |
| Tall grass | its bottom half behind the grass, like the map sprites |
| Boot, door, warp, fly, teleport in the same map | on the player's cell (hidden), behind the player after the first step |
| Walking into a connected map | behind the player right away, with its back view if the player walked up |
| Ledge jump | hidden during the jump, behind after the next step |
| Bike, Surf, fishing | hidden (still tracked: it is behind when the player gets off) |
| Text box or START menu over it | hidden, as the map sprites |
| Lead fainted, empty party, option OFF | hidden |
| New lead (party reordered, a mon received) | its icon and colors at the next overworld iteration |
| Shiny lead | its shiny colors |
| Battles, menus | back at its cell afterwards |

## Why not Yellow's engine

Pokémon Yellow's Pikachu is map sprite 15. Its engine (pret/pokeyellow
`engine/pikachu/`, about 4 200 lines) touches around 100 places: spawn state per
warp type, collisions with the player, scripted scenes that hide or move it,
Pokémon Centers, the surfing Pikachu. Yellow's maps were also edited so that slot 15
is always free. Porting it to the Red base would mean auditing every map's sprite
count and every cutscene.

GX draws the follower itself instead. It is not a map object, so:

- no sprite slot, no VRAM sprite-set slot, no map edit;
- no collision code: it stands on the cell the player just left, which is walkable
  by definition (the player can walk back through it: they swap places);
- scripts never see it: cutscenes that move the player keep working, the follower
  just keeps following.

The price: it cannot block or push anything, and it does not use NPC-style
4-direction sprites (see Limits).

## Mechanism

```mermaid
flowchart TD
    subgraph Main["OverworldLoop iteration (main context, wram bank 1)"]
        T[FollowerOverworldTick] --> I{lead species<br>!= wFollowerTilesSpecies?}
        I -->|yes| L["GetMonIconPointer → FarCopyToVRAMBank1<br>(ROM0, 128 bytes, HBlank / VBlank)"]
        L --> P["StoreFollowerPaletteID (PAL_*), shiny flag<br>set PALETTE_DIRTY"]
        I -->|no| D
        P --> D{PALETTE_DIRTY?}
        D -->|yes, GBC colors| C["LoadFollowerPalette (bank 2C):<br>PAL_* + FollowerPalettes (normal or shiny)"]
    end
    subgraph Frame["Every DelayFrame (PrepareOAMData, after the map sprites)"]
        O[FollowerOAM] --> TR["FollowerTrack<br>(walk counter 0 → n: a step starts;<br>n → 0: it arrives)"]
        TR --> H{FollowerHidden?<br>option, HP, bike/surf, jump,<br>on the player, palette dirty}
        H -->|drawn| S["FollowerScreenPosition<br>player + offset·16 + (its step − player step)·pixels walked"]
        S --> X{FollowerUnderTextBox?<br>tile ≥ MAP_TILESET_SIZE}
        X -->|no| W["FollowerWriteOAM: 4 entries<br>VRAM bank 1, palette 6, mirror, grass priority"]
    end
    LO["LoadOverworldSpritePalettes<br>(map load, menus)"] -->|writes palette 6 again| C2[LoadFollowerPalette]
```

### Tracking

The player's map coordinates change at the end of each step, when `wWalkCounter`
reaches 0. `FollowerTrack` runs every frame and compares the walk counter with the
value it saw last frame:

- **0 → n**: the player starts a step from (`wYCoord`, `wXCoord`). The follower's step
  is the vector from its cell to that cell (zero if it is on the player). The
  player's step vector is stored too (high nibble of `wFollowerSteps`).
- **n → 0**: the step is over; the follower's cell += its step.
- More than one cell away (a teleport in the same map): back on the player.
- Map changed (`wFollowerMap`): if the player stands on the edge it walked through
  (a step up ends on the bottom row of the map above, etc.), the follower is placed
  one cell behind, against the player's last step, which is still the previous map's
  side (Y = -1 when walking down into a map); otherwise (door, warp, fly) it goes on
  the player.

The screen position needs no state of its own: the player's sprite is fixed at
($3C, $40), so the follower is at the player's position + (its cell − the player's
cell) × 16 + (its step − the player's step) × pixels walked. Pixels walked come from
the walk counter (2 px per count at 30 fps, 1 at 60), so the follower follows the
camera at both rates, on the bike and with B.

### Graphics

- **Tiles**: the lead's GX party icon (16×16, two frames, 8 tiles) is copied to tiles
  0-7 of **VRAM bank 1**, and its back view to tiles 8-15 (see [Back view](#back-view-b68)), which the game never uses for tile data (pokered-gbc only
  uses bank 1 for background attributes). OAM attribute bit 3 selects that bank, so
  the follower never competes with the map sprites' tiles. The copy runs with
  interrupts off, one byte per HBlank / VBlank check, because the interrupt wrapper
  does not save `rVBK` (a VBlank handler running with bank 1 mapped would write the
  background map into the attribute map). It is a ROM0 routine: the icon's bank must
  be mapped while copying.
- **Colors**: object palette 6, the overworld "tree" palette, which no map sprite uses
  (`SpritePaletteAssignments` never names `SPR_PAL_TREE`). Colours 0 (transparent) and 3
  (the black outline) are the species' `PAL_*` ones (`DeterminePaletteID`, as in battle);
  colours 1 and 2, the icon's light and dark shades, come from `FollowerPalettes` (B6.9,
  [below](#colours-b69)), the shiny pair of the table for a shiny lead. That is done by
  `LoadFollowerPalette` alone, in bank $2C, from `wFollowerTilesSpecies` and
  `wFollowerFlags` (wram0): the old shiny detour (a predef, wram bank 1, the follower hidden
  for one iteration) is gone.
  `LoadOverworldSpritePalettes`, which reloads all 8 object palettes after a map load
  or a menu, writes palette 6 again right away (no frame with wrong colors). With the RED /
  YELLOW color styles, every sprite uses the classic palette and so does the follower.
  At morning and night the palette is tinted like every object palette, when the palette
  buffers are built: the follower's data is never rewritten (see Colors in
  [day-night.md](day-night.md)).
- **OAM**: 4 entries after the map sprites, in `PrepareOAMData`'s order, so the map
  sprites and the player are drawn in front of it when they overlap. Only when at
  least 4 entries are free, and never in the last 4 (the ledge shadow and the fishing
  rod use them).

### State

| Bytes | Where | Content |
|-------|-------|---------|
| `wFollowerY`, `wFollowerX`, `wFollowerSteps`, `wFollowerLastWalkCounter`, `wFollowerFlags`, `wFollowerTilesSpecies`, `wFollowerPalette` | section "Follower State", the 7 free bytes before `$c100` (wram0) | tracking, flags (`BIT_FOLLOWER_RIGHT`, `_SHINY`, `_PALETTE_DIRTY`, `_UP`), loaded icon, PAL_*. In wram0 so that the palette code can read them with wram bank 2 mapped. |
| `wFollowerMap` | section "Follower Map", free bytes under the stack | the map the coordinates refer to |
| `wOptions3` bit 1 | saved | `BIT_FOLLOWER_OFF` |

None of it is saved except the option: after loading a game the follower starts on
the player.

## Colours (B6.9)

**The problem.** An icon is 4 shades (white = transparent, light, dark, black) that took
colours 1-2 of the species' battle palette. But the icons come from two sources (Polished
Crystal's, and reductions of the Gen 3 ones by luminance), so which shade is the body and
which the detail varies per species, and a battle palette is built for the battle sprite:
the Bulbasaur icon's body is its *dark* shade, which `PAL_BULBASAUR` makes red.

**The table.** `data/pokemon/follower_palettes.asm`, in bank $2C next to the code,
8 bytes per **internal species index** (1 .. `NUM_POKEMON_INDEXES`, 196 entries; the 3
non-species ones hold the `PAL_MEWMON` colours): light, dark, shiny light, shiny dark, as 15-bit
colours. An internal index, not a Pokédex number, because the code that reads it has
`wFollowerTilesSpecies` and runs with any wram bank mapped (no `IndexToPokedex` predef).
`LoadIconColors` / `LoadIconColorsShiny` (`color/sprites.asm`) write the pair into colours
1-2 of an object palette; they do nothing for an egg, for an index with no entry, or in the
RED / YELLOW styles. They serve two callers:

- the follower: `LoadFollowerPalette` (palette 6);
- the party menu icons: `SetPal_PartyMenu` loads palette N for party mon N with
  `LoadSGBPalette_Sprite`, then calls `LoadIconColors` for it (no shiny there, as before; an
  egg keeps `PAL_EGG`).

**The generator.** `tools/gx/gen_follower_palettes.py --upstream DIR` writes the table. Like
`follower_backs.py` (same upstream clone and commit, see [Back view](#back-view-b68)), it
stretches the front frame of the species' `overworld.png` onto the icon's bounding box and
looks, for each icon shade, at the source pixels under it: the colour is the weighted mean of
the dominant colour family there (palette entries within 70 of the heaviest, outline
colours darker than a luminance of 55 ignored), and the shiny colour is the mean of the same
pixels in `overworld_shiny.pal`. Then:

- a body colour darker than a luminance of 75 is scaled up (it would vanish on the black outline);
- when both shades are the same colour (closer than 40), the dark one is shaded to 74 % so
  the sprite keeps two tones;
- `OVERRIDES` fixes what the alignment gets wrong, by palette index of the source sprite (the
  shiny colour follows for free) or by an RGB: 20 species (Bulbasaur, whose light shade
  caught the red of the eyes, and Caterpie, Magikarp, Cubone, Scyther, Blastoise, Mr. Mime,
  Parasect, Umbreon, Slowking, Krabby, Snorlax, Bagon, Goldeen, Rhyperior, Gloom, Vileplume,
  Dratini, Smoochum, Butterfree).

`--sheet FILE` (all species: the source sprite, then old icon, old back view, new icon, new
back view, ×4 on the grass colour), `--shiny-sheet`, `--night-sheet` (a rough night filter),
`--only a,b` and `--coverage` make the review sheets: `b69_colours_sheet.png`,
`b69_shiny_sheet.png`, `b69_night_sheet.png` in `~/Images/pokemon-gx-tests/follower/`.

**For the next step (all four directions from the upstream art).** One palette serves every
frame of a species, so a reducer should map each source pixel to the nearest of the table's
colours (light, dark, black), not by luminance: the icon's light shade is not always the
brighter colour. `follower_backs.py` already holds the pieces: `source_frames` returns the 6
frames of the sheet, `FRAME_DOWN` / `FRAME_UP` / `FRAME_LEFT` (0, 2, 4; two frames each,
left mirrored for right) and `auto_view(upstream, name, first)` reduces any of them with the
centroids learned from the icon. `gen_follower_palettes.py --coverage` lists the species whose
two colours miss most of the 6 frames (Rhyperior, Venusaur, Aerodactyl, Porygon2, Ivysaur at
about half): those will look flatter in the side and front views, and are the first
candidates for a hand-chosen pair.

## Back view (B6.8)

Going up, the follower turns its back, as Pikachu does in Yellow. Only that direction
has its own picture: the other three keep the icon (front view going down, the icon on
the left, mirrored on the right).

```mermaid
flowchart LR
    ST["FollowerTrack: the follower starts a step<br>vector (dy, dx) to the player's cell"] -->|dx != 0| H["clear UP<br>RIGHT = (dx > 0)"]
    ST -->|dy = -1| U["set UP"]
    ST -->|dy = +1| D["clear UP"]
    CN["map connection:<br>the player's last step"] -->|up| U
    CN -->|else| D
    U --> W["FollowerWriteOAM<br>tiles 8-15, unmirrored"]
    H --> W2["tiles 0-7, mirrored if RIGHT"]
    D --> W2
```

**Direction.** `BIT_FOLLOWER_UP` of `wFollowerFlags` is set when the follower's own step
goes up and cleared by any other step: the follower turns when *it* moves, not when the
player does (the player turning right with the follower below makes it walk up once more
before it faces right). It is kept while the follower stands. After a map connection, the
follower starts behind the player, so the bit comes from the player's last step (up: set,
else cleared). After a warp it keeps its direction until its first step.

**Display.** `FollowerWriteOAM` draws tiles 8-11 (frame 1) or 12-15 (frame 2) with no
mirroring when the bit is set; the frame, the palette (6), the grass priority and the
text-box test are the same as for the icon.

**Loading.** `FollowerLoadIcon` copies the icon to tiles 0-7 and the back view to tiles
8-15 (`FarCopyToVRAMBank1`, 128 bytes each) before `wFollowerTilesSpecies` is updated.
`FollowerBackPointers` (`data/pokemon/follower_back_pointers.asm`, 3 bytes per species in
Pokédex order, generated) points to the species' back view, **or to its icon** when it has
none, so there is no special case in the engine: a species without a back view just shows
its icon unmirrored going up. The egg has no view of its own (its icon again) and never
follows. `GetMonIconPointer` and `GetFollowerBackPointer` share one lookup
(`GetMonPointer`).

**ROM.** The views are `INCBIN`s of `gfx/follower_backs/<name>.2bpp` (128 bytes per
species) in the sections `"Follower Backs 1"` to `"Follower Backs 4"` (64 views each, 8 KiB),
pinned to banks `$40-$41` in `layout.link`: the new half of the 2 MB ROM, so the views
never take room from the first megabyte. The four sections exist from the start (empty
ones too: `rgblink` refuses a pinned section that does not exist). 193 species would take
about 24 KiB. The engine costs 0 bytes of ROM0, the pointer table and the code 631 bytes
of floating ROMX.

### Graphics

`tools/gx/follower_backs.py` makes `gfx/follower_backs/<name>.png` (16×32: 2 frames,
4 shades, like `gfx/icons/mon/`; the Makefile turns them into `.2bpp`) and the two
generated assembly files. Frame 2 is frame 1 one pixel higher (the hop), so the top row
stays empty, as for the icons.

- **Source**: the back-facing frames of `graphics/pokemon/<name>/overworld.png` in
  [rh-hideout/pokeemerald-expansion](https://github.com/rh-hideout/pokeemerald-expansion)
  (6 frames of 32×32: down, up and left, 2 frames each; palette index 0 is the
  transparent colour). Commit `f878591dfb6ae73b1da1eee27115a0461a5c8ffa` (2026-11-29,
  version 1.17.2 by its README). The upstream checkout is not in this repository: a
  shallow, sparse clone of `graphics/pokemon/*/overworld.png` is enough
  (`git clone --depth 1 --filter=blob:none --sparse`, then `git sparse-checkout set --no-cone
  '/graphics/pokemon/*/overworld.png'`), given to the script with `--upstream` or
  `$POKEEMERALD_EXPANSION`.
- **Consistency with the icon**: the palette of a species is shared with its icon (light /
  dark / black), but which shade an icon gives to which body part varies (the Bulbasaur
  icon's body is the *dark* shade, which `PAL_BULBASAUR` makes red). So the script learns it
  from the icon: the front frame is stretched onto the icon's bounding box and the mean
  source colour under each icon shade becomes that shade's centroid; each pixel of the back
  frame takes the nearest centroid (black when much darker than the dark one).
- **Size**: the sprite is scaled uniformly to the icon's height (up to the full 16 columns)
  and bottom centred; a pixel is opaque when the source covers half of it; the silhouette's
  edge is black, the outline every icon has.
- **Hand retouching**: a species listed in `RETOUCH` uses its own 16×16 grid (frame 1, as in
  `hoenn_icons.py`; the script makes frame 2): 14 species so far, where the automatic view
  lost the feature that identifies the species (Bulbasaur's and Ivysaur's bulb and bud, Pidgey,
  Spearow and Fearow's wings and tail, Dodrio's three heads, Lapras's shell, Steelix's segments, Jigglypuff's ears, Mew's tail, Caterpie, Persian,
  Geodude's fists, Primeape). The retouched view is kept only where it is clearly better.
  `~/Images/pokemon-gx-tests/follower/b68_retouch_sheet.png` shows auto, retouched and icon.
- **Review**: `--sheet FILE` makes the sheet for the batch: per species, the source back
  frame, back frame 1, back frame 2, the source front reduced the same way, and the icon,
  ×4 on the grass colour (`~/Images/pokemon-gx-tests/follower/b68_batch1_sheet.png`, `b68_batch2_sheet.png`). A back
  view that is unreadable or inconsistent with its icon is redone before the next batch.

### Batches

| Batch | Species | State |
|-------|---------|-------|
| 1 (37) | the three starter lines, Pikachu, Raichu, Eevee, Vaporeon, Jolteon, Flareon, the Pidgey, Rattata, Caterpie, Weedle and both Nidoran lines, Clefairy, Jigglypuff, Snorlax, Mew, Mewtwo | done |
| 2 (50) | Spearow to Slowbro in Pokédex order: Spearow, Fearow, Ekans, Arbok, Sandshrew, Sandslash, Clefable, Vulpix, Ninetales, Wigglytuff, Zubat, Golbat, Oddish, Gloom, Vileplume, Paras, Parasect, Venonat, Venomoth, Diglett, Dugtrio, Meowth, Persian, Psyduck, Golduck, Mankey, Primeape, Growlithe, Arcanine, the Poliwag, Abra, Machop and Bellsprout lines, Tentacool, Tentacruel, Geodude, Graveler, Golem, Ponyta, Rapidash, Slowpoke, Slowbro | done |
| 3 (50) | Magnemite to Gyarados in Pokédex order (Magnemite, Magneton, Farfetch'd, Doduo, Dodrio, Seel, Dewgong, Grimer, Muk, Shellder, Cloyster, the Gastly line, Onix, Drowzee, Hypno, Krabby, Kingler, Voltorb, Electrode, Exeggcute, Exeggutor, Cubone, Marowak, Hitmonlee, Hitmonchan, Lickitung, Koffing, Weezing, Rhyhorn, Rhydon, Chansey, Tangela, Kangaskhan, Horsea, Seadra, Goldeen, Seaking, Staryu, Starmie, Mr. Mime, Scyther, Jynx, Electabuzz, Magmar, Pinsir, Tauros, Magikarp, Gyarados) | done |
| 4 (56) | the other 56: Lapras, Ditto, Porygon, the fossils, Aerodactyl, the three birds, the Dratini line, Steelix, the baby Pokémon (Pichu, Cleffa, Igglybuff, Tyrogue, Smoochum, Elekid, Magby, Mime Jr., Happiny, Munchlax), Crobat, Bellossom, Politoed, Espeon, Umbreon, Slowking, Scizor, Kingdra, Porygon2, Hitmontop, Blissey, the Larvitar, Aron and Bagon lines, Magnezone, Lickilicky, Rhyperior, Tangrowth, Electivire, Magmortar, Leafeon, Glaceon, Porygon-Z, Sylveon, Annihilape | done |

Every species has an `overworld.png` upstream (Kadabra's has 8 frames instead of 6: the extra
pair comes after the six, the script reads the first six; Steelix's frames are 64x64). Adding a batch: append the names to `BACKS` in `follower_backs.py`, run it with `--sheet`,
review, retouch, rebuild. Nothing else changes (the tables and sections are generated).

### Credits

The back views are reductions of pokeemerald-expansion's overworld sprites. Its README asks
projects that use it to credit RHH (Rom Hacking Hideout) and, optionally, the version:
"Based off RHH's pokeemerald-expansion 1.17.2". The repository has no licence file at
that commit (checked with `git ls-tree`), and its `CREDITS.md` lists the contributors. The
credit is in the README's Credits section.

## Limits

- **Icons, not overworld sprites.** The follower is the party menu icon, mirrored for
  right, 2 frames; only going up it shows a back view (below), and only for the species
  that have one. Real 4-direction walking sprites for 193 species would be 193 sprite
  sheets to draw (HGSS-style) and a VRAM slot each.
- No jump animation over ledges: it reappears behind after the next step.
- During a scripted scene it keeps following the player; an NPC walking to the player
  may cross it.
- It flashes with the other palettes 4-7 sprites during the Cut animation (OBP1).
- Turning towards it needs the Gen 1 short tap (holding the direction walks into it
  and swaps places).

## Tests

`tools/gx/tests/follower/b45_follower.py` (video): hidden on the player at boot,
icon and species colors loaded; one cell behind along a path (4 OAM entries, VRAM
bank 1, palette 6); facing and mirroring after walking right / left; its relative
position frame by frame during a perpendicular step (2 px every other frame at 30 fps,
1 px every frame at 60); turning with a short tap, A: cry and text; hidden under the
START menu, on the bike (still tracked), when the lead faints, with the option OFF;
options page 4 rows and cursor; the front tiles when no step went up (B6.8); a new lead (Pikachu: icon and colors), a shiny lead
(shiny colors, all 4 colours); after a door (on the player, then behind); into a connected map
(behind right away); tall grass (bottom entries behind it); a ledge jump (hidden,
then behind); after a battle (same cell, colors back).

`tools/gx/tests/follower/b69_follower_colours.py`: the ROM table byte for byte; every
species (193, normal and shiny): palette 6 = the `PAL_*` transparent colour, the table's two
colours, the `PAL_*` black; the shiny colours differ from the normal ones; Bulbasaur, Caterpie,
Squirtle, Ivysaur, Pidgey and Pikachu have the colours the players know; day, morning and
night (the filter on the species' colours, on screen), shiny at night; the RED and YELLOW
styles keep the classic palette; palette 6 again after the bag, the party menu, OPTION, a
battle, a fly and a new lead; the party menu icons (slot N = party mon N, an egg keeps
`PAL_EGG`).

`tools/gx/tests/follower/b68_back_view.py` (video, and the clip `b68_walk.gif`): the ROM
table for the 193 species (back view or icon, byte for byte) and the files of
`gfx/follower_backs/`; VRAM bank 1 tiles 0-7 and 8-15 for species with and without a back
view and for an egg; going up after walking right (back tiles 8-11 / 12-15 in order, no
mirroring, palette 6), then right, down and left (the follower's own step decides:
front tiles, mirrored after a step to the right); 70 frames standing (direction kept, both
frames shown); per frame at 30 and 60 fps (frame 1 in the first half of the step, frame 2
in the second); a species without a back view (its icon going up: skipped since batch 4, every species has one); tall grass (bottom
entries behind it); the map connection with the follower placed on the player, so that only
the connection code can set (up) or clear (down) the bit.
