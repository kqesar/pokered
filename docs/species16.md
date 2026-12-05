# 16-bit species: the convention (11.4, model H)

Species ids are words from 11.4 on, with **no growth of any saved structure**: the high byte of a Pokémon in the party, a
box or the Day Care is struct byte 26 (`MON_SPECIES_HI`), and every transient variable has a `*Hi` companion byte in W1's
range ([save-v6-plan.md](save-v6-plan.md), "Transient allocation"). This page is the one place that says how a lookup routine
receives a species, so that sub-steps (b) to (g) of [johto-engine-plan.md](johto-engine-plan.md#29-migration-path-and-tests)
convert their call sites the same way. It was built in 11.4 step 1 (storage) and sub-step (a) (tables and helpers); the
spike it re-implements is `git show 9c1c57c0:docs/species16-spike.md` (never merged).

## The id space

| | Value |
|---|---|
| Kanto and GX species | `$01-NUM_POKEMON_INDEXES` (`$C4`), unchanged; `EGG` = `$C5` |
| New species | `FIRST_NEW_SPECIES` + k = `$0101` + k, in **Pokédex order**: the number of species k is `FIRST_NEW_DEX` (194) + k, so id and number differ by the constant `NEW_SPECIES_DEX_SHIFT` (`$3F`), with no table |
| Never a species | `$0100`, and any new id whose low byte is `$00`, `EGG` or `$FF` (the 8-bit species lists keep only the low byte, where those are the empty slot, the egg marker and the terminator) |
| Test species (debug ROM only) | `TEST_MON_1-3` = `$0101-$0103`, clones of BULBASAUR, CHARIZARD and MEWTWO; their low bytes are RHYDON, KANGASKHAN and NIDORAN_M, so an access that still reads 8 bits shows a Kanto species. The release has `NUM_NEW_SPECIES` = 0 until Lot 13 (done in 13a: 94 Johto species at `$0101-$015E`, and the 3 test species of the debug ROM moved after them, `$015F-$0161`, numbers 288-290: [johto-species-data.md](johto-species-data.md)) |

Why Pokédex order: Johto's ids are assigned in Lot 13, so nothing needs the id order to differ from the number order, and the
arithmetic costs 6 instructions where a table would cost a byte per species and a bank switch.

## Where the two bytes live

| Kind | Low byte | High byte |
|---|---|---|
| Party, box, Day Care, enemy structs | `MON_SPECIES` (byte 0) | `MON_SPECIES_HI` (byte 26; 0 in every v5 file) |
| Hall of Fame record | species | `HOF_MON_SPECIES_HI` (first spare byte, offset 13) |
| `wPartySpecies`, `wBoxSpecies`, `wEnemyPartySpecies` | low byte only | the struct's byte 26 at the same index |
| Transient variables | the 8-bit variable | `<name>Hi`, `ram/wram.asm` at `wGXV6Transient` (`$d546`, 23 B) |
| Saved variables (fossil, starters, wild slots) | the 8-bit variable | `wFossilMonHi`, `wPlayerStarterHi`, `wRivalStarterHi`, `wGrassMonsHi`, `wWaterMonsHi` (persistent part, `$d589`) |

`wPokedexNum` and `wNamedObjectIndex` are one byte, and so are `wPokedexNumHi` and `wNamedObjectIndexHi`.
Hi bytes live in WRAM bank 1: code that runs with another bank mapped (the colour code) maps bank 1 first.
The range is saved with Main Data, so a file holds the bytes as they were when it was saved, and a v5 file holds its PC items there:
`TryLoadSaveFile` moves the items (`MigrateToV6`) and clears the range before the first lookup (`RecalcPartyStats`), see
[save-v6-plan.md](save-v6-plan.md#transient-allocation).

## The register convention

A species or a Pokédex number is a word. **In a register it is `de`** (`d` = high byte, `e` = low byte). The routines that
already took a species in `a`, `b` or an 8-bit variable keep their signature, and take the **high byte from a named byte
that they consume (clear)**:

| Argument | Low byte | High byte (consumed) |
|---|---|---|
| `GetMonHeader` | `wCurSpecies` | `wCurSpeciesHi` |
| `GetMonName`, `GetName` (monster list) | `wNamedObjectIndex` | `wNamedObjectIndexHi` |
| `IndexToPokedex`, `PokedexToIndex` | `wPokedexNum` | `wPokedexNumHi`, in and out (the result is in the same two bytes) |
| a routine whose argument is a register: `PlayCry` (`a`), `GetGenderRatio` (`a`), `AbilityRow` and `GetSpeciesWeight` (`b`), `CalcSpDef` (`d`), `GetMonIconPointer`, `GetFollowerViewPointer`, `GetPartyMonSpriteID`, `GetEggGroups`, the `Breed*` lookups, the palette id routines | the register | `wCurSpeciesHi` |

**Consume and clear, at entry.** The routine that reads such a byte sets it to 0, **on every path, an early return included** (`PlayCry`,
the palette id routines and `GetMonPointer` clear it before they test for `EGG`). Review rule for every new consumer: take the byte before
the first branch. A caller that knows nothing about 16 bits never sets
it, finds it 0, and passes a species below 256: this is what keeps every Kanto path byte for byte as it was. The persistent
bytes (`wCurPartySpeciesHi`, `wEnemyMonSpeciesHi`...) are not consumed: they are the species of a battle or a menu, set where the
8-bit variable is set and copied into the argument byte (`ld a, [wCurPartySpeciesHi]` / `ld [wCurSpeciesHi], a`) before a call.
A converted writer of an 8-bit species variable must write its `Hi`; the checker (`species_width.py`) is how the rest is found.

**Three routines return a word instead of consuming one**, so the byte is not 0 afterwards and their caller clears it: `IndexToPokedex`
(for a number of 256 and above), `PokedexToIndex` (for every new species) and `LearnMoveFromLevelUp` (it hands `wPokedexNum` / `wPokedexNumHi`
back as it got them, for the evolution code that reads the species there next, step (d)). The callers that do not know about 16 bits are
safe only while the result fits in a byte; every converted caller of these three leaves the byte as it found it (`SpeciesToDex`, `GetMonPointer`, `LoadFrontSpriteByMonIndex` save and restore it) or clears it (`ShowPokedexData`).

**The guard.** The scratch bytes (`wCurSpeciesHi`, `wPokedexNumHi`) are 0 whenever the game is idle. `GX.guard_species_hi()` (harness; any test with
`GX_HI_GUARD=1`) records a violation each time the game reaches `OverworldLoop`, `DisplayTextID`, `DisplayBattleMenu`, `HandleMenuInput` or
`MainInBattleLoop` with one set, and `close()` prints a `FAIL` line for it. `b114b_species16_rest.py` runs the main flows with a test species in
the party under it; every converted sub-step (b) to (g) adds its flows there.

**The persistent bytes were step (b)'s trap, and are closed.** `wCurPartySpeciesHi` is read by nine converted routines and 53 lines wrote
`wCurPartySpecies` without it. 11.4 (b) converted every writer: a writer whose source has a companion byte copies it (`wEnemyMonSpeciesHi`,
`wEnemyMonSpecies2Hi`, `wEvoOldSpeciesHi`, `wCurOpponentHi`, `wBattleMonSpecies2Hi`, `wRivalStarterHi`...), a writer fed by a party, box or
enemy list takes the high byte from the struct (`GetPartyMonSpecies16`...), and a writer of a constant or of a table of 8-bit species
clears it. The writers that are not species writers at all (`wCurItem`, `wCurListMenuItem`: the union of the byte) leave it alone, and no
reader of the byte reads a value that an item flow wrote. The same holds for `wEnemyMonSpecies2Hi` (written by the battle's loaders and cleared
after a gift) and `wEvoOldSpeciesHi` (written by `TryEvolvingMon`).

## The helpers (`home/species16.asm`, ROM0)

| Routine | In | Out |
|---|---|---|
| `SpeciesToSlot` | `de` = species | `de` = 1-based row of a table with one row per species slot: ids `1..EGG` are their own slot, the new species follow `EGG` (`id - SPECIES_SLOT_SHIFT`). Keeps `bc`, `hl` |
| `GetSpeciesTableEntry` | `hl` = table, `bc` = row size, `de` = species | `hl` = its row. Keeps `bc` |
| `GetTableEntry16` | `hl` = table, `bc` = row size, `de` = 1-based slot | `hl` = `hl + (de - 1) * bc` (shift and add, 9 steps for 300 slots). Keeps `bc`. **A Pokédex number is its own slot**: a table in Pokédex order is indexed with the number in `de` |
| `SpeciesIsReal` | `de` = species | carry if it has data (`1..NUM_POKEMON_INDEXES` or a new species; not 0, `EGG`, the gaps) |
| `DexIsReal` | `de` = number | carry if `1..NUM_DEX_SLOTS` |
| `SpeciesToDex` | `de` = species | `de` = number, carry if it is a species with a number. Keeps `wPokedexNum` and `wPokedexNumHi` |
| `TakeSpeciesHi` | `[wCurSpeciesHi]` | `d` = it, the byte cleared. Keeps `e`, `bc`, `hl` |
| `GetStructSpecies16` | `hl` = a struct | `de` = its species word. Keeps `hl`, `bc` |

Two kinds of table, and which one a table is follows its consumer: **by species** (names, evolution pointers, abilities, wild items,
follower palettes, the Pokédex entry pointers, the tutor bit arrays: bit `slot - 1`) have a row for `EGG` and then one per new species;
**by Pokédex number** (base stats, base Sp. Def, gender, egg groups, egg cycles, egg species, egg moves, EV yields, follower views,
icon pointers, the Gen 1 pic tables, the cry headers, the party icon nybbles) have `NUM_DEX_SLOTS` rows. Every table asserts its
length against `NUM_SPECIES_SLOTS` or `NUM_DEX_SLOTS`. `EggSpecies` is now a `dw` table, `TUTOR_FLAGS_LENGTH` follows
`NUM_SPECIES_SLOTS`, `MonColorsJohto` has `NUM_MON_COLORS_JOHTO` = `NUM_NEW_SPECIES` rows (index = low byte - 1 for high byte 1).

## The test species

The debug ROM's rows come from `IF DEF(_DEBUG)` blocks at the end of each table, written by a one-off script that clones the
row of the source species (`tools/gx/tests/species16/b114a_species16_tables.py` finds them by independent arithmetic and
compares them with the clone's). The universal tutor moves (RETURN, FRUSTRATION, HIDDEN_POWER) carry `| TUTOR_TEST_BITS`,
which `gen_tutor.py` emits. Lot 13a put the 94 real rows in front of the `IF DEF(_DEBUG)` blocks (the test rows stay, after them) and raised `NUM_NEW_SPECIES`.

## What 11.4 (a) did not convert, on purpose

The callers: sub-steps (b) to (g) set the `*Hi` bytes where they set the 8-bit variables. Not converted yet, and the reason:
`MegaForms` (done in step (c)); the evolution entries (`db species`, step (d)); the Pokédex list,
flags and pages (`pokedex_gx_pages.asm`, the 8-bit counters and `FlagAction`, step (e)); the follower and icon palette routines
that take the species in `d` (`color/`, step (g): the 8 call sites of `LoadMonColors` OR the high byte into `e` bits 5-7); the wild
data and trainer parties (step (f)); `MON_SPECIES_HI` was written by nobody until sub-step (b) (`InitMonGXBytes` stored 0).

## Cost

ROM0: 1,838 B free before, 1,616 B after (floor 300). Stack: `GetMonHeader` +2 B, a lookup that goes through
`GetTableEntry16` +2 B. `make check`: `species_width.py` counts a line that names a low byte next to its `*Hi` byte (within 8
lines of the same routine) as converted, so the baseline went from 967 to 844; a heuristic like the rest of the checker
(`; species-lo ok` still marks an access that is meant to be 8 bits).

## 11.4 (b): the party, the PC, the Day Care, the eggs

The rules that every path of this sub-step follows (docs: [johto-engine-plan.md](johto-engine-plan.md#114-as-built-b)).

**The species word of a member.** The list entry is the low byte (`EGG` for an egg) and the struct's byte 26 is the high byte, except for an egg:
its word is `EGG` itself (high byte 0) and its real species (both bytes) stays in its struct, as in Gen 2. Helpers in ROM0:

| Routine | In | Out |
|---|---|---|
| `GetPartyMonSpecies16`, `GetEnemyMonSpecies16`, `GetBoxMonSpecies16` | `a` = index in the list | `de` = the word (an egg: `EGG`). Clobbers `a`, `bc`, `hl` |
| `SetCurPartySpecies` / `GetCurPartySpecies` | `de` / `wCurPartySpecies` + `Hi` | the persistent pair / `de`. Keep `bc`, `hl` |
| `CurPartyToCurSpecies`, `CurPartyToNamedObject`, `CurPartyToPokedexNum` | the persistent pair | the argument bytes of `GetMonHeader` / `PlayCry`, `GetMonName`, `IndexToPokedex` (each consumes its high byte) |
| `PlayCurPartyCry` | the persistent pair | plays the cry of the word |
| `SetListMenuMonSpecies` | `wListPointer`, `wWhichPokemon` | `wCurPartySpecies` / `Hi` of the entry a PC or party list menu chose (called by `DisplayListMenuID`, so Bill's PC and every list that picks a Pokémon sets the high byte) |
| `GivePokemon16` | `d:b` = species, `c` = level | `GivePokemon` is `GivePokemon16` with `d` = 0 |

`LoadMonData` is the one entry that fills the pair for every other path: it reads the list entry, copies the struct to `wLoadedMon`, then sets
`wCurPartySpeciesHi` from the copy's byte 26 (0 for an egg) and loads the header of the real species (an egg's from its struct). `PartyMenuChosen`
(the party menu's A) sets both bytes and `wBattleMonSpecies2` / `Hi`.

**Who writes byte 26.** `InitMonGXBytes` (the one routine every new Pokémon goes through: `_AddPartyMon`, `SendNewMonToBox`, a catch) writes it from
`wCurPartySpeciesHi`, so every gift, starter, fossil, trainer mon, egg and caught Pokémon has the word it was made with; for a Pokémon received over
the cable (`NEW_MON_LINK`) it writes 0. `_MoveMon` and the Day Care copy the box struct (33 bytes: byte 26 included), `RemovePokemon` and the swap of two
members move the structs whole, a box switch copies the box block: none of them reads a species. The Day Care slots are box structs, so slot 1
(WRAM) and slot 2 (the SRAM copy) keep the byte, and `EnterGrannySlot` empties a slot whose word is not a species (`SpeciesIsReal`).

**Breeding.** The scratch copy of a parent (`wBreedMon1`/`2`) is 10 bytes since `BM_SPECIES_HI` (it overlays `wEnemyMon` and the battle's base stats that
follow it, asserted; nothing reads them outside a battle). `BreedSpeciesArg` hands `GetGender` / `GetEggGroups` / `BreedTableEntry` the low byte
and `wCurSpeciesHi` of a parent, `BreedIsDitto` compares the word, and the same-species test compares both bytes. `CreateEgg` takes the egg species
word from `EggSpecies` (a mother of 256+ may have a Kanto egg, byte 26 = 0, and a Kanto mother a 256+ egg), or the mother's own word when the row is empty.

**What is deliberately not done here.**
- **Evolution was 11.4 (d), done ([below](#114-d-evolution-learnsets-tutor-relearner)):** `TryEvolvingMon` sets `wEvoOldSpeciesHi` from the struct and skips a Pokémon whose word is 256 or more (the Day Care's
  `DaycareLearnAndEvolve`, a Rare Candy and a battle level-up reach it); the test species would otherwise evolve into a Kanto species with a stale
  high byte. (d) removes the skip.
- **The link is 8-bit until 11.6.** `EncodeLinkMon` sends the low byte, so a Pokémon of 256+ in the party is refused first by the Pokémon Center attendant (before the
  connection), then, as a second line, in the Trade Center (`CheckLinkTradeMon`) and the Colosseum (`CheckLinkBattleParty`), for every partner, with the species' name ("... ne connaît pas ESSAI1"); an NPC trade
  treats it as the wrong Pokémon (it never matches the species asked for). 11.6 sends the byte in the side channel's entry byte 4 and replaces the
  refusal with the partner's advertised range ([save-v6-plan.md](save-v6-plan.md#link-v6)).
- **Pokédex flags, pages and numbers of 256 and above were 11.4 (e), done ([below](#114-e-the-pokédex)):** the flag code took `wPokedexNum` as one byte (a comment at each site; the code that
  marks an entry clears `wPokedexNumHi` after `IndexToPokedex`); the numbers of the test species are 194-196.
- **Colours are 11.4 (g):** `wWholeScreenPaletteMonSpeciesHi` is set by the hatch and evolution scenes for the palette code to read; the status screen
  and the party menu still colour a 256+ species with its low byte's palette.
- **Hall of Fame (f)** was done in [11.4 (f)](#114-f-gifts-trades-statics-wild-data-generated-trainers-hall-of-fame): a record's high byte is offset 13, the induction and the League PC pass the word.

**Cost of (b).** ROM0 1,610 to 1,450 B free (floor 300); the Battle Core bank $0F 196 to 130 B of slack (the real room, with the floating "Moved from Home", is johto_budget's 1,669 to 1,603 B); no WRAM (the parent scratch grew by 2 B inside `wEnemyMon`'s neighbours);
`species_width.py` baseline 838 to 578 sites.

## 11.4 (c): the battle

The battle's four species bytes each have a high byte in W1's range (not consumed, **persistent in a battle**): `wBattleMonSpeciesHi`, `wEnemyMonSpeciesHi` (the species on the field:
a Transform changes them), `wBattleMonSpecies2Hi`, `wEnemyMonSpecies2Hi` (its own species), and `wCurOpponentHi` for a wild or static request. A writer of one low byte writes its high
byte; the loaders take it from struct byte 26 (`LoadBattleMonFromParty`, `LoadEnemyMonFromParty`) or from `wEnemyMonSpecies2Hi` (`LoadEnemyMonData`). `InitBattleVariables` clears the
on-the-field pair, `EndOfBattle` clears `wBattleMonSpeciesHi`, `wEnemyMonSpeciesHi`, `wEnemyMonSpecies2Hi` and `wCurOpponentHi`. `wBattleMonSpecies2Hi` is **not** cleared: other code
writes it outside a battle (`PartyMenuChosen`, the egg check of `egg.asm`), so like `wCurPartySpeciesHi` it is a persistent byte, never 0 "at rest"; its readers (`BattleMon2ToCurSpecies`,
`LoadMonBackPic`, `ChangeMonPic`) all run after `StartBattle` or `PartyMenuChosen` has set it. The test harness's guard (`HI_GUARD_BATTLE_BYTES`) checks the other four, and
`wCapturedMonSpeciesHi`, at the overworld loop once no battle is requested or running.

**The species word 0** (a trainer's picture, the player's back picture) is what `DeterminePaletteID` / `DetermineBackSpritePaletteID` test first, right after consuming
`wCurSpeciesHi`, before any `IndexToPokedex` call: `_ScrollTrainerPicAfterBattle` and `InitBattleCommon` therefore clear `wEnemyMonSpecies2Hi` with `wEnemyMonSpecies2`, or a trainer
that scrolls back in after a win whose last enemy was a species of 256 and above would be taken for that species (colours: [mon-colors.md](mon-colors.md)).

| Routine (ROM0) | Does |
|---|---|
| `BattleMonToCurSpecies`, `EnemyMonToCurSpecies`, `BattleMon2ToCurSpecies`, `EnemyMon2ToCurSpecies` | the pair to `wCurSpecies` / `wCurSpeciesHi` (`a` = the low byte), for `GetMonHeader`, `PlayCry`, `GetGender`... |
| `PlayBattleMonCry`, `PlayEnemyMonCry`, `PlayEnemyMon2Cry` | `PlayCry` of the word |

Rules that came out of the battle:
- **A routine that compares a species with a constant compares the word.** `HeldSpeciesOfSide` returns 0 for a species of 256 and above (every caller compares it with a Kanto species); the
  ghost tests (`cp RESTLESS_SOUL`) test the high byte first; `MegaForms` and `MegaTrainers` hold `dw` species.
- **A routine that reloads a header twice** must set `wCurSpeciesHi` twice (the first load consumes it): `ComputeMegaStats` now leaves the reload to its callers.
- **`ShowPokedexData` clears `wCurPartySpeciesHi`**: a caller that needs the persistent pair afterwards sets it again (`ItemUseBall` before `AddPartyMon`).
- **`LearnMoveFromLevelUp` hands the word back in `wPokedexNum` / `wPokedexNumHi`:** `GainExperience` clears the high byte after it.
- `GX.guard_species_hi` also checks `wCurOpponentHi` and `wEnemyMonSpecies2Hi` at the overworld loop when no battle is requested or running.

Not done in (c): the colour sites (g), the Pokédex flags (e), evolution (d), the wild slots' high bytes (f); a link battle is 8-bit (the loaders read byte 26, which is 0 for a partner).
Cost: ROM0 1,450 to 1,362 B free, Battle Core 1,603 to 1,575 B, 2 spare transient bytes used (`wChangeMonPicEnemyTurnSpeciesHi`, `wChangeMonPicPlayerTurnSpeciesHi`), `species_width.py` baseline 578 to 420.

## 11.4 (d): evolution, learnsets, tutor, relearner

**The evolution entries.** The species an entry leads to is a word, written by `evo_species` (`macros/data.asm`): the low byte, then the high byte **plus
one**. The learnset readers (`LearnMoveFromLevelUp`, `WriteMonMoves`, the Day Care, the Reminder, the egg-move check: six sites) skip the evolutions up to
the first 0 byte; a plain `dw` would put a 0 inside every entry that leads to a Kanto species and send them into the learnset. With the +1 no byte
of an entry is 0, those readers stay as they are, and only the two readers of the species decode it (`TryEvolvingMon`, the Pokédex evolution page). Entry
sizes: level 4, item 5, trade 4, stat 5, happiness 4 (`EVO_*_SIZE`); `.nextEvoEntry1/2` skip 2 bytes of species, the party menu's stone check reads
`MAX_EVO_ENTRY_SIZE` bytes. The release ROM grows by 112 B (one byte per entry). `EvosMovesPointerTable` already took the word since (a).

**`TryEvolvingMon` / `EvolutionAfterBattle`.** The skip of a Pokémon of 256 and above is gone. `wEvoNewSpeciesHi` comes from the entry; the evolved struct is
copied back from `wLoadedMon`, so its byte 26 (`wLoadedMon + MON_SPECIES_HI`) is set to it before the copy; `LearnMoveFromLevelUp` and `SetPartyMonTypes`
get the word in `wPokedexNum` / `wPokedexNumHi` (the first handed it back, the caller clears the byte: `EvolutionAfterBattle` does after the Pokédex step, `GainExperience` and a
Rare Candy as before). The evolution screen: `Evolution_LoadPic` takes the high byte of the pair `wCurPartySpecies` / `Hi` that its three callers set, the two
cries set `wCurSpeciesHi`, the names (`GetName` through `wNamedObjectIndexHi`, which is `wPokedexNumHi`), and `wWholeScreenPaletteMonSpeciesHi` is set before each
`NightSetSpeciesPalette` (done in (b)). **Not done: the colours** of a species of 256 and above are the low byte's until (g) (the contact sheet shows
a BULBASAUR-shaped picture in RHYDON's greys); **the Pokédex flags** of a number of 256 and above (e): the evolution step skips them and clears `wPokedexNumHi`
(numbers below 256 are set as before: the test species are 194-196).

**Three bugs of the base build, found by the tests and fixed here** (parity test: the two builds differ by exactly these):
1. *The evolved Pokémon keeps the old species' nickname* (since 8.0). `RenameEvolvedMon` compared the nickname with the name of `wMonHIndex`, but the night
   screen (8.7) loads the header of the NEW species last, so a default nickname was compared with the new name and never renamed. It reads `wEvoOldSpecies` / `Hi` now.
2. *A Rare Candy teaches the level-up move of the wrong species.* `ItemUseMedicine` read `wCurSpecies` for `LearnMoveFromLevelUp`, which `RedrawPartyMenu` (the icons)
   leaves at the last drawn party member's species: a candy on PICHU learnt PIDGEOT's move when PIDGEOT was last. It uses the pair `LoadMonData` set (`CurPartyToPokedexNum`).
3. A vitamin / candy read the header of the low byte of a 256+ struct (`GetMonHeader` without `wCurSpeciesHi`).

**Tutor, Reminder, TM.** `CanLearnTM` / `CanLearnTutorMove` / `MoveReminderBuildList` and the Day Care learnset already took the word ((a), (b)); (d) tests them (below) and
changes nothing there.

**The debug chain** (`data/pokemon/evos_moves_test.asm`, debug ROM only): FARFETCHD -> `$0101` -> `$0102` -> CHARIZARD and `$0101` -> IVYSAUR / VENUSAUR, level, stone, the cable
item, trade (`TryEvolvingMon` in the trading state: the NPC trades only evolve GRAVELER and HAUNTER, which have no entry), happiness by night, and the three stat comparisons on
`$0103`. A row is walked to its end after an evolution, so the triggers of a row are exclusive (one family per row; the stat entries ordered so that the species a
comparison leads to matches none of the entries after it). The test species keep their clones' learnsets. Existing tests that level or
withdraw a test species now see it evolve: `b114d` gives its Day Care mon an EVERSTONE.

**Tests** (`tools/gx/tests/species16/`, `GX_HI_GUARD=1`): `b114i_evolution16` (every method in both directions with the expected result computed from the source: word, nickname, stats, types,
HP, moves, cries, pictures, names, palette high bytes, Pokédex; Rare Candy, stones, battle, Day Care, trade hook, B-cancel then evolve, EVERSTONE, the stone menu, the Pokédex page; 9 mutants of the
engine each fail it), `b114j_tutor16` (TM / HM bits against the clone, the Reminder's list, the level-up word, the real Tutor and Reminder in Saffron), `b114k_kanto_parity_evolution` (release ROMs of lot11-int
and this build, seeded: 30 evolution snapshots, the learnset, TM, tutor and Reminder tables of every species equal; the nickname and Rare Candy differences above asserted). Updated: `b59_evolution_data`, `b61_data`,
`b114a` (the evolution row of a test species has its own evolutions and its clone's learnset), `b114d`; tools: `evolution_tools.source_evos`, `gen_mons.py`, `audit_dex.py`.
Parity `b114h` (battle) ignores only the default-nickname difference. Setup fixes found by this sub-step (timing-sensitive tests that passed by luck of the frame phase): `b111_p2_core_diet` reads
the "after" RAM at the next `Joypad` entry (a frame boundary lands inside the VBlank audio code), `h4_field_hooks` settles after the fly, `b96_sources` waits for the gambler to leave the vendor's tile,
`b106c_link_pair` pins the Colosseum's random list on both sides.
`species_width.py` baseline 420 to 377 (new markers on the 8-bit lines that are move, item or NPC-trade ids). ROM0 and WRAM unchanged.

## 11.4 (f): gifts, trades, statics, wild data, generated trainers, Hall of Fame

Everything that *names* a species in data or hands one over outside the party and battle code of (b) and (c). One rule runs through it: **the
Kanto data stays byte for byte what it was**, and only a 256+ entry needs the new spelling.

**Wild data: bit 7 of the level byte.** A row is still the 2 bytes of Gen 1's `db level, species`. A level is at most 100, so bit 7 of the level
byte carries the high byte of the species (ids `$0101-$01FF`; the 300 slots of the id space never need more). The `wild_mon LEVEL, SPECIES` macro
(`macros/data.asm`) writes it and asserts both limits; a row that names a species below 256 is the plain `db` it always was, so **no byte of any
Kanto table changed** (a `db` with a 256+ species does not assemble). Why not a third byte per row: +1 B for each of the 1,899 rows of the Kanto
tables for a feature no Kanto row uses, and every table offset (`NUM_WILDMONS * 2`, the three-periods stride) would have changed. The RAM side keeps
the Gen 1 layout: `LoadWildData` / `LoadGrassWildData` (`CopyWildTable`) split each row into the clean level and the low byte (the rows of
`wGrassMons` / `wWaterMons`) and the high bytes into the persistent `wGrassMonsHi` / `wWaterMonsHi` of [save-v6-plan.md](save-v6-plan.md) (one byte a
slot, rewritten at every map load and period change, saved with the file, 0 in every v5 file). `TryDoWildEncounter` reads the slot's high byte
from the same array (the slot is the row offset halved) and writes it to `wCurPartySpeciesHi` and `wEnemyMonSpecies2Hi`. The fishing code reads
the same rows from ROM: `RodResponse` (the three rods end there) clears bit 7 for `wCurEnemyLevel` and writes it to `wCurOpponentHi`. **The
Pokédex area is a reader of the format too**: `FindWildLocationsOfMon` (`CheckMapForMon` and the Super Rod loop) compares the word of
`wPokedexNum` / `wPokedexNumHi` with the species and bit 7, so that a 256+ species is not listed where its low byte's Kanto namesake lives
(`LoadTownMap_Nest` still has to put the species word in those two bytes: step (e), which owns the page).
Surf tables, the grass of the three periods, the Super Rod groups and the Good Rod's four mons all use the one row. There is no roaming Pokémon
in Kanto; Lot 12's Crystal conversion (roamers) will need a place for the roamer's word. Debug ROM: unused map `$0B` has a grass table of the three
periods, a surf table (`data/wild/debug_big.asm`) and a Super Rod group (`.GroupDebug`), with Kanto and test rows mixed.

**Static encounters.** `wCurOpponent` + `wCurOpponentHi` was ready since (c) (`InitOpponent` copies it, `EndOfBattle` clears it): a static
battle of a 256+ species is those two bytes and the level. Today's statics (Snorlax, the Old Man's Weedle, the ghost, the legendary birds and the
Power Plant mons, which are `object_event_mon` objects with ONE species byte) are Kanto, so their sites are marked 8-bit; a Johto static is a
script that sets the pair, and the VM's `loadwildmon` (Lot 12.3) will stage both bytes. `object_event_mon` keeps one byte on purpose (the macro does
not assemble a species of 256 and above): the object's second byte has no spare bit (level up to 100, bit 7 = "a Pokémon").

**Gifts.** `GivePokemon` (b = species, c = level) stays the Kanto call (it passes high byte 0); `GivePokemon16` takes `d:b`. New: the VM's
`givepoke16 SPECIES_WORD, LEVEL` (`gxs_givepoke16`, command `$30`, appended after the last one: the byte form `givepoke` is unchanged). The
fossil of the Cinnabar lab is a pair (`wFossilMon` / `wFossilMonHi`, persistent): picking a fossil sets the Kanto species and clears the byte, the
name and the gift read the pair (`GivePokemon16`). The starters of the three balls and the Game Corner prizes are Kanto: the starters write
`wPlayerStarterHi` from the pair the ball set, the prize list is three bytes (`wPrize1-3`), so its sites are marked.

**In-game trades.** `TradeMons` has words and 16-byte entries (`dw give, receive; db dialog set; dname nick`); the offset is `wWhichTrade * 16`,
one `swap`. The high bytes of the two species live in `wTradedPlayerMonSpeciesHi` (given) and `wTradedEnemyMonSpeciesHi` (received) for the
whole dialogue (the trade animation of (g) consumes and clears them, so `InGameTrade_DoTrade` keeps them on the stack across it) and are 0 again when `DoInGameTradeDialogue` returns (a wrapper: any exit path clears them, and the trade animation, which reads
the same bytes in (g), and the link never see a stale one). The "wrong Pokémon" test compares the word; the received Pokémon is added with its
word (byte 26); `InGameTrade_GiveHeldItem` and `InGameTrade_CheckForTradeEvo` test the high byte before their 8-bit species (a species of 256+
whose low byte is FARFETCHD or GRAVELER is neither). The debug ROM appends two trades past `NUM_NPC_TRADES` (TROC1: a TEST_MON_1 for a MR_MIME,
TROC2: an ABRA for a TEST_MON_3). The trade scene's text uses the pair for the names; **its pictures, cries and colours are (g), its Pokédex
marking (`trade2.asm`) is (e)**. The code left the Hall of Fame's bank (`bank $1C` is full to the byte): section "In-game Trades".

**Generated trainers.** The party record of 11.2 already holds a species word and `ReadTrainer` already passes it on. What was left:
`RandomTrainerPool` is a table of words (`dw`, written by `gen_random_pool.py`; at most 255 entries because the pick is `Random mod size`), and the
duplicate test compares **words**: it walks the enemy party with `GetEnemyMonSpecies16`, so a pool entry of 256+ that shares its low byte with a
Kanto one is not a duplicate of it. The draws are the same (one `Random` per pick and per reroll, one for the level), which is why the seeded Kanto
parties are identical. The debug ROM adds the three test species to the pool. The mirror match was converted in (b).

**Hall of Fame.** A record is `HOF_MON` = 16 B: species (low byte), level, 11 of name, **offset 13 = the high byte** (`HOF_MON_SPECIES_HI`, the first
of three spare bytes; a v5 file holds 0 there because `AnimateHallOfFame` zeroes `wHallOfFame` before each recording, so every older record is a
Kanto species and stays readable; nothing was migrated). `wHoFMonSpeciesHi` is the first byte of `wSpecies16Spare`. `AnimateHallOfFame` takes
the word of each member from `GetPartyMonSpecies16` (eggs are still skipped), `HoFRecordMonInfo` writes the byte right after the name,
`LeaguePCShowMon` reads it from the record. Both screens go through `HoFShowMonOrPlayer` / `HoFDisplayMonInfo`, which set the whole word where it is
read: the front picture (`wCurPartySpecies` / `Hi`), the back picture (`wBattleMonSpecies2` / `Hi`), the types (`wCurSpeciesHi` before `PrintMonType`'s
`GetMonHeader`), the cry (`wCurSpeciesHi` before `PlayCry`), and `wWholeScreenPaletteMonSpeciesHi` for (g)'s palette code. The player's screen
and the end of the League PC clear the byte. The 50 teams of SRAM, `SaveHallOfFameTeams` and `LoadHallOfFameTeams` copy whole records: no change.
**A fact for (e):** `DexRatingsTable` ends at `NUM_POKEMON + 1`, so a Pokédex that owns more than that (the test species' numbers 194-196 with a
full Kanto dex) runs off it and the induction jumps into data; the Hall of Fame test clears the numbers above `NUM_POKEMON` for that reason. It
becomes real the day the first Johto species is owned.

**Not done here, on purpose.** The trade animation's pictures, cries and colours (g); the Pokédex marking at the end of a trade and `LoadTownMap_Nest`'s
two bytes (e); the Game Corner prize list and `object_event_mon` (Kanto data, one byte); the VM's `loadwildmon` (12.3); the link (11.6).

**Tests** (`tools/gx/tests/species16/`, `GX_HI_GUARD=1`): `b114f_wild_fishing` (the tables of map `$0B` in three periods against the source, every Kanto map,
`TryDoWildEncounter` slot by slot for grass and surf, a real encounter, `ReadSuperRodData`, `RodResponse`, the Pokédex area), `b114f_gifts_trades`
(`givepoke16`, the fossil, two real trades through the animation, the refusals), `b114f_trainers` (the debug YOUNGSTER party, the seeded random trainer with
duplicates and a shared low byte, the mirror), `b114f_hall_of_fame` (an induction of test species, the SRAM record, SAUVER + power cycle + League PC,
the pictures and types against the clones' own, an old-style record), `b114f_kanto_parity` (release ROMs of lot11-int and this build, seeded: 171 wild loads, 3 x 86 encounters, the Super Rod of
every map, 12 random trainers, the mirror, two gifts, two real trades, a Hall of Fame induction and League PC, and **the base build's save with a Hall of Fame team opened by this build**).
Updated: `tools/gx/wild_data.py` (the debug alias of map `$0B`), `species_width.py` (the in-game trade pairs).
Cost: ROM0 unchanged (1,362 B free: everything is in ROMX), bank `$1C` was full so the healing machine and the trades have sections of their own, no WRAM
(`wHoFMonSpeciesHi` is a spare byte), `species_width.py` baseline 377 to 282.

## 11.4 (g): follower, icons, cries, pictures, colours

**Colours.** `LoadMonColors` takes the species in `d` (low byte) and `e` (palette, flags, and the high byte in bits 5-7, `MON_COLORS_HI_SHIFT`): a far call
keeps only those two. A site ORs the high byte in with `or_species_hi_into_e` (`macros/color.asm`: `swap`, `rlca`, `or e`), never over the palette or the flags.
Sites: the battle's two sides and their shiny pairs (`ApplyBattleMonColors`; `LoadShinyColors` takes the high byte in `b`), the status screen, the hatch's shiny
pair (`ApplyHatchShinyColors`, whose high byte `NightSetSpeciesPalette` copies from `wWholeScreenPaletteMonSpeciesHi`), the Pokédex page, the whole-screen palette
(evolution, hatch, trade). The title screen and the intro cycle through Kanto species: high byte 0, stated at the site. `SetPal_StatusScreen`, `SetPal_Pokedex`,
the party menu (`GetPartyMonSpecies16`) and `SetPal_PokemonWholeScreen` set `wCurSpeciesHi` before `DeterminePaletteID` (which consumes it); a species of 256 and above
is `PAL_MON` whatever the sprite style (`GetNewSpeciesPaletteID`).

`LoadIconColors` / `LoadIconColorsShiny` (party icons, follower) take the same packing: `e` = palette slot (bits 0-2), `BIT_MON_COLORS_SHINY` (the shiny pair),
high byte (bits 5-7); `d` = low byte. `FollowerPalettes` is a table by species slot: the row of a new species is `EGG + (low byte - 1)`, computed without the stack (the
routine runs with any wram bank mapped). In the RED / YELLOW palette styles (GBC sprite style) it hands over to `LoadMonColors`, which has the 256+ blocks.
`LoadFollowerPalette` reads `wFollowerTilesSpeciesHi` (W1) by mapping bank 1 for one byte.

**Follower.** `FollowerLoadIcon` gets the lead's word (`GetPartyMonSpecies16`), compares both bytes with `wFollowerTilesSpecies` / `Hi` (a new lead with the same low byte but
another high byte is a new lead), `GetFollowerViewPointer` takes the high byte in `wCurSpeciesHi`, `StoreFollowerPaletteID` the lead's struct byte 26. `FollowerHidden`
compares the word every frame, `FollowerTalkScript` plays the word's cry. The egg of a 256+ species is `EGG` (high byte 0) everywhere, as in the party list.

**Trade animation.** `wTradedPlayerMonSpeciesHi` / `wTradedEnemyMonSpeciesHi` (set by an in-game trade; a cable trade is 8-bit until 11.6 and leaves 0) feed `GetMonName`,
the Pokédex number (a word, printed from `wSpecies16Tmp`), `Trade_LoadMonSprite` (picture and whole-screen palette), `PlayCry` and the icon of the moving mon. Which of the two
gameboys shows which mon depends on the clock, so the last spare transient byte is `wTradeAnimExternalClock` (0 internal, 1 external): the left gameboy's mon is the player's or the enemy's.
`Trade_Cleanup` clears the three bytes (the animation consumes them).

**Pictures, cries.** The lookups were word-aware since (a)-(d) (`GetMonHeader`, `LoadFrontSpriteByMonIndex`, `LoadMonBackPic`, `GetMonIconPointer`, `PlayCry` through the cry
table by Pokédex number); (g) fixed the callers that were left: the trade animation, the follower, the Pokédex side menu's cry (the species word `PokedexToIndex` leaves in
`wPokedexNum` / `Hi`).

**`wWholeScreenPaletteMonSpeciesHi`.** It pairs with `wWholeScreenPaletteMonSpecies` and is what `SetPal_PokemonWholeScreen` reads (not consumed: the evolution reads it back). The scenes that
set it clear it when they end (evolution, hatching, trade) so that it is 0 at rest. **Trap found by the tests:** the command overwrites and consumes `wCurSpeciesHi`, so a caller
sets `wCurSpeciesHi` after the command and before `GetMonHeader` (`Trade_LoadMonSprite` set it before: the picture of a 256+ species was its low byte's). The Hall of Fame and the league
PC (f) set the pair per Pokémon and `wCurSpeciesHi` after the command.

**Johto colours.** `MonColorsJohto` is `data/pokemon/mon_colors_johto.asm`, generated by `tools/gx/gen_mon_colors_johto.py` from the staging palettes (94 rows, staging order = id order),
included by `color/mon_colors.asm` unconditionally since Lot 13a (the release has the 94 rows, the debug ROM 94 + its 3 clones).

**Tests** (`tools/gx/tests/species16/`, `GX_HI_GUARD=1`): `b114g_follower_icons` (views in VRAM bank 1, palette 6 normal and shiny, the lead-change case, the cry data of the talk, party icons
in the three palette styles, the RED sprite style, the egg), `b114g_screens` (battle both roles and the status screen next to the Kanto clone, pixel for pixel, normal and shiny; palettes against the
source tables; cries by data; the Pokédex page), `b114g_scenes` (evolution both ways, hatching, the trade animation on both clocks: pictures, colours, cries, icons, names), `b114g_kanto_parity` (the same
scenes with Kanto species on the build before: 67 log entries equal), `b114g_johto_colors` (no emulator). Contact sheets: `~/Images/pokemon-gx-tests/species16-g/`. Six mutants of the engine: five
were killed by them, one survives by equivalence (the party menu's palette id of a 256+ species in the RED sprite style: the classic palettes share the white and black ends, and colours 1-2 are overwritten).
`species_width.py` baseline 377 to 298; ROM0, WRAM0 and HRAM unchanged, one transient byte used.

## 11.4 (e): the Pokédex

The Pokédex numbers and flags are words, through one path. Johto's numbers run 194 to about 287, so a number can exceed 255 (the last
ones), and the flags of 201-296 do not fit the 25-byte arrays of Main Data. Nothing here grows a saved structure beyond what
[save-v6-plan.md](save-v6-plan.md) reserved (the 24 bytes of `sGXDexOwnedExt` / `sGXDexSeenExt` in the GX block, inside the 69 reserved bytes).

**The flags** (`home/dex_flags.asm`, ROM0, a section of its own: the Home section is full).

| Number n | Where | How |
|---|---|---|
| 1 to `DEX_WRAM_FLAGS` (200 in the game) | bit n-1 of `wPokedexOwned` / `wPokedexSeen` (Main Data, unchanged: an old file keeps its dex byte for byte) | plain WRAM |
| `DEX_WRAM_FLAGS` + 1 to `NUM_DEX_FLAGS` (296) | bit n-201 of `sGXDexOwnedExt` / `sGXDexSeenExt`, SRAM bank 1, play copy at `$b56b` / `$b577` (saved copy +`$80`) | SRAM opened for the access and closed after it, as every GX accessor |
| 0, above 296 | no flag | nothing is written, a test finds 0 (a glitch species' number no longer writes into the bytes that follow the arrays: the old code did, past number 200) |

| Routine | In | Out |
|---|---|---|
| `DexFlagAction` | `hl` = `wPokedexOwned` or `wPokedexSeen`, `b` = `FLAG_RESET` / `FLAG_SET` / `FLAG_TEST`, `de` = the number | `c` = the result as `FlagAction` gives it. Keeps `b`, `de`, `hl` |
| `DexFlagActionNum` | the same, the number in `wPokedexNum` / `wPokedexNumHi` (left as they are) | the same, keeps `de` too |
| `CountDexFlags` | `hl` = one of the arrays | `de` = the count, 16 bits (clobbers `wNumSetBits`, which is `wPokedexNum`: the caller sets a number again) |
| `CountDexOwnedSat` | | `a` = the owned count, 255 at most: every threshold of the game (Oak's aides, the posters, the Celadon game designer) is below it |
| `PrintDexNum` | `hl` = the tile, the number in the pair | 3 digits with leading zeros, through `wSpecies16Tmp` (the big-endian word `PrintNumber` wants) |
| `PrintDexCount` | `hl`, `de` = a count | 3 digits, right-aligned |

The array is told apart by the low byte of `hl` (asserted: the two addresses differ). Every site that marks a species seen or owned calls
`DexFlagActionNum` or `DexFlagAction`: the wild battle (`LoadEnemyMonData`), `AddPartyMon` and `SendNewMonToBox` (so every catch, trade and
gift that goes through them), `SetPokedexOwnedFlag` (gifts, in-game trades), the capture's owned test and set (`ItemUseBall`), the hatch, the
evolution, `_DisplayPokedex` (an NPC's entry: it also keeps `wPokedexNumHi` through the data screen, which clears it), the enemy HUD's owned ball,
and the egg's save and restore of the species' own flags (`BreedDexFlag`). **Every caller of `IndexToPokedex` that reads the number clears
`wPokedexNumHi` after it** (the stale byte of 11.4 (a) point 3): `AddPartyMon`, the hatch, the evolution, `SetPokedexOwnedFlag`, the capture, the
battle's seen mark, `_DisplayPokedex`, the enemy HUD, the status screen and the Sp. Def lookup of the pages.

**The debug ROM's boundary.** `DEX_WRAM_FLAGS` is 195 in the debug ROM (`constants/pokedex_constants.asm`): TEST_MON_3 (#196) lives in SRAM and
TEST_MON_1 and 2 (#194, #195) in WRAM, so every flow (battle, catch, hatch, evolution, the list) runs both ranges with the three test species, and
the helpers (`b114e_dex_flags.py`) are checked against the real boundary (200) on the release ROM as well. Test code reads a flag through
`GX.dex_flag(which, n)` / `set_dex_flag` / `clear_dex_flags` (`tools/gx/harness.py`), which know both ranges. Nothing else differs between the ROMs.

**The list** (`engine/menus/pokedex.asm`). The offset and the highest seen number are words: `wListScrollOffset` / `wDexScrollOffsetHi` and
`wDexMaxSeenMon` / `wDexMaxSeenHi`, the two new bytes in the 1-byte union of `wDexMaxSeenMon` (`ram/wram.asm`; the union is 30 bytes, nothing else
of it is live while the Pokédex runs; no WRAM was added). The highest seen number is found by testing the flags from `NUM_DEX_FLAGS` down (so a stray bit of 194-200 counts, as the old scan did) (the
bit scan of the 25-byte array is gone; at most 296 tests, once, when the menu opens). Up, Down, Left and Right move the offset by
1 or 7 rows between 0 and highest - 7 with 16-bit arithmetic. The rows keep the number in the pair (`wPokedexNum` / `wPokedexNumHi`, saved on
the stack around `GetMonName`, which consumes the high byte), print it with `PrintDexNum` and the panel's counts with `PrintDexCount`. **The side
menu keeps the species word in `wCurPartySpecies` / `wCurPartySpeciesHi`** (persistent bytes) while it waits: `wPokedexNumHi` is 0 whenever a menu
runs (the guard), and a species of 256 and above has a high byte. INFO, CRY (`PlayCry` with `wCurSpeciesHi`) and AREA (the nest screen's
`GetMonName` takes the pair) all read it from there. **AREA of a 256+ species** still lists the maps of its low byte's wild data until (f)
converts the wild tables (`FindWildLocationsOfMon` compares `wPokedexNum` only); the name on the screen is right.

**The entry** (`ShowPokedexDataInternal`, `pokedex_gx_pages.asm`): the number is printed with `PrintDexNum`, the owned test reads either
range, the base stats page loads the header of the word (it read `wCurSpecies` without the high byte) and looks up the base Sp. Def of the number
with `GetTableEntry16` (it indexed an 8-bit slot); the evolution page already read the word (11.4 d).

**Counts.** The CONTINUE box, the save box and the list's panel count both ranges (`CountDexFlags`, `PrintDexCount`). `DisplayDexRating` keeps
the two counts as words in `wDexRatingNumMonsSeen` / `Owned` (the WRAM union of the Hall of Fame and the trainer card, now 2 bytes each; the text
prints them with `text_decimal ..., 2, 3`, the Hall of Fame's too), and chooses the rating from the owned count capped at 254
(`hDexRatingNumMonsOwned`, which stays one byte: HRAM is full). The last row of `DexRatingsTable` is `$ff` (it was `NUM_POKEMON + 1`, past
which a count of 194 would have walked off the table). **The CONTINUE box reads the SAVED copy of the second range**: `DisplayContinueGameInfo`
calls `LoadGXExtData` first (saved copy into the play copy, what CONTINUE does next; a block with a wrong checksum is zeroed, as there), or the box
would show flags that the main data does not hold after a reset without saving.

**Completion.** The Celadon game designer's "complete" test (the Diploma's gate) is `CountDexOwnedSat` >= `NUM_POKEMON - 1` (192 of 193: Mew is
discounted), which counts every flag, Johto's too. A player with 192 Johto species and no Kanto ones also passes. A Kanto-only test would need the
first range's count alone; this is a decision for Lot 13, when Johto has species (a one-line change: count `wPokedexOwned` only). **Decided at Lot 16:** the Diploma counts the first range only (`CeladonMansion3F`), Oak's aides and posters keep the national total, and a Johto count has no reward of its own.

**Old files.** A v2 to v6 file keeps its dex byte for byte (the arrays and their addresses are the v5 ones) and the 24 bytes of the second range
read 0 in every file before this build (`IsV3ExtBlock` needed no change: the fields are inside the bytes it checks, and a file that never
wrote them has zeros there). A reset without saving brings back the last saved state of the second range (play copy / saved copy of the GX block).
`SavePartyAndDexData` (the Cable Club's save after a trade, "this allows reset into Pokecenter") writes the first range and the party only, so the
Cable Club calls `SaveGXDexExt` right after it (`engine/menus/save.asm`: the 24 bytes of the second range, play copy to saved copy, then the block's
checksum): a reset does not lose the entry of the Pokémon received (the trade marks it through `AddEnemyMonToPlayerParty`, an evolution after it through
`TryEvolvingMon`). It adds one window like the one of every save, in which a power cut between the copy and the seal makes `LoadGXExtData` zero the block.
The trade animation's two number prints (`trade2.asm`) go through `PrintDexNum`.

**Tests** (`tools/gx/tests/species16/`): `b114e_dex_flags` (every number 0 to 293 and four more on both arrays, set / test / reset bit for bit, the registers, the
counts on 12 random patterns, the printing; debug and release builds), `b114e_dex_flows` (the flows above with the guard on, the list and its
scroll with a forced highest seen number of 290 across 255 / 256, the side menu, the data screen and its pages of TEST_MON_1 and 3, the rating),
`b114e_dex_saves` (9 old fixtures and a v6 file of the build before, a save and a power cycle of flags 201, 250, 296, the CONTINUE box),
`b114e_kanto_parity_dex` (the release ROMs of before and after: 48 entries, flags, screens, counts and rating texts equal). Updated for the
debug boundary: `b114c`, `b114d`, `b114i`, `b114g2`, `battle16_tools`, `b53_data` (`fill_dex_flags`: the list runs to the last flag); for the layout: `b63_layout`, `b110_v6_freeze`; `p1_home_budget` floor 1,300 to 1,100;
`b67_hatch_review` (its NPC freeze read the wrong byte and froze nothing: the 234 bytes of code moved a wandering NPC to the edge of the count).

**Cost.** ROM0 1,362 to 1,128 B free (floor 300): `home/dex_flags.asm` is 234 B; the Battle Core gained 7 B of room. No WRAM or HRAM.
`species_width.py` baseline 377 to 353.
