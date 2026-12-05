# Happiness and save versions (Batch 5, B5.5)

In-game labels are quoted the way the French game prints them ([french.md](french.md)).

Crystal's friendship, in a Gen 1 engine: every Pokémon has a happiness value (0 to
255) that starts at 70 and moves with what the player does. This step is the core:
storage, the Crystal table, the hooks, the save format. What *reads* the value comes
later (B5.9 evolutions, done: see [Evolutions](#evolutions-b59); B5.10 Return /
Frustration, see [Return and Frustration](#return-and-frustration-b510)) or is described at the end of this
page ([B5.11](#what-reads-it-b511): the rater, the haircut brothers, Daisy's grooming,
the follower's remark, the clock on the trainer card).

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
withdraw, Day Care, evolution) carries the value along for free.

```mermaid
flowchart LR
    A[AddPartyMon<br/>capture, gift, trade, trainer mons] -->|BASE_HAPPINESS 70| S[(Happiness byte<br/>struct offset 7)]
    B[LoadEnemyMonData<br/>wild battle mon] -->|70| S
    S -->|ChangeHappiness<br/>d = party index, e = event| S
    T[HappinessStep<br/>every 512 steps] --> S
    S -->|copied as is| P[PC boxes, Day Care,<br/>evolution]
    L[_AddEnemyMonToPlayerParty<br/>cable trade] -->|"70, or kept from a GX partner"| S
```

Creation: `AddPartyMon` (capture, gifts, in-game trades, trainer parties, a mon sent
to a box) and the wild battle mon set `BASE_HAPPINESS` (70). A caught mon keeps 70:
the box copy is the battle struct, written at battle start.

Cable trade: the partner's party struct crosses the cable unchanged. On vanilla Gen 1 (or a GX build older
than 7.0, which has no side channel) its byte 7 is a catch rate, so, as Crystal's Time Capsule does
(`Link_ConvertPartyStruct1to2` writes `BASE_HAPPINESS` in every Gen 1 mon it receives),
`_AddEnemyMonToPlayerParty` (only the Trade Center calls it) sets 70 in `wLoadedMon` before the copy.
Crystal itself resets every non-egg Pokémon received in a trade to 70, Gen 2 to Gen 2 included
(`AddTempmonToParty` in pokecrystal `engine/pokemon/move_mon.asm`, called by the link trade in
`engine/link/link.asm`; only an egg keeps its byte, the hatch counter). Since B8.6 GX deliberately deviates
from that between two GX builds (8.0 and later): the Pokémon keeps its real value, because moving a Pokémon between
one's own cartridges should not cost its friendship (approved in the Batch 8 plan). The partner is known to be
GX when `FindLinkSideChannel` found a valid natures side channel, and `DecodeLinkParties` records that in
`wLinkGXPartner`; an egg keeps its hatch counter too (as in Crystal). A 7.0 build receiving from 8.0 still resets to
70 (old code), while 8.0 keeps the value of a Pokémon received from 7.0. Details, the
flag's lifetime and the egg case: [natures.md](natures.md#happiness-in-a-trade-b86). The mon given
away leaves with its value, which the other game reads as it likes.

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
| `USEDITEM` | +5 | +3 | +2 | vitamins (PV PLUS, PROTEINE, FER, CARBONE, CALCIUM, ZINC; not when the vitamin has no effect) |
| `USEDXITEM` | +1 | +1 | 0 | ATTAQUE + / DEFENSE + / VITESSE + / SPECIAL + in battle |
| `GYMBATTLE` | +3 | +2 | +1 | a battle against a gym leader, the Elite Four or the Champion starts |
| `LEARNMOVE` | +1 | +1 | 0 | TM taught, Move Tutor |
| `FAINTED` | -1 | -1 | -1 | the player's mon faints in battle |
| `POISONFAINT` | -5 | -5 | -10 | faints from poison on the map |
| `BEATENBYSTRONGFOE` | -5 | -5 | -10 | faints against a foe 30 or more levels above |
| `OLDERCUT1` | +1 | +1 | +1 | older haircut brother, 30 % ([B5.11](#haircut-brothers)) |
| `OLDERCUT2` | +3 | +3 | +1 | the same, 50 % |
| `OLDERCUT3` | +5 | +5 | +2 | the same, 20 % |
| `YOUNGCUT1` | +1 | +1 | +1 | younger haircut brother, 60 % |
| `YOUNGCUT2` | +3 | +3 | +1 | the same, 30 % |
| `YOUNGCUT3` | +10 | +10 | +4 | the same, 10 % |
| `GROOMING` | +3 | +3 | +1 | Daisy ([B5.11](#daisys-grooming)) |

Crystal's other rows (Heal Powder, Energy Root, Revival Herb "bitter" medicines, and
"gained a level where it was caught") have no Gen 1 equivalent and are left out.

## Hooks

| Event | Hook | File |
|-------|------|------|
| level up in battle | `.printGrewLevelText`, party index in `wWhichPokemon`; once per level-up, not per level gained (several levels at once = one event, as Crystal) | `engine/battle/experience.asm` |
| Rare Candy (SUPER BONBON) | after the level is raised | `engine/items/item_effects.asm` |
| vitamins | after the "rose" text | `engine/items/item_effects.asm` |
| X items | after `StatModifierUpEffect`, the mon out in battle | `engine/items/item_effects.asm` |
| TM | after `LearnMove` returns "learned" (not when the player gives up); HMs excluded as in Crystal's `TeachTMHM` | `engine/items/item_effects.asm` (`ItemUseTMHM`, also the TM case's path) |
| Move Tutor | after `LearnMove`, before the payment; the free Move Reminder gives nothing (Crystal has none) | `engine/events/move_tutor.asm` |
| faint | `HappinessPlayerMonFainted`, at the end of `RemoveFaintedPlayerMon`, so both orders of a double faint count once: the player's mon first (`HandlePlayerMonFainted`) or the foe first (`FaintEnemyPokemon` removes the player's mon itself after a Self-Destruct or recoil; Crystal's `UpdateBattleStateAndExperienceAfterEnemyFaint` applies the event there too, found by `h7_double_faint.py`); the foe's level against the mon's level + 30 picks `FAINTED` or `BEATENBYSTRONGFOE` (Crystal: `>=`) | `engine/battle/core.asm` |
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

Link battles: no happiness change of any kind happens during a cable battle
(`ChangeHappiness` returns at once while `wLinkState` is `LINK_STATE_BATTLING`). Crystal
applies the events there but reloads the party saved before the link afterwards
(`LoadPokemonData` in `engine/link/link.asm`), so every change is lost; Gen 1 has no such
reload (it only heals, `HealParty`), hence the guard, which gives the same result.

### Steps

Crystal counts steps in `wStepCount` (wraps every 256) and flips `wHappinessStepCount`
each time; the party gains 1 when it falls back to 0: +1 every **512 steps**. Gen 1's
`wStepCounter` is cleared on every map change, so a persistent counter is needed:

- `wHappinessStepCount` counts steps (wraps at 256);
- the **phase** is bit 7 of `wGXSaveVersion` (`BIT_HAPPINESS_STEP_PHASE`): every wrap
  flips it, and the gain happens on the flip back to 0;
- since B6.7 the same counter gives the **egg cycle**: when it reaches `$80` (every 256 steps)
  `HappinessStep` runs `EggStep` and returns carry if an egg must hatch ([breeding.md](breeding.md#hatching-b67)).

Both are saved, so the counter survives a save, a map change and a reset. Only real
steps count (the hook sits after the "walking animation finished" test, which is
skipped while the game simulates button presses); walking, biking and surfing all count.

## Evolutions (B5.9)

`EVOLVE_HAPPINESS` is the fifth evolution type: `db EVOLVE_HAPPINESS, TR_x` + `evo_species`, 4
bytes (3 before 11.4 d, when the species became a word) (the entry format table is in [new-pokemon.md](new-pokemon.md#constraints-met-on-the-way)).
`TR_ANYTIME` / `TR_MORNDAY` / `TR_NITE` are 1 / 2 / 3, as in Crystal (never 0: the learnset
code skips evolutions up to the first 0 byte). The rule is Crystal's `EvolveAfterBattle`:

```mermaid
flowchart TD
    E[evolution entry of type HAPPINESS] --> H{happiness >= 220?}
    H -- no --> X[next entry]
    H -- yes --> T{time condition}
    T -- TR_ANYTIME --> Y[evolve]
    T -- TR_MORNDAY --> M{wTimeOfDay is night?}
    M -- no --> Y
    M -- yes --> X
    T -- TR_NITE --> N{wTimeOfDay is night?}
    N -- yes --> Y
    N -- no --> X
```

| Line | Entry |
|------|-------|
| Golbat to Crobat, Chansey to Blissey, Pichu to Pikachu, Cleffa to Clefairy, Igglybuff to Jigglypuff, Munchlax to Snorlax | `TR_ANYTIME` (they were level evolutions, which are gone) |
| Eevee to Espeon | `TR_MORNDAY` (04:00-17:59) |
| Eevee to Umbreon | `TR_NITE` (18:00-03:59) |

Sun Stone (PIERRE SOLEIL) and Moon Stone (PIERRE LUNE) no longer evolve Eevee (they keep Gloom, Clefairy, Jigglypuff,
Nidorina, Nidorino). A Pokémon holding the PIERRE STASE (B9.6) does not evolve by level, happiness, stats or trade; a stone
used from the bag still works ([held-items-ui.md](held-items-ui.md#evolution)).

**When it is checked.** The evolution runs after a level up: in `EvolutionAfterBattle`
for a won battle and for the Rare Candy (`TryEvolvingMon`), with the happiness of
the mon *after* the `GAINLEVEL` of that level up (Crystal order). So a Golbat at 218 or 219
evolves on its next level up (220 / 221), one at 217 gets 219 and does not. A stone, the
trade and the link ignore these entries. The Day Care's `TryEvolvingMon` on withdrawal
reads them too (it only looks at the species, level and happiness, as for a level
evolution). `wTimeOfDay` is the clock's period as the overworld loop last set it
([day-night.md](day-night.md)); battles and menus do not refresh it, so the time is that of
the last overworld frame, which is also what Crystal does.

**Parsers.** Every place that walks evolution data knows the new entry:

| Where | What |
|-------|------|
| `engine/pokemon/evos_moves.asm`, `.checkHappinessEvo` | the rule above. An entry that does not apply (stone used, link trade) is **skipped by size** (`.skipEntry`: 4 or 5 bytes since 11.4 d), not the whole mon: Eevee's stones come after Espeon and Umbreon. Found by the tests: the first version left the mon at the first entry that did not apply and Leaf, Ice and Shiny Stones stopped working on Eevee |
| `engine/menus/party_menu.asm` | "APTE" / "PAS APTE" next to each mon when a stone is used: the 4-byte entries (5 for item and stat) include happiness; entries are read one at a time (`wEvoDataBuffer` holds 3 entries, Eevee has 8). A happiness entry never makes a stone usable |
| `engine/menus/pokedex_gx_pages.asm` | the evolution page prints `BONHEUR`, `BONHEUR JOUR` or `BONHEUR NUIT` in the "how" row (two entries per page, so Eevee still takes 4 pages) |
| `engine/events/gx_guide.asm` | the guide's items topic mentions the happiness evolutions of Espeon and Umbreon |
| learnset readers (`LearnMoveFromLevelUp`, `WriteMonMoves`, Day Care, Move Tutor) | skip to the first 0 byte: unchanged, they need the no-zero rule |
| `tools/gx/gen_mons.py`, `audit_dex.py`, `gen_random_pool.py` | `H` entries in the generator; the audit and the random pool only look at the target species / the `EVOLVE_` prefix |

## Saved data

The block of 7 bytes that was `ds 7` before `wPlayTimeHours` in `wMainData` (padding, 0:
WRAM is cleared at boot, and `PrepareOakSpeech` clears `wPlayerName` .. `wBoxDataEnd`
for a new game, so a save made by any previous build holds zeros there, **except** the first
two after a link session, see [below](#the-cable-club-and-the-version-byte)) became:

| Byte | Meaning |
|------|---------|
| `wGXSaveVersion` | bits 0-6: format version, 0 in a save made before Batch 5; bit 7: the step phase |
| `wHappinessStepCount` | steps since the last phase flip |
| `wTimeOfDay`, `wCurTimeOfDay` | the clock's period of the day (B5.6, [day-night.md](day-night.md)) |
| `wDailyFlags`, `wDailyFlagsDay` | what was done today and on which in-game day (B5.11, see [Daily flags](#daily-flags)) |
| 1 byte | reserved |

A second block, the **`ds 5` after `wOverworldFpsFlags`** (in `wMainData`, padding of the build
before Batch 5), is the clock's start offset (B5.6):

| Byte | Meaning |
|------|---------|
| `wStartDay` | weekday offset 0-6 |
| `wStartHour` | 0-23 |
| `wStartMinute` | 0-59 |
| `wStartSecond` | 0-59 |
| `wRTCFlags` | `BIT_RTC_CLOCK_SET`: the player answered the time question |

These two blocks are the **only** saved bytes Batch 5 took: 7 + 5 = 12, both in the
filler of `wMainData`, all 0 in a save of the build before Batch 5 (checked on a real file
by `save-compat/b5_old_save.py`). `ds 5` no longer exists and `ds 1` (the last of the 7) is
the only reserved byte left. A save made with the ROM built before Batch 5 loads and plays;
`wCurDay` and `wRTCBootStatus` (the clock's other state) are not saved ([day-night.md](day-night.md#hard-constraint-old-saves)).

### The Cable Club and the version byte

The party block the Cable Club receives (424 bytes at `wSerialEnemyDataBlock`) ends on `wGXSaveVersion`, and the `$FE` the
exchange writes after it lands on `wHappinessStepCount`: in Red / Blue those were padding. Until Batch 7 the next save stored
the partner's last byte as the version (final review B1). The exchange now keeps both bytes, and a file with the plain checksum
(6.9 or older) has its version decided from its content, not from that byte: [natures.md](natures.md#version-byte-of-a-plain-file).
A garbage step count is harmless (any value is a count: the next flip and the next egg cycle move, once).

### Version scheme

`GX_SAVE_VERSION` (`constants/ram_constants.asm`) is the current format: 1 for
happiness, 2 for the French nicknames (below), 3 for the SRAM extension block of Batch 6
([breeding.md](breeding.md#save-v3-b63): both copies zeroed), 4 for the EVs and natures of Batch 7 ([natures.md](natures.md): the
stat exp of every Pokémon becomes EVs, a nature is derived, and the main checksum is keyed), 5 for the held item, ball and ability slot
of Batch 9 ([save-v5.md](save-v5.md)), 6 for the PC items moved to an SRAM block and the Johto badge byte (Lot 11.1,
[save-v6-plan.md](save-v6-plan.md)), 7 for the machines that stop being item ids, the new items taking their ids and the TM case growing
(Lot 15d, "As built in Lot 15d" of the same plan; the stamp rule is there too). The comment of `GX_SAVE_VERSION` is the one-line list to
keep in step when a version is added. A new game sets it (`InitPlayerData`). `UpgradeGXSave`
(`engine/pokemon/happiness.asm`) runs after every successful load
(`TryLoadSaveFile`): a version below the current one gets its upgrade step, then the
version is raised. A later change of format adds a step there and bumps the constant;
the step phase bit is left alone, and a step runs only for the versions below its own. Always compare with `GX_SAVE_VERSION_MASK`.

Version 0 to 1: the old games wrote the species' catch rate in the struct byte, so
`UpgradeGXSave` sets 70 in

- every party mon (count checked against 6) and the current box (against 20),
- the Day Care mon,
- the 12 PC boxes in SRAM (banks 2 and 3), only if the player ever changed boxes
  (`BIT_HAS_CHANGED_BOXES`: before that the SRAM boxes are blank), skipping a box whose
  count is not valid; then `RecalcBoxChecksums` (`engine/menus/save.asm`) writes the box
  checksums again.

Version 1 to 2 (the game switched from English to French): a mon caught in an older
save carries the English species name as its nickname (the default nickname is the name
copied at capture), so the French game would show "BULBASAUR". `RenameEnglishNicknames`
(`engine/pokemon/rename_english_nicks.asm`, floating ROMX, `callfar` from
`UpgradeGXSave` for every version below 2) walks the same places as the happiness step
(party, current box, day care mon, the SRAM boxes with their checksums written again),
plus the **Hall of Fame** records, and, for each mon, compares the nickname with the English name **of its own species**:
only an exact match (the 10 padded letters, then the terminator) is replaced by the
French name from `MonsterNames`. A real nickname, a name of another species, or a
shorter / longer variant stays untouched. The English names are `EnglishMonsterNames`
(`data/pokemon/names_english.asm`, 196 x 10 bytes, same order as `MonsterNames`),
generated by `tools/gx/gen_english_names.py` from commit `b54ff977`, the last
English-only build; its glyphs (A-Z, 2, space, `- . '`, the gender signs) have the same
codes in the old and new charmaps. The step is idempotent: a version 2 save is never
walked again, so a player who renames a mon back to an English name keeps it.

The Hall of Fame (`sHallOfFame`, SRAM bank 0, no checksum) records each team when the
Champion is beaten: per mon `HOF_MON` (16) bytes, species, level and the nickname it had
then, 6 records per team (a smaller team ends with a `$ff` species, the records after it
are 0). The step walks the `wNumHoFTeams` first teams (`HOF_TEAM_CAPACITY`, 50, at most:
beyond, the game drops the oldest) and renames the same way; a `$ff` or `0` species is not a
species, so the end marker and the empty records are skipped by the species check. It
runs whatever `BIT_HAS_CHANGED_BOXES` says.

Version 3 to 4 (Batch 7, `MigrateToV4`, `engine/pokemon/natures.asm`): every Pokémon struct that does not pass the v4 test
(party, current box, Day Care slot 1 in WRAM; the 12 PC boxes in SRAM in place; slot 2 of the extension block in its play
copy) gets its stat exp turned into EVs and a nature. Unlike the steps above it is **not idempotent by nature**
(converting twice would read EVs as stat exp), so each struct says what it is (the v4 test, [natures.md](natures.md#struct-save-version-4)),
and `UpgradeGXSave` returns carry: `TryLoadSaveFile` then writes the file at once (`FinishMigration`: party, extension block, main data, with the
keyed checksum), so the version byte never reaches the file before the structs.

The upgrade only touches WRAM, the SRAM boxes and the Hall of Fame. A save from before Batch 5 has no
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
    A[GetCurrentMove<br/>each turn, ATTAQ menu cursor] --> L[LoadMoveStats<br/>copy the 6 data bytes]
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
damage code means the ATTAQ (FIGHT) menu also shows the *real* power of the move under the cursor
("28" for Return at 70; a power of 1 reads `---` there, as for the fixed-damage moves, since the menu cannot tell them apart), and Metronome / Mirror Move need no special case.

Whose happiness: the side whose turn it is (`hWhoseTurn`). The player uses the battle mon's
`wBattleMonHappiness` (a copy of the party struct made at send-out; `ChangeHappiness` keeps it in
step), the enemy `wEnemyMonHappiness`, which is 70 for every wild and trainer mon (set when the
battle mon is built) and the real byte of the opponent's party in a link battle. A Transformed mon
keeps its own happiness (as Crystal): Gen 1's `TransformEffect_` copied the target's types,
"catch rate" byte and moves in one block, it now skips that byte. Without it the player's
transformed mon took the foe's 70 for Return, an enemy Ditto took the player's value, and a
transformed wild mon caught into a box (`SendNewMonToBox` copies the battle struct) kept it
(`r4_return_transform.py`).

Animations are borrowed (Crystal draws two unique ones): Return plays Tackle's, Frustration
Thrash's, with their sounds.

Tests (`r1`-`r3`, names kept apart from the B5.9 / B5.11 `h*` scripts):

| Script | What |
|--------|------|
| `r1_return_unit.py` | move data (effect, power 1, type, accuracy, PP), French names, animation / sound / split tables; the power routine for every happiness 0-255, both moves, both sides (2048 calls), minimum 1, other moves untouched; `GetCurrentMove` / `ReloadMoveData` per side; damage maths against an independent formula (control Tackle) with GEN 1 and MODERN rules; physical on both |
| `r2_return_battle.py` | real battles: damage of both moves at 0 / 70 / 255 (MODERN and GEN 1), ATTAQ menu power and French names, the enemy using them, Mirror Move copying Return with the copier's happiness, Metronome forced onto the two IDs (and refusing the IDs above), 60 random Metronome turns |
| `r3_return_tutor.py` | compatibility of every species (the 7 refused), prices, list of 26, info box (`RETOUR`, `PUI/---`, `PHYSIQUE`), the paid flow, Metapod refused, already known, LEARNMOVE happiness |
| `r4_return_transform.py` | Transform on both sides: species, types, moves, DVs and 5 PP copied, the happiness kept (250 / 70, the player at 0 and 255 for the foe), Return / Frustration power right after |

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
| `h7_double_faint.py` | both mons fainting on one move: the player's Self-Destruct (the foe seen first, `FAINTED` and `BEATENBYSTRONGFOE`) and the foe's (the player's mon first), one event each time |
| `h8_link_trade.py` | cable trade: `AddEnemyMonToPlayerParty` without a GX channel (`wLinkGXPartner` 0): the partner's byte 45 (a Gen 1 catch rate), 220, 0, 255 gives 70; with it: 213, 0, 255 and an egg's counter kept, no Pokédex mark for an egg; every other byte, the OT and the nickname as sent, a full party refused; the call order in `TradeCenter_Trade` (source) |
| `h9_link_battle.py` | link battle: every event at the three bands, the battle mon's copy and the gym hook untouched while `wLinkState` is `LINK_STATE_BATTLING`, changes applied in every other link state |

`save-compat/b5_nick_rename.py` writes default English nicknames into the old fixture
(party, current box, day care) at version 0, 1 and 2: after CONTINUE the first two show
the French names (custom, other-species and truncated nicknames untouched), the version
2 save is untouched, and a SAVE plus reload keeps it. It also writes Hall of Fame teams
(a 4-mon team ended by `$ff`, a full team, a slot past the recorded ones; the version 1 save
says 60 teams, so the 50th slot is renamed and the 51st is not) and reads them back from the
written `.sav`. `h6_save_migration.py` covers the
SRAM boxes and their checksums.

B5.9 adds shared helpers in `tools/gx/evolution_tools.py` and six scripts, played through
the real menus and battles (the clock is set on the MBC3 and the overworld loop refreshes
`wTimeOfDay`; Crystal's rule is written again in the test, not read from the game):

| Script | What |
|--------|------|
| `b59_evolution_data.py` | the ROM image itself: constants, the six restored lines, Eevee's 8 entries (no Sun / Moon Stone), the other uses of the stones, every one of the 196 species walked by entry size and by "skip to the first 0" (same end), valid targets and times, learnsets equal to the source |
| `b59_level_up_evolution.py` | Golbat at 0 / 99 / 150 / 199 / 200 / 215-221 / 255 with a Rare Candy (gain applied first), the threshold alone in a battle with the evolution flag and no level up (219 no, 220 yes), Fire Stone on happy Golbat, Pichu, Chansey (nothing), the six lines at 150 / 217 / 218 / 255, a level evolution and a final form unchanged, the same in won battles, exp without a level up |
| `b59_eevee_time.py` | Eevee at 220 at twelve hours around the boundaries (04:00, 09:59, 10:00, 17:59, 18:00, 03:59...), the happiness bands at noon and 22:00, the clock changing between two level ups, won battles at several hours, the six stones at 70 and 255 at noon and at night, Sun and Moon Stone doing nothing, the other uses of those stones |
| `b59_stone_menu.py` | "APTE" / "PAS APTE" for every stone and every party mon of three parties (Eevee first, last and in the middle, happy mons, final forms): exactly the species whose data lists the stone |
| `b59_dex_pages.py` | Pokédex evolution pages (captures in `happiness/`): Eevee (4 pages, "BONHEUR JOUR" under the stones, "BONHEUR NUIT"), Golbat, Chansey, Pichu, Cleffa, Igglybuff, Munchlax, "N'EVOLUE PAS." for Crobat and Blissey |
| `b59_learnsets.py` | after an evolution by Rare Candy the new species' moves of that level are learned (8 evolutions, 3 levels each), and wild mons of 25 species of these lines at levels 10 and 50 have exactly the Gen 1 move set |

A save written by the release build of `b54ff977` (before Batch 5) is loaded by
`tools/gx/tests/save-compat/b5_old_save.py`: zeros in the 12 bytes, happiness 70 and
version 1 after CONTINUE, in RAM and in the file written at once.

## What reads it (B5.11)

Everything below is Crystal's, in French, and lives in `engine/events/happiness_events.asm`
(floating section "Clock", next to the weekday helpers) unless said otherwise.

```mermaid
flowchart LR
    H[(Happiness byte)] --> RT[GetHappinessTier<br/>below 50 / 100 / 150 / 200 / 250 / rest]
    RT --> RA[Rater: Fan Club]
    RT --> FO[Follower remark:<br/>A in front of it]
    CH[Haircut brothers<br/>Route 5 / Route 6] -->|ChangeHappiness<br/>OLDERCUT1-3 / YOUNGCUT1-3| H
    DA[Daisy, Blue's house<br/>15:00-15:59] -->|ChangeHappiness<br/>GROOMING| H
    CL[(wCurDay, weekday, hour)] --> CH
    CL --> DA
    DF[(wDailyFlags<br/>wDailyFlagsDay)] <--> CH
    DF <--> DA
```

### Tiers

`GetHappinessTier` is Crystal's `GoldenrodHappinessRater` ladder: the tier is the number
of limits 50, 100, 150, 200, 250 that the value reaches (`>= 250` is tier 5, `< 50` tier
0). The rater and the follower use the same six tiers. The rater's texts are the official
French Or / Argent / Cristal ones as quoted by Poképédia ("Bonheur" page); tier 3 has no
quote there and keeps a translation of the English line.

| Tier | Happiness | Rater | Follower, A in front of it |
|-----:|-----------|-------|----------------------------|
| 0 | 0-49 | "Il n'a pas l'air de t'aimer beaucoup." | "(nom) te suit à regret." |
| 1 | 50-99 | "Tu devrais mieux le traiter, c'est pour ton bien." | "(nom) te suit sans trop d'envie." |
| 2 | 100-149 | "C'est trop chou." | "(nom) marche tranquillement derrière toi." |
| 3 | 150-199 | "Il est amical envers toi. Il a l'air plutôt heureux." | "(nom) est content de marcher avec toi!" |
| 4 | 200-249 | "J'ai le sentiment qu'il te fait vraiment, vraiment confiance." | "(nom) est ravi de marcher avec toi!" (the former single text) |
| 5 | 250-255 | "Il a l'air très content! Il doit t'aimer énormément!" | "(nom) t'adore! Il ne te quitte pas d'une semelle!" |

- **Rater**: an NPC (middle-aged woman, 7th object) in the Vermilion Pokémon Fan Club (`scripts/PokemonFanClub.asm`) at
  (4, 5), the closest thing Kanto has to Goldenrod's rater house. She reads the *first*
  party Pokémon (Crystal skips Eggs, Gen 1 has none), says the intro with its nickname,
  then the tier text. No limit, nothing changes. The new object is the 7th, so the two
  signs' text ids moved up by one (they are looked up by name).
- **Follower** (`FollowerTalkScript`, `engine/overworld/field_move_prompt.asm`): the cry,
  then the tier text of the lead's happiness, read by `GetLeadHappinessTier`. The six
  texts are `_FollowerTalkTier0Text`..`5` in `data/text/field_move_prompts.asm`.

### Haircut brothers

Crystal's two brothers keep the same days, prices and odds
(`data/events/happiness_probabilities.asm`, same `percent` macro). Goldenrod's
underground has no Kanto twin, so they take two of the underground path entrance houses
(small interiors with a free spot at (5, 3), `SPRITE_SUPER_NERD` as in Crystal): the
**younger** in the Route 5 house (next to the trader), the **older** in the Route 6
house. The Route 7 and 8 houses are left alone.

| | Older | Younger |
|-|-------|---------|
| Where | Route 6 entrance | Route 5 entrance |
| Open | Tuesday, Thursday, Saturday | Sunday, Wednesday, Friday |
| Price | 500 yen | 300 yen |
| Rows | 30 % `OLDERCUT1`, 50 % `OLDERCUT2`, 20 % `OLDERCUT3` | 60 % `YOUNGCUT1`, 30 % `YOUNGCUT2`, 10 % `YOUNGCUT3` |
| Daily bit | `BIT_DAILY_OLDER_CUT` | `BIT_DAILY_YOUNGER_CUT` |

The odds are cumulative thresholds of one random byte: older `76 / 128 / rest`, younger
`154 / 76 / rest` (30 percent = 30 * 255 / 100 = 76, as in Crystal). Sequence, as
Crystal's script: weekday check (a closed day says "Nous sommes fermés aujourd'hui."
and asks nothing) and daily bit ("une coupe par jour"), the money box and the offer,
OUI / NON, `HasEnoughMoney`, the party menu (`ChooseMonForGrooming`, the normal menu of
the tutor's code; B cancels), the day's bit is set, the price is taken, the "watch it
become beautiful" text, the white fade with the healing jingle (`GroomingAnimation`),
"all done", then the roll, `ChangeHappiness`, and the outcome text (a little happier /
happy / delighted by the row) with the cry. Decisions (default):

- the brothers stand there on every day and say "fermés" on the closed ones, where
  Crystal hides them with a map callback: no toggleable objects, same effect;
- one daily bit per brother, where Crystal has one shared `GOT_HAIRCUT` flag: they are
  never open on the same day, so it is the same rule;
- the roll comes after the animation, Crystal's before it: nothing visible differs (mon,
  money and bit are settled before the animation either way).

### Daisy's grooming

`BluesHouseDaisySittingText` (`scripts/BluesHouse.asm`) is unchanged until she has given
the TOWN MAP (`EVENT_GOT_TOWN_MAP`; rival-at-the-lab text, the gift, the bag-full text).
From then on, when the in-game hour is `DAISY_GROOMING_HOUR` (15, so 15:00 to 15:59), the
map reminder is replaced by `DaisysGrooming`: offer, OUI / NON, party menu,
`HAPPINESS_GROOMING`, animation, "a l'air content" with the cry, "Voilààà! C'est fini!";
later the same day: "Je me fais du thé toujours à cette heure." Her lines are the official
French Or / Argent / Cristal ones (Poképédia, "Nina Chen" page). Crystal's table with a
single row skips the gain once in 256 (a known bug of its `docs/bugs_and_glitches.md`):
here the gain is always given, no roll.

### Daily flags

Two of the last three bytes of the 7-byte block ([Saved data](#saved-data)) hold `wDailyFlags`
(bits `BIT_DAILY_OLDER_CUT`, `_YOUNGER_CUT`, `_GROOMING`) and `wDailyFlagsDay` (the in-game day
number `wCurDay` they belong to); the third stays reserved. All are 0 in a save from before
Batch 5 (checked on the old file), which reads as "nothing done today".

`RefreshDailyFlags` runs at the start of each service: if `wCurDay` differs from
`wDailyFlagsDay` it clears the flags and takes the new day. Crystal clears its daily
flags at midnight (`ClearDailyTimers`); the lazy test needs no midnight hook and also
copes with the player setting the clock back. `wCurDay` is the day counter folded to
0-139 (140 days = 20 weeks, [day-night.md](day-night.md)): `139 -> 0` is a change like
any other and clears. The one blind spot is a stored day that comes back **exactly 140
days later**: the flags are then kept, so a service done 20 weeks earlier on the same day
of the cycle may be refused once. Not worth a second byte; the reserved one could hold a
cycle count if it ever matters. No event flag is used: nothing here is one-off.

### Trainer card

`DrawTrainerInfo` ends with `farjp DrawTrainerCardClock`, which refreshes the time
(`UpdateTime`: menus do not) and draws the French weekday abbreviation (DIM LUN MAR MER
JEU VEN SAM) at (1, 9) and `HH:MM` at (15, 9), either side of the BADGES title (row 9,
the only free row between the name box and the badges). Static: it shows the time of the
moment the card opened, like the play time.

### Tests (B5.11)

| Script | What |
|--------|------|
| `b511_units.py` | `GetHappinessTier` for every value 0-255 and the follower's entry, the brothers' data (days, flag bits, prices, odds) against an independent copy of Crystal's, `HaircutRoll` on all 256 random bytes (rows, events, proportions within 1 point), `RefreshDailyFlags` (same day, new day, clock set back, 139 -> 0, a whole cycle, the 140-day blind spot), layout of the 7-byte block |
| `b511_rater.py` | the real dialogue at 0 / 49 / 50 / 99 / 100 / 149 / 150 / 199 / 200 / 249 / 250 / 255 (tier text, nickname, nothing changed, second slot ignored), asked twice, after a party swap, the NPC's cell and sprite |
| `b511_haircut.py` | both brothers: every day of two weeks, money, gain in Crystal's set for the band, outcome text matching the gain, cry, flag and day, second visit (10:00 and 23:00), NO, B, one yen short / exactly enough, other bits set, saturation at 255, the 139 -> 0 wrap |
| `b511_daisy.py` | old scripts intact, every hour 0-23 plus 14:59 / 15:59, grooming per band, once a day, next day again, NO and B, haircut bits set, the wrap |
| `b511_npc_layout.py` | the changed maps: object tables, text ids (signs, chairman, receptionist, trader, Route 6 girl, Daisy), cells reachable and clear |
| `b511_texts.py` | static: charmap glyphs, vocabulary, spacing, endings, one text per tier, width linter |
| `follower/b511_follower_talk.py` | the six tiers at their edges, cry, pages, nothing moves, a new lead speaks |
| `day-night/b511_trainer_card_clock.py` | the card at 7 weekdays and 25 times, the start offset's carry, the wrap, static while open, fresh on the next opening, the rest of the card intact |
| `save-compat/b511_old_save_daily.py` | the old save's 3 daily-flag bytes are 0, CONTINUE, Daisy grooms (the clock answer is Thursday 15:45), SAVE, reload: flag and day back, same day refused, next day grooms again |

## Soothe Bell (B9.6)

A Pokémon holding the GRELOT ZEN (`SOOTHE_BELL`) gets every **positive** change of `ChangeHappiness` multiplied by 1.5, rounded down
on the half (`b + b / 2`: +1 stays +1, +2 becomes +3, +3 becomes +4, +5 becomes +7, +10 becomes +15). Negative and zero changes are
unchanged, the result still saturates at 255, and no other held item does anything here. `held-items/b96_evolution.py` checks every
event of the table at 50 / 150 / 220 with the bell, with another item and without.
