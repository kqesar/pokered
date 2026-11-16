# Happiness (Batch 5, B5.5)

Crystal's friendship, in a Gen 1 engine: every Pokémon has a happiness value (0 to
255) that starts at 70 and moves with what the player does. This step is the core:
storage, the Crystal table, the hooks, the save format. What *reads* the value comes
later (B5.9 evolutions, [B5.10 Return / Frustration](#return-and-frustration-b510), B5.11
the rater, the haircut brothers, grooming and the follower's talk).

Sources: pret/pokecrystal `data/events/happiness_changes.asm`,
`engine/events/happiness_egg.asm` (`ChangeHappiness`, `StepHappiness`),
`engine/pokemon/level_up_happiness.asm`, `constants/pokemon_data_constants.asm`;
pret/pokeyellow `engine/events/pikachu_happiness.asm` for the Gen 1 hook points.

## Storage

The box / party / battle struct byte at offset 7 (after the two types) was the
species' catch rate in Gen 1: written when a mon was created and never read again
(the catch maths read `wEnemyMonActualCatchRate`, copied from the base stats header).
It is now `Happiness` (`MON_HAPPINESS`, `wPartyMon1Happiness`, `wBattleMonHappiness`,
`wBoxMon1Happiness`, `wDayCareMonHappiness`...), in `macros/ram.asm`. The struct size
and layout are unchanged, so nothing moves and every copy routine (PC deposit and
withdraw, Day Care, evolution, link trade) carries the value along for free.

```mermaid
flowchart LR
    A[AddPartyMon<br/>capture, gift, trade, trainer mons] -->|BASE_HAPPINESS 70| S[(Happiness byte<br/>struct offset 7)]
    B[LoadEnemyMonData<br/>wild battle mon] -->|70| S
    S -->|ChangeHappiness<br/>d = party index, e = event| S
    T[HappinessStep<br/>every 512 steps] --> S
    S -->|copied as is| P[PC boxes, Day Care,<br/>evolution, link trade]
```

Creation: `AddPartyMon` (capture, gifts, in-game trades, trainer parties, a mon sent
to a box) and the wild battle mon set `BASE_HAPPINESS` (70). A caught mon keeps 70:
the box copy is the battle struct, written at battle start.

## ChangeHappiness

`ChangeHappiness` (`engine/pokemon/happiness.asm`, a floating ROMX section, reached
with `callfar`): `d` = party index, `e` = event (`HAPPINESS_*`, rows of the table).
The delta comes from `HappinessChanges` (3 values per event) by the *current* value:
below 100, below 200, 200 or more. The result saturates at 0 and 255. If a battle is
running and mon `d` is the one out, `wBattleMonHappiness` follows.

`callfar` clobbers `a`, `b`, `c` and `hl` (and the routine all the registers), so the
parameters travel in `d` and `e`; Crystal passes the event in `c`.

| Event | < 100 | < 200 | >= 200 | Where |
|-------|------:|------:|-------:|-------|
| `GAINLEVEL` | +5 | +3 | +2 | level up in battle, Rare Candy |
| `USEDITEM` | +5 | +3 | +2 | vitamins (HP Up, Protein, Iron, Carbos, Calcium) |
| `USEDXITEM` | +1 | +1 | 0 | X Attack / Defend / Speed / Special in battle |
| `GYMBATTLE` | +3 | +2 | +1 | a battle against a gym leader, the Elite Four or the Champion starts |
| `LEARNMOVE` | +1 | +1 | 0 | TM taught, Move Tutor |
| `FAINTED` | -1 | -1 | -1 | the player's mon faints in battle |
| `POISONFAINT` | -5 | -5 | -10 | faints from poison on the map |
| `BEATENBYSTRONGFOE` | -5 | -5 | -10 | faints against a foe 30 or more levels above |
| `OLDERCUT1-3`, `YOUNGCUT1-3`, `GROOMING` | | | | rows kept for B5.11 (haircut brothers, Daisy) |

Crystal's other rows (Heal Powder, Energy Root, Revival Herb "bitter" medicines, and
"gained a level where it was caught") have no Gen 1 equivalent and are left out.

## Hooks

| Event | Hook | File |
|-------|------|------|
| level up in battle | `.printGrewLevelText`, party index in `wWhichPokemon`; once per level-up, not per level gained (several levels at once = one event, as Crystal) | `engine/battle/experience.asm` |
| Rare Candy | after the level is raised | `engine/items/item_effects.asm` |
| vitamins | after the "rose" text | `engine/items/item_effects.asm` |
| X items | after `StatModifierUpEffect`, the mon out in battle | `engine/items/item_effects.asm` |
| TM | after `LearnMove` returns "learned" (not when the player gives up); HMs excluded as in Crystal's `TeachTMHM` | `engine/items/item_effects.asm` (`ItemUseTMHM`, also the TM case's path) |
| Move Tutor | after `LearnMove`, before the payment; the free Move Reminder gives nothing (Crystal has none) | `engine/events/move_tutor.asm` |
| faint | `HappinessPlayerMonFainted`, after `RemoveFaintedPlayerMon`; the foe's level against the mon's level + 30 picks `FAINTED` or `BEATENBYSTRONGFOE` (Crystal: `>=`) | `engine/battle/core.asm` |
| gym leader, Elite Four, Champion | `HappinessGymBattle`, at the start of a trainer battle: every party mon that is not fainted gets `GYMBATTLE` (Crystal does it at the start too, not at the win) | `engine/battle/core.asm` |
| poison faint | in `ApplyOutOfBattlePoisonDamage`, for each mon that falls | `engine/events/poison.asm` |
| steps | `HappinessStep`, called per step from `ApplyOutOfBattlePoisonDamage` (the routine the Day Care step also uses) | `engine/events/poison.asm` |

