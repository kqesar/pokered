# 9-bit moves: the convention (11.5)

A move id is a **low byte and one high bit**, with **no growth of any saved structure**: the high bit of the four moves of a
Pokémon is bit `MOVE_HI_SHIFT + slot` (4-7) of struct byte 25 (`MON_BALL`, whose bits 0-3 are the ball), every transient move
variable has a `*Hi` companion byte in W1's range ([save-v6-plan.md](save-v6-plan.md), "Transient allocation"), and a v5 file has
0 in all of them. This page is the one place that says how a move travels, so that Lot 13 (the 70 new moves' rows and effects) and
11.6 (the link) do the same. The species twin is [species16.md](species16.md); the conventions are the same on purpose.

## The id space

| | Value |
|---|---|
| Kanto and GX moves | `$01-NUM_ATTACKS` (`$C5`), unchanged (a save stores them by index) |
| Animation ids | `$C6-$EA` (`NUM_ATTACK_ANIMS`), unchanged; `wAnimationID` stays 8 bits |
| **New moves** | `FIRST_NEW_MOVE` `$101` to `LAST_NEW_MOVE` `$146`: the 70 Crystal moves of the plan, in its order (SKETCH `$101` ... BEAT_UP `$146`) |
| Never a move | `$100` (and `$FF`, `CANNOT_MOVE`). **Deviation from the frozen plan, which had `$100-$145`:** a move whose low byte is 0 would read as an empty slot, because every move list is ended by `and a` on the low byte (`PrintMoveEffectivenessMarks`, `SelectEnemyMove`, `WriteMonMoves`, the learn code...). Shifting the range by one keeps all of them as they are; nothing named an id of the range yet. |

`LAST_NEW_MOVE_LOW` (`$46`) is the one number the code of a Kanto id needs: **a Kanto constant above it cannot be the low byte of a
new move**, so `cp STRUGGLE`, `cp EXPLOSION` or `cp REST` stay 8-bit and correct. A constant at or below it (`COUNTER` `$44`,
`SEISMIC_TOSS`, `SONICBOOM`, `CUT`, `FLY`, `SURF`, `STRENGTH`, `BLIZZARD`, `RAZOR_WIND`, `THRASH`, `ROAR`, `GROWL`, `TWINEEDLE`,
`LOW_KICK`...) also matches a new move with that low byte, so every comparison of a move that can be new tests the high bit first
(below, "What a compare does"). The checker `tools/gx/move_width.py` knows this rule: it counts only those constants.

**Lot 13c:** `NUM_NEW_MOVES` is 70 in every build: the rows, names, flags and effects are real ([johto-moves.md](johto-moves.md)); the clone rows `ESSAI01-70` of 11.5 are gone.
`M(k) = $100 + k` is still the id of the k-th move in the tests, so the low-byte collisions are real ones (REVERSAL has CUT's low byte, ROCK SMASH COUNTER's, `$144`).
`TEST_MOVE_1-3` (debug) are SKETCH, TRIPLE_KICK and THIEF, taught by TEST_MON_1's learnset at levels 98-100.

## Where the two halves live

| Kind | Low byte | High bit |
|---|---|---|
| Party, box, Day Care, enemy structs | `MON_MOVES` + slot | bit 4 + slot of `MON_BALL` |
| A **packed** copy (`wBattleMonMovesHi`, `wEnemyMonMovesHi`, `wMovesHi`) | the 4-byte list it goes with | the four bits **in the layout of `MON_BALL`**: a struct goes in and out with one byte and a mask (deviation from the plan, which put them in bits 0-3: this saves a shift at every site) |
| A single move variable (`wPlayerSelectedMove`, `wEnemyMoveNum`, `wPlayerUsedMove`, `wPlayerDisabledMoveNumber`, `wMoveNum`, `wChargeMoveNum`...) | the 8-bit variable | `<name>Hi`: 0 or 1 |
| Learnset entry (`db level, move`) | the move byte | **bit 7 of the level byte** (levels stop at 100): `learn_move_hi LEVEL, MOVE` (macros/data.asm). Every reader masks the level with `$7f` |
| Hall of Fame | a move is not stored | none |

`wMoveNum` is the move of the learn flows (a TM, a tutor, a level-up, a Reminder entry, a field move), `wMoveNumHi` its bit. The
battle's persistent bytes are cleared with the move they pair with (`xor a` at the places that cleared the 8-bit one).

## The register convention

A move in a register is `de` (`d` = 0 or 1, `e` = the low byte) when a routine returns it; the lookups that always took the move in `a`
keep that, and take the high bit from `wMoveArgHi`, which they **consume (clear)** on every path, as the species routines do with
`wCurSpeciesHi`. A caller that does not know about 9 bits never sets it and passes a move below 256: this is what keeps every Kanto path
byte for byte as it was. The macro `set_move_arg HiVariable` is `ld a, [HiVariable]` / `ld [wMoveArgHi], a`.

| Routine (`home/moves16.asm`, ROM0) | In | Out |
|---|---|---|
| `MoveRowPointer` | `a` = low, `wMoveArgHi` | `hl` = its row of `Moves` or `NewMoves` (both in `BANK(Moves)`), `bc` = `MOVE_LENGTH` |
| `LoadMoveRow9` | `a`, `wMoveArgHi`, `de` = where | copies the row (past the entry in `de`); a new move's row holds an existing **animation** in byte 0, which is replaced by the move's low byte: `wPlayerMoveNum` is always the move id |
| `GetMoveAnimation` | `a`, `wMoveArgHi` | `a` = the animation id (the row's first byte for a new move); `PlayMoveAnimation` and `TurnMoveAnimation` call it |
| `GetMoveName` | `wNamedObjectIndex`, `wMoveArgHi` | `de` = `wNameBuffer`; list `NEW_MOVE_NAME` (`NewMoveNames`, its own bank) for a move of 256+; a Reminder entry (below) is remapped here |
| `SpecialMoveFlagsPointer` | `wMoveArgHi` | `hl` = `SpecialMoveFlags` or `NewSpecialMoveFlags` (bit low byte - 1) |
| `GetMove9Bits` / `SetMove9Bits` | `hl` = list, `c` = slot, `b` = packed bits | `de` = the move / the low byte written and the bit set in `b` |
| `GetStructMove9`, `SetStructMove9`, `GetStructSlotMove9`, `GetStructSlotMoveName`, `StructKnowsMove9`, `StructMoveHiBits` | a struct's moves (or the address of one slot) | the same through byte 25 |
| `GetBattleMonMove9`, `GetEnemyMonMove9`, `GetForeMove9`, `SetPlayerSelectedMove9` | `c` = slot | `de`, or the selected move + Hi |
| `GetTurnMoveNumHi` | `hWhoseTurn` | `a` = the high bit of the move in use |
| `MoveHiMask`, `SwapMoveHiBits`, `CompactHiBits` | a slot / two slots / a bit set and a mask | the mask of a slot's bit / the bits swapped / the bits of the kept moves in order |

### What a compare does

- A **move variable that is compared with a Kanto constant at or below `LAST_NEW_MOVE_LOW`** loads through `ld_move_for_cp lo, hi` (a move of
  256+ becomes `NO_MOVE`, which no constant matches) or tests its `Hi` byte first (`HandleCounterMove`, `ChargeMoveEffectText`, the weather AI).
- The abilities read the move in use through `AbilityMoveId` / `IvMoveId`, which return **0 for a move of 256+** (a new move has no Kanto id, no
  `MoveFlags` row and no ability interaction until Lot 13 gives it one: Forewarn, Anticipation and Magic Bounce skip it).
- A **list lookup of a struct's moves** is `StructKnowsMove9` (known? by low byte AND bit), `GetStructMove9` (the move of a slot): a mon that
  knows POUND does not "know" ESSAI01, and a mon that knows ESSAI15 (low byte CUT's) has no field move and no HM.
- A site that is 8-bit **on purpose** carries `; move-lo ok (why)` (the checker): an empty slot is a low byte of 0 (the high bit of an empty slot is never
  read), a pointer, a list copy whose high bits are handled next to it, a Kanto-only list (the TM, the tutor, the field moves), a link battle (below).

## The flows

**Battle.** `LoadBattleMonFromParty` / `LoadEnemyMonFromParty` / `LoadEnemyMonData` (wild: `WriteMonMoves` leaves the bits in `wMovesHi`) set
`wBattleMonMovesHi` / `wEnemyMonMovesHi`; the FIGHT menu (`move_menu.asm`) prints the names through `FormatMovesString` (the bits in `wMovesHi`), writes
`wPlayerSelectedMove` + Hi (also the cursor: the info box), swaps the high bits with the moves; the enemy's pick (`SelectEnemyMove`, the AI layers through
`ReadMove`, which finds the slot from its loop counter) writes the pair; `GetCurrentMove` copies the selected pair to `wPlayerMoveNum` / `wEnemyMoveNum` +
Hi and loads the row; `DisplayUsedMoveText` stores the used pair for Mirror Move. Mirror Move, Mimic, Transform (the four bits), Disable (number + bit),
Struggle (`wPlayerSelectedMoveHi` 0), Metronome (draws among the ids below 256 until the new effects are final: it clears the bit), PP Up / Ether / the
status screen / the Pokémon Center (`GetMaxPP`, `AddPartyMon_WriteMovePP`, `RestoreBonusPP`, `HealParty`: the PP of the row of the move) are converted.

**Learning.** `LearnMove` writes the move through `SetStructMove9` and takes the PP from its row; the forget menu names the moves through
`wMovesHi`, an HM is refused only when it is the HM (`IsMoveHM` is asked for a move with a high bit of 0); `LearnMoveFromLevelUp` and `WriteMonMoves`
read bit 7 of the level, compare both halves for "already known", and shift the high bits with the moves. The learnset of a Pokémon being made
(`AddPartyMon`) leaves its bits in `wMovesHi`, which `InitMonGXBytes` merges into byte 25 with the ball.

**The Move Reminder** lists moves through the list menu, whose entries are bytes: a move of 256+ is listed as `REMIND_NEW_FIRST` (`$F0`) + k, and
`wMoveRemap[k]` (the first bytes of the battle state's 28 B: the Reminder never runs in a battle) is its low byte. `RemindEntryToMove` turns an entry back into
a move (`GetMoveName` and `DrawListMenuInfoBox` do it, and the Reminder's choice); up to 14 new moves can be listed. The **tutor** and the **machines** teach
Kanto-id moves only (the TM bits are the 55 Kanto moves: `CanLearnTM` answers "no" for a move with a high bit). The **Deleter** shifts the high bits with the
moves it moves up. The **Day Care** repair (`ConvertDayCare2Play`-time validation of a slot) accepts a new move by `NUM_NEW_MOVES` and compacts the bits with the moves.

**Breeding** passes on moves of 256+ too (Lot 13c): the scratch copy `BM_MOVES` has a `BM_MOVES_HI` byte (the high bits in the layout of byte `MON_BALL`), the egg-move
lists write a 9-bit move as `egg_move_hi`, and the inheritance compares and writes both halves ([breeding.md](breeding.md#the-egg-createegg)).

**The link refuses every move of 256+, for every partner, until 11.6** (`LinkMovesUnknown`: before a trade or a battle starts, with the move's name in the
text, like the species). Payload byte 5 of the extension block (the highest move above `$FF` this build knows, 0 today) is 11.6's, and the shared maximum
stays the `$C5` of byte 0: a partner built after 11.0 advertises a range, a partner built before it knows none ([link-protocol.md](link-protocol.md),
[save-v6-plan.md](save-v6-plan.md#link-v6)).

## Machine ids, I1

**I1 is done:** the 14 elevator floors are not items. `FLOOR_*` is an index 1-14 into `FloorNames`, the elevator menu is the list type `ELEVATORLISTMENU`
(names from `GetFloorName`, list type `FLOOR_NAME`), `ItemNames`, `ItemPrices` and `KeyItemFlags` end at `NUM_ITEMS` (`KeyItemFlags` keeps a bit for every
number below `HM01`, so the 34 ids `$A2-$C3` read as "not a key item"): **34 item ids were free** (Lot 13a, 14b and 14i used them all, Lot 15d took 13 of the 55 retired machine ids: [johto-items.md](johto-items.md)).

**The machines of an older file are bits.** `MigrateMachinesToBits` (engine/items/tm_case.asm) moves the machines of the PC box (SRAM) and of the bag into the
TM case bits and gives the TM CASE if a bit is set. 11.5 ran it at every CONTINUE with no version gate; **since Lot 15d it runs once, from `MigrateToV7`,
for a file of version 6 or older** (the ids `$C4-$FA` are items now, so a v7 bag must never be scanned for machines). Collapsing to one bit loses the extra
copies of a machine (no sell value).

**Done in Lot 15d: the 55 item ids are retired.** The 11.5 migration is what made it safe, and the version stamp is what made it final: a file older than
v7 gets its machines moved into the bits once, at the load, before the stamp ([save-v6-plan.md](save-v6-plan.md#items-i1-and-the-machine-ids)); from
v7 on `$C4-$FA` are items. A machine is a number (1-90), travels as `wCurItem = ITEM_MACHINE` + `wMachineNum`, and is listed by `MACHINELISTMENU`
([tm-case.md](tm-case.md)); the gift scripts, ground balls, marts, prizes, the Johto VM and the converter name machines by number through macros.
Deviation 3 of 11.5 (the retirement as a separate, later step with the plan's fallback) is closed. The tutor and the machines teach 9-bit moves now
(`CanLearnTM` of a move of 256 and above reads `TechnicalMachines2` and `MachineCompat`), which the paragraph on the tutor above did not.

## Tests

`tools/gx/tests/moves16/`: `b115a_tables` (ids against the base, the 70 rows and names of the debug ROM, the RAM layout, the checker at 0),
`b115b_battle` (menu, both sides, AI, Mirror Move, Metronome, Transform, Disable, Struggle, COUNTER's low byte), `b115c_menus` (learnset, learn, forget, HM,
status screen, PP Up / Ether against the Kanto move, field-move collisions, the Reminder and the Deleter by their NPCs, the elevator menu, the helpers against
models), `b15d_save_v7` (every fixture, the 11.5 migration made final by the Lot 15d stamp), `b115e_kanto_parity` (the base build's release ROM and this one, seeded), `b115f_link_refusal`.
