# Batch 8 — plan

Batch 8 is the "small things" batch before Johto: the real 13-letter names, a free-room cleanup of the battle
engine, Hidden Power, the nature mints (Aromates), hand-picked boss natures, a Giovanni rematch, happiness kept
over a GX-to-GX trade and a new evolution screen. Roadmap (Batches 8 to 16) and decisions below come from the
user's validation of 2026-12-01. The save format **stays v4**: release 8.0 installs over a 7.0 save without any
conversion, and `tools/gx/tests/save-compat/` must pass unchanged.

Companion pages: [next-batch-plan.md](next-batch-plan.md) (status table of every batch), [release.md](release.md)
(how a release is cut), [french.md](french.md) (text rules), [natures.md](natures.md) (the save v4 design).

## Standing rules (2026-12-01)

- The game must run without trouble on **BGB, mGBA and RetroArch**. The cartridge therefore stays at **2 MiB MBC3
  with a clock**: the 4 MiB MBC30 is only partly handled by Gambatte and Gearboy.
- After every evolution of the game the built ROM goes to `~/pokemon-gx.gbc`; the shared release page is updated
  when needed.
- The branch is pushed to GitHub with few commits: one commit per release.
- Useful repositories may be cloned into `~/wd` (licences and credits checked, credits in the README).
- If room runs short for Johto: first reclaim what is unused without breaking anything. A port of the PC (PRNG
  box code, banks) is the very last resort.

## Decisions (2026-12-01)

