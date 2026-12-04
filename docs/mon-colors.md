# Per-species colours (Lot 11.3)

Every species has its own two colours, normal and shiny, in `data/pokemon/mon_colors.asm`: **8 bytes per species**
(light and dark shade of a normal mon, then the same two for a shiny one, 5 bits per channel), indexed by the species
id, **16 bits from the start**. The `PAL_*` id each species used to have (a whole 8-byte `SuperPalettes` entry, plus
a row in `MonsterPalettes` and a shiny pair in `ShinyPalettes`) is gone for the GBC sprite style.

## Why

- `PAL_*` ids are one byte and **256 of 256 were used** (170 of them by species): no Johto trainer class could get a
  palette. Retiring the species entries leaves 87 ids in use and 169 free.
- A species costs 8 bytes instead of an 8-byte palette plus a 1-byte table row plus a 4-byte shiny row, and Johto's
  94 species fit without a 16-bit `PAL_*`.
- Before, the normal colours were pokered-gbc's approximations of the Gen 1 ones, the shiny ones Crystal's: the same
  picture could show colours from two sources. Now both are Crystal's wherever Crystal has the species.

## How a picture gets its colours

```mermaid
flowchart TD
    A[a screen with a species picture] --> B[DeterminePaletteID /<br>DetermineBackSpritePaletteID]
    B -->|trainer, egg, no Pokédex number| T[class palette / PAL_EGG / PAL_HERO]
    B -->|species, sprite style GBC| M[PAL_MON: white, grey, grey, black]
    B -->|species, sprite style RED or YELLOW| G[classic PAL_*, MonsterPalettesGen1,<br>unchanged]
    M --> L[LoadMonColors: colours 1-2 from MonColors]
    G --> S[only a shiny gets its pair]
    L --> S2[a shiny: the shiny pair on top]
    S2 --> X[a mega: its own colours on top<br>ApplyBattleMegaColors]
```

`PAL_MON` is the neutral base (`color/mon_colors.asm`, `PAL_MON` is the first id after the classic ones). It is also
what `StoreFollowerPaletteID` gives the follower, whose colours 0 and 3 (transparent, outline) are PAL_MON's, as they
were every species'.

**`LoadMonColors`** (bank `$2C`, `color/mon_colors.asm`) writes colours 1-2 of one palette of the wram bank 2 buffer
(`W2_BgPaletteData` or the object one). A far call keeps only `d` and `e`, so the parameters are packed:

| Register | Meaning |
|---|---|
| `d` | low byte of the species id |
| `e` bits 0-2 | the palette, 0-7 |
| `e` bit 3 (`BIT_MON_COLORS_OBJECT`) | an object palette |
| `e` bit 4 (`BIT_MON_COLORS_SHINY`) | the shiny pair |
| `e` bits 5-7 (`MON_COLORS_HI_SHIFT`) | the **high byte** of the species id |

The lookup is by **internal species id**, not by Pokédex number: no `IndexToPokedex` call, and Johto's Pokédex numbers
(194 to about 287) do not fit a byte. High byte 0 is `MonColors` (ids `$01`-`NUM_POKEMON_INDEXES`, 196 entries: the 193
species and the two fossils and the ghost, whose entries are never read); high byte 1 is `MonColorsJohto`, **empty in the release**
(`NUM_MON_COLORS_JOHTO` = `NUM_NEW_SPECIES`: 0, and 3 clones of existing rows in the debug ROM since 11.4, see [species16.md](species16.md)); any other id has no colours and keeps its base palette. The routine reads no
byte past a block, whatever the id.

The normal pair is only written in the GBC sprite style (the RED and YELLOW sprite styles keep their classic palette);
the shiny pair is written in every style, as it always was. The caller's wram bank is kept on return, and nothing is
pushed while bank 2 is mapped.

### The sites

Since 11.4 (g) every site ORs the species high byte into `e` (`or_species_hi_into_e`, `e |= hi << MON_COLORS_HI_SHIFT`; the byte is `wBattleMonSpeciesHi` and its
siblings of [save-v6-plan.md](save-v6-plan.md)); it does not replace `e`, which also holds the palette number (the enemy side is palette 1) and the flags.

