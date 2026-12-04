# Follower Pokémon

The lead party Pokémon walks one cell behind the player, like Pikachu in Yellow or
every Pokémon in HeartGold / SoulSilver. **Options → page 4 → POKéMON SUIVEUR:
OUI / NON** (`wOptions3` bit 1, ON by default: the bit means OFF).

## Behaviour

| Situation | Follower |
|-----------|----------|
| Walking (30 or 60 fps, running with B) | one cell behind, on the cell the player just left, moving with the player's step |
| Facing | the direction of its own last step, with a picture per direction ([views](#views-b68-b68b)): front going down, back going up, side going left, the side mirrored going right; kept while it stands, after menus, battles and warps |
| Animation | the view's second frame in the second half of each step; once a second while standing |
| A in front of it (turn with a short tap, as in Gen 1) | its cry, then a remark by its happiness (six tiers, "MEWTWO est / ravi de marcher / avec toi!" at 200-249; [happiness.md](happiness.md#tiers)) |
| Tall grass | its bottom half behind the grass, like the map sprites |
| Boot, door, warp, fly, teleport in the same map | on the player's cell (hidden), behind the player after the first step |
| Walking into a connected map | behind the player right away, facing the way the player walked |
| Ledge jump | hidden during the jump, behind after the next step |
| Bike, Surf, fishing | hidden (still tracked: it is behind when the player gets off) |
| Text box or START menu over it | hidden, as the map sprites |
| Lead fainted, empty party, option OFF | hidden |
| New lead (party reordered, a mon received) | its views and colors at the next overworld iteration |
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

The price: it cannot block or push anything, and its pictures come from a table of
reduced overworld art, not from NPC-style sprite sets (see Limits).

## Mechanism

```mermaid
flowchart TD
    subgraph Main["OverworldLoop iteration (main context, wram bank 1)"]
        T[FollowerOverworldTick] --> I{lead species<br>!= wFollowerTilesSpecies?}
        I -->|yes| L["GetFollowerViewPointer → FarCopyToVRAMBank1 ×3<br>(ROM0, 128 bytes each, HBlank / VBlank)"]
        L --> P["StoreFollowerPaletteID (PAL_*), shiny flag<br>set PALETTE_DIRTY"]
        I -->|no| D
        P --> D{PALETTE_DIRTY?}
        D -->|yes, GBC colors| C["LoadFollowerPalette (bank 2C):<br>PAL_* + FollowerPalettes (normal or shiny)"]
    end
    subgraph Frame["Every DelayFrame (PrepareOAMData, after the map sprites)"]
        O[FollowerOAM] --> TR["FollowerTrack<br>(walk counter 0 → n: a step starts, sets its direction;<br>n → 0: it arrives)"]
        TR --> H{FollowerHidden?<br>option, HP, bike/surf, jump,<br>on the player, palette dirty}
        H -->|drawn| S["FollowerScreenPosition<br>player + offset·16 + (its step − player step)·pixels walked"]
        S --> X{FollowerUnderTextBox?<br>tile ≥ MAP_TILESET_SIZE}
        X -->|no| W["FollowerWriteOAM: 4 entries<br>view tiles, VRAM bank 1, palette 6, mirror, grass priority"]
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

- **Tiles**: the lead's three views (16×16, two frames each, 8 tiles per view) are copied
  to tiles 0-23 of **VRAM bank 1** (front 0-7, back 8-15, side 16-23; see [Views](#views-b68-b68b)),
  which the game never uses for tile data (pokered-gbc only
  uses bank 1 for background attributes). OAM attribute bit 3 selects that bank, so
  the follower never competes with the map sprites' tiles, and the party menu icons, which
  are in bank 0, do not depend on it. The copy runs with
  interrupts off, one byte per HBlank / VBlank check, because the interrupt wrapper
  does not save `rVBK` (a VBlank handler running with bank 1 mapped would write the
  background map into the attribute map). It is a ROM0 routine: the views' bank must
  be mapped while copying.
- **Colors**: object palette 6, the overworld "tree" palette, which no map sprite uses
  (`SpritePaletteAssignments` never names `SPR_PAL_TREE`). Colours 0 (transparent) and 3
  (the black outline) are those of the base palette `PAL_MON` (`DeterminePaletteID`; before 11.3 each species' `PAL_*`, which had the same white and black);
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
| `wFollowerY`, `wFollowerX`, `wFollowerSteps`, `wFollowerLastWalkCounter`, `wFollowerFlags`, `wFollowerTilesSpecies`, `wFollowerPalette` | section "Follower State", the 7 free bytes before `$c100` (wram0) | tracking, flags (`BIT_FOLLOWER_RIGHT`, `_SHINY`, `_PALETTE_DIRTY`, `_UP`, `_SIDE`), loaded views, PAL_*. In wram0 so that the palette code can read them with wram bank 2 mapped. |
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
`follower_views.py` (same upstream clone and commit, see [Views](#views-b68-b68b)), it
stretches the front frame of the species' `overworld.png` onto the icon's bounding box and
looks, for each icon shade, at the source pixels under it: the colour is the weighted mean of
the dominant colour family there (palette entries within 70 of the heaviest, outline
colours darker than a luminance of 55 ignored), and the shiny colour is the mean of the same
pixels in `overworld_shiny.pal`. Then:

- a body colour darker than a luminance of 75 is scaled up (it would vanish on the black outline);
- when both shades are the same colour (closer than 40), the dark one is shaded to 74 % so
  the sprite keeps two tones;
- **a shiny that must show** (`distinct_shiny`): the sampled shiny pair is often the same as the
  normal one, because the sampled pixels are a part whose colour does not change in the shiny
  (Mewtwo's body; its tail is what turns green) or the dark shade collapses to the outline. When the
  gap between the two pairs (sum of |dRGB| over the 4 colours, in 0-31 units) is under `SHINY_GAP`
  (7), the shiny *dark* shade becomes the shiny colour of the overworld palette entry that changes
  most between `overworld_normal.pal` and `overworld_shiny.pal` (near-blacks excluded), and only if
  that widens the gap. The normal colours never change. 27 species were concerned (Rhydon, Scyther,
  Hitmonchan, Igglybuff, Seel, Diglett, Venonat, Omanyte, Omastar, Flareon, Jolteon, Paras, Blissey,
  Primeape, Dugtrio, Mewtwo, Aron, Lairon, Clefable, Happiny, Magnemite, Rhyperior, Charmander,
  Electivire, Magmortar, Leafeon, Glaceon): all have a different shiny in the games, so none needs
  to be whitelisted. `SHINY_OVERRIDES` hand-sets the shiny colours where the pick was ugly or too
  weak: Blissey (the pick was a flat grey, now magenta), Paras and Charmander (gold and yellow-orange;
  the sampled change was a slightly redder or lighter orange), and, with *both* shades set, the species
  that stayed too close to the normal one at 1x size (Mewtwo, Flareon, Jolteon, Primeape, Magnemite,
  Seel, Glaceon, Clefable, Happiny, Leafeon), from the colours of GX's battle shiny so that follower and
  battle agree (Mewtwo pale green, Jolteon lime, Flareon burnt orange, Magnemite dull gold, Seel pale
  pink, Glaceon and Happiny lavender; Primeape golden brown and olive). The battle shiny palettes
  (the shiny pairs, now in `mon_colors.asm`) were not used: they colour the battle sprite's two middle colours, which are not
  the icon's two shades, so they would need the same per-species alignment.
- `OVERRIDES` fixes what the alignment gets wrong, by palette index of the source sprite (the
  shiny colour follows for free) or by an RGB: 20 species (Bulbasaur, whose light shade
  caught the red of the eyes, and Caterpie, Magikarp, Cubone, Scyther, Blastoise, Mr. Mime,
  Parasect, Umbreon, Slowking, Krabby, Snorlax, Bagon, Goldeen, Rhyperior, Gloom, Vileplume,
  Dratini, Smoochum, Butterfree).

`--sheet FILE` (all species: the source sprite, then old icon, old back view, new icon, new
back view, ×4 on the grass colour), `--shiny-sheet`, `--night-sheet` (a rough night filter),
`--only a,b` and `--coverage` make the review sheets: `b69_colours_sheet.png`,
`b69_shiny_sheet.png`, `b69_night_sheet.png` in `~/Images/pokemon-gx-tests/follower/`
(`--night-shiny-sheet` is the shiny colours under the night filter).

**Used by the views (B6.8b).** One palette serves every frame of a species, so the view
reducer maps each source pixel to the nearest of the table's colours (light, dark, black), not
by luminance: the icon's light shade is not always the brighter colour. `follower_views.py`
reads the table (`table_colors`). `gen_follower_palettes.py --coverage` lists the species
whose two colours miss most of the 6 frames (Rhyperior, Venusaur, Aerodactyl, Porygon2, Ivysaur
at about half): they look flatter in the side and front views and are the first candidates for
a hand retouch (see below).

## Views (B6.8, B6.8b)

The follower has a picture per direction, as Pikachu in Yellow: its front going down, its back going
up, its side going left, mirrored going right. Party menu icons are not involved: they keep
their own tiles and the [colour table](#colours-b69).

```mermaid
flowchart LR
    ST["FollowerTrack: the follower starts a step<br>vector (dy, dx) to the player's cell"] -->|dx != 0| H["clear UP, set SIDE<br>RIGHT = (dx > 0)"]
    ST -->|dy = -1| U["set UP, clear SIDE"]
    ST -->|dy = +1| D["clear UP and SIDE"]
    CN["map connection:<br>the player's last step"] -->|same rules| ST2["UP / SIDE / RIGHT<br>from that step"]
    U --> W["FollowerWriteOAM<br>tiles 8-15, unmirrored"]
    H --> W2["tiles 16-23<br>X flip if RIGHT"]
    D --> W3["tiles 0-7, unmirrored"]
```

**Direction.** `wFollowerFlags` holds it in `BIT_FOLLOWER_UP` (back), `BIT_FOLLOWER_SIDE`
(side) and `BIT_FOLLOWER_RIGHT` (with SIDE: mirrored); neither UP nor SIDE is the front. Each
step the follower starts sets them from its own step vector: the follower turns when *it* moves,
not when the player does (the player turning right with the follower below makes it walk up once
more before it faces right). Standing, menus, battles and warps keep them (after a warp it keeps its
direction until its first step). After a map connection the follower starts behind the player, so the
flags come from the player's last step (up, down, left or right). The player's step is the
follower's own step in the same direction, so a connection gives what the next step would have.

**Display.** `FollowerWriteOAM` takes the frame (first half of the step: frame 1; second half, or
one second out of two standing: frame 2), then the view: `set 3` of the first tile for the back
(8 / 12), `set 4` for the side (16 / 20), nothing for the front (0 / 4). Only the side is mirrored,
and only to the right: OAM X flip, with the columns swapped (tile of entry *i* = first tile xor *i*).
The palette (6), the grass priority and the text-box test are the same for every view.

**VRAM bank 1.**

| Tiles | Content |
|-------|---------|
| 0-3 / 4-7 | front, frame 1 / frame 2 |
| 8-11 / 12-15 | back |
| 16-19 / 20-23 | side, facing left |

Bank 1 holds nothing else in the object tile area (`$8000-$87FF`); the other users of
`rVBK` are the background attribute map (`color/refreshmaps.asm`, `color.asm`, `ssanne.asm`)
and the follower copy itself. The party menu icons are bank 0.

**Loading.** `FollowerLoadIcon` (named after the icon it first loaded) gets the species' pointer
from `FollowerViewPointers` (`data/pokemon/follower_view_pointers.asm`, 3 bytes per species in
Pokédex order, generated) and copies the 384 bytes (front, back, side: 128 each, one after another
in the ROM) in three `FarCopyToVRAMBank1` calls, before `wFollowerTilesSpecies` is updated. The
egg never follows: nothing is loaded for it. `GetMonIconPointer` and `GetFollowerViewPointer` share
one lookup (`GetMonPointer`). When the lead has the **same species** as the one loaded (a swap of two
Charmanders, a neighbour leaving the party), the views stay but `IsLeadShiny` is asked again on every
OverworldLoop iteration (one `callfar`): a changed shiny state sets `BIT_FOLLOWER_SHINY` and the palette flag,
so the colours follow the new lead (`b69_follower_colours.py` swaps a shiny and a plain Pikachu without
resetting the cache; before, the follower kept the old colours). The engine costs 0 bytes of ROM0 (`home/` is untouched; the code is
in the floating "Mon Icons Engine" section).

**ROM.** The views are `INCBIN`s of `gfx/follower_views/<name>.2bpp` (384 bytes per species) in
the sections `"Follower Views 1"` to `"Follower Views 5"` (42 species, 15.75 KiB each), one per
bank, pinned to banks `$40-$44` in `layout.link`: the new half of the 2 MB ROM, so the views never
take room from the first megabyte. The five sections always exist (`rgblink` refuses a pinned
section that does not exist). 193 species take 72.4 KiB. Before B6.8b (back views only) 193 × 128
bytes sat in `"Follower Backs 1-4"`, banks `$40-$41`.

### Graphics

`tools/gx/follower_views.py` makes `gfx/follower_views/<name>.png` (16×96: front, back, side,
each 16×32 with 2 frames, 4 shades, like `gfx/icons/mon/`; the Makefile turns them into
`.2bpp`, 24 tiles in the order the engine copies) and the two generated assembly files.

- **Source**: the frames of `graphics/pokemon/<name>/overworld.png` in
  [rh-hideout/pokeemerald-expansion](https://github.com/rh-hideout/pokeemerald-expansion)
  (6 frames of 32×32: down 0-1, up 2-3, left 4-5; palette index 0 is the
  transparent colour; the left frames face left). Commit `f878591dfb6ae73b1da1eee27115a0461a5c8ffa` (2026-11-29,
  version 1.17.2 by its README). The upstream checkout is not in this repository: a
  shallow, sparse clone of `graphics/pokemon/*/overworld.png` is enough
  (`git clone --depth 1 --filter=blob:none --sparse`, then `git sparse-checkout set --no-cone
  '/graphics/pokemon/*/overworld.png' '/graphics/pokemon/*/*.pal'`), given to the script with `--upstream` or
  `$POKEEMERALD_EXPANSION`. Kadabra's sheet has 8 frames (the script reads the first six), Steelix's
  frames are 64×64.
- **Colours**: the three colours of the species' palette (light and dark from `FollowerPalettes`,
  and black): the same table serves every view, the party icon and the shiny version. A source
  pixel is black when it is much darker than both body colours *and* darker than a luminance of 25
  (the upstream outlines are pure black; the dark shades of a body, luminance 40-70, are body: a
  first version that took them for outline turned Aggron or Gyarados black); otherwise it takes the
  nearer of the light and dark colours in RGB, never a luminance guess. An output pixel
  is black when 30 % of its source area is outline. (B6.8 first learned the shades from the icon
  by luminance, per back view; B6.8b replaced it.)
- **Faces**: halving a 32×32 sprite loses its eyes, so a small dark blob inside the sprite (not
  touching the outline, at most 24 pixels: an eye, a nostril, a mouth) is kept as one black
  pixel at its centre, and lone light / dark pixels inside a patch of the other shade are
  smoothed away (`smooth`): a scale or a dither is noise at half size.
- **Size**: each view fits the icon's height and the 16 columns, but is at most 30 % bigger than the
  species' tightest view (`SCALE_SPREAD`): one scale for all of them made a front tiny because the
  side view has a tail, and per-view fitting made the sprite jump in size when it turns; it stands on
  the icon's ground line, centred on the icon's box. A pixel is opaque when the source covers half of
  it; the silhouette's edge is black, the outline every icon has.
- **Frames**: the two source frames of the direction on the same grid; when they reduce to the same
  picture (a standing pose), frame 2 is frame 1 one pixel higher (the hop).
- **Hand retouching**: a view listed in `RETOUCH_BACK`, `RETOUCH_FRONT` or `RETOUCH_SIDE` is not
  reduced. The value is its own 16×16 grid (frame 1, as in `hoenn_icons.py`; the script makes frame
  2: the hop), 32 rows (both frames), or `ICON`: the party menu icon as it is, front view and
  bounce. `ICON` is what saves a front whose face does not survive 16 pixels (the Pokémon looks
  like a blob from the front otherwise); the icons are hand-drawn 16×16 art in the same palette.
  Hand grids drawn for Aggron, Rhyperior and Gyarados looked worse than the automatic views and were
  dropped. `--dump` prints the automatic grid to start from.
- **Review**: `--sheet FILE` makes the sheet of a batch: per species the source down / left / up,
  then front 1-2, side 1-2, back 1-2, ×4 on the grass colour in the table's colours
  (`~/Images/pokemon-gx-tests/follower/b68b_batchN_sheet.png`). A view that is unreadable or off-model
  is redone before the batch is committed.

### Batches

`follower_views.py --batch N` (1-4) rebuilds the views of the batch from the source; names can also
be given. The batches are those of the back views:

| Batch | Species | Retouched |
|-------|---------|-----------|
| 1 (37) | the three starter lines, Pikachu, Raichu, Eevee, Vaporeon, Jolteon, Flareon, the Pidgey, Rattata, Caterpie, Weedle and both Nidoran lines, Clefairy, Jigglypuff, Snorlax, Mew, Mewtwo | 9 fronts = icon (Charmander, Charmeleon, Squirtle, Eevee, Raticate, Nidoran♀, Nidorina, Beedrill, Mew); 6 hand backs (B6.8: Bulbasaur, Ivysaur, Pidgey, Jigglypuff, Mew, Caterpie) |
| 2 (50) | Spearow to Slowbro in Pokédex order | 20 fronts = icon (Spearow, Fearow, Ekans, Arbok, Sandshrew, Clefable, Ninetales, Wigglytuff, Oddish, Venonat, Persian, Golduck, Mankey, Primeape, Arcanine, Poliwhirl, Poliwrath, Machop, Victreebel, Graveler); 5 hand backs (Spearow, Fearow, Persian, Geodude, Primeape) |
| 3 (50) | Magnemite to Gyarados in Pokédex order | 12 fronts = icon (Magneton, Grimer, Muk, Shellder, Cloyster, Gastly, Drowzee, Voltorb, Rhyhorn, Tangela, Scyther, Magikarp); 1 hand back (Dodrio) |
| 4 (56) | the other 56: Lapras, Ditto, Porygon, the fossils, Aerodactyl, the three birds, the Dratini line, Steelix, the baby Pokémon, Crobat... Annihilape | 17 fronts = icon (Kabutops, Articuno, Zapdos, Espeon, Slowking, Porygon2, Smoochum, Hitmontop, Politoed, Aron, Lairon, Aggron, Rhyperior, Tyranitar, Sylveon, Happiny, Salamence); 2 hand backs (Lapras, Steelix) |

58 fronts of 193 are the icon; every side and back view comes from the upstream art, except the 14 hand
backs of B6.8 (Bulbasaur, Ivysaur, Pidgey, Jigglypuff, Mew, Caterpie, Spearow, Fearow, Persian, Geodude,
Primeape, Dodrio, Lapras, Steelix). Reviewed and kept as reduced although their palette covers little of
the sprite (`--coverage`): Venusaur, Ivysaur, Jolteon, Weedle, Aerodactyl, Porygon2 (side, back),
Happiny (side, back), Aron (side, back), Salamence (side, back), Rhyperior (side, back). Weakest of
the automatic ones: Gyarados (dark teal pair, a coil of fine detail), Aggron (black and white plates),
Aerodactyl's side. The review sheets are `b68b_batch1_sheet.png` to `b68b_batch4_sheet.png`.

Adding a species or redoing one: edit `RETOUCH_*` if needed, run the script with its name and
`--sheet`, review, rebuild. The tables and sections are generated. A new species needs a place in a
batch list and in `SECTION_VIEWS` / `layout.link` (42 per section, 5 sections).

### Credits

The views are reductions of pokeemerald-expansion's overworld sprites. Its README asks
projects that use it to credit RHH (Rom Hacking Hideout) and, optionally, the version:
"Based off RHH's pokeemerald-expansion 1.17.2". The repository has no licence file at
that commit (checked with `git ls-tree`), and its `CREDITS.md` lists the contributors. The
credit is in the README's Credits section.

## Limits

- **16×16 reductions, 2 frames.** The views are 16×16 reductions of the 32×32 upstream overworld sprites
  with three colours each, not the real walking sheets (HGSS-style, a VRAM slot each). A species
  with a small palette in the colour table looks flatter from the side than its source.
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
colours, the `PAL_*` black; no species has a shiny pair within `SHINY_GAP` of the normal one (unless whitelisted
with a reason, none today); a shiny Mewtwo lead shows other colours than a normal one; Bulbasaur, Caterpie,
Squirtle, Ivysaur, Pidgey and Pikachu have the colours the players know; day, morning and
night (the filter on the species' colours, on screen), shiny at night; the RED and YELLOW
styles keep the classic palette; palette 6 again after the bag, the party menu, OPTION, a
battle, a fly and a new lead; the party menu icons (slot N = party mon N, an egg keeps
`PAL_EGG`).

`tools/gx/tests/follower/b68_back_view.py` (video): the ROM table for the 193 species (front, back
and side, 384 bytes, byte for byte) and the files of `gfx/follower_views/`; VRAM bank 1 tiles 0-23 for
5 species and the egg (nothing loaded); going up after walking right (back tiles 8-11 / 12-15 in
order, no mirroring, palette 6), then right, down and left (the follower's own step decides);
70 frames standing (direction kept, both frames shown); per frame at 30 and 60 fps (frame 1 in the first
half of the step, frame 2 in the second); tall grass (bottom entries behind it); the map connection
with the follower placed on the player, so that only the connection code can set (up) or clear (down)
the bit.

`tools/gx/tests/follower/b68b_four_views.py` (video, and the clip `b68b_walk.gif`): VRAM equal to the built
`.2bpp` for 9 species (Steelix and Kadabra included); the tiles, flags and mirroring after each kind of step
of a walk in a square (mirrored only to the right); 70 frames standing in each direction; frame 1 then
frame 2 within a step in each direction at 30 and 60 fps; the same view after the START menu, the party
menu, a battle and a fly warp (kept until its first step); connections down, right, left and up from
each previous direction; tall grass priority in each view; the party menu icons unchanged (VRAM bank 0 =
the icon files, and the screen shows each icon's shades one to one).
