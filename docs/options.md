# Options menu and `wOptions2`

The options menu ([engine/menus/options.asm](../engine/menus/options.asm)) has four pages that share one layout and the same cursor bytes. The labels below are the French ones shown in the game (see [french.md](french.md)); the START entry is OPTION, the title-screen one OPTIONS:

| Page | Rows | Storage |
|------|------|---------|
| 1 | VIT. TEXTE / ANIMATION COMBAT / STYLE COMBAT | `wOptions` (original game) |
| 2 | MUSIQUE VELO / MUSIQUE SURF / SPRITES POKéMON | `wOptions2` |
| 3 | PALETTE COULEURS / REGLES COMBAT / MULTI EXP | `wOptions2` |
| 4 | FPS EXPLORATION / POKéMON SUIVEUR (two rows) | `wOptions3` |

SUIVANT moves forward one page (the page number is printed as PAGE n). RETOUR on page 4 returns to page 1. Page 4 has two rows:
its third box is cleared, and down from the second row / up from the bottom row skip
it (`SHORT_OPTIONS_PAGE`).

`wOptions3` (batch 4) is a byte that was unused after `wLastRepelUsed`, so it is saved
and is 0 in older saves. `InitOptions` clears it and `PrepareOakSpeech` keeps it across
a New Game.

| Bit | Constant | Values |
|-----|----------|--------|
| 0 | `BIT_OVERWORLD_60FPS` | set = the map scrolls at 60 fps while walking ([overworld-60fps.md](overworld-60fps.md)); 0, the default, = 30 fps as in the original game |
| 1 | `BIT_FOLLOWER_OFF` | set = no follower Pokémon ([follower.md](follower.md)); 0, the default, = the lead follows the player |

`wOptions2` reuses a byte that was unused in the original save, so it is saved with the game. It survives a New Game, just like `wOptions`. `InitOptions` (title menu) sets it to music ON plus GBC sprites and colors before the save file is loaded. Without that, a game with no save would start from leftover RAM, and the page 2/3 cursors would show random values. Older saves have `0` for the style fields, i.e. the pokered-gbc look.

| Bits | Constant | Values |
|------|----------|--------|
| 0-1 | `SPRITE_STYLE_MASK` | `SPRITE_STYLE_GBC` (0), `_RED`, `_YELLOW` |
| 2-3 | `PALETTE_STYLE_MASK` | `PALETTE_STYLE_GBC` (0), `_RED`, `_YELLOW` |
| 4 | `BIT_GEN1_BATTLE_RULES` | set = GEN 1 battle rules; 0, the default, = MODERNE (the choices are MODERNE / GEN 1; special split, per-move split, Gen 3+ status / crit / catch rules, see [battle-rules.md](battle-rules.md)) |
| 5 | `BIT_EXP_SHARE` | set = MULTI EXP on OUI: the whole party gets experience (see [quality-of-life.md](quality-of-life.md)) |
| 6 | `BIT_BIKE_MUSIC` | set = play the bike music |
| 7 | `BIT_SURF_MUSIC` | set = play the surf music |

## PALETTE COULEURS

pokered-gbc colors the screen through two independent systems. The option drives both:

```mermaid
flowchart LR
    opt[wOptions2<br>PALETTE_STYLE_*] --> sgb[LoadSGBPalette<br>GetSuperPalettePointer]
    opt --> ow[SetPal_Overworld]
    sgb -->|GBC| t1[SuperPalettes]
    sgb -->|RED, PAL_* < NUM_CLASSIC_PALS| t2[SuperPalettesRed]
    sgb -->|YELLOW, PAL_* < NUM_CLASSIC_PALS| t3[SuperPalettesYellow]
    ow -->|GBC| tile[LoadTilesetPalette<br>per-tile palettes]
    ow -->|RED / YELLOW| cl[LoadClassicOverworldPalettes<br>one PAL_* for all 8 BG + 8 OBJ palettes]
```

- **Palette tables** (battles, Pokémon, HP bars, menus, town map, title). `LoadSGBPalette` picks its table from the option. Only the first `NUM_CLASSIC_PALS` entries (`PAL_ROUTE`…`PAL_GAMEFREAK`) have classic variants, stored in [data/sgb/sgb_palettes_classic.asm](../data/sgb/sgb_palettes_classic.asm):
  - RED: the Super Game Boy palettes of Pokémon Red (pret/pokered).
  - YELLOW: `CGBBasePalettes` of Pokémon Yellow (pret/pokeyellow), i.e. its Game Boy Color colors.
  - The pokered-gbc-only entries (`PAL_MON`, `PAL_EXP`, the trainers') are shared by all styles. Since 11.3 a species has no `PAL_*` in the GBC sprite style: its colours come from `MonColors` ([mon-colors.md](mon-colors.md)), the same in every palette style.
- **Overworld.** In GBC style, tiles get their own palettes (`color/data/map_palette_*.asm`). In RED and YELLOW styles, `LoadClassicOverworldPalettes` copies the palette of the current town, route or dungeon into all 8 BG and all 8 OBJ palettes. The logic is the original `SetPal_Overworld`: a building takes the palette of `wLastMap`, Pokémon Tower is gray, caves use `PAL_CAVE`. Sprite palettes are then remapped to colors 0, 0, 1, 3. pokered-gbc keeps `OBP0` at `%11100100`, but Red and Yellow use `%11010000`, so their sprites never show color 2. The tile→palette map is left untouched, so switching back to GBC needs no other state.
- The option applies as soon as the menu is closed from the start menu (`StartMenu_Option` reruns the default palette command).

The option is independent from SPRITES POKéMON (choices ROUGE / JAUNE / GBC, as for the palette). The sprite style chooses the Pokémon pics and their colours: the species' own two colours (`MonColors`, GBC) or the classic `PAL_*` of the 151 (RED / YELLOW). The palette style chooses the colors behind the classic `PAL_*`.

## Pitfall: the stack lives in switchable WRAM

`wStack` is at `$dfff`, inside WRAMX, and the color code switches `rWBK` (palette buffers are in bank 2, `wOptions2` in bank 1). Every value pushed while bank N is mapped must be popped while bank N is mapped again. `call`/`ret` follow the same rule. Breaking this rule doesn't fail right away: the bad `pop` usually returns stale data, then the game crashes later into a `rst $38` loop with the LCD off. This happened during development when the game came back from the party menu. `LoadSGBPaletteInto` therefore reads `wOptions2`, maps the caller's bank back, and only then uses the stack.