| Screen | Where | What |
|---|---|---|
| Battle, both sides, send-out, switch | `ApplyBattleMonColors` (end of `SetPal_Battle_Common`, `engine/gfx/shiny.asm`) | the species' pair, then the shiny pair if the DVs say so, then the mega's colours |
| Battle, a trainer's picture | same | `W2_EnemyMonPalette` is not `PAL_MON`: the class palette is left alone |
| Battle, a transformed mon | same | Transform changes the picture and the stats, not the colouring (as `W2_BattleMonPalette` always kept the palette): the mon keeps its own colours, **shiny ones if it is itself shiny**, on every refresh. The player's two final colours are kept in `W2_BattleMonColors` at each refresh while not transformed and put back while transformed (the DVs Transform copies are the target's and must not decide again); an enemy's shininess is read from `wTransformedEnemyMonOriginalDVs` while transformed. Before, the animation showed a shiny Ditto's shiny colours and the next refresh turned them normal. Crystal itself copies the DVs, so there the target's shininess shows; keeping the user's own is this port's choice, and what the 10.0 palette already did for the normal colours |
| Status screen | `ApplyStatusScreenColors` | the species' pair, the shiny pair, the star |
| Pokédex data | `SetPal_Pokedex` | the species' pair, never the shiny one |
| Title screen | `SetPal_TitleScreen` | the cycling mon |
| Evolution, hatch, trade, Hall of Fame, night screen | `SetPal_PokemonWholeScreen` | the species' pair in slot 0; the hatch then adds the shiny pair (`ApplyHatchShinyColors`) |
| Intro | `SetPal_NidorinoIntro`, `GetNidorinoPalID` | Nidorino's pair (it had a `PAL_NIDORINO` of its own) |
| Party menu icons, follower | `LoadIconColors` | the icon colours of `FollowerPalettes` (GBC palette style); in the RED / YELLOW palette styles with the GBC sprite style, the species' pair, which is what the `PAL_*` gave them |

The RED and YELLOW *sprite* styles use `MonsterPalettesGen1` and the classic tables as before; the RED and YELLOW
*palette* styles change nothing for the species (the species palettes were already the same in every palette style).

### Trainers and the player's back picture (11.4 c fix)

`DeterminePaletteID` and `DetermineBackSpritePaletteID` get the species **word**; a trainer's picture and the player's back picture pass the word 0. It is tested **before** any
`IndexToPokedex` call (after consuming `wCurSpeciesHi`), and goes to:

| Picture | GBC sprite style | RED / YELLOW sprite styles |
|---|---|---|
| a trainer's | `TrainerPalettes[wTrainerClass]`, one palette per class (`PAL_YOUNGSTER`, `PAL_BROCK`, ...; Crystal's colours where Crystal has the class); a link opponent `PAL_HERO`; a class past the table `PAL_HERO` | `PAL_VERMILION` |
| the player's back picture | `PAL_HERO` | `PAL_VERMILION` |

History: 10.0 converted the species 0 with `IndexToPokedex`, which reads `PokedexOrder[255]` (past its table, `$D5` in every build), then read the palette table at `$D5`, also past
its end. By layout luck that gave a coloured palette to every trainer and to the player: `PAL_PSYCHIC` in the GBC sprite style, `PAL_VERMILION` in the RED and YELLOW ones
(measured on the 10.0 ROM). 11.3 turned the trainer test into "Pokédex number 0", which `$D5` is not, so the species path took them and drew them in `PAL_MON` grey (the 11.3 review
only compared the changed species). The fix tests the word 0 first, so nothing is read past a table any more; the classic sprite styles keep `PAL_VERMILION` as a constant, pixel
for pixel (recorded from the 10.0 ROM in `tests/mon-colors/trainer_intro_10_0.json`). A species id past `PokedexOrder` (above `NUM_POKEMON_INDEXES`, not the egg) takes `PAL_MON`
without a lookup, and an id with no Pokédex number (the ghost) keeps the class path it always had. A Jessie / James battle uses `PAL_ROCKET`.

`tests/mon-colors/b114d_trainer_intro.py` checks the pixels of the intro for every class and the player, the classic styles against the 10.0 recording, the routines by direct calls
(link, guard, species words) and the picture that scrolls back in after a win; its contact sheet is `~/Images/pokemon-gx-tests/mon-colors/trainer_intro.png`.

### Deviations from 10.0 (visible or not)

- A trainer's picture now has its class palette in the GBC sprite style (10.0: `PAL_PSYCHIC` for all, by an out-of-table read) and the player's back picture `PAL_HERO` (10.0: `PAL_PSYCHIC`).

- The intro's Nidorino uses `PAL_PURPLEMON` in the RED and YELLOW sprite styles (10.0: `PAL_NIDORINO` in every style), as
  `GetNidorinoPalID` always did for the picture. The intro only plays with the options as they are after boot (GBC style), so
  nobody sees it; the pixel parity of the classic styles is broken only there, in theory. In the GBC style Nidorino has its Crystal pair.
- A transformed mon keeps its shiny colours (above); in the RED / YELLOW sprite styles too.
- Megas follow their base species' colours: `python3 tools/gx/gen_megas.py --colors-only` rewrites the colour lines of
  `mega_forms.asm` from `mon_colors.asm` (no sprite sources needed) and ran in 11.3: Mega Venusaur, Aerodactyl and Scizor
  changed with their base species, so no colour jump on Mega Evolution. Run it again whenever a base species' pair changes.

## The data

Generated once by `tools/gx/convert_mon_colors.py` from the 10.0 tables (`--base-rev b3e2068c`), **then edited by
hand**: the file is the source of truth, the script is not meant to run twice (`gen_shiny.py` went with the old shiny
table).

