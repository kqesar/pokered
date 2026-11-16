# Happiness (Batch 5, B5.5)

Crystal's friendship, in a Gen 1 engine: every Pokémon has a happiness value (0 to
255) that starts at 70 and moves with what the player does. This step is the core:
storage, the Crystal table, the hooks, the save format. What *reads* the value comes
later (B5.9 evolutions, B5.10 Return / Frustration) or is described at the end of this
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
| `wDailyFlags`, `wDailyFlagsDay` | what was done today and on which in-game day (B5.11, see [Daily flags](#daily-flags)) |
| 1 byte | reserved |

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
0). The rater and the follower use the same six tiers.

| Tier | Happiness | Rater | Follower, A in front of it |
|-----:|-----------|-------|----------------------------|
| 0 | 0-49 | "Il n'a pas l'air de t'aimer du tout. Il a l'air méchant." | "(nom) te suit à regret." |
| 1 | 50-99 | "Tu devrais mieux le traiter. Il n'est pas habitué à toi." | "(nom) te suit sans trop d'envie." |
| 2 | 100-149 | "Il est plutôt mignon." | "(nom) marche tranquillement derrière toi." |
| 3 | 150-199 | "Il est amical envers toi. Il a l'air plutôt heureux." | "(nom) est content de marcher avec toi!" |
| 4 | 200-249 | "J'ai le sentiment qu'il te fait vraiment confiance." | "(nom) est ravi de marcher avec toi!" (the former single text) |
| 5 | 250-255 | "Il a l'air vraiment heureux! Il doit beaucoup t'aimer." | "(nom) t'adore! Il ne te quitte pas d'une semelle!" |

- **Rater**: an NPC (middle-aged woman, 7th object) in the Vermilion Pokémon Fan Club at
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
YES / NO, `HasEnoughMoney`, the party menu (`ChooseMonForGrooming`, the normal menu of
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
map reminder is replaced by `DaisysGrooming`: offer, YES / NO, party menu,
`HAPPINESS_GROOMING`, animation, "a l'air content" with the cry, "Voilà, c'est fini!";
later the same day: "Je prends toujours le thé à cette heure-ci". Crystal's table with a
single row skips the gain once in 256 (a known bug of its `docs/bugs_and_glitches.md`):
here the gain is always given, no roll.

### Daily flags

The 3 bytes left of the old `ds 7` (before `wPlayTimeHours`) hold `wDailyFlags` (bits
`BIT_DAILY_OLDER_CUT`, `_YOUNGER_CUT`, `_GROOMING`), `wDailyFlagsDay` (the in-game day
number `wCurDay` they belong to) and one reserved byte. All three are 0 in a save from
before Batch 5 (checked on the old file), which reads as "nothing done today".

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
| `b511_units.py` | `GetHappinessTier` for every value 0-255 and the follower's entry, the brothers' data (days, flag bits, prices, odds) against an independent copy of Crystal's, `HaircutRoll` on all 256 random bytes (rows, events, proportions within 1 point), `RefreshDailyFlags` (same day, new day, clock set back, 139 -> 0, a whole cycle, the 140-day blind spot), layout of the 3 bytes |
| `b511_rater.py` | the real dialogue at 0 / 49 / 50 / 99 / 100 / 149 / 150 / 199 / 200 / 249 / 250 / 255 (tier text, nickname, nothing changed, second slot ignored), asked twice, after a party swap, the NPC's cell and sprite |
| `b511_haircut.py` | both brothers: every day of two weeks, money, gain in Crystal's set for the band, outcome text matching the gain, cry, flag and day, second visit (10:00 and 23:00), NO, B, one yen short / exactly enough, other bits set, saturation at 255, the 139 -> 0 wrap |
| `b511_daisy.py` | old scripts intact, every hour 0-23 plus 14:59 / 15:59, grooming per band, once a day, next day again, NO and B, haircut bits set, the wrap |
| `b511_npc_layout.py` | the changed maps: object tables, text ids (signs, chairman, receptionist, trader, Route 6 girl, Daisy), cells reachable and clear |
| `b511_texts.py` | static: charmap glyphs, vocabulary, spacing, endings, one text per tier, width linter |
| `follower/b511_follower_talk.py` | the six tiers at their edges, cry, pages, nothing moves, a new lead speaks |
| `day-night/b511_trainer_card_clock.py` | the card at 7 weekdays and 25 times, the start offset's carry, the wrap, static while open, fresh on the next opening, the rest of the card intact |
| `save-compat/b511_old_save_daily.py` | the old save's 3 bytes are 0, CONTINUE, Daisy grooms (the clock answer is Thursday 15:45), SAVE, reload: flag and day back, same day refused, next day grooms again |