The classes are those of Crystal's `GymLeaders` list (`data/trainers/leaders.asm`, which
also decides the battle music there): the gym leaders, **the Elite Four and the
Champion**. Here `HappinessGymLeaders`: `BROCK` .. `SABRINA`, `LORELEI`, `BRUNO`,
`AGATHA`, `LANCE`, `RIVAL3` (the Champion), and `GIOVANNI` only in `VIRIDIAN_GYM` (his
class is also the Rocket boss of the Hideout and Silph Co.). A generated trainer
(post-game random battles) of one of those classes counts too. The first B5.5 build
left the Elite Four and the Champion out; the review of the merge (B5.6) added them.

No "level up where it was caught" bonus: Gen 1 has no catch location.

### Steps

Crystal counts steps in `wStepCount` (wraps every 256) and flips `wHappinessStepCount`
each time; the party gains 1 when it falls back to 0: +1 every **512 steps**. Gen 1's
`wStepCounter` is cleared on every map change, so a persistent counter is needed:

- `wHappinessStepCount` counts steps (wraps at 256);
- the **phase** is bit 7 of `wGXSaveVersion` (`BIT_HAPPINESS_STEP_PHASE`): every wrap
  flips it, and the gain happens on the flip back to 0.

Both are saved, so the counter survives a save, a map change and a reset. Only real
steps count (the hook sits after the "walking animation finished" test, which is
skipped while the game simulates button presses); walking, biking and surfing all count.

## Saved data

The 7 bytes that were `ds 7` before `wPlayTimeHours` in `wMainData` (padding, always 0:
WRAM is cleared at boot, and `PrepareOakSpeech` clears `wPlayerName` .. `wBoxDataEnd`
for a new game, so a save made by any previous build holds zeros there) became:

| Byte | Meaning |
|------|---------|
| `wGXSaveVersion` | bits 0-6: format version, 0 in a save made before Batch 5; bit 7: the step phase |
| `wHappinessStepCount` | steps since the last phase flip |
| `wTimeOfDay`, `wCurTimeOfDay` | the clock's period of the day (B5.6, [day-night.md](day-night.md)) |
| 3 bytes | reserved (B5.11) |

No other layout changes: a save made with the ROM built before Batch 5 loads and plays.
The 5 spare bytes after `wOverworldFpsFlags` became the clock's start offset (B5.6).

### Version scheme