| Topic | Decision |
|-------|----------|
| Order | Batch 8, then Batch 9 (held items + abilities, save v5), then Johto, Batches 10 to 16 |
| Size of Johto | **complete with the whole family**: about 94 species (the 78 of Gen 2 plus the relatives from later generations), about 230 maps, no Battle Tower, no Mobile features |
| Border | the Route 22 gate becomes a 4-door crossroads like Crystal's `VICTORY_ROAD_GATE`: Route 26 to New Bark after the League, Route 28 to Mt. Silver after 16 badges |
| Johto starters (Elm's lab) | the player picks 1 and Silver steals the one that beats him; Elm gives the 3rd after the 4th Johto badge; his assistant gives an egg of the stolen one after the last fight against Silver |
| Johto levels | raised to about 40-75; Johto starters at level 5 |
| FIGHT menu in 13 letters | frame shifted one column; "lance" alone on its line for a 13-letter name |
| Aromates | 21 items "AROM. MODESTE" that replace the nature; 20 000 P, second seller on Celadon's 5th floor after the League |
| Hidden Power | power 60, type from the DVs (16 types), taught by the Move Tutor |
| Git | one commit per version (6.8, 6.9, 7.0 done, squashed on 2026-12-02); afterwards one commit per release |

To be decided in the plan of the batch concerned: abilities and the held-item list (Batch 9); phone, radio, Bug
Catching Contest, Unown (Batch 10); Giovanni's departure (Batch 10).

Constraint for Batch 9: its new cable data (held items, abilities) must keep sending the v4 side channel unchanged and extend the 8.0
extension block that follows it (new payload bytes after byte 0, a larger length: [natures.md](natures.md#extension-block-80)).
`FindLinkSideChannel` accepts exactly version 4; a 9.0 that bumped the version would make an 8.0 treat its partner as vanilla: happiness
reset to 70 (B8.6) and derived natures.

## Batch 8 steps

Method: one worktree per step, execution by Sonnet at `high` effort, at most 3 agents at a time. Lane A:
B8.1 -> B8.2 -> B8.3, then B8.4. Lane B: B8.5 -> B8.6. Lane C: B8.7. Before each merge: `make check` (0 lines too
wide) and the full suite. Lane A is merged first because it owns the move, item and text tables. Review fixes go
into follow-up commits.

| # | Step | Files | Tests | Review | Status |
|---|------|-------|-------|--------|--------|
| B8.0 | This plan; the docs fixed after the push of the squashed history (tags are on GitHub since 2026-12-02); useful clones in `~/wd` (pokecrystal, pokeyellow, pokecrystal16, pokecrystal-mobile-fra, pokeyellow-fr) | `docs/batch8-plan.md`, `docs/next-batch-plan.md`, `docs/release.md` | - | - | **done** |
| B8.1 | Nothing visible. The "X used Y" text leaves the Battle Core: its free room goes from 35 to about 250 bytes for the next batches | `engine/battle/used_move_text.asm`, `engine/battle/core.asm` | `battle-rules/b81_used_move_text.py` | Opus high | **done** ([B8.1 as built](#b81-as-built)) |
| B8.2 | **Real 13-letter names**: POING METEORE, ECLAT MAGIQUE, VENT FEERIQUE, DRACO-SOUFFLE, PIERRE SOLEIL, ECAILLE DRACO, CHARME CHROMA. FIGHT menu shifted; texts checked everywhere (bag, PC, marts, TMs, Move Tutor, learning, battle) | `constants/text_constants.asm`, `data/moves/names.asm`, `data/items/names.asm`, `engine/battle/core.asm`, `engine/battle/used_move_text.asm`, `data/text/`, `tools/gx/check_text.py` | `move-info-box/b82_long_names.py`, `french/b53_data.py` limit | Opus high + contact sheet | **done** ([B8.2 as built](#b82-as-built)) |
| B8.3 | **HIDDEN POWER** (PUISS. CACHEE): new Special move, power 60, type from the DVs, shown in the FIGHT menu and the move info box, taught by the Move Tutor | move tables, `engine/battle/`, tutor data | `type-chart/b83_hidden_power.py`, `b83b_hidden_power_tutor.py` | Opus xhigh | **done, reviewed, fixes in the B8.3/B8.4 review-fixes commit** ([B8.3 as built](#b83-as-built)) |
| B8.4 | **21 Aromates** (AROM. MODESTE, AROM. TIMIDE...): they set the nature, stats recomputed at once; refused when the nature is already the same (an egg is refused by the party menu); ¥20 000, one clerk of Celadon 5F after the League | item tables, `engine/items/`, `engine/pokemon/natures.asm`, 5F script, `wItemList` | `natures/b84_mints.py` | Opus high | **done, reviewed, fixes in the B8.3/B8.4 review-fixes commit** ([B8.4 as built](#b84-as-built)) |
| B8.5 | **Giovanni rematch** in his gym after the League. **Hand-picked natures** for gym leaders, Elite Four, Champion, rival and Giovanni. **A line before each enemy Mega Evolution** (Peter, the Champion) | trainer data, Giovanni scripts, mega lines | `post-game-battles/`, `mega-evolution/`, `natures/` | Sonnet review | **done** ([B8.5 as built](#b85-as-built)) |
| B8.6 | **Happiness is kept over a trade between two GX** (it still falls back to 70 with a Red / Blue / Yellow partner) | `engine/link/`, `engine/pokemon/add_mon.asm` | `happiness/`, link tests | Opus xhigh | **done** ([B8.6 as built](#b86-as-built)) |
| B8.7 | **3rd-generation style evolution screen**: white silhouette on a night-blue background, spiralling sparks, acceleration, flash, then the evolved Pokémon in its colours (shiny included). B still cancels, and the scene is no longer than today's | `engine/movie/evolution.asm`, `engine/gfx/night_screen.asm`, `color/vblank.asm` | `evolution/` | sheet + video | **done** ([B8.7 as built](#b87-as-built); the hatching scene got the same screen) |
| B8.8 | Docs, full test run, final review, **release 8.0**: BPS patches on the Drive, shared page updated (news, photos, video with sound, Johto roadmap), ROM in `~/pokemon-gx.gbc`, launch test on BGB, mGBA and RetroArch (Gambatte and SameBoy cores), GitHub push | docs, `tools/gx/release/` | full suite, `save-compat/` unchanged | Opus xhigh | **done**: release 8.0, commit `31cd4f91`, tag `gx-8.0` ([release.md](release.md)) |

### Budgets

| Resource | Before | After Batch 8 (planned) |
|----------|--------|-------------------------|
| ROM0 | 344 bytes free | unchanged (the B8.3/B8.4 review fixes freed 32: the sale halves the unit price in a ROMX helper, 376 free) |
| Battle Core `$0F` | 35 | about 250 |
| WRAM0 | 4 bytes free | 20 (B8.4 frees the 16 bytes of the old `wItemList`); **as built: 4 free, 15 reserved** (`wLinkGXPartner` took the first reserved byte), see [Budgets as built](#budgets-as-built) |
| SRAM | unchanged | unchanged |
| Free room elsewhere in the cartridge | 986 KB | about -5 KB |
| Free item numbers | 61 | 40 |
| Free move numbers | 26 | 25 |

New code goes into floating ROMX sections; battle hooks are `callfar`s.

## Roadmap after Batch 8

| Batch | Content | Release |
|-------|---------|---------|
| 9 | Held items (about 20 chosen, plus a real held EVERSTONE), abilities (about 45 active under the MODERN rules, disabled in link battles), capture Ball. Save v5: reserved bytes 24-26 and bits 5-6 of the nature byte, a new block on the cable | 9.0 (save upgrade) |
| 10 | Jessie, James and Meowth at the 4 places of Yellow; the Route 22 crossroads (Johto doors guarded); Giovanni leaves after his rematch; **technical trials** (a Johto map, New Bark converted with 192 tiles, species no. 272, a mini script engine), then the "go on or reduced Johto" decision | 10.0 |
| 11 | Engine I, invisible: trainers separated from species, more than 55 classes, colours per species, species and Pokédex on 16 bits, save v6 | 11.0 |
| 12 | Engine II, invisible: map groups, Crystal-format tilesets (192 tiles, collision per quarter), a second badge byte, a Crystal-style script engine, a map converter | - |
| 13 | The about 94 species: data, pictures (Gold / Silver style only), icons, followers, cries, French Pokédex; the 3 starters first. In parallel with Batch 12 | - |
| 14 | Johto I: Routes 26-27, Tohjo Falls, New Bark (starters), up to Violet City, 5 badges, Silver, Slowpoke Well with Jessie / James | 14.0 |
| 15 | Johto II: Goldenrod to Ebonavale, badges 6-8, Rocket HQ and Radio Tower, Lugia, Ho-Oh, the legendary dogs | 15.0 |
| 16 | Last fight against Silver, 16 badges, Route 28, Mt. Silver, **Gold at the summit**; French text review, fully scripted game | **16.0 "Johto complete"** |

Estimated room for Johto: 600 to 750 KB out of about 960 KB free after Batch 9. It fits, on the condition that the
new species get a single picture style, the Gold / Silver one.

Sources: official French Crystal text from `pokecrystal-mobile-fra`; Jessie and James from `pret/pokeyellow` and
`pokeyellow-fr`; pictures from `pokecrystal`; icons from PokeAPI; followers from RHH. Everything is credited in the
README and the release notes.

## Verification

- Per step: the tests of the step (`b81` to `b87`) on a ROM copy outside the repository; the full suite (about 175
  scripts); `make check`; for any UI a contact sheet read by eye and redone when it is mediocre.
- Before 8.0: `save-compat/` passes unchanged (proves save v4 is intact); the BPS patches applied to Red, 7.0, 6.9,
  6.8 and 5.11 give exactly the 8.0 ROM; the patch is downloaded again from the Drive and the page button tested in
  a browser; real launch in mGBA and, if possible, in RetroArch with the Gambatte and SameBoy cores.

## As built

Notes of each step (deviations from the plan, numbers measured) are added below as the step lands. B8.8 shipped as
release 8.0 (`31cd4f91`, [release.md](release.md)). The figures of [Budgets as built](#budgets-as-built) were measured on `feat-gx-expansion` at `9829eb52`
(`make -j16`, `python3 tools/gx/bank_space.py`, the totals of `pokered.map`).

### B8.1 as built

- `engine/battle/used_move_text.asm` is included from `main.asm` in the floating section `"Used Move Text"` (60
  bytes). `core.asm` calls it with `callfar` at both sites; **Battle Core: 35 -> 262 bytes free** (the plan said
  about 250). ROM0 and WRAM0 unchanged.
- The grammar was dead, as expected: `UsedMove1Text` and `UsedMove2Text` were identical and the five
  `EndUsedMove*Text` were empty. One more finding: `_MoveNameText` ran straight into `_EndUsedMove1Text` in the
  data (no `text_end` between them), so the `text_asm` that picked an `EndUsedMove*` text after the move name
  was never reached. All of it is gone, and the move name text now ends with `done` itself. `GetMoveGrammar`,
  `MoveGrammar` (`data/moves/grammar.asm`) and `wMoveGrammar` are removed.
- `wPlayerUsedMove` / `wEnemyUsedMove` are still written by the first `text_asm` (Mirror Move).
- `battle-rules/b81_used_move_text.py`: the box of all 191 moves for both sides (text rows and both registers),
  four moves also with the disobedience variant, then real turns (GROWL against EMBER, six Metronome turns, Mirror
  Move). Built against the `gx-7.0` tag (`git archive`, `make pokered_debug.gbc`, passed as `GX_REF70_DIR`): every
  tile map is identical to the 7.0 one, and so are the lines of a plain turn and of Mirror Move.

### B8.2 as built

- **Constants and buffers.** `ITEM_NAME_LENGTH` 13 -> 14 (`list_start ITEM_NAME_LENGTH - 1`: 13 letters), the move
  names `list_start MOVE_NAME_LENGTH - 1` (13 letters; `MOVE_NAME_LENGTH` stays 14). Every buffer follows the
  constants: `wOaksAideRewardItemName` (`ds ITEM_NAME_LENGTH`, inside the 180-byte union, so no WRAM change) and the
  three gate scripts that copy `ITEM_NAME_LENGTH` bytes from `wNameBuffer` (20 bytes); `wTempMoveNameBuffer`,
  the tutor's copies (`bc = MOVE_NAME_LENGTH`) were already 14 wide; `wMovesString` was not (4 x (13 + `<NEXT>`) + the final `@` = 57 bytes
  in a 56-byte field: see the review fixes below). `GetName` copies
  `NAME_BUFFER_LENGTH` (20) bytes whatever the list, so nothing there. WRAM0, SRAM, ROM0 and Battle Core are
  unchanged (ROM0 344, Battle Core 262 free); floating ROMX -32 bytes (seven letters of names, 26 bytes of check in
  the used-move text).
- **Names restored.** POING METEORE, ECLAT MAGIQUE, VENT FEERIQUE, DRACO-SOUFFLE (moves), PIERRE SOLEIL, ECAILLE
  DRACO, CHARME CHROMA (items). POUV.LUNAIRE (15 letters) and COURROUSIN (species field: 10) stay cut; the Game
  Designer and the GX guide now say "CHARME CHROMA".
- **FIGHT menu.** `MoveSelectionMenu` draws the box at column 3 with `c = 15` (right border still at column 19),
  names at column 5, cursor column 4 (`wTopMenuItemX`), swap marker `▷` at column 4. The marks stay at column 18; the
  `─` at (3,12) and the `┘` at (10,12) join the TYPE / PP box as before; `◆MEGA` and the Mimic / forget / status
  layouts did not need a change (see [move-info-box.md](move-info-box.md#13-letter-names-b82)).
- **Used-move text.** `UsedMoveText` scans the first 13 bytes of `wStringBuffer` for the terminator (keeping `bc`, the
  text cursor): none means 13 letters and the text becomes `lance` / `cont` / the name (`_UsedMoveLongText`). The
  first version scanned 12 bytes and printed the 12-letter DRACO-GRIFFE on two lines: the test caught it
  (`'lance DRACO-GRIFFE'` on one line is exactly 18 tiles). The disobedience variant is unchanged.
- **Dialogues.** `check_text.py` counts `wNameBuffer`, `wStringBuffer`, `wcd6d`, `wTempMoveNameBuffer` and
  `wOaksAideRewardItemName` at 13 and found 16 lines: 9 are a Pokémon or stat name in a shared buffer (baseline, with
  the reason) and 3 were real: `PP de <move>` (the name now leads: `<move>` / `PP déjà au max.`, `PP augmentés.`) and
  `Jeter: <item>, OK?` (now `<item>?`). Every other text fits at 13, including "obtient", "utilise" and the learn /
  forget dialogues. The tests of the old limits were moved to 13 (`french/b53_data.py`,
  `b54_names_consistency.py`, `b53_scripts_dialogues.py`); `battle-rules/b81_used_move_text.py` expects the long
  layout for 13 letters and compares with 7.0 only the names of 12 letters or less.
- **`move-info-box/b82_long_names.py`** (about 70 assertions, 5 contact sheets in
  `~/Images/pokemon-gx-tests/long-names/`): FIGHT menu against FAIRY (`! . . x`) and FIRE (`v v v .`) with ◆MEGA X,
  cursor on the 4th move, swap marker; the used-move text (13, 12 and short names, both sides, disobedience); the Mimic
  and the forget menus; the status page 2; the bag, TOSS ("Jeter:" / "PIERRE SOLEIL?"), PP UP (menu and text);
  Celadon 4F marts (list and "Cela fera" question); the PC item list; the Move Tutor list and the whole learn flow with
  DRACO-SOUFFLE (price, forget menu, "1, 2 et... Pouêt!", "apprend..."); the Move Reminder list. The borders of every
  dialogue frame are checked. No TM teaches a 13-letter move, so the TM case shows the same info box as the tutor
  list and is covered by `g12b_move_info_box.py` (name row of 18 tiles).

- **Review fixes** (Opus review of B8.1 / B8.2, `~/Pokemon-GX/reviews/b81-b82-review.md`).
  - *I1, the A press in the middle of a 13-letter move:* `_UsedMoveLongText` used `cont`, which waits for A. It is now
    `lance`, `text_pause` (30 frames), `<SCROLL>`, the name: the box scrolls by itself, on both sides and through Metronome /
    Mirror Move. `text_scroll` (TX_SCROLL) is not usable: the debug build maps it to `_ContTextNoPause`, a char-mode routine
    (the test hung with garbage on screen), so the scroll is the `<SCROLL>` character in a second `text` string. The tests
    assert no `WaitForTextScrollButtonPress`, no `▼`, the `<mon>` / `lance` frame and 30 <= frames < 300.
  - *N1:* `wMovesString` is `NUM_MOVES * MOVE_NAME_LENGTH + 1` bytes; the extra byte is the former `wUnusedCurMapTilesetCopy`
    (written twice in `LoadMapHeader` / `.loadMapData`, never read), so the WRAM layout is unchanged and ROM0 gains 9 bytes (344 -> 353 free).
  - *N2 / N3:* `check_text.py` starts the top row on a text that begins with `text_ram` or `text_start`, and the baseline is
    keyed by file, label and first string (30 entries, each with its own reason; `_WillBeTradedText` and the trade texts were
    hidden by the old `"@"` entry). The newly checked texts all hold a Pokémon name in a buffer counted at 13.
  - *N4:* `_IgnoredOrdersText` is "ignore l'ordre!" (15 tiles; "ignore les ordres!" put the `▼` on the "!"). *N5:* "PP déjà au max.".
    *N6:* `move-info-box.md` column wording.

### B8.3 as built

- **Move.** `HIDDEN_POWER` = `$C0` (the move animations shifted by +1, free animation numbers `$E6`-`$FE`), PUISS. CACHEE (13 tiles),
  Special, power 60, 100 %, 15 PP, Conversion's animation. Design and tables: [hidden-power.md](hidden-power.md).
- **Type.** Set in `SetHappinessMovePower` (the end of the move loader, shared with Return and Frustration); three readers of the
  move table got a helper in the same file: `HiddenPowerMarkType` (FIGHT menu marks, 8 bytes of Battle Core), `HiddenPowerEnemyMove`
  (trainer AI) and `HiddenPowerSmartAIType` (party rating; scratch `wBuffer + 8..10`). Trainers' DVs are fixed, so it is Rock.
- **Info box.** The move list's type reads VARIABLE (no Pokémon to ask), and the category too with the GEN 1 rules.
- **Move Tutor.** The 27th tutor move, 3000 ¥, 186 compatible species (the tutor's list is full: `tutor_moves.asm`,
  [move-tutor.md](move-tutor.md)).
- **13-letter layout.** The agent saw the name overlap its price in the old 12-wide list and the `!` mark overwrite the last letter;
  B8.2's layout fixes both (checked after the merge: `move-info-box/b82_long_names.py`, scenes 17b and 26: the name at columns
  5-17 / 6-18, the price on the line below, the mark at column 18, the last letter intact; contact sheet in
  `~/Images/pokemon-gx-tests/long-names/`). French: PUISSANCE CACHEE -> PUISS. CACHEE ([french.md](french.md)).
- **Status:** merged into `feat-gx-expansion`; reviewed, fixes in the review-fixes commit (selling mints, current HP after a mint, build asserts).

### B8.4 as built

- **Items.** `MINT_LONELY` ... `MINT_CAREFUL` = `$79`-`$8D` (20 natures that change a stat + `MINT_SERIOUS`, by nature index; HARDY, DOCILE, BASHFUL
  and QUIRKY have none), named "AROM. " + the French nature (13 tiles at most), ¥20 000, not key items, all in `UsableItems_PartyMenu`. The
  elevator floors moved to `$8E`-`$9B`; free item numbers 61 -> 40.
- **Effect.** The use table sends them to `ItemUseVitamin` (refused in battle, then the party menu); `.useMint` calls `ApplyMint`
  (`natures.asm`) and the vitamin's `.recalculateStatsKeepHP` (the max HP gained, from pending HP EVs, also raises the current HP; fainted stays 0). Text: "La nature de / X est" + "devenue / MODESTE!". Same nature: the vitamins'
  "Ca ne marche pas.", mint kept. **Deviation:** an egg is not refused by the mint code but by the party menu (`PartyMenuChosen` refuses every
  item on an egg, "Cela ne s'utilise pas sur un OEUF."): the check I wrote first in `ApplyMint` could never run and was removed.
- **Two bugs the 21 items exposed.** `UseItem_` doubled the item index in 8 bits (`dec a / add a`): from `$81` on it read the wrong entry
  (the 9th mint, AROM. TIMIDE, printed "CHEN: Allô?..." in the test). And `IsKeyItem_` copied 15 bytes of `KeyItemFlags` (18 needed;
  an `ASSERT` already caught it at build time).
- **One shop of 21 items.** `wItemList` held 14 items. It is `MAX_ITEM_LIST_LENGTH` (24) bytes now, in a `UNION` with the Gym statue names
  (28 bytes), and the 16 bytes it used to take stay as free WRAM. The clerk is a `text_asm` that checks the League and runs the shop with
  `callfar DisplayPokemartDialogue_` (a first version with `homecall` hung: the code of the clerk runs in a switched bank, which `homecall`
  replaces under its own feet). At most 49 are sold at a time (99 x ¥20 000 overflows the price). The two-clerk split of the Mega Stones
  was not needed here.
- **Pre-League line** (three boxes): "Nos AROMATES sont réservés aux CHAMPIONS de la LIGUE POKéMON. Revenez quand vous l'aurez vaincue!"
- **The clerk stands at (9, 3)**, in the open floor: the counter alcove of the two other clerks has room for two.
- **Tests.** `natures/b84_mints.py` (all 21 mints against `nature_tools.stat`, the refusals, status screen, bag, Everstone, link side channel,
  shop before / after the League, purchase); contact sheets in `~/Images/pokemon-gx-tests/mints/`.

### B8.5 as built

- **The table.** `data/trainers/boss_natures.asm` (`BossNatures`, in the `Natures` section, next to the code that reads it): 53 records
  of 8 bytes (class, trainer number as `wTrainerNo`, six natures, unused slots `HARDY`), ended by a 0 class. The `boss_natures` macro
  asserts 1 to 6 natures per record; the species of the party sit in a comment at the end of each line, which the test parses.
  Covered: the three rival classes (the Champion is `RIVAL3`), the eight gym leaders, Giovanni (4 parties), the Elite Four and Lance. The
  rematch teams have their own records because the key is the party, not the Pokémon. Reasoning and the nature chosen per trainer:
  [natures.md](natures.md#boss-natures-b85).
- **The hook.** `WriteNewMonNature` calls `FindBossNature` before `TrainerNatureHash` and falls back to the hash when the party has no
  record, so every other trainer, the generated ones (`RANDOM_TRAINER_NO`) and the mirror match behave as in B7.3. The enemy reads the
  byte through `PickEnemyMonDVsAndNature`, so stats and Mega stats follow with no further change. Cost: one linear scan per trainer
  Pokémon at party creation, never in the battle loop.
- **Giovanni.** He leaves his gym after the first defeat (his object is hidden). `ViridianGymShowGiovanni` (`scripts/ViridianGym.asm`, run
  every frame by the map script) shows him again once `EVENT_BEAT_ELITE_FOUR` and `EVENT_BEAT_VIRIDIAN_GYM_GIOVANNI` are set; it tests the
  toggle flag first because `ShowObject` redraws the sprites. His dialogue calls the new `GiovanniRematch`
  (`engine/events/gym_leader_rematch.asm`), which shares `StartGymLeaderRematch` with `GymLeaderRematch` but passes its own challenge and end
  texts (a retired boss, not a leader who trained). The party is trainer number 4, the strongest of his four records; no badge or TM is
  given again. B10.4 ([plan](johto-engine-plan.md#104-as-built)) then has him say goodbye and leave for good after this fight.
- **Enemy Mega lines.** `MegaEvolveEnemy` prints `MegaLanceText` ("PETER: Voici la vraie puissance des dragons! MEGA-EVOLUTION!") or
  `MegaChampionText` (the rival's taunt) before "réagit à la GEMME SESAME!". The test is `cp LANCE`: `MegaTrainers` lists only Lance's
  Salamence and the Champion's three starters, so anything else is the Champion.
- **Tests.** `natures/b85_boss_natures.py` (table against `parties.asm`, `ReadTrainer` of every record twice, `FindBossNature` found / not
  found, non-boss trainers keep the hash, `wEnemyMonNature` in battle); `post-game-battles/b512_gym_rematch.py` (Giovanni hidden before the
  League and back after it, his own texts, rematch party with NIDOQUEEN first, no badge or TM again); `mega-evolution/b46_mega.py` (Lance's
  line, and a new Champion fight with a Mega Blastoise and his line); `natures/b73_creation.py` and `b73_struct_audit.py` adjusted.

### B8.6 as built

- **What the problem really was.** Byte 7 of a party struct crosses the cable untouched in both directions, so a GX partner already sent its
  real happiness; `_AddEnemyMonToPlayerParty` overwrote it with 70 for every partner, because the struct cannot tell a GX game from a
  Red / Blue / Yellow one (where the byte is a catch rate). The plan listed `engine/movie/evolution.asm`: nothing there needed to change.
- **The flag.** `wLinkGXPartner` (WRAM0, 1 byte, not saved): cleared by `EncodeLinkParty` at the start of every exchange, set to 1 by
  `DecodeLinkParties` when `FindLinkSideChannel` found a valid natures side channel. `_AddEnemyMonToPlayerParty` keeps the received byte
  only when it is 1. No new wire byte, no save or protocol version bump. The flag could not live next to the side channel (the union of
  `wTileMapBackup`, which the trade menus overwrite between exchange and trade), hence one byte of WRAM0 outside the union: the first byte of the 16 reserved ones B8.4 left in place of the old `wItemList`
  (`$CF7B`, fixed WRAM0; it first sat in "Clock State" at `$DEFC`, in the switchable CGB bank, and was moved by the review). No other
  address moved (`.sym` compared before and after).
- **Deviation from Crystal.** Crystal resets every non-egg Pokémon received in a trade to 70, Gen 2 to Gen 2 included
  (`AddTempmonToParty`, pokecrystal `engine/pokemon/move_mon.asm`, called by `engine/link/link.asm`); the plan's premise "as Crystal does"
  was wrong. Keeping the value between two GX 8.0+ games is a deliberate GX choice, approved by the user; an egg keeping its counter is
  Crystal's behaviour. 7.0 receiving from 8.0 still resets to 70 (old code); 8.0 keeping what a 7.0 sends is correct (byte 7 has been
  the happiness since Batch 5 and 7.0 sends a valid v4 channel).
- **Fallbacks.** A Red / Blue / Yellow partner, a GX build older than 7.0 (no side channel) and a channel damaged in transit all give 70, as
  before.
- **Deviation, a fix found on the way.** An egg keeps its hatch counter through the trade (resetting it to 70 would add about 70 cycles), and
  `_AddEnemyMonToPlayerParty` now skips the Pokédex marks for it, and for any glitch species past the egg (it would index past
  `PokedexOrder`): an egg has no number, and `dec a` on 0 flagged bit 255, outside `wPokedexOwned`. The Cable Club refuses parties with
  an egg, so this only matters for a modified partner.
- **Tests.** `happiness/h8_link_trade.py` (flag 0 gives 70 for any byte; flag 1 keeps 213 / 0 / 255 and an egg's counter; no Pokédex mark for
  an egg) and `natures/b76_link_trade.py` (scripted partner: GX keeps 213 with the flag at 1, Red and a damaged channel give 70 with the flag
  at 0, with the flag preset to the opposite value so that a stale one is proved overwritten); `h8` compares the whole 25-byte Pokédex arrays
  and the bytes after them. Design notes: [natures.md](natures.md#happiness-in-a-trade-b86), [happiness.md](happiness.md).

### Review fixes (B8.5 / B8.6)

- **TM before the rematch (all 8 gyms, a bug older than B8.5).** Every leader text tested `EVENT_BEAT_ELITE_FOUR` before
  `EVENT_GOT_TMxx`, so a TM refused for a full bag was lost for good once the League was beaten. The TM test now comes first; the rematch is
  tested only for a leader whose TM was received. `post-game-battles/b512_gym_rematch.py` covers all 8: beaten, TM missing, League beaten, the
  first talk gives the TM and starts no battle, the second starts the rematch.
- **Mega lines.** `MegaEvolveEnemy` picks the line per trainer class (Lance, the Champion's `RIVAL3`); another class says nothing instead of the
  Champion's taunt.
- **French.** Giovanni: "Retiré, mais pas fini! Mes POKéMON se sont endurcis." (he was beaten, so "vaincu" was false); the Champion's Mega line no
  longer splits "MEGA-EVOLUTION" over two lines.

### B8.7 as built

The scene is documented in [evolution.md](evolution.md) (phases, silhouettes, atomic swap, cancel, timing, memory, tests); only what
differs from the plan is listed here.

- **Scope grew to the hatching scene.** The plan only named the evolution. The night screen is one routine set,
  `engine/gfx/night_screen.asm` (`Night*`: palette, fades, sparkles on a spiral), used by `engine/movie/evolution.asm` and
  `engine/pokemon/hatch.asm`. The three files share the ROMX section `"Evolution Movie"` (`$0f29` = 3 881 bytes in all), so no bank switch
  happens in the per-frame path. The egg keeps its own colours on a night sky, its text box on palette slot 1.
- **Three iterations.** (1) `1f41a138`: night palette (colour 0 blue, colours 1-3 white), sparkles, flash, fade-in to the real (shiny) colours.
  (2) `ee5d3c07`: colour 0 is also the light inside a picture, so the first silhouettes read as outlines; a run-time flood fill from outside
  on the decompressed tile data makes every pixel that is not outside white (`Evolution_Silhouette`, work map in WRAM bank 4,
  `W4_SilhouetteMap`, about 3 frames of CPU per picture). (3) `13e0e3ad`: swapping silhouettes by rewriting `wTileMap` caused a 2-frame
  wipe, because the window redraws a third of the screen a frame. Both silhouettes now have a full screen in VRAM (`$9800` / `$9C00`) and
  one write flips LCDC bit 6, done by `GbcVBlankHook` (`color/vblank.asm`) when `W2_FlipWindowMap` is set. The write cannot come from the
  scene code, which resumes at scanline 4 and tears; waiting for LY 144 cost a whole frame per swap.
- **Timing guarantee.** "No longer than today's" holds: a Pidgey evolved with a Rare Candy takes 476 frames against 485 in 7.0 (7
  back-and-forth rounds instead of 8, first wait `EVO_FIRST_WAIT` = 14 frames); other species are 5 to 13 frames shorter.
  `evolution/b87f_evolutions.py` compares each with its 7.0 figure. B still cancels, unless a stone forced the evolution.
- **Cost.** 1 078 bytes of ROMX for the two scenes, the silhouettes and the swap; ROM0 and WRAM0 unchanged: five bytes (`wEvoFrame`,
  `wEvoRings`, `wEvoSparkleOut`, `wEvoCenterX`, `wEvoCenterY`) in the existing `wBuffer` union, `W2_FlipWindowMap` in WRAM bank 2, the
  silhouette map in WRAM bank 4 (otherwise unused).
- **Tests** (`tools/gx/tests/evolution/`): `b87_evolution_screen.py` (frame-by-frame palette RAM, OAM and screen for five kinds of
  evolution, cancel paths, 3 sprite styles x 3 palette styles, duration against 7.0, contact sheet), `b87b_evolution_video.py`,
  `b87c_hatch_screen.py` (normal and shiny hatching), `b87d_hatch_video.py`, `b87e_silhouettes.py` (20 species x 3 styles against a Python
  breadth-first fill), `b87f_evolutions.py` (17 complete evolutions, no frame mixes the two silhouettes). `breeding/b67_hatch_*` still run.
  `GX_MEDIA_CLEAN=1` (`794c83f8`) records caption-free clips for the release page; `f87701e0` made the hatch tests independent of where
  NPCs walk, after the merge shifted frame timing.
- **Final review fixes (RB1, RB2).** The fill's seeds moved from the CPU stack to a 127-entry software stack in WRAM bank 4, with a
  rescan when a seed is dropped: an interrupt ran its handler on bank 1 with the fill's deep SP and overwrote the box's nicknames. The
  evolution started on the map left `$9800` (the overworld's BG map, borrowed for the swap) garbled: `EvolveMon` now saves its 18 rows,
  tile ids and attributes, to WRAM bank 5 during the first cry and writes them back during the last one, on every path. Durations are
  unchanged (17 species: same frame counts, Pichu +1, all under 7.0); the section grew by 242 bytes and the linker moved it out of bank
  `$10`. Details in [evolution.md](evolution.md#why-it-is-built-this-way).

### Link compatibility with 7.0 (final review I1, M1, M2)

- **Problem.** Hidden Power (`$C0`) is unknown to 7.0, and 7.0 and 8.0 sent the same v4 side channel, so 8.0 could not tell its
  partner's version: a Hidden Power Pokémon traded to 7.0 breaks it, a 7.0 vs 8.0 battle desyncs with Hidden Power and, once in
  about 253 Metronome uses, without it.
- **Fix.** 8.0 appends a 6-byte extension block after the v4 channel (7.0 never reads past the channel, checked in its code and by
  running the 7.0 build on 8.0's list); `wLinkSharedLastMove` = the last move both builds know. Against a partner without the block
  (7.0, older GX, Red / Blue / Yellow) the Trade Center refuses a Pokémon that knows Hidden Power, the Colosseum does not start if one is
  in the party, and Metronome rerolls `$C0` exactly as 7.0 does. Two 8.0 games: unchanged. Design:
  [natures.md](natures.md#extension-block-80), [hidden-power.md](hidden-power.md#link-cable).
- **Reuse of the vanilla rule.** GX never filtered its own moves or species for a Red / Blue / Yellow partner (the Cable Club only refuses
  eggs, before connecting). That stays: the bound for any partner without the block is `$BF`, so only moves added since 8.0 are refused.
- **Budgets.** Bank 1 had almost no room left: the Cable Club only calls `CheckLinkTradeMon` / `CheckLinkBattleParty`; the checks, the
  texts and their box live in the `Natures` bank. Battle Core: 15 bytes (Metronome). WRAM0: 1 of the 15 reserved bytes
  (`wLinkSharedLastMove`, 14 left).
- **Save written by 7.0 (M2).** `save-compat/fixtures/v4_gx70.sav` (+ `.rtc`, `.json`, `make_v4_70_save.py --regenerate`, which
  builds the `gx-7.0` tag outside the repo) is the v3 fixture saved by the 7.0 release ROM; `save-compat/b8_v4_70_load.py` loads it
  with the current ROM: nothing written at load, party, box, player, bag, Day Care identical to 7.0's, save and reload.
- **Tests.** `natures/b76_link_unit.py` (G), `natures/b76_link_trade.py` (8.0, 7.0-style and Red partners, Hidden Power refusals, the
  7.0 build decoding 8.0's list), `natures/b76_link_battle.py` (Colosseum refusal), `type-chart/b83c_metronome_link.py` (against the 7.0
  build). The 7.0 parts build `gx-7.0` once in `$GX_WORKDIR/old-gx-7.0` (or use `$GX_REF70_DIR`) and are skipped if it cannot be had.

**Compatibilité (texte des notes de version)**

- Deux jeux en 8.0 sont entièrement compatibles par câble : échanges et combats, PUISS. CACHEE comprise.
- Avec un jeu en 7.0 : un POKéMON qui connaît PUISS. CACHEE ne peut être ni échangé (le jeu refuse au moment du choix) ni emmené au
  COLISEE (le combat est annulé ; côté 7.0, il faut éteindre la console). Les autres POKéMON s'échangent et combattent comme avant.
  Pour tout utiliser, mettez les deux jeux en 8.0.
- Une sauvegarde 8.0 ne doit pas être rechargée dans la 7.0 dès qu'elle contient un aromate (AROM. ...) ou un POKéMON qui connaît PUISS. CACHEE :
  la 7.0 ne les connaît pas. Gardez une copie du fichier .sav avant de passer en 8.0.

### Budgets as built

Measured on `9829eb52` (B8.1 to B8.7 merged, B8.8 not started): `make -j16`, `python3 tools/gx/bank_space.py`, totals of `pokered.map`.

| Resource | Before (7.0) | As built | Note |
|----------|--------------|----------|------|
| ROM0 | 344 free | **376 free** | B8.1 to B8.7 add no ROM0 code; the 32 bytes come from the B8.3/B8.4 review fixes (the sale halves the unit price in a ROMX helper) and the B8.2 review (`wMovesString`) |
| Battle Core `$0F` | 35 free | **254 free** | B8.1 reached 262; Hidden Power's `HiddenPowerMarkType` took 8 |
| WRAM0 | 4 free | **4 free**, plus **15 reserved** | the linker's figure (re-measured after the review fix). The 16 bytes of the old `wItemList` stay as `ds 16 ; free`, which the linker counts as used; `wLinkGXPartner` (B8.6) is the first of them (`$CF7B`), the other 15 are `ds 15 ; free (GX)` that nothing can take without moving later addresses. The plan's "20" was wrong: the gain is reserved bytes, not free room |
| SRAM | unchanged | unchanged (25 391 used, 7 377 free) | save stays v4 |
| Floating ROMX | about 986 KB free | **983 701 bytes free** (9 240 in banks `$01`-`$3f`, 974 461 in `$40`-`$7f`) | the plan estimated -5 KB; the 986 KB start value is the plan's, not re-measured |
| Free item numbers | 61 | 40 | the 21 mints |
| Free move numbers | 26 | 25 | Hidden Power |
| Tight pinned banks | - | `$19` 32 B, `$1a` 1 B, `$1b` 0 B, `$31` 0 B | no Batch 8 code lives there; `bank_space.py` prints them as warnings |

`make check`: 1 764 files, 0 too wide, 30 known (baseline).
