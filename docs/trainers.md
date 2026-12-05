# Trainers: classes, battle requests and the party format (Lot 11.2)

Before 11.2 a trainer was a species id: `wCurOpponent` held the trainer class plus `OPP_ID_OFFSET` (200), and every
reader told a wild battle from a trainer one with `cp OPP_ID_OFFSET`. That put two limits on the game: species ids could
not use `$C8-$FE`, and trainer classes could not pass `255 - 200`. The 16-bit species of Lot 11.4 and the Johto classes
(about 55 more) both needed the coupling gone first. This page is what replaced it.

## The three bytes of a battle request

| Byte | Meaning |
|---|---|
| `wCurOpponent` | 0 = no battle requested; a species (the low byte; `wCurOpponentHi` is 11.4's) = a wild or static battle; `OPPONENT_TRAINER` (`$FF`) = a trainer battle |
| `wTrainerClass` | the trainer class, 1-254 (`$FF` ends the class lists, 0 is wild / nobody). Set by whoever requests the battle, **before** `wCurOpponent` is |
| `wTrainerNo` | which party of the class (1-based, in the order of `data/trainers/parties.asm`); `$F0` and `$F1` are the generated parties |

The overworld loop still starts a battle as soon as `wCurOpponent != 0`, so a request writes the class first, the marker last.
The `set_opponent_trainer CLASS` macro (`macros/code.asm`) does it for the scripts; the script VM's `startbattle`
(`GXSStartBattle`), the Cable Club (`RIVAL1`, as before), the Jessie and James macro and the Indigo Plateau lobby use it.
Nothing is written "to wCurOpponent + something" any more.

`$FF` was never a species (a 16-bit species keeps the low bytes `$00`, `$C5` and `$FF` out of use for good,
[save-v6-plan.md](save-v6-plan.md#species-ids)), so the marker costs no id. The rule "never `$C8-$FE`" that save-v6-plan.md
carried until 11.2 is gone: those 55 low bytes are species ids now (`make check` reports 57 free species ids).

Readers of the old encoding, and what each reads now:

| Reader | Before | Now |
|---|---|---|
| `InitBattle` / `InitBattleCommon` (`engine/battle/core.asm`) | `wEnemyMonSpecies2 - OPP_ID_OFFSET`, carry = wild | `inc a`, nonzero = wild (the marker is `$FF`); the class is already in `wTrainerClass` |
| `GetBattleTransitionID_WildOrTrainer` | `cp OPP_ID_OFFSET` | `cp OPPONENT_TRAINER` |
| `PlayBattleMusic` | the class from `wCurOpponent` | the marker, then `wTrainerClass` (the final battle for `RIVAL3`, the gym theme for `LANCE`) |
| `HandlePlayerBlackOut` | `wCurOpponent == OPP_RIVAL1` | `wTrainerClass == RIVAL1` (0 in a wild battle) |
| `ReadTrainer`, `FindBossNature`, `TrainerNatureHash`, `EliteFourRematchTeam` | `wCurOpponent - OPP_ID_OFFSET` | `wTrainerClass` |
| `InitBattleEnemyParameters` (the overworld engage, the gym rematches) | copied `wEngagedTrainerClass` into `wCurOpponent` | see "Map objects" |
| `EndTrainerBattle` (does the sprite go?) | `wEnemyMonOrTrainerClass >= OPP_ID_OFFSET` | `wEnemyMonOrTrainerClass != 0` (it holds the class, 0 for a Pokémon object) |
| script VM `startbattle`, `GXSLoadTrainer` | `class + OPP_ID_OFFSET` | `set wTrainerClass` + marker |

What did **not** change: `wTrainerClass` has always held the plain class (the AI, the pictures, the names, the palettes, the
mega trainers and `GetTrainerName_` read it), the wild path (`wCurOpponent` = a species: static Pokémon, the ghost, the Old Man,
Safari, `IsAlphaWildMon`), the Pokédex and catch code (they read `wIsInBattle`), and the link battle (it sets `RIVAL1`, and
`ReadTrainer` returns at once when `wLinkState` is set). Class tables are indexed with 16-bit arithmetic wherever they are
read (`ReadTrainer`: `add hl, hl` on a zero `h`; the AI pointers, the pictures and the palettes use `AddNTimes` or
`add hl, bc`; the names and move choices scan), so classes up to 254 work without further changes: a new class is a row in
each table of `constants/trainer_constants.asm`'s list.

## Map objects: a trainer or a Pokémon

A map object that starts a fight stores two bytes in `wMapSpriteExtraData`. They used to be "class + 200 or species, number
or level"; now:

| Macro | Byte 0 | Byte 1 |
|---|---|---|
| `object_event ..., CLASS, NUMBER` | the trainer class | the trainer number |
| `object_event_mon ..., SPECIES, LEVEL` | the species (low byte) | the level **or `OBJECT_MON_FLAG`** (bit 7) |

`EngageMapTrainer` copies both to `wEngagedTrainerClass` / `wEngagedTrainerSet`; `InitBattleEnemyParameters` reads bit 7 of the
second to tell which it is, then requests the battle as above (a Pokémon object: `wCurOpponent` = the species,
`wCurEnemyLevel` = the level, no class). `GetEngagedTrainerClass` (`home/trainers.asm`) returns the class, or 0 for a Pokémon
object, and is what the engage music and the rival rule (`SetEnemyTrainerToStayAndFaceAnyDirection`) read, so a species whose
number equals a class id is never taken for that class. 12 objects use `object_event_mon` (the three birds, Mewtwo, the Power
Plant). The Johto object format of 12.0 will carry its own flag; a species of 256 and above has no place in these two bytes.

## The party format

`data/trainers/parties.asm` (the class table `TrainerDataPointers` is unchanged: one list of parties per class, party `n` is
`wTrainerNo = n`):

```
trainer_party FLAGS              ; or  party_flat LEVEL, SPECIES...   (no flags, one level for all)
party_mon LEVEL, SPECIES[, ITEM][, NATURE][, MOVE1, MOVE2, MOVE3, MOVE4]
end_party                        ; a 0 level
```

| Flag | Field per Pokémon | Notes |
|---|---|---|
| `PARTY_ITEM` | held item | 0 = none |
| `PARTY_NATURE` | nature byte | 0-24, the ability slot in bits 5-6 (as the old `BossNatures` byte); without it the nature is `TrainerNatureHash`, as before |
| `PARTY_MOVES` | 4 move ids | 0 = keep the move the level gave; only the id is written, never the PP (what the Elite Four's `TeamMoves` did) |
| `PARTY_LONE` | none | the party takes the gym leader's lone move when `wLoneAttackNo` is set (`LoneMoves`, picked by the gym script) |
| `PARTY_DVS` | reserved | not read |
| `PARTY_MOVES_HI` | one byte: bit j = the high bit of move j | with `PARTY_MOVES`; a move of 256 and above (the Johto parties, [johto-trainers.md](johto-trainers.md)) |

The species is a **word** (`dw`; the high byte is read and skipped until 11.4 widens `wCurPartySpecies`). Each record is
`3 + item + nature + 4 * moves` bytes, so skipping a party to reach the n-th costs one multiply-free loop (`PartyRecordSize`).
The macros assert that the fields match the flags.

How a field reaches `AddPartyMon`: `ReadTrainer` stages the nature and the item of the record it is about to add in two WRAM
bytes, `wTrainerMonNature` (bit 7 set = present, `BIT_NATURE_STAGED`; 0 = none, so a zeroed WRAM is "no record") and
`wTrainerMonItem`, then calls `AddPartyMon`. `FindBossNature` (the `rst $30` hook of 9.1, unchanged for its caller) returns the
staged nature with carry set, which makes the origin `NEW_MON_BOSS`; `GetNewMonItem` returns the staged item for `NEW_MON_BOSS`
and `NEW_MON_TRAINER`. The two bytes are the old `wUnusedNamePointer` (never read, its three writers removed), so WRAM has not
grown; `ReadTrainer` clears them at the start of every record and at `.FinishUp`. Moves are written after `AddPartyMon` (they
change no stat). This replaces B8.5's `BossNatures` table and B9.5's `BossItems` table and `FindBossItem`, which found a record
by (class, number, slot) in two sources that had to be kept in step by a test.

What stayed in code: the **lone moves** (`LoneMoves`, `data/trainers/special_moves.asm`), because the move depends on a
variable the gym script writes; **HARD mode's level bonus** (`HardModeTrainerLevel`, per Pokémon now, the same result as the
once-per-party call it replaces); the **generated parties** (`ReadGeneratedTrainer`: the random trainer and the mirror match, no
record, `wTrainerMonNature = wTrainerMonItem = 0`); the prize money (the last level).

The Elite Four's Blizzard / Fissure / Toxic / Barrier (mon 5, slot 3), the Champion's Sky Attack (mon 1) and starter move
(mon 6: Blizzard, Mega Drain or Fire Blast by its species, which is what `wRivalStarter` chose the party by) are `PARTY_MOVES`
fields of their parties now. The old code applied them to every party of those classes; the converter did the same.

### Adding a trainer

(The Johto classes are generated: `tools/gx/crystal_import/r1_classes.py` appends them after YELLOW with one `INCLUDE` a table, see [johto-trainers.md](johto-trainers.md). The steps below are for a hand-made class.)

Add the class to `constants/trainer_constants.asm` (a `trainer_const`), a row to each class table
(`names.asm`, `name_pointers.asm`, `pic_pointers_money.asm`, `ai_pointers.asm`, `move_choices.asm`, `TrainerPalettes`, and the
party list), and parties in `parties.asm`. A boss writes the nature (and the item, and the moves) on each `party_mon`: a
`PARTY_NATURE` party that lists a nature for only some Pokémon does not assemble.

## Conversion and parity

`tools/gx/convert_trainer_parties.py` converted the 11.1 data (the `db level, species..., 0` and `db $FF, level, species, ... 0`
formats, `boss_natures.asm`, `boss_items.asm`, `TeamMoves`, and the Champion's hard-coded moves) into the format above:
410 parties, 1,095 Pokémon, every record cross-checked against its species list (the tool fails on a mismatch). It reads the old
files with `git show f6854775:...`, so it can be run again to see how the conversion was done; the data is hand-edited now.

`tools/gx/tests/trainers/b112_parity.py` is the acceptance test: it builds the commit 11.2 started from (`git archive` into
`/var/tmp/gx-parity-cache`, `GX_PARITY_BASE_DIR` for a tree you already built), runs `ReadTrainer` in both ROMs for every party
of every class, and compares the whole result byte for byte: the species list, every 44-byte struct (levels, moves and PP, held
items, natures with their ability slot, DVs, EVs, stats), the nicknames, the prize money and the last level. 964 dumps: the 410
parties, every one again under HARD, and the 8 leader classes' parties under each of the 8 lone moves; the Champion's
starter set as its party implies. Also the mirror match with the same player party, and the random trainer's invariants (the
pool, the level range, no item: it draws from `Random`, which two ROMs do not share).
`trainers/b112_flow.py` covers the new request path: the engage of a trainer and of a Pokémon object (also one whose species
equals a class id), the Elite Four's rematch party, the music, a real battle start of four classes and of a wild species, and
that nothing stays staged.

**One difference, unreachable:** before 11.2 `ReadTrainer` also gave a gym lone move to the other `$FF` parties (the Elite Four,
the rivals, Oak, Giovanni's first two) when `wLoneAttackNo` was not 0, **instead of** their own moves. Only the 8 gym scripts set
it, and every map entry clears it, so no fight can reach it; the converter flags `PARTY_LONE` on all the old `$FF` parties
anyway, so the lone move is still applied to them (on top of their record's moves, not instead).

## Room

ROM: the party data grows from about 2.2 KiB to about 4.9 KiB (the class table, 410 parties, the lone moves) and no longer fits
"Battle Engine 7"; `ReadTrainer`, the generated parties, `LoneMoves` and the parties moved to a floating section, **"Trainer
Parties"** (5,591 bytes, ROMX, in `main.asm`; `HardModeTrainerLevel` stays behind and is reached with `callfar`). The two boss
tables (about 1 KiB) are gone. ROM0: 18 bytes (two `ld a, [wCurOpponent]` blocks and the new helper `GetEngagedTrainerClass`),
1,838 B free. WRAM: none. Save: no saved field changes format, but two saved bytes change meaning and both are safe:
`wEnemyMonOrTrainerClass` is rewritten at every engage (no save can fall between an engage and `EndTrainerBattle`), and
**`wMapSpriteExtraData`** (saved with the map's NPC tables, `SAVED_NPC_TABLES`) now holds a class where a 9.0 / 10.0 save has class + 200,
and a level with bit 7 for a Pokémon object. It is ROM data, reloaded at every map load, which is what makes the engage safe, but
`SavedMapPlace` used to compare it with the save before putting the saved NPC state back: on the 74 maps with trainer or
Pokémon objects an old save then lost the cells and facings of its NPCs (a pushed boulder came back to its ROM cell). It now compares
only `wMapSpriteData` (picture and text id) and the picture loop; `save-compat/b112_old_save_npcs.py` pushes a Victory Road boulder in a
real 10.0 build and checks that this build's CONTINUE keeps it. No object of a trainer map may hold a trainer number or a level of
`$80` and above (bit 7 says "Pokémon object"): `object_event` asserts it.
