# Type chart

The game uses the **current (Gen 6+) type chart** for its 18 types, generated from
PokeAPI `type_efficacy.csv` by `tools/gx/gen_types.py` into
[data/types/type_matchups.asm](../data/types/type_matchups.asm) (120 non-neutral pairs).
It is not tied to the "battle rules" option: Steel, Dark and Fairy only make sense
with the modern chart. Since 10.0 every species also has its modern types ([types.md](types.md)).

## Changes from the previous table (2026-10-14)

| Attacker → defender | Before | Now | Why it was wrong |
|---------------------|--------|-----|------------------|
| Ghost → Psychic | ×0 | ×2 | Gen 1 bug (meant to be ×2) |
| Bug → Poison | ×2 | ×0.5 | Gen 1 chart |
| Poison → Bug | ×2 | ×1 | Gen 1 chart |
| Ice → Fire | ×1 | ×0.5 | Gen 1 chart |
| Flying → Steel | ×1 | ×0.5 | the entry used `FLY` (the move id) instead of `FLYING`, so it never matched |
| Fairy → Fire | ×1 | ×0.5 | missing |
| Fairy → Grass | ×0.5 | ×1 | wrong entry |
| Fairy → Poison | ×2 | ×0.5 | wrong entry |
| Steel → Grass | ×0.5 | ×1 | wrong entry |
| Steel → Water | ×1 | ×0.5 | missing |

## Engine notes

- `AdjustDamageForMoveType` (`engine/battle/core.asm`) walks the whole table and
  applies every pair whose defender type is one of the target's two types, so 4× and
  ¼× work. `wDamageMultipliers` (used for the "super effective" text) keeps the
  multiplier of the **last** matching pair: a ×2 / ×0.5 dual matchup prints the text of
  whichever pair comes last in the table (Gen 1 behaviour, unchanged).
- `AIGetTypeEffectiveness` stops at the **first** matching pair and only feeds the
  trainer AI's move choice; the smarter AI step (G3) will revisit it.
- The table is sorted by attacking type, then defending type (PokeAPI ids).

## Move animation colours

`TypeColorTable` (`color/sprites.asm`) gives the palette of the attack sprites that follow the
move's type (`ColorNonOverworldSprites` indexes it with the type constant). It has one commented
line per constant of `constants/type_constants.asm`, in order (`$00`-`$09`, unused `$0a`-`$13`
grey, `$14`-`$1c`), and `assert_table_length NUM_TYPES` guards the length: after Dark / Steel /
Ghost / Fairy took their constants the old table (29 entries too, the assert held) was shifted by two
against them: Fire and Water got grey, Grass red, Ghost the Ice colour and Fairy the blue one. Nothing
read past the end. The palettes are the original ones
per type; Dark is the dark brown palette (as in Gen 6), Steel stays grey (metal), Fairy uses
the magenta purple (the sprite palettes have no pink, and red already means Fire).

## Test

`tools/gx/tests/type-chart/t11_type_chart.py`: nine wild battles against level-100 defenders,
reading the multiplier the engine applied (hook on `DisplayEffectiveness`). Video
`t11_type_chart.mp4`.

`t11b_type_colors.py`: the table against the constants (static: one line per type, ROM bytes,
length, both ROMs), then real moves (Absorb, Mega Drain, Ember, Water Gun) and Ember's animation
with the type forced to each of the 19 types: the sprites the table colours carry its palette
on every frame. `GX_ROM_DIR=<older build>` shows the failures of the old table.
