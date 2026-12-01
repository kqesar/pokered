# Alpha Pokémon

Batch 3, idea 5 (inspired by the alphas of *Legends: Arceus* and *Legends: Z-A*).
About 1 random wild encounter in 85 is an **alpha**: a stronger Pokémon worth
fighting or catching.

| | Plain wild mon | Alpha |
|-|----------------|-------|
| Level | from the encounter table | +5 (100 at most) |
| DVs | random | Defense, Speed and Special 15, Attack 15 (male, genderless) or the highest female Attack DV (female): best stats for its level, HP DV 15 unless female |
| Nature | uniform random | uniform random, as any wild Pokémon ([natures.md](natures.md#nature-sources)): an alpha is strong through its DVs and level, not its nature |
| Intro | "Un NOSFERAPTI sauvage apparaît!" | "Un NOSFERAPTI ALPHA apparaît!" (the adjective follows the name; a 10-letter name leaves no room for "sauvage") |
| Gender | from the DVs | drawn like a plain mon's ratio (see [breeding.md](breeding.md#alphas)) |
| HUD | | **α** after the level and the gender mark, for the whole battle (`PlaceEnemyHUDMarks`, glyph `$de` of the font, next to the shiny ★ and the Mega ◆ in `$dd-$df`) |
| Cry | species cry | pitch lowered by $10, length +12.5 %: slightly deeper, still recognizable (a first version used $40 and +25 %, which shifted high notes by up to 7 semitones: the species could not be recognized) |
| EXP | ×1 | ×1.5 (same boost as trainer battles, stacks with the traded-mon boost) |
| Caught | | keeps its DVs: the best stats its gender allows (Defense, Speed, Special 15; Attack 15, or the female maximum), and the nature it was drawn with |

Only random encounters can be alphas (grass, water, caves, Safari Zone): fishing,
static encounters (Snorlax, legendaries, gifts) and trainer Pokémon never are. An
alpha is never shiny (shiny needs Defense / Speed / Special DVs at 10). Wild grass depends
on the time of day ([day-night.md](day-night.md#encounters-b58)): an alpha is one of the period's
species, at any hour.

## Design

Nothing new is saved and no WRAM byte is spent: **an alpha is a wild Pokémon of a
random encounter (`wCurOpponent` = 0) whose Defense, Speed and Special DVs are 15 and whose Attack DV is
15 or the female maximum of its species** (Batch 6: before, the DVs were always `$ffff`). A plain roll gives
those DVs twice in 65 536 encounters, which would just make it an alpha too (without the level bonus).

```mermaid
sequenceDiagram
    participant O as Overworld step
    participant B as InitBattle (core.asm)
    participant W as wild_dvs.asm
    O->>B: DetermineWildOpponent → TryDoWildEncounter: encounter
    B->>W: RollAlphaEncounter: Random < 3?
    W-->>B: alpha: wCurEnemyLevel += 5, RollAlphaDVs sets wEnemyMonDVs (else 0)
    B->>B: InitWildBattle → LoadEnemyMonData
    B->>W: RollWildMonDVs: keeps an alpha's DVs, else random DVs
    Note over B,W: PrintBeginningBattleText: PlayWildMonIntroCry,<br>IsAlphaWildMon → "Un X ALPHA apparaît!"
    Note over B,W: GainExperience: IsAlphaWildMon → BoostExp
```

The roll happens when the encounter is decided, not in `LoadEnemyMonData`: with the
SILPH SCOPE, the Pokémon Tower loads the enemy mon twice, which would roll again and
add the 5 levels twice.

| Routine | Called from | Role |
|---------|-------------|------|
| `RollAlphaEncounter` | `DetermineWildOpponent` (after `TryDoWildEncounter`) | 3 / 256 chance, level bonus, then `RollAlphaDVs` (gender) |
| `RollWildMonDVs` | `LoadEnemyMonData` (wild, not transformed) | random DVs unless alpha (the Shiny Charm re-rolls here) |
| `IsAlphaWildMon` | intro text, cry, HUD, `GainExperience` | carry for an alpha (Attack DV 15 or the female maximum, `IsFemaleAlphaDVs`) |
| `PlayWildMonIntroCry` | `PrintBeginningBattleText` | `PlayCry` with the alpha pitch / length (`PokemonCries` read directly, then `_PlayCry`) |

Limit: a Ditto alpha that transforms takes the player's DVs (Gen 1 Transform) and
gives plain EXP.

## Test

`tools/gx/tests/alpha-pokemon/a5_alpha.py` (video): random encounters in Mt. Moon
with the roll forced by a hook on `RollAlphaEncounter.roll`: intro text, α in the
HUD (and none for a plain mon), +5 levels,
DVs (Defense, Speed, Special 15, Attack 15 or the female maximum), cry pitch / length against `PokemonCries`, one more `BoostExp` than a plain
encounter, a caught alpha keeps its DVs (`$ffff` for a male or genderless alpha, a lower Attack DV for a
female), a static encounter with `$ffff` left in `wEnemyMonDVs` stays plain.

`alpha-pokemon/b62_alpha_gender.py` (B6.2): the gender of alphas, see [breeding.md](breeding.md#gender-b62).
