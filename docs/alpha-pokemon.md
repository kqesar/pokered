# Alpha Pokémon

Batch 3, idea 5 (inspired by the alphas of *Legends: Arceus* and *Legends: Z-A*).
About 1 random wild encounter in 85 is an **alpha**: a stronger Pokémon worth
fighting or catching.

| | Plain wild mon | Alpha |
|-|----------------|-------|
| Level | from the encounter table | +5 (100 at most) |
| DVs | random | all 15 (best stats for its level, HP DV 15) |
| Intro | "Un NOSFERAPTI sauvage apparaît!" | "Un NOSFERAPTI ALPHA apparaît!" (the adjective follows the name; a 10-letter name leaves no room for "sauvage") |
| HUD | | **α** after the level, for the whole battle (`PlaceAlphaMark`, glyph `$de` of the font, next to the shiny ★ and the Mega ◆ in `$dd-$df`) |
| Cry | species cry | pitch lowered by $10, length +12.5 %: slightly deeper, still recognizable (a first version used $40 and +25 %, which shifted high notes by up to 7 semitones: the species could not be recognized) |
| EXP | ×1 | ×1.5 (same boost as trainer battles, stacks with the traded-mon boost) |
| Caught | | keeps its DVs: a perfect-DV Pokémon |

Only random encounters can be alphas (grass, water, caves, Safari Zone): fishing,
static encounters (Snorlax, legendaries, gifts) and trainer Pokémon never are. An
alpha is never shiny (shiny needs Defense / Speed / Special DVs at 10). Wild grass depends
on the time of day ([day-night.md](day-night.md#encounters-b58)): an alpha is one of the period's
species, at any hour.

## Design

Nothing new is saved and no WRAM byte is spent: **an alpha is a wild Pokémon of a
random encounter (`wCurOpponent` = 0) whose DVs are `$ffff`**. A plain roll gives
those DVs once in 65 536 encounters, which would just make it an alpha too.

```mermaid
sequenceDiagram
    participant O as Overworld step
    participant B as InitBattle (core.asm)
    participant W as wild_dvs.asm
    O->>B: DetermineWildOpponent → TryDoWildEncounter: encounter
    B->>W: RollAlphaEncounter: Random < 3?
    W-->>B: alpha: wCurEnemyLevel += 5, wEnemyMonDVs = $ffff (else 0)
    B->>B: InitWildBattle → LoadEnemyMonData
    B->>W: RollWildMonDVs: keeps $ffff for an alpha, else random DVs
    Note over B,W: PrintBeginningBattleText: PlayWildMonIntroCry,<br>IsAlphaWildMon → "Un X ALPHA apparaît!"
    Note over B,W: GainExperience: IsAlphaWildMon → BoostExp
```

The roll happens when the encounter is decided, not in `LoadEnemyMonData`: with the
SILPH SCOPE, the Pokémon Tower loads the enemy mon twice, which would roll again and
add the 5 levels twice.

| Routine | Called from | Role |
|---------|-------------|------|
| `RollAlphaEncounter` | `DetermineWildOpponent` (after `TryDoWildEncounter`) | 3 / 256 chance, level bonus, DV marker |
| `RollWildMonDVs` | `LoadEnemyMonData` (wild, not transformed) | random DVs unless alpha (the Shiny Charm re-rolls here) |
| `IsAlphaWildMon` | intro text, cry, HUD, `GainExperience` | carry for an alpha |
| `PlayWildMonIntroCry` | `PrintBeginningBattleText` | `PlayCry` with the alpha pitch / length (`PokemonCries` read directly, then `_PlayCry`) |

Limit: a Ditto alpha that transforms takes the player's DVs (Gen 1 Transform) and
gives plain EXP.

## Test

`tools/gx/tests/alpha-pokemon/a5_alpha.py` (video): random encounters in Mt. Moon
with the roll forced by a hook on `RollAlphaEncounter.roll`: intro text, α in the
HUD (and none for a plain mon), +5 levels,
DVs, cry pitch / length against `PokemonCries`, one more `BoostExp` than a plain
encounter, an alpha caught with a Master Ball keeps `$ffff`, a static encounter with
`$ffff` left in `wEnemyMonDVs` stays plain.