| Species | Normal pair | Shiny pair |
|---|---|---|
| The 173 of Gen 1 and Gen 2 that pret/pokecrystal has | the two middle colours of `gfx/pokemon/<name>/front.png` (Crystal's `normal.gbcpal` is made from them; `front.png` and `back.png` agree for all 276 folders) | Crystal's `shiny.pal` (unchanged: it already was) |
| The 20 of Gen 3 and later (Aron to Salamence, Mime Jr., Happiny, the Gen 4 evolutions, Sylveon, Annihilape) | GX's own colours (pokered-gbc), unchanged | unchanged (pokeemerald / polishedcrystal) |

**Visual parity with 10.0, decided per species: 48 of the 193 normal pairs changed** (37 of the 151, 11 of the 22 Gen 2
species GX added), the **193 shiny pairs and the 20 later species did not**. The rule is Crystal's: GX's pictures are
Crystal's, drawn for Crystal's palette, and pokered-gbc had approximated the Gen 1 ones by hand (Pidgey and Spearow
were pink and pale, Jynx yellow, Scizor borrowed Poliwag's palette, Slowking Lickitung's). A few kept their shades but
moved a channel or two (Tentacool, Weezing, Squirtle). The list is in `tests/mon-colors/b113_mon_colors_data.py`
(`CHANGED`); the contact sheets are in `~/Images/pokemon-gx-tests/mon-colors/`:

- `gbc_page1-5.png`: all 193 species, [normal before | normal after] over [shiny before | shiny after], a red frame on a changed pair;
- `changed.png`: the 48, large;
- `red_before_after.png`, `yellow_before_after.png`: the classic styles, identical (the sheet script exits 1 on a single differing colour);
- `screens_after.png` / `screens_before.png`: battle, status, Pokédex in the GBC and RED styles.

`tools/gx/mon_colors_sheet.py BEFORE AFTER OUT` makes the sheets from two built ROMs (it reads the tables, it does not
run them); `tests/mon-colors/b113_screens_sheet.py` makes the screens, with `GX_ROM_DIR` on the 10.0 build for the
"before".

## Wiring the Johto species (11.4, Lot 13)

1. Set `NUM_MON_COLORS_JOHTO` (constants/palette_constants.asm) to the number of ids from `$0101` (the index is the low
   byte minus 1, so the block is as long as the highest Johto low byte).
2. Fill `MonColorsJohto` (`color/mon_colors.asm`), one 8-byte entry per id, in id order. The staging data
   (`data/pokemon/johto_staging/palettes.asm` on the Johto import branch, `JohtoPalettes`) already has the same four
   pairs per species, from Crystal's `front.png` and `shiny.pal`; ids with no species (`$C5`, `$FF`, holes) need a
   filler entry.
3. Done in 11.4 (g): the species high byte is in `e` bits 5-7 at the sites above and in `LoadIconColors` (`FollowerPalettes` is a table by species slot,
   the new species after the egg's row). Step 2 is also done in the data (`data/pokemon/mon_colors_johto.asm`, generated by `tools/gx/gen_mon_colors_johto.py`,
   included when `NUM_NEW_SPECIES` is 94): Lot 13 only sets the constant.

`tests/mon-colors/b113_mon_colors_rom.py` already checks that a high byte of 1 to 7 writes nothing while the block is
empty, and that no id reads past a table.

## Tests

| Test | What |
|---|---|
| `tests/mon-colors/b113_mon_colors_data.py` | no emulator: 196 entries, the ROM holds the table, shiny pairs equal 10.0's, the normal pairs that changed are exactly the 48 and are Crystal's, the 20 later species unchanged, no species `PAL_*` left, the classic RED / YELLOW tables are byte for byte 10.0's, the room for Johto |
| `tests/mon-colors/b113_mon_colors_rom.py` | the palette buffers: `LoadMonColors` for all ids (normal, shiny, object palettes, 16-bit ids, ids past the table, the three sprite styles), then each screen above, a trainer's picture, a transformed mon, the party icons in the three palette styles, the intro |
| `tests/mon-colors/b114d_trainer_intro.py` | the trainer and back pictures of the intro (above) |
| `tests/mon-colors/b113_screens_sheet.py` | the screens as a contact sheet; the RED style battle screens are pixel for pixel the 10.0 ones when `GX_BEFORE_SHOTS` points at the "before" folder |
| `shiny/*`, `follower/b45`, `b69`, `evolution/b87*` | still green: they read the same colours through `PAL_MON` and the table |

## As built: numbers

Palette ids in use 256 to 87 (`PAL_MON` added, `PAL_EGG`, the trainer palettes, the classic and utility ones stay);
`MonsterPalettes` (194 B) and `ShinyPalettes` (772 B) and 170 `SuperPalettes` entries (1,360 B) replaced by `MonColors`
(1,568 B) and the lookup (about 100 B). New WRAM: `W2_EnemyMonPalette` and `W2_BattleMonColors` (5 bytes of the bank 2 holes,
`johto_budget.py` knows them). HRAM and WRAM0: nothing.