`GX_SAVE_VERSION` (`constants/ram_constants.asm`) is the current format, 1 for
happiness. A new game sets it (`InitPlayerData`). `UpgradeGXSave`
(`engine/pokemon/happiness.asm`) runs after every successful load
(`TryLoadSaveFile`): a version below the current one gets its upgrade step, then the
version is raised. A later change of format adds a step there and bumps the constant;
the step phase bit is left alone. Always compare with `GX_SAVE_VERSION_MASK`.

Version 0 to 1: the old games wrote the species' catch rate in the struct byte, so
`UpgradeGXSave` sets 70 in

- every party mon (count checked against 6) and the current box (against 20),
- the Day Care mon,
- the 12 PC boxes in SRAM (banks 2 and 3), only if the player ever changed boxes
  (`BIT_HAS_CHANGED_BOXES`: before that the SRAM boxes are blank), skipping a box whose
  count is not valid; then `RecalcBoxChecksums` (`engine/menus/save.asm`) writes the box
  checksums again.

The upgrade only touches WRAM and the SRAM boxes. A save from before Batch 5 has no
clock either, so CONTINUE asks the time and writes the save at once (B5.6,
`ContinueClockCheck`): the migrated party, box and version 1 reach the file then. If the
game is reset before that, the next load migrates again from the file, and the SRAM boxes
are idempotent (70 again). The SRAM boxes are reached by bank number only (`rRAMB`
2 and 3): the MBC3 has no banking mode, and `$6000` is the clock latch.

## ROM and code notes

