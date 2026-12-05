# Save version 6 (frozen at 11.0, built in Lot 11)

Status: **frozen** at step 11.0 (2026-12-03), from Batch 9 and the three spikes as built, **amended the same day after the
Opus review** (the amendments are marked *review C1* and so on). **Implemented in step 11.1 (2026-12-04): W1 (the PC items in
SRAM), W4 (the Johto badge byte) and the v6 stamp, together** (the version-gated part of the migration; the as-built notes, the
five fixtures and the two deviations are in [johto-engine-plan.md](johto-engine-plan.md#111-as-built)). Still to build: 11.4 the
species high byte, 11.5 the 9-bit moves and the machine migration, **11.6 the rest of the blocks (the Johto block, the dex
extension, the link v6 block) and the fixtures: done, see [As built in 11.6](#as-built-in-116)**. Release 10.0 stays **v5** ([save-v5.md](save-v5.md)); a build from 11.1 on writes
**v6**, the first release is 11.0. A number below changes only through a recorded deviation, and
`tools/gx/tests/tooling/b110_v6_freeze.py` checks every address of the layout against the build (`pokered.sym`), so a
change to `ram/*.asm` that moves one fails a test instead of silently invalidating this page.

Version 6 is the one save change the whole Johto path needs. It carries 16-bit species, 9-bit moves, a Johto block, a
region for the blackout point and the PC items' new home, and it reserves every field Johto will ever need, so that
**Lots 12 to 16 add no layout change**. The version stamp is another matter: **the first release that writes anything 11.0 cannot read stamps v7** by an identity migration
(see rule 5 of [The migration rule](#the-migration-rule)), because 11.0 refuses v7 untouched and would otherwise load a later v6 file blindly.

## What the freeze corrected

Reading the plan against the build at 11.0 found four statements that the code contradicts. The build wins:

| The plan said | The build shows | Effect |
|---|---|---|
| W1 frees 101 B | `wNumBoxItems` (1) + `wBoxItems` (101) = **102 B**, `$d546-$d5ab`; `wCurrentBoxNum` follows at `$d5ac` | every "101 B" of the plans reads 102 B |
| TMs and HMs become a 7-B bit field in v6, converted from the bag | **already so since the TM case** ([tm-case.md](tm-case.md)): `wTMCaseFlags`, 7 B at `$d5d2`, saved in Main Data, zero in every older file | v6 adds **no TM field**; what is left is retiring the machine *item ids* (see [The id plans](#the-id-plans)), and moving the machines still in a v5 bag or PC box into the bits during the migration |
| 71 unnamed saved bytes in Main Data | 68 (`johto_budget.py --full`: 31 runs, largest 10) | the blackout byte below is one of them |
| a 6-byte spare in the link list | the v6 block needs 2 more bytes (see [Link v6](#link-v6)) | the link list ends at byte 196 of 200 |
| `wBeatGymFlags` can be the Johto badge byte (W4 in 12.5) | **the 8 Kanto gym scripts set it** (a played v5 file holds the Kanto badges there; the fixtures show 0 only because their badges were injected) | *review C1*: W4 moves into 11.1 and the migration zeroes `$d736` (below) |
| `LoadMainData` clears the transient range, the migration copies the PC items | `LoadMainData` runs **before** `FinishMigration`: the clear would wipe the v5 PC items first | *review C2*: the clear runs after the migration (rule 1 below); the W1 copy and the v6 stamp land in the same step |
| the Main Data is 2,965 B | `$da8c - $d2f7` = **1,941 B** | corrected |

## What changes, and what does not

The decisive property is that **no Pokémon struct grows**. The party struct stays 44 bytes, the box struct 33, the
current box 1,122 B, and every SRAM address of the 9.0 layout stays where it is. Model H of the 16-bit spike (species
high byte in struct byte 26) and 9-bit moves (high bits in struct byte 25) use bytes that v5 reserved as 0 for
exactly this purpose. A v5 file therefore already holds the right value for every Pokémon in every place.

```mermaid
flowchart LR
    subgraph v5["v5 struct (unchanged size)"]
        a25["byte 25: ball bits 0-3 | bits 4-7 = 0"]
        a26["byte 26 = 0"]
    end
    subgraph v6["v6 struct (same bytes)"]
        b25["byte 25: ball bits 0-3 | bit 4+j = high bit of move j+1"]
        b26["byte 26 = species high byte"]
    end
    a25 -->|"no conversion: 0 is a valid value"| b25
    a26 -->|"no conversion: 0 is a valid value"| b26
```

## The frozen layout, byte by byte

### Pokémon structs

| Byte | v5 | v6 | Constant |
|---|---|---|---|
| 0 | species | species **low** byte | `MON_SPECIES` |
| 23 | marker, nature, ability slot | unchanged | `MON_NATURE` |
| 24 | held item | unchanged. A v5 mon never holds a machine id (`$C4+`), which 11.5 retires: the migration test asserts it | `MON_ITEM` |
| 25 | bits 0-3 ball, bits 4-7 = 0 | bits 0-3 ball, **bit 4 = move 1 high bit, bit 5 = move 2, bit 6 = move 3, bit 7 = move 4** | `MON_BALL`, new `MOVE_HI_SHIFT` = 4 |
| 26 | 0 | **species high byte** | `MON_GX_RESERVED` becomes `MON_SPECIES_HI` |

Applies to the party (44 B), the 12 boxes and the current box (33 B), both Day Care slots and the enemy structs. **Hall
of Fame:** a recorded Pokémon is 16 B (`HOF_MON`): species, level, 11 of name, **3 spare**. The species high byte takes
the first spare byte (offset 13, `HOF_MON_SPECIES_HI`). It is 0 in every 9.0 team because `AnimateHallOfFame` zeroes
`wHallOfFame` before each recording (checked at 11.0 in `engine/movie/hall_of_fame.asm`). A move in the Hall of Fame is
not stored, so its high bit has no home there. Species lists (`wPartySpecies`, `wBoxSpecies`, `wEnemyPartySpecies`)
stay low bytes and are read with the struct's byte 26 at the same index (`GetPartyMonSpeciesHi`).

### Main Data (`wMainDataStart` `$d2f7` to `wMainDataEnd` `$da8c`, 1,941 B)

Its image in SRAM bank 1 starts at `sMainData` `$a5a3`, so **SRAM = WRAM - `$2d54`** for every address below.

| Field | WRAM | SRAM bank 1 | Size | In a v5 file | v6 |
|---|---|---|---:|---|---|
| Pokédex owned / seen, dex 1-200 | `$d2f7` / `$d310` | `$a5a3` / `$a5bc` | 25 + 25 | as today | unchanged |
| Bag (`wNumBagItems`, `wBagItems`) | `$d329` | `$a5d5` | 1 + 41 | machines may sit here | machines moved into the bits, the entries removed |
| **PC items** (`wNumBoxItems`, `wBoxItems`; since 11.1 the range is `wGXV6Transient` / `wGXV6Persistent`) | `$d546-$d5ab` | `$a7f2-$a857` | 1 + 101 = **102** | the items | **leave Main Data (W1)**: copied to SRAM bank 1 (below), then the 102 B are zeroed and reused (next table) |
| `wToggleableObjectFlags` | `$d5b2` | `$a85e` | 32 | as today | unchanged |
| `wTMCaseFlags` (TM01-50 = bits 0-49, HM01-05 = bits 50-54, 1 spare bit) | `$d5d2` | `$a87e` | 7 | as today | unchanged in v6; **v7 (Lot 15d) adds `wTMCaseFlags2`** (5 B of the persistent reserve, machines 57-90: [tm-case.md](tm-case.md)) |
| `wLastBlackoutMap` | `$d725` | `$a9d1` | 1 | as today | unchanged |
| **`wLastBlackoutRegion`** (new name) | `$d722` | `$a9ce` | 1 | **unnamed byte between `wRivalStarter` and `wPlayerStarter`**, 0 (a new game zeroes it; W3, as 10.1b did for `wCurRegion`) | 0 = Kanto, 1 = Johto: set together with `wLastBlackoutMap` |
| `wBeatGymFlags`, renamed `wJohtoBadges` in 11.1 (second badge byte, **W4**) | `$d736` | `$a9e2` | 1 | **the Kanto badges**, set by the 8 gym scripts | **zeroed by the v5 to v6 step; from 11.1 no code writes it for Kanto** (the 9 references read `wObtainedBadges`); Johto badges: bits 0-7, written from 12.5 |
| `wEventFlags` | `$d753` | `$a9ff` | 320 | 2,034 of 2,560 flags free | Johto flags take free bits |
| `wGXSaveVersion` (bit 7 = happiness phase) | `$da46` | `$acf2` | 1 | 5 | **6, written last** |
| `wCurRegion` | `$da4c` | `$acf8` | 1 | 0 | unchanged |

**Why W4 moves into Lot 11 (review C1, option a).** Each choice was weighed: (a) convert W4's 9 references in 4 files (the
7 Kanto gym scripts, `gym_statues.asm`, `ram_constants.asm`) to `wObtainedBadges` and zero `$d736` in the migration; (b) take a
byte proven zero in every v5 file instead (`$d735` and `$d737` are unnamed, but a proof needs the same writer audit and
fixtures as `$d722`). (a) wins: the conversion is mechanical and low-risk, the byte is already named and documented as a
duplicate of `wObtainedBadges`, and after it no v6 file can hold a stale Kanto bit there, whereas (b) leaves a dead
duplicate byte that every gym victory keeps writing. The cost is that W4 is scheduled with the stamp in 11.1, not in 12.5.
Since the Kanto bits live on in `wObtainedBadges`, zeroing loses nothing.

**What W1 leaves behind in `$d546-$d5ab`.** The 102 bytes stay in Main Data, so they are copied to the file and back like
the rest. The first 67 are **transient** (cleared by a load and by a new game, rule 1 below); the other 35 are **persistent**
(never cleared, saved):

| WRAM | Size | Kind | Owner |
|---|---:|---|---|
| `$d546-$d55c` | 23 | transient | **species high bytes**: 12 single bytes and `wSpecies16Tmp` (14 B, the spike's list, see [Transient allocation](#transient-allocation)), 4 for evolution and trade, 3 spare (2 became `wChangeMonPic{Enemy,Player}TurnSpeciesHi` in 11.4 c) |
| `$d55d-$d56c` | 16 | transient | **move high bytes** (battle copies, the selected and used moves, the 4-slot nibbles of the lists), 2 spare |
| `$d56d-$d588` | 28 | transient | **battle state of the 70 new moves** (review M6): per side Protect, Perish Song, Encore (turns, move low and high), Rollout, Fury Cutter, Safeguard and Future Sight (turns, damage) counters and substatus bits, named in 11.5 |
| `$d589-$d58b` | 3 | **persistent** | `wFossilMonHi`, `wPlayerStarterHi`, `wRivalStarterHi` (review I1): they pair with saved Main Data fields that must survive a save |
| `$d58c-$d59f` | 20 | persistent (refreshed) | the high bytes of the wild slots `wGrassMons` / `wWaterMons` (10 + 10, review M5): a Johto map mixes Kanto and Johto species; `LoadWildData` rewrites them at every map load |
| `$d5a0-$d5ab` | 12 | persistent | reserve |

### GX extension block, SRAM bank 1 (`GX_EXT_SIZE` = 128, kept twice)

The size does not change: the Pokédex flags 201-296 take 24 of the 69 reserved bytes. Offsets are those of the play copy
(`sGXExtPlay` `$b530`); the saved copy (`sGXExtSaved` `$b5b0`) is the same 128 B at +`$80`, followed by its checksum at
`$b630`.

| Field | Play copy | Saved copy | Size |
|---|---|---|---:|
| Day Care slot 2 and breeding fields (9.0) | `$b530-$b56a` | `$b5b0-$b5ea` | 59 |
| **`sGXDexOwnedExt`**: dex 201-296 owned (bit n-201) | `$b56b-$b576` | `$b5eb-$b5f6` | 12 |
| **`sGXDexSeenExt`**: dex 201-296 seen | `$b577-$b582` | `$b5f7-$b602` | 12 |
| `sGXExtReserved` (shrinks from 69 to 45, still 0) | `$b583-$b5af` | `$b603-$b62f` | 45 |

**Why 296.** The Pokédex has 193 entries today and Johto adds about 94 species, so Johto's numbers run 194 to about 287:
flags 1-200 stay in WRAM (25 B, the 7 spare bits cover 194-200) and 201-296 sit here. Extending to 384 would need 46 B
and is not planned. `IsV3ExtBlock` (which tests that the reserved bytes are 0, and only plain-checksum files reach it, whose dex bytes
are 0) needs no change; `b63_layout` takes the new field list.

### New SRAM bank 1 blocks (the tail from `$b631`, 2,511 B free)

Each block follows the pattern of `sGXExtPlay`: a **play copy** the game reads and writes, a **saved copy** that only a save
writes (a reset without saving returns the last saved state, so a deposit cannot be duplicated by a reset) and a checksum
(`CalcCheckSum` of the saved copy). **A bad saved checksum is not a reason to zero a block** (review I4): a power cut while the
saved copy was being written leaves the play copy intact, so the loader keeps the play copy when it is well formed (PC:
count at most 50 and `$FF` at offset `1 + 2n`; Johto: format byte 1), copies it to the saved copy and reseals; only an ill-formed
play copy is zeroed. **A never-written tail** is `$FF` on many emulators and carts, and 256 bytes of `$FF` have a *valid*
checksum (`CalcCheckSum` of 256 x `$FF` is `$FF`), so the format byte and the PC count and terminator are what makes a
block valid, never the checksum alone. **New Game clears both play copies** (the saved copies follow at the first save); the
vanilla starting POTION is added through the redirected PC routines, so after the clear. **Save order (changed in 11.1, review I2):** Main Data, **the PC block right after it**
(its saved copy carries a count of `$FF` while it is copied and the real count last, so a cut inside it keeps the play copy), then the party and
boxes as today, the GX block and, from 11.6, the Johto block (right after the PC block, whose saved copy is invalidated first: see "As built in 11.6", review M2). A cut between Main Data and the PC block would leave the new bag with the old
PC list; that window is the few cycles (about 12 us) between the main checksum and the first store, not the 50 ms that the copies of the box,
the party and the GX block take. The migration's own order is different (below).

| Block | Play | Saved | Checksum | Size |
|---|---|---|---|---:|
| **PC items (W1)** `sGXPCItems*` (count byte, 50 pairs, terminator: `wNumBoxItems` and `wBoxItems` as they are) | `$b631-$b696` | `$b697-$b6fc` | `$b6fd` | 102 + 102 + 1 |
| **Johto block** `sGXJohto*` | `$b6fe-$b7fd` | `$b7fe-$b8fd` | `$b8fe` | 256 + 256 + 1 |
| free | `$b8ff-$bfff` | | | 1,793 |

W1 keeps the pattern's rules: SRAM stays enabled and bank 1 selected for every PC item menu path (about 9 direct references
in 4 files plus the generic inventory routines, which the earlier 14 and 17 counts included), and the RTC register select
is never left on.

**Johto block, 256 B** (sizes frozen, names appended; a new file holds 0 everywhere **except offset 0, the format byte, which is 1**):

| Offset | Size | Content |
|---:|---:|---|
| 0 | 1 | block format (1) |
| 1 | 56 | scene byte of each map that has scenes (Crystal: 53 maps) |
| 57 | 4 | Johto Fly and visited flags |
| 61 | 24 | 3 roamers, 8 B each |
| 85 | 8 | fruit trees and Johto daily flags |
| 93 | 8 | Kurt and the Apricorn balls in progress |
| 101 | 8 | Bug-Catching Contest |
| 109 | 32 | rematch and tournament records |
| 141 | 115 | spare |

Johto event flags take free bits of `wEventFlags` (2,034 free of 2,560), so they need no new bytes.

### Other banks

SRAM bank 0 (sprite buffers, `$100` gap, Hall of Fame at `$a598`) and banks 2 and 3 (the 12 boxes, 1,453 B free each) are
**byte-identical to v5**. `GX_SAVE_VERSION` is 6 and the checksum key `$a5` stays, which is what makes 9.0 and 10.0 refuse the
file ("version above 5", `TryLoadSaveFile`).

## Transient allocation

`wGXScriptState` (`$d112-$d138`, 39 B, **unsaved**) belongs to the script VM and stays whole. 10.5c merged first, as
built, and its state is smaller than the spike's 20 + 5 + 1:

| `wGXScriptState` | Bytes | Owner |
|---|---:|---|
| VM state: bank, pos, var, flags, wait, talked, depth, 12 B stack, trainer, map | 22 | script VM (10.6 criterion: at most 24, met) |
| `wGXScriptTextFar` 5, `wGXScriptScene` 1, `wGXScriptCoordMap/X/Y` 3 | 9 | VM aux: the text stub, the debug scene byte (the Johto block replaces it), the coord-event memory |
| `wGXScriptSpare` | 8 | VM growth in 12.3 |

The rest comes from W1's range (table above), which is **saved**, so these rules hold:
1. The **67 transient bytes `$d546-$d588` are cleared after the PC items have left them, and before any species lookup** (review C2,
   amended at 11.4): `TryLoadSaveFile` runs `LoadMainData`, the version check, **`MigrateToV6` (a file older than v6: the PC
   items go to SRAM and the range is zeroed), `ClearGXTransient`**, then `UpgradeGXSave`, `RecalcPartyStats`, `LoadGXExtData` and
   `FinishMigration`, and clears once more at the end. The first plan cleared only at the end and ran `MigrateToV6` inside
   `FinishMigration`; with the species high bytes in this range, `RecalcPartyStats` read stale bytes (the PC items of a v5 file, the
   leftovers of a saved game) as high bytes. A new game clears them (`PrepareOakSpeech` already zeroes
   `wPlayerName` to `wBoxDataEnd`). `LoadMainData` itself must not touch the range.
2. The v5 to v6 step **zeroes the whole range (all 102 B) right after copying the PC items out**, because a v5 file holds the
   items there and the first game frame would read them as high bytes. The 35 persistent bytes start at 0.
3. No save can happen in a battle, so a persistent-in-battle byte (`wCurOpponentHi`, `wBattleMonSpeciesHi`) never reaches a file
   with a stale value, and rule 1 covers the rest. The three persistent species bytes (`$d589-$d58b`) and the wild-slot bytes
   are **not** cleared at load: they pair with saved fields.
4. They are in WRAMX bank 1 like `wGXScriptState` (`$d1xx` and `$d5xx`): code that runs with another bank mapped (the colour
   code, the follower palettes) maps bank 1 first. The stack rule is unchanged.

**Species high bytes, transient** (23 B at `$d546`): `wCurSpeciesHi`, `wCurPartySpeciesHi`, `wPokedexNumHi` (= `wNamedObjectIndexHi`),
`wMonHIndexHi`, `wEnemyMonSpeciesHi`, `wEnemyMonSpecies2Hi`, `wBattleMonSpeciesHi`, `wBattleMonSpecies2Hi`, `wCurOpponentHi`,
`wCapturedMonSpeciesHi`, `wWholeScreenPaletteMonSpeciesHi`, `wFollowerTilesSpeciesHi` (12 single bytes) and `wSpecies16Tmp` (word):
14 B, the spike's list. Then `wEvoOldSpeciesHi`, `wEvoNewSpeciesHi`, `wTradedPlayerMonSpeciesHi`, `wTradedEnemyMonSpeciesHi` and 5 spare.
**Persistent** (`$d589`): `wFossilMonHi`, `wPlayerStarterHi`, `wRivalStarterHi`. Scratch bytes are **consumed and
cleared** by the routine that reads them (`GetMonHeader`, `GetMonName`, `PlayCry`, the palette lookups); the persistent
ones are set in `InitBattleVariables` / `InitOpponent` and cleared at the end of a battle (the spike's convention).

**Move high bytes** (16 B at `$d55d`, one byte each with the bit in bit 0: unpacked on purpose, because a byte costs nothing
here and packed bits would cost code in the Battle Core, which has 587 B): `wBattleMonMovesHi`, `wEnemyMonMovesHi` (the four
slot bits of each side, bits 0-3), `wPlayerSelectedMoveHi`, `wEnemySelectedMoveHi`, `wPlayerMoveNumHi`, `wEnemyMoveNumHi`,
`wPlayerUsedMoveHi`, `wEnemyUsedMoveHi`, `wPlayerDisabledMoveHi`, `wEnemyDisabledMoveHi`, `wMoveNumHi`, `wChargeMoveHi`,
`wLinkSharedLastMoveHi`, `wMovesHi` (the slot bits of `wMoves` / `wMonHMoves`), 2 spare.

| Budget | Bytes |
|---|---:|
| Need: VM 31 + species 23 + moves 16 + move battle state 28 + persistent 3 + wild slots 20 | 121 |
| Have: `wGXScriptState` 39 + W1's range 102 | 141 |
| Left after the allocation | 8 (VM spare) + 12 (reserve) |

The fallbacks of the earlier plan (the 16 B in 10 small gaps, H1 = 10 B of HRAM) are not needed. WRAM0 itself keeps its 4 B
of empty tail.

## Order of the v6 step since 11.4 (note for 11.6)

`MigrateToV6` runs in `TryLoadSaveFile` **before** `UpgradeGXSave`, `RecalcPartyStats`, `LoadGXExtData`, `ConvertDayCare2Play` and `MigrateToV5`.
The Pokédex-extension write of 11.6 ("Order of writes in the v6 step", zero the extension in the play copy) must therefore not be added to
`MigrateToV6` as written: `LoadGXExtData` copies the saved copy over the play copy afterwards, and `ResetGXExtData` (a file older than v3) zeroes
both. Write both copies and seal them, or do that part in `FinishMigration`, which runs after the load of the block.

**As built (11.4 e):** `sGXDexOwnedExt` / `sGXDexSeenExt` exist at `$b56b` / `$b577` and are read and written by `DexFlagAction` / `CountDexFlags`; the bytes are 0
in every v3 to v5 file (the reserved bytes were), so 11.6 needs no write for them. `DisplayContinueGameInfo` calls `LoadGXExtData` to count them from the saved copy.

## As built in 11.6

Step 11.6 (2026-12-04), tests in `save-compat/b116_save_v6.py`, `natures/b116_link_unit.py`, `link-v6/b116_link_pair.py`. What differs from the text of this page:

- **The Johto block** (`sGXJohto` `$b6fe`, saved `$b7fe`, checksum `$b8fe`; `SaveGXJohto`, `LoadGXJohto`, `EmptyGXJohtoPlay` in `engine/menus/save.asm`) is built **idempotently by the load**, not
  inside `MigrateToV6`: `LoadGXJohto` runs at `.loaded` of `TryLoadSaveFile` for every version (a v5 file just migrated, a v6 file of an 11.x dev build, a file whose tail is `$FF`). The commit of
  the v6 step is therefore unchanged, and a cut between it and the block is repaired by the next load. A format byte of 1 makes a block valid, never the checksum (256 x `$FF` has a right one).
- **Recovery** (review I4): the saved copy becomes the play copy when its format byte and checksum are right; otherwise the play copy is kept when its format byte is right and is copied to the
  saved copy; only when both are ill formed is a new block made (format byte 1, zeros). `SaveGXJohto` writes the saved copy's format byte 0 first and the real one last, so a cut anywhere in the copy leaves a
  block that the loader rejects and the play copy (the newer one) is recovered. (A saved copy with a good format byte and a bad checksum, together with an ill-formed play copy, becomes a new block:
  the page says only a well-formed play copy is kept.)
- **New Game** (review I6): `ClearGXExtPlay` empties the Johto play copy (format byte 1, zeros) with the extension block's and the PC list's; the saved copies stay until the first save.
- **Save order changed once more:** the Johto block is saved **right after the PC block** (Main Data, PC block, Johto block, current box, party, GX block), not last. Its scene bytes pair with the event
  flags of Main Data. Review M2 corrected the first estimate (the window was the whole of `SaveGXPCItems`, about 2.4 ms, not the 256-byte copy): `SaveGameData` now calls `InvalidateGXJohtoSaved` (one store,
  the saved copy's format byte 0) right after `SaveMainData`, so the window in which a cut leaves the new flags with the old scenes is a few dozen cycles (about 25 us, the PC block's own about 12 us grew by the same
  call), and a cut anywhere after it recovers the play copy for both blocks. The residual window is a cut between the main checksum and that store, as the PC block's always was.
- **Review M1:** `MigrateToV6` zeroes both Johto format bytes at the commit point (next to `wJohtoBadges`), so the sound block that a 10.0 New Game left in the cartridge tail (10.0 never touches it)
  is not adopted by the migrated file (`b116_save_v6.py` G; idempotent: a cut before the commit leaves a v5 file that migrates again).
- **Review I1:** `TradeCenter_Trade` sets `wTradedPlayerMonSpeciesHi` (`GetPartyMonSpecies16`, read before `wTradedPlayerMonSpecies` is stored: it shares its address with `wTradingWhichPlayerMon`) and
  `wTradedEnemyMonSpeciesHi` (the `d` of `GetEnemyMonSpecies16`); `Trade_Cleanup` clears both, `InGameTrade_DoTrade` keeps them across the animation. The 11-11 pair asserts the picture, cry and name of a 256+ species on both
  Game Boys (`b116_link_pair.py`).
- **Review M3:** a species `$0100` or a move `$100` is no id (`FIRST_NEW_SPECIES` / `FIRST_NEW_MOVE` = `$101`): the three guards (`LinkBoundBigIds`, `LinkBigSpeciesUnknown`, `LinkMovesUnknown`) and the model
  treat low byte 0 as unknown. An over-bound high bit is still cleared, which leaves the low byte as a Kanto id (a hacked partner only).
- **Review M5 (a choice, not a bug):** each side checks only its own party against the shared bound, so a build with a bigger bound facing 11.0 refuses its own 256+ party and returns to the room while
  11.0 starts its battle and waits (the old Red / 8.0 pattern). Making each side refuse also when the partner's party exceeds the bound would stop both together; not done in 11.0 (no 256+ party exists in the release).
- **The dex extension needs no write.** `sGXDexOwnedExt` / `sGXDexSeenExt` are zero in both copies of every v3 to v5 file (tested on all the fixtures), so the v6 step does not touch them (writing
  the saved copy would have meant resealing a block whose checksum might have been wrong on purpose); a v2 file gets an all-zero block from the existing chain. They survive a load and a save in both copies
  (the full-box fixture).
- **The downgrade rule** is the existing one: a build refuses a file whose version is above its own (`cp GX_SAVE_VERSION + 1`), status 1, cartridge RAM untouched (9.0 and 10.0 refuse v6: `b111_v6_downgrade.py`;
  this build refuses a stamp of 7: `b116_save_v6.py` D).
- **Link v6: `n = 7`, bytes 5 and 6, not `n = 6`, bytes 4 and 5** (below, and [link-protocol.md](link-protocol.md#link-v6-110)): the plan numbered the new bytes without 10.0's data level at payload byte 4.
  Entry byte 4, the guards, the own-party restore and `InitMonGXBytes` are as planned. The Pokémon Center attendant's 11.4 b refusal is gone (the check is against the partner's block).
- **Fixtures** (`save-compat/fixtures/v6/`, made by `make_v6_fixtures.py`): `v6_lot11int_pc50` (written by commit `e4c785dd`, a v6 file without the Johto block) and `v6_gx110_fullbox` (the debug ROM,
  267 Pokémon in every place a save holds them, species and moves of 256+, the dex extension filled). `b111_v6_migration`'s model (`v6_tools.v6_model`) now includes the Johto block; the older v3 to v5
  fixtures (6.8, 6.9, 7.0, 8.0, 9.0, 9.0.1, 10.0) go through it byte for byte as before. The "bank 1 after the block" checks of the older tests start after the Johto block.

## Link v6

The Cable Club exchange is the 200-byte patch list ([link-protocol.md](link-protocol.md)): stock list 0-149, the v4 side
channel at 150 (35 B), the `GXE` extension block at 185 (9 B in 9.0). v6 changes two things, and no field of the Gen 1
party block:

> **As built in 11.6: the block is `n = 7`.** Payload byte 4 stays 10.0's data level; the species bound is byte 5 and the move bound byte 6 (12 bytes, 197 of 200). The text below keeps the plan's numbering
> for the reasoning; read "payload byte 4" as 5 and "5" as 6 in the table and the rules.

1. **Side channel entry byte 4** (struct byte 26, "always 0" in 7.0 to 9.0; 7.0 and 8.0 skip entry bytes 2-4, 9.0 skips byte 4
   and writes struct byte 26 = 0; the review decoded v6 lists with the real 7.0, 8.0, 9.0 and 9.0.1 ROMs and got byte-identical results) becomes `(move high nibble << 3) | species high byte`. The species
   high byte is at most 7 (ids below `$0800`), the nibble is struct byte 25 bits 4-7, so the byte is at most `$7F`: it
   can never be `$FD-$FF`, the serial protocol's bytes. Species, moves and ball keep their old entries.
2. **Extension block, `n = 6`** (`LINK_EXT_PAYLOAD_LENGTH` 6, 11 B, offsets 185-195; the exchange is 150 + 35 + 11 = 196 of
   200 and the `ASSERT` holds): payload bytes 0-3 are 9.0's, **unchanged in meaning**, bytes 4 and 5 are new. `n >= 6`
   **is** the "I am an 11.0" signal, as `n >= 4` was for 9.0 (8.0 and 9.0 accept any `n` below 11).

| Payload byte | Content |
|---|---|
| 0 | last move ID known, **stays `$C5`**: a 9.0 reads it as its bound, so sending `$45` (the low byte of `$145`) would refuse every move above `$45` |
| 1 | last item ID known (`NUM_ITEMS`, grows with Johto's items; a 9.0 takes the minimum of both) |
| 2, 3 | ability slots, as 9.0 |
| 4 | **highest species id above `$FF` this build knows, minus `$FF`** (0 = none: 11.0 itself, before Lot 13 brings the data), at most `$7F`, so the highest species a block can advertise is `$17E` (126 new ids) |
| 5 | **highest move id above `$FF` this build knows, minus `$FF`** (review I2): 0 until the effects of the new moves are final, then up to `$47` for `$146`. Link battles are lockstep, so a move is exchangeable only when both builds compute it identically, which no step of Lots 11-16 guarantees for the 70 effects before they are written; the byte lets 11.0 advertise none and a later build advertise all, instead of a release gate |

Rules (the D4 guards), in `CheckLinkTradeMon` and `CheckLinkBattleParty`:

| Partner | Species | Moves | Ball, item, slot |
|---|---|---|---|
| 11.0 or later (`n >= 6`) | up to `$FF` + its payload byte 4 | up to `$FF` + its payload byte 5 | as 9.0 |
| 9.0 / 10.0 (`n` = 4) | none above `$FF` | none above `$C5` | as 9.0 |
| 8.0 / 7.0 / Red, Blue, Yellow, a partner without a channel | none above `$FF`; **the existing rules for a partner without a channel apply first** (decision, review M9: this page does not widen them, and the rule of [the plan](johto-engine-plan.md) that Red, Blue and Yellow only exchange the 151 stays whatever it is today) | none above the last they know (as today) | as today |

A refused Pokémon or party is refused with the existing texts: the move text ("ne connaît pas"), and the same text with the
species name for a species. The refusal happens **before** a trade is chosen or a battle starts, from the block just
received, so an older partner never plays a Pokémon whose low byte it would read as another species. The old partner
does see our party list once (the exchange is simultaneous); it holds low bytes only, and our side cancels. Link battles
stay lockstep: both sides compute the same battle because held items and abilities are off there and the 9-bit moves and
species are in the data that was exchanged.

**Our own party comes back whole (review I3).** 9.0's `DecodeLinkMon` restores our own struct byte 25 from the masked entry byte 3 and
writes byte 26 = 0 for every struct it decodes, ours included, and `InitMonGXBytes` writes byte 26 = 0 for `NEW_MON_LINK`. Kept
as they are, **every Cable Club session, even with a Gen 1 partner, would strip our 9-bit moves and species high bytes**. 11.6
therefore: (1) our own party's byte 26 and byte 25 high nibble are restored from the entry byte 4 saved in `wLinkOwnSideChannel`,
whatever the partner; (2) a **received** struct takes byte 26 and the nibble from its entry byte 4 only from an `n >= 6` partner
(and only within the advertised bounds), else 0; (3) `InitMonGXBytes` keeps byte 26 and the nibble for `NEW_MON_LINK`. Test: our party
with a `$01xx` species and a `$1xx` move, a session with a Gen 1, a 9.0 and an 11.0 partner, our party compared byte for byte.
The link fixtures cover Gen 1, 8.0, 9.0 and 11.0 partners (11.6).

## The id plans

### 9-bit moves

> **As built in 11.5** ([moves16.md](moves16.md), [johto-engine-plan.md](johto-engine-plan.md#115-as-built)): the ids are `$101-$146` (`$100` can never be a move: a low byte of 0 ends
> a move list), the packed high bits keep byte 25's layout, I1 is done, the machines of an old bag and PC box move into the bits at every load; the item ids of the machines are not
> retired yet.

Moves `$101-$146` (**70 new**, [table](#the-70-new-moves)), animation ids unchanged (`$C6-$EA`), `CANNOT_MOVE` `$FF`: **M1 is not
needed**. A new move reaches the animation code through a table of ROMX (one byte per new move: an existing animation to
reuse, or one of the 20 free animation ids `$EB-$FE`); `wAnimationID` stays 8 bits.

**Static scan of the 8-bit move sites** (`tools/gx/move_width.py --files`, 2026-12-03): **272 lines in 38 files** that name a
symbol carrying a move id (the struct field `Moves`, `wPlayerSelectedMove`, `wEnemyMoveNum`, `MON_MOVES`, ...). The plan's
"about 300" held.

| Area | Sites | Files |
|---|---:|---:|
| `engine/battle` (core 94, effects_gx 15, abilities_iv 11, trainer_ai 9, effects 8, abilities 6, then 14 files of 1-4) | 176 | 22 |
| `engine/pokemon` (learn_move 5, status_screen 5, evos_moves 4, happiness 4, add_mon 3, breeding 3, daycare_exp, bills_pc) | 26 | 8 |
| `engine/items` (item_effects 20, tmhm 2, tms 2) | 24 | 3 |
| `engine/events` (move_tutor 14, heal_party 3, quality_of_life 2) | 19 | 3 |
| `engine/overworld` (field_move_prompt 7, daycare_exp 2) | 9 | 2 |
| `engine/menus` (text_box 4, start_sub_menus 2), `engine/link` (link_gx 6), `engine/debug` (debug_party 6) | 18 | 4 |
| **Total** | **272** | **38** |

Beyond the scan, the **data tables** that hold an 8-bit move id need a format decision in 11.5: `data/moves/moves.asm`,
`names.asm`, `animations.asm`, `tutor_moves.asm`, `hm_moves.asm`, `field_moves.asm`, `special_moves.asm` (a bitmap indexed
by `move - 1`: 9 more bytes), the learnsets of `data/pokemon/evos_moves.asm` (`db level, move`: **bit 7 of the level byte**
is free, levels stop at 100, and can carry the high bit), `data/trainers/special_moves.asm` and `move_choices.asm`,
`data/battle/critical_hit_moves.asm`, the tutor and tutor-price tables. The level-1 moves of a new species go in its
learnset (`WriteMonMoves` already reads it up to the Pokémon's level), so `BASE_MOVES` stays `NO_MOVE` for them.
**TM01-50 and HM01-05 stay Kanto's 55 moves**: `TechnicalMachines` is a byte table and the base stats carry a 7-byte
learnable bit field per species, so no Johto TM exists in Lots 11-16; a new species learns its new moves by level and
from the tutors.

`move_width.py` counts the sites in `make check` against `tools/gx/move_width_baseline.json` (a file may not gain one) and
must reach 0 at 11.5; an 8-bit access that is meant carries `; move-lo ok`.

### Species ids

Species `$0100` and above, **appended**: no existing id changes (Kanto `$01-$C4`, `EGG` `$C5`, `OPP_ID_OFFSET` `$C8` until 11.2
removes it). Two rules on the **low byte** of a new id, both permanent (review M4): it is **never `$00`, `$C5` or `$FF`**,
because model H keeps only the low byte in `wPartySpecies` / `wBoxSpecies` / `wEnemyPartySpecies`, where `$00` is the end of
an empty slot, `$C5` the EGG marker and `$FF` the list terminator (so `$0100`, `$01C5` and `$01FF` are never species); and,
until 11.2, never `$C8-$FE` either, because `InitBattleCommon` read a low byte of 200 or more as a trainer (spike risk 4).
**11.2 lifted that rule** ([trainers.md](trainers.md)): `wCurOpponent` stayed a byte, a trainer battle is the marker `$FF` (already
excluded) and the class is in `wTrainerClass`, so `$C8-$FE` are species low bytes like any other. Johto's species all have a high byte of 1 (94 and their relatives fit in the other ids
of `$0101-$01FE`), and its dex numbers run 194 to about 287, so the dex flags above (1-200 in
WRAM, 201-296 in the extension block) cover them and the link's 3-bit high byte is ample.

`species_width.py` counts **701 lines in 133 files** today (`tools/gx/species_width.py --files`; the spike counted 746 with
a hand-made list), by area: `engine/battle` 159, `engine/pokemon` 148, `engine/movie` 76, `engine/menus` 59,
`engine/events` 59, `scripts` 47, `home` 39, `engine/items` 32, `engine/gfx` 27, `engine/overworld` 18, `engine/link` 16,
`color` 12, the rest 9 (the list now includes the starters, the fossil and the wild slots). `make check` fails when a file gains a site; the count must reach 0 at the end of 11.4, and the marker
`; species-lo ok` means "this access is meant to be 8 bits". **The checkers are name heuristics** (review M10): 0 sites does
not mean done. They miss `wNamedObjectIndex` used as a move id (`GetMoveName`), reads relative to `hl` on a struct, `cp SPECIES`
and `NUM_POKEMON` loops; the debug ids at or above `$100` (test species, test moves) in the suites stay the real gate.

### Items: I1, and the machine ids

Items today: 161 (`$01-$A1`), 14 elevator floors (`$A2-$AF`), **20 free** (`$B0-$C3`), HM01 `$C4`, TMs up to `$FA`. Johto's maps
and marts name about **63 items GX lacks** (Apricorns and the Apricorn balls, the Crystal key items, berries, held items,
mail: counted from `pokecrystal` maps, marts and events), so 20 is short, and so is 34.

- **I1: the 14 elevator floors leave the item list** (+14 = 34 free). They are in no bag by construction (the comment of
  `item_constants.asm`), so no save is touched. Sites: **36 lines in 9 files**: `constants/item_constants.asm`,
  `data/items/{key_items,names,prices}.asm`, `data/predef_pointers.asm`, `engine/events/elevator.asm`,
  `engine/items/item_effects.asm` (3), and the three elevator scripts (`CeladonMartElevator` 8, `RocketHideoutElevator` 6,
  `SilphCoElevator` 14). The elevator menu gets its own floor list.
- **Machine ids retire** (+55 = 89 free, 63 needed). The TM **bits** exist already, but the 55 machines still have **item
  ids** (`$C4-$FA`, "unchanged" per [tm-case.md](tm-case.md)) that scripts, marts, item balls and `GiveItem` name, so the ids
  are not free yet. About **130 lines in 70 files** name them (30 object-data files for ground TMs, 28 scripts, `marts.asm`,
  `prizes.asm`, and the TM case, list menu and item-name code). 11.5 retires the ids by giving every data site that names a
  machine a machine-typed form (a `tm_item` macro that emits the site's own give or sell path) instead of an item id,
  and by removing the `cp HM01` tests that today mean "this id is a machine". **This is the one part of D6 that is bigger
  than the plan said** (the review counted 151 lines in 68 files); if 11.5 finds it too large, the fallback is to keep the window and fit Johto's items in the 34 ids
  (cut about 29: the mail and the cosmetic boxes and bows first), which loses content but changes no save.
- **The machines still in a v5 bag or PC box must reach the bits before their ids are reused**, or an old bag entry would read
  as a Johto item. Today the bag is migrated when it is opened (`MigrateBagMachines`) and the PC box keeps its machines until
  withdrawn. **This part is idempotent and has no version gate**: it runs at every load of a file that still holds a machine in
  either list (bits set, entries removed), and it lands in 11.5 with the retirement, not with the stamp. Collapsing to one bit
  loses the extra copies of a machine (9.0's `MigrateBagMachines` already did; there is no sell value to keep), and the TM CASE
  is given when the bits become non-zero (`GiveTMCaseIfMissing`), as on the bag path.
- **HM06 and HM07 are not machines** was the plan's line, written before Lot 15d (the field moves are gated by a badge and Crystal's TMs "are not
  planned"). **Superseded by Lot 15d**, below: Crystal's 33 TMs and the two HMs are machines 56-90 and the case grew by 5 bytes.

#### As built in Lot 15d (the machine ids retire, the v7 stamp)

The first release that writes anything 11.0 cannot read stamps v7 by an identity migration (rule 5 below); Lot 15d is that release (new item ids
`$C4-$D0` in a bag, TM bits above 55, a Johto block already in v6 files of the development builds), so it implements the stamp and uses it as the gate
of the machine migration, which cannot be ungated any more (a bag entry `$C4` is a machine in a v6 file and BLACKBELT_I in a v7 one).

- `GX_SAVE_VERSION` is 7; `GX_V6_VERSION` (6) is what `MigrateToV6` and `UpgradeGXSave` build. `TryLoadSaveFile` calls `MigrateToV7` last (after the Johto
  block): a file below 7 gets `MigrateMachinesToBits` (the PC list's play copy in SRAM, the bag and the bits in WRAM), then `SaveMainData` (version still 6), `SaveGXPCItems`,
  and last `SaveMainData` with the version 7 (the commit). Order and cuts: [as the routine's comment](../engine/menus/save.asm) says, nothing is lost at any cut (the PC
  saved copy keeps its machines until the bits are saved; `LoadGXPCItems` prefers a sound saved copy), and the next load repeats the step to the same result
  (`b15d_save_v7`: the RAM captured at each save of the step, and a cut inside the PC copy, load to the uninterrupted file).
- **Layout.** `wTMCaseFlags` stays 7 bytes (bits 0-55: machines 1-56); `wTMCaseFlags2` is the first 5 bytes of the persistent reserve of W1's range
  (`wGXV6PersistentReserve` 10 to 5 bytes): bits 56-95, saved with Main Data, zero in every older file. `NUM_ITEMS` is `$D0`; `KeyItemFlags` has
  `(NUM_ITEMS + 7) / 8` = 27 bytes. No SRAM address moves.
- **The gate.** 11.0 refuses v7 untouched ("file destroyed", `b116_save_v6` D now tests a v8 file against this build, and the 11.0 behaviour is the one
  `b111_v6_downgrade` pins for 9.0 and 10.0); this build loads every older file, writes it back as v7 at once, and never again reads an item id `$C4-$FA` as a
  machine. A player who then saves on 11.0 over a v7 file loses nothing the stamp promises: the file is refused.
- **Held items and the link.** A machine is never held (`IsItemHoldable` stops at `NUM_ITEMS`, `ITEM_MACHINE` `$FD` is above it). A partner's byte above the
  shared item bound (min of both builds' `NUM_ITEMS`, [link-protocol.md](link-protocol.md)) becomes "no item", so a machine id of an old build, or an id this build gave to
  a new item, never crosses to a partner that does not know it.

### The 70 new moves

Crystal's own order, the French names of `pokecrystal-mobile-fra`; the 70 are exactly the Crystal moves (to BEAT UP, `$FB`
in Crystal) that GX lacks (`FAINT_ATTACK` is GX's `FEINT_ATTACK`). All names fit the 12 letters of the FIGHT menu.

| Id | Move | French (Crystal, 12 letters at most) | Crystal # |
|---|---|---|---:|
| `$101` | `SKETCH` | GRIBOUILLE | 166 |
| `$102` | `TRIPLE_KICK` | TRIPLE PIED | 167 |
| `$103` | `THIEF` | LARCIN | 168 |
| `$104` | `SPIDER_WEB` | TOILE | 169 |
| `$105` | `MIND_READER` | LIRE-ESPRIT | 170 |
| `$106` | `NIGHTMARE` | CAUCHEMAR | 171 |
| `$107` | `FLAME_WHEEL` | ROUE DE FEU | 172 |
| `$108` | `SNORE` | RONFLEMENT | 173 |
| `$109` | `CURSE` | MALEDICTION | 174 |
| `$10A` | `FLAIL` | FLEAU | 175 |
| `$10B` | `CONVERSION2` | ADAPTATION2 | 176 |
| `$10C` | `AEROBLAST` | AEROBLAST | 177 |
| `$10D` | `COTTON_SPORE` | SPORE COTON | 178 |
| `$10E` | `REVERSAL` | CONTRE | 179 |
| `$10F` | `SPITE` | DEPIT | 180 |
| `$110` | `POWDER_SNOW` | POUDREUSE | 181 |
| `$111` | `PROTECT` | ABRI | 182 |
| `$112` | `MACH_PUNCH` | MACH PUNCH | 183 |
| `$113` | `SCARY_FACE` | GRIMACE | 184 |
| `$114` | `BELLY_DRUM` | COGNOBIDON | 187 |
| `$115` | `SLUDGE_BOMB` | BOMB-BEURK | 188 |
| `$116` | `MUD_SLAP` | COUD'BOUE | 189 |
| `$117` | `OCTAZOOKA` | OCTAZOOKA | 190 |
| `$118` | `SPIKES` | PICOTS | 191 |
| `$119` | `ZAP_CANNON` | ELECANON | 192 |
| `$11A` | `FORESIGHT` | CLAIRVOYANCE | 193 |
| `$11B` | `DESTINY_BOND` | PRLVT DESTIN | 194 |
| `$11C` | `PERISH_SONG` | REQUIEM | 195 |
| `$11D` | `ICY_WIND` | VENT GLACE | 196 |
| `$11E` | `DETECT` | DETECTION | 197 |
| `$11F` | `BONE_RUSH` | CHARGE-OS | 198 |
| `$120` | `LOCK_ON` | VERROUILLAGE | 199 |
| `$121` | `GIGA_DRAIN` | GIGA-SANGSUE | 202 |
| `$122` | `ENDURE` | TENACITE | 203 |
| `$123` | `ROLLOUT` | ROULADE | 205 |
| `$124` | `FALSE_SWIPE` | FAUX-CHAGE | 206 |
| `$125` | `SWAGGER` | VANTARDISE | 207 |
| `$126` | `MILK_DRINK` | LAIT A BOIRE | 208 |
| `$127` | `SPARK` | ETINCELLE | 209 |
| `$128` | `FURY_CUTTER` | TAILLADE | 210 |
| `$129` | `STEEL_WING` | AILE D'ACIER | 211 |
| `$12A` | `MEAN_LOOK` | REGARD NOIR | 212 |
| `$12B` | `SLEEP_TALK` | BLABLA DODO | 214 |
| `$12C` | `HEAL_BELL` | GLAS DE SOIN | 215 |
| `$12D` | `PRESENT` | CADEAU | 217 |
| `$12E` | `SAFEGUARD` | RUNE PROTECT | 219 |
| `$12F` | `PAIN_SPLIT` | BALANCE | 220 |
| `$130` | `SACRED_FIRE` | FEU SACRE | 221 |
| `$131` | `MAGNITUDE` | AMPLEUR | 222 |
| `$132` | `DYNAMICPUNCH` | DYNAMOPOING | 223 |
| `$133` | `MEGAHORN` | MEGACORNE | 224 |
| `$134` | `BATON_PASS` | RELAIS | 226 |
| `$135` | `ENCORE` | ENCORE | 227 |
| `$136` | `PURSUIT` | POURSUITE | 228 |
| `$137` | `RAPID_SPIN` | TOUR RAPIDE | 229 |
| `$138` | `SWEET_SCENT` | DOUX PARFUM | 230 |
| `$139` | `VITAL_THROW` | CORPS PERDU | 233 |
| `$13A` | `MORNING_SUN` | AURORE | 234 |
| `$13B` | `SYNTHESIS` | SYNTHESE | 235 |
| `$13C` | `MOONLIGHT` | RAYON LUNE | 236 |
| `$13D` | `CROSS_CHOP` | COUP-CROIX | 238 |
| `$13E` | `TWISTER` | OURAGAN | 239 |
| `$13F` | `MIRROR_COAT` | VOILE MIROIR | 243 |
| `$140` | `PSYCH_UP` | BOOST | 244 |
| `$141` | `EXTREMESPEED` | VIT.EXTREME | 245 |
| `$142` | `ANCIENTPOWER` | POUV.ANTIQUE | 246 |
| `$143` | `FUTURE_SIGHT` | PRESCIENCE | 248 |
| `$144` | `ROCK_SMASH` | ECLATE-ROC | 249 |
| `$145` | `WHIRLPOOL` | SIPHON | 250 |
| `$146` | `BEAT_UP` | BASTON | 251 |

## The migration rule

This is the rule for v6 and for every later layout change:

1. **A save-layout break is acceptable only with a migration** that carries every existing save forward, with nothing
   lost: position, follower, clock, events, toggles, Pokédex, items, the Hall of Fame (the one deliberate collapse is the extra copies of a machine, above).
2. **In the game, at first boot, is the preferred form.** It is how v3 to v4 (7.0) and v4 to v5 (9.0) worked.
3. **An offline converter in the web page is the fallback**, used only when the new layout cannot be written in place
   (for example when the old and the new layouts never fit in the 32 KiB of SRAM together, as a rebase on pokecrystal
   would have forced). The page already reads the player's ROM to pick the patch; it would also take the `.sav`, return a
   converted file and keep the original. v6 does not need it: its changes are zero in a v5 file, or a copy of 102 B, or
   the machines of the bag and the PC box moved into the existing bits.
4. **Power-cut safe.** Each bank's version mark is written last, so a cut at any write leaves a file that migrates again
   from the start (idempotent), as `b93_power_cut.py` proves for v5.
5. **No way back.** An older build refuses a newer file ("file destroyed", nothing written, `TryLoadSaveFile`); 9.0 and
   10.0 refuse any version above 5, 11.0 any version above 6. A player who starts a New Game on an older build and saves overwrites the file: the
   warning of [natures.md](natures.md) still applies.
   **The stamp rule (review I2 of 11.6).** The refusal works by the version byte alone, and 11.0 is the first v6 release: its behaviour towards every
   later v6 file is fixed the day it ships. So **the first release that can write anything 11.0 cannot read stamps version 7 through an identity
   migration** (a step that moves no byte and only raises the stamp, at the load, last, like every step). "Anything 11.0 cannot read" is: a map id above
   11.0's last, a species or a move of 256 and above beyond 11.0's tables, an item or a machine it lacks, a Johto block whose format byte is not 1, any new
   use of a reserved field. Without the stamp, 11.0 would load such a file and crash or re-save it damaged (a block of format 2 would even be rebuilt
   empty by `LoadGXJohto`, not refused). The same rule applies to each later release against the one before it. "No layout change until Lot 16" stays
   true: only the stamp moves. 11.0 itself already refuses a stamp of 7 and above, untouched (`b116_save_v6.py` D). The release checklist of 11.7 and of
   every later release carries this line: *does this build write a value the previous release cannot read? then stamp the next version.*

```mermaid
stateDiagram-v2
    [*] --> v2: 5.11 file
    [*] --> v3: 6.8 / 6.9 file
    [*] --> v4: 7.0 / 8.0 file
    [*] --> v5: 9.0 / 9.0.1 / 10.0 file
    v2 --> v3: existing steps
    v3 --> v4: MigrateToV4
    v4 --> v5: MigrateToV5
    v5 --> v6: first load of 11.0, one way
    v6 --> v6: save
    v6 --> Refused: 9.0 / 10.0 (version above 5)
    note right of v5
        W1 copies the 102 B of PC items to SRAM, machines of the bag and PC become bits,
        both Johto format bytes zeroed (the block itself is built by the load that follows), GX_SAVE_VERSION stamped last.
        Every older file passes through the existing chain first, in one load.
    end note
```

**Two migrations, because of the schedule (review C2).** The W1 copy is the only non-idempotent, version-gated part of v5 to
v6: until it and the stamp land together, a dev build would read a v5 file's PC items from an empty block, and a file that
build saved would still say v5 with nothing in `$d546`. So:

- **The v6 step (11.1, version-gated: v5 only):** build the PC block, copy the PC items from WRAM into it, zero `$d736` and the
  102 bytes of `$d546-$d5ab`, stamp `GX_SAVE_VERSION` = 6. W4 lands in the same step (nothing writes `$d736` any more).
- **Idempotent steps (no version gate, run on every load that needs them):** the Johto block built when absent or ill-formed
  (11.6), the machines of the bag and PC box moved into the bits (11.5), the Johto flag bits of the unnamed event-flag tail zeroed
  (see I5 below), the transient clear (rule 1). They can land later without a second version.

**Order of writes in the v6 step.** Everything that can be done without touching the old copy is done first:
1. build the PC block: copy the PC items (`wNumBoxItems` and `wBoxItems`, still intact in WRAM because the clear of rule 1 runs
   after the migration) into the play copy, then the saved copy with its checksum, and verify it byte for byte;
2. (as built in 11.6) zero the two Johto format bytes, play and saved, so that a stale block of the cartridge tail is not adopted (the block itself is
   built by the `LoadGXJohto` that follows the commit; the Pokédex extension needs no write);
3. **zero `$d546-$d5ab` and `$d736` in WRAM**; struct bytes 25 and 26, `wLastBlackoutRegion` and the dex flags 201-296 are
   already 0 (proved on every v5 file the review could produce, 42 files from 9.0 and 9.0.1);
4. write Main Data last, with `GX_SAVE_VERSION` = 6. This write is the commit.

A cut before step 4 leaves a valid v5 file (old PC items still in Main Data) plus harmless new data that the next load
rebuilds, because steps 1-3 only read the old copy and write the new blocks.

## Tests and fixtures

- The `save-compat/` fixtures: `v2_ee879cef` and `v2_205ed4d4` (5.11), `v3_14480da6` (6.9), `v4_gx70`, `v4_gx80`, the
  moved-map saves, and the v5 file that the 9.0 migration writes. **None of them has a machine in the bag or the PC, a full PC,
  a gym won by play, or more than 5 event flags set** (review I5).
- **Added before 11.6** (the first four from 11.1, since the 11.1 migration needs them): a **10.0** file (the build most players migrate from); a **real gym
  victory** made by play or by the victory script (`$d736` set in the file, zero after the migration and after another Kanto gym
  win in 11.0); **50 PC items**; **machines with quantities above 1 in the bag and the PC**, from an 8.0 file continued by 9.0
  without opening the bag; **Day Care 2 in use** together with Johto dex bits.
- Added in 11.6: a **6.8** fixture (the v3 layout as 6.9, per [release.md](release.md)) and a **9.0.1** fixture, both built
  by the existing `make_*_save.py` from the real release ROMs, plus a copy of any real player save (never the original).
- Checks for each fixture after the load:
  - every struct byte equal to the old file's except the documented fields; byte 26 = 0, and bits 4-7 of byte 25 = 0;
  - the PC items byte-exact after the move (machines excluded once 11.5 lands), the TM bits equal to the old bits plus the machines that sat in the bag or the PC box, `$d546-$d5ab` and `$d736` zero after the load;
  - a bad PC or Johto saved checksum recovered from the play copy, an all-`$FF` tail rejected, a New Game clearing both play copies (review I4, I6);
  - **Johto event flags:** every Johto flag is unnamed in the 9.0 **and** 10.0 constants (a static rule, as `b103b_stable_ids` does for toggles), and the v6 step zeroes the unnamed tail of `wEventFlags` so no 2-5-flag fixture has to prove "2,034 free";
  - the Johto block zero with a valid checksum, region and blackout region 0;
  - CONTINUE on the same cell, with the follower;
  - a power cut at every write of the migration, and a downgrade refused by 9.0 and 10.0 with the cartridge RAM unchanged.
- A full-box stress fixture (260 Pokémon) and species and moves above 255 in the debug ROM, saved and reloaded.
- Link fixtures (`tools/gx/link_tools.py`) for Gen 1, 8.0, 9.0 and 11.0 partners: species and moves above what the partner
  knows are refused (D4), and the v6 block carries the high bytes between two v6 builds.

## Risks

| Risk | Answer |
|---|---|
| W1's access discipline: SRAM stays open during the PC item menus and the RTC register select must not be left on | the pattern of `sGXExtPlay`; tests on every PC item path (17 references in 9 files) |
| `b63_layout` reads the reserved bytes the dex extension now writes | update the layout test (`IsV3ExtBlock` needs no change) |
| A stale persistent high byte turns the next Kanto lookup into a new species | set centrally, cleared on use; `species_width.py` in `make check` |
| The migration cannot be undone | the fixtures above, and one release (11.0) that carries it alone |
| A transient byte in W1's range is saved with the file | cleared at load and by a new game, zeroed by the migration; `b110_v6_freeze.py` pins the range |
| Machine ids retire: a missed `cp HM01` or a bag entry read as a Johto item | the migration converts bag and PC machines first; `move_width`-style grep of `HM01` in 11.5; the TM case, mart and prize suites |
| A v6 link block read by 9.0 | payload bytes 0-3 keep their meaning, entry byte 4 is zeroed by 9.0 and ignored by 8.0; link fixtures for every partner |
