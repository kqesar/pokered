# Day Care

> Since B6.5 an old woman keeps a second Pokémon with the same rules: see [breeding.md](breeding.md#day-care-second-slot-b65). What follows describes the gentleman (slot 1); her script runs the same code on slot 2. Since B6.6 two compatible Pokémon in the two slots make an egg, which an old man on Route 5 hands over ([breeding.md](breeding.md#breeding-engine-b66)); both keepers refuse to give a Pokémon back while it waits.

The Route 5 Day Care (PENSION) keeps its Gen 1 deal (one Pokémon, ¥100 + ¥100 per level gained,
no HM moves) with three changes taken from Shin Pokémon (roadmap item G9):

| Change | Gen 1 | GX |
|---|---|---|
| Experience per step | 1 | 1 + number of badges (9 with all 8) |
| Moves on withdrawal | `WriteMonMoves` silently overwrites the oldest moves with every level-up move up to the new level | each move learned between the deposit level (excluded) and the new level is offered like at a level up: the player picks the move to forget, or skips it |
| Evolution | none: the mon comes back unevolved and evolves at its next level up | it evolves on the spot if its new level allows it (level, or happiness at 220 and the right time of day) |
| Level cap | n/a | with the level cap option ([difficulty.md](difficulty.md)) the mon cannot come back above the cap; the extra experience is lost |

## Why

With 1 exp per step, the Day Care is useless after the first gyms: a level-40 mon needs
thousands of steps per level. Scaling with badges keeps it relevant without making it a
free level grinder early on (with 0 badges it is unchanged).

Gen 1's withdrawal overwrites moves without asking, which is how a mon loses an HM or a
TM move for good. Offering each move with the standard "forget which move?" dialog makes
the Day Care safe to use with a built team.

## Flow

```mermaid
sequenceDiagram
    participant P as Player
    participant S as scripts/Daycare.asm
    participant Q as DaycareLearnAndEvolve<br/>(engine/events/quality_of_life.asm)
    participant E as LearnMove / TryEvolvingMon
    Note over S: every step: DayCareStep<br/>adds 1 + badges (exp capped at $50xxxx)
    P->>S: talk to the gentleman
    S->>S: CalcLevelFromExperience → level d
    S->>S: GetLevelCapFar(box level) → cap<br/>d ≥ cap: d = cap, exp = CalcExperience(cap)
    S->>P: "Ses niveaux ont augmenté de N!" then "Donne-moi X¥ et je te rends ton POKéMON."
    P->>S: OUI
    S->>S: remove from Day Care, add to party (last slot), max HP
    S->>Q: farcall after "<PLAYER> récupère X!"
    loop learnset entries with start level < level ≤ d
        Q->>E: LearnMove (skipped if the move is known)
        E->>P: the standard "forget a move?" / "which move?" prompts (in French)
    end
    Q->>E: TryEvolvingMon (level and happiness evolutions)
    E->>P: evolution scene (B cancels)
    Q->>S: screen restored if it evolved
```

## Implementation

| Piece | Where |
|---|---|
| Exp per step: counts the bits of `wObtainedBadges`, adds `1 + count` to the 3-byte big-endian `wDayCareMonExp`; the high byte saturates at `$50` as in Gen 1 (above the 1,640,000 max exp of every growth rate) | `DayCareStep` (`engine/overworld/daycare_exp.asm`), called by `ApplyOutOfBattlePoisonDamage` once per step; it also feeds the old woman's slot ([breeding.md](breeding.md#day-care-second-slot-b65)) |
| Level cap at withdrawal: replaces Gen 1's `MAX_LEVEL` clamp. `GetLevelCapFar` returns `MAX_LEVEL` when the cap is off or after the Hall of Fame, so the same code path covers both | `DaycareGentlemanText` (`scripts/Daycare.asm`), after `CalcLevelFromExperience` |
| The price is computed after the clamp, so the player pays only for the levels kept | same script, `.calcPriceLoop` |
| `predef WriteMonMoves` removed from the withdrawal | same script |
| Missed moves: reads the learnset after the evolution list of `EvosMovesPointerTable` (`GetFarByte`, the table is in another bank), keeps the entries with `wDayCareStartLevel` < level ≤ new level, and calls `LearnMove` for each unknown move | `DaycareLearnAndEvolve` (`engine/events/quality_of_life.asm`) |
| Evolution: `wCurItem = 0` (otherwise `TryEvolvingMon` would also try an item evolution with the last used item), then `TryEvolvingMon` on the last party slot | same routine |

The new level is kept in `wCurEnemyLevel` during the learnset scan: it is free outside
battle and `LearnMove` does not touch it.

## Limits

- **One evolution stage per withdrawal.** A level-5 Pidgey withdrawn at level 40 becomes
  Pidgeotto, not Pidgeot: `TryEvolvingMon` evolves once, like after a battle. The second
  stage happens at its next level up (or the next Day Care stay).
- **The learnset scanned is the deposited species'.** Moves that only the evolved form
  learns between the two levels are not offered (the evolution itself teaches the moves
  of its exact level, as in Gen 1).
- Trade and item evolutions are never triggered here; happiness evolutions are (the happiness is kept in the Day Care, see [happiness.md](happiness.md#evolutions-b59)).
- The HM restriction stays: a mon that knows an HM move is refused at deposit.
- **Species of 256 and above (11.4 b).** The slot is a box struct, so byte 26 (the high byte) is kept in both slots; the exp, the level and the missed moves
  come from the header of the whole word, the cry is played with it, and a slot whose word names no species is emptied by `EnterGrannySlot`. A Pokémon of
  that range does not evolve here until 11.4 (d): `TryEvolvingMon` skips it ([species16.md](species16.md#114-b-the-party-the-pc-the-day-care-the-eggs)).

## Tests

| Test | Covers |
|---|---|
| `tools/gx/tests/daycare/g9_daycare.py` (video `g9_daycare.mp4`) | deposit; exp per step with the debug ROM's 7 badges (+8 per step); Pidgey (ROUCOOL) 5 → 20: VIVE-ATTAQUE learned in the free slot, CYCLONE with the forget dialog (CHARGE forgotten), evolution into Pidgeotto (ROUCOUPS); DIFFICILE + level cap: Pidgeotto 20 with level-60 exp comes back as Pidgeot (ROUCARNAGE) at the cap (55) with the cap level's exact exp |