- ROM0 is full: no home code was added (the step hook lives in `poison.asm`'s bank).
- The Battle Core bank went from 35 to 18 bytes of room (`make check` warns below 64):
  two `callfar` and the wild-battle write.
- Rare Candy: `GetLevelCapFar` returns the cap in `d` (GX difficulty, Batch 2), but the
  level-up code after it took `de` as the party index and species (vanilla), so the
  stats box, the learned moves and the evolution check read the wrong mon. Found by
  these tests (a Pidgey at level 17 did not evolve with a Rare Candy); the code now
  reads `wUsedItemOnWhichPokemon` and `wCurSpecies`.

## Return and Frustration (B5.10)

Two new moves after `ZEN_HEADBUTT`: `RETURN` (`$BE`, French RETOUR) and `FRUSTRATION`
(`$BF`), Normal, physical (both in Crystal and in the split table), 100 % accuracy, 20 PP,
no side effect. `NUM_ATTACKS` is `$BF`; every table keyed by move ID got its two rows (move
data, names, animation, sound, `tutor_moves.asm`; `special_moves.asm` keeps its 24 bytes,
the bits are 0). Metronome's pool is `1..NUM_ATTACKS` so it can pick them with no change;
Mimic and Mirror Move copy them like any move. Nothing teaches them but the Move Tutor
([move-tutor.md](move-tutor.md): 5000 and 1500 ¥, 186 species), and no trainer has them.

**Power** (Crystal's `BattleCommand_HappinessPower` / `FrustrationPower`): Return
`happiness * 10 / 25`, Frustration `(255 - happiness) * 10 / 25`, i.e. 2/5 of the value,
rounded down, so 0 to 102. At 0 / 70 / 255 Return is 1 / 28 / 102 and Frustration 102 / 74 / 1.
**The power is never below 1**: Crystal deals no damage with Return at happiness 0..2 and
Frustration at 253..255 (a bug, listed in its `docs/bugs_and_glitches.md`); here the move
always hits for at least power 1.

```mermaid
flowchart LR
    A[GetCurrentMove<br/>each turn, FIGHT menu cursor] --> L[LoadMoveStats<br/>copy the 6 data bytes]
    B[ReloadMoveData<br/>Mirror Move, Metronome] --> L
    L -->|jpfar| P[SetHappinessMovePower<br/>move is RETURN / FRUSTRATION?]
    P -->|player: wBattleMonHappiness<br/>enemy: wEnemyMonHappiness| W[wPlayerMovePower /<br/>wEnemyMovePower]
    W --> D[GetDamageVars...Attack<br/>reads the power as for any move]
```

The table holds power 1 for both moves (so the move counts as damaging for the category
letter, "---" in the info boxes and every "power 0 = status" test) and the loader replaces
the byte in WRAM right after copying the move. The Battle Core bank had 18 bytes of room, too
little for two `callfar`: the copy code that `GetCurrentMove` and `ReloadMoveData` both had
(`dec a`, `AddNTimes`, `FarCopyData`) is now one `LoadMoveStats` that ends in a `jpfar` to the
routine in the happiness section (14 bytes left). Doing it at the loader rather than in the
damage code means the FIGHT menu also shows the *real* power of the move under the cursor
("28" for Return at 70; a power of 1 reads `---` there, as for the fixed-damage moves, since the menu cannot tell them apart), and Metronome / Mirror Move need no special case.

Whose happiness: the side whose turn it is (`hWhoseTurn`). The player uses the battle mon's
`wBattleMonHappiness` (a copy of the party struct made at send-out; `ChangeHappiness` keeps it in
step), the enemy `wEnemyMonHappiness`, which is 70 for every wild and trainer mon (set when the
battle mon is built) and the real byte of the opponent's party in a link battle. A Transformed mon
keeps its own happiness (as Crystal).

Animations are borrowed (Crystal draws two unique ones): Return plays Tackle's, Frustration
Thrash's, with their sounds.

Tests (`r1`-`r3`, names kept apart from the B5.9 / B5.11 `h*` scripts):

| Script | What |
|--------|------|
| `r1_return_unit.py` | move data (effect, power 1, type, accuracy, PP), French names, animation / sound / split tables; the power routine for every happiness 0-255, both moves, both sides (2048 calls), minimum 1, other moves untouched; `GetCurrentMove` / `ReloadMoveData` per side; damage maths against an independent formula (control Tackle) with GEN 1 and MODERN rules; physical on both |
| `r2_return_battle.py` | real battles: damage of both moves at 0 / 70 / 255 (MODERN and GEN 1), FIGHT menu power and French names, the enemy using them, Mirror Move copying Return with the copier's happiness, Metronome forced onto the two IDs (and refusing the IDs above), 60 random Metronome turns |
| `r3_return_tutor.py` | compatibility of every species (the 7 refused), prices, list of 26, info box (`RETOUR`, `PUI/---`, `PHYSIQUE`), the paid flow, Metapod refused, already known, LEARNMOVE happiness |

## Tests

`tools/gx/tests/happiness/` (shared helpers in `tools/gx/happiness_tools.py`, which
holds an independent copy of Crystal's table):

| Script | What |
|--------|------|
| `h1_happiness_table.py` | unit: every event at 50 / 150 / 220 and at 99 / 100 / 199 / 200, saturation at 0 and 255, the other mons untouched, each party slot, the battle copy, `HappinessPlayerMonFainted` levels, `HappinessGymBattle` classes, Giovanni by map, fainted mons skipped |
| `h2_battle_hooks.py` | real battles: level up (one event for several levels, none without a level), X item, faint against a foe 15 and 45 levels above, Brock's battle start and end, a Youngster |
| `h3_item_hooks.py` | Rare Candy (also before an evolution and at the cap), two vitamins, a vitamin without effect, a TM (4 moves: forget prompt), an HM, a refused TM |
| `h4_field_hooks.py` | poison faint (two mons at once, no faint), the step counter (10 steps, 256, 512, saturation, smaller party, map change, 1024 real steps), the paid Move Tutor, a mon that cannot learn |
| `h5_base_and_storage.py` | base 70 for wild battle structs, captures into the party and the box, gifts, in-game trade; catch maths unchanged; PC deposit / withdraw (engine and Bill's PC menu), Day Care (engine and the Gentleman), Moon Stone evolution |
| `h6_save_migration.py` | an "old" save (version 0, catch rates everywhere, 4 SRAM boxes, one full, one invalid) migrated, SRAM checksums, nothing else touched; a version 1 save left alone, values / step counter / phase saved |

A save written by the release build of `b54ff977` (before Batch 5) is loaded by
`tools/gx/tests/save-compat/b5_old_save.py`: zeros in the 7 bytes, happiness 70 and
version 1 after CONTINUE, in RAM and in the file written at once.
