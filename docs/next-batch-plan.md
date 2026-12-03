# Next batch — detailed plan

Status: **validated by the user on 2026-10-14 — implementation in progress** (see the
"Done" column of the final roadmap). Follows the GX expansion
([gx-expansion-progress.md](gx-expansion-progress.md)). Each step is independent, ends
with a build of both ROMs and a PyBoy check (harness: scratchpad copy of the ROM,
screenshots in `~/Images/pokemon-gx-tests/`), and is committed on its own.

| Step | Topic | Effort | Risk |
|------|-------|--------|------|
| A | Trainer parties use the GX species — done 2026-10-14; **A2 rework planned**: League first-time teams back to Gen 1, GX species moved to new League rematch teams | S | none (data) |
| A2 | Elite Four / Champion rematch teams — **done 2026-10-14** (tested through the 5 rooms, first run and rematch) | S | low (map scripts) |
| D | Flash prompt in dark caves — **done 2026-10-14** (tested in Rock Tunnel 1F) | S | low |
| B | Physical / special split per move — **done 2026-10-14** with 12, see [battle-rules.md](battle-rules.md) | M | medium (battle engine) |
| C | Move Tutor for the GX moves — **done 2026-10-14** with G4 (Reminder + Deleter), see [move-tutor.md](move-tutor.md) | M | medium (new NPC + menu) |
| E | Gen 3 party icons | S | none (gfx) |
| F+ | New ideas (see last section) | — | — |

Implementation order: see **Final roadmap** at the end of this file.

---

## A. Trainer parties

**Goal:** the new species appear in battles, not only in the wild.

**Format** ([data/trainers/parties.asm](../data/trainers/parties.asm)): `db level, MON, MON, 0`
or `db $FF, level, MON, level, MON, …, 0`. Movesets come from the learnsets
(`WriteMonMoves`), so trainers get the GX moves for free.

**Rules**
- Keep each team size and level curve; replace at most 1-2 members per team.
- A species only appears once it is obtainable at that point of the game
  (evolution level ≤ trainer level, stones sold from Celadon).
- Gym rematches (the hack already has post-League teams) and the Elite Four get the
  strongest additions; early trainers get babies (Pichu, Cleffa, Igglybuff…).

**Proposed changes**

| Trainer | Team | Change |
|---------|------|--------|
| Lorelei | E4 | Slowbro → Slowking, Dewgong → Glaceon |
| Bruno | E4 | Onix (53) → Steelix, Hitmonlee → Hitmontop |
| Agatha | E4 | Golbat → Crobat |
| Lance | E4 | one Dragonair → Kingdra, the other → Salamence |
| Rival 3 | Champion | Rhydon → Rhyperior, Alakazam stays, Pidgeot stays |
| Giovanni (gym / rematch) | | Rhydon → Rhyperior (rematch), Dugtrio → Tyranitar (rematch) |
| Brock rematch | | Golem → Aggron, Rhydon → Rhyperior |
| Misty rematch | | Seadra → Kingdra, Vaporeon → Politoed |
| Lt. Surge rematch | | Electabuzz → Electivire, Magneton → Magnezone |
| Erika rematch | | Tangela → Tangrowth, Vileplume → Bellossom, Scyther → Leafeon |
| Koga rematch | | Venomoth → Crobat |
| Blaine rematch | | Magmar → Magmortar (the rest unchanged) |
| Sabrina rematch | | Kadabra → Espeon, Mr. Mime stays, Slowbro → Slowking |
| Juggler / Psychic / Black Belt / Tamer classes | mid-game | a few Hitmontop, Mime Jr., Munchlax, Smoochum, Elekid, Magby at matching levels |
| Cooltrainers (Victory Road) | | Larvitar/Pupitar, Lairon, Shelgon |

Validated and applied (2026-10-14); the League part is reworked by A2.

**Steps:** edit `parties.asm` → build → PyBoy: start each rematch with `wCurOpponent` =
`OPP_*` and `wTrainerNo` set, check the enemy species list. **Doc:** a table in
`docs/new-pokemon.md` ("Trainers").

---

## A2. Elite Four and Champion rematches (user request 2026-10-14)

**Goal:** the first League run keeps the Gen 1 teams; the GX species of the League
appear in a **rematch**, like the gym leaders already have after the League.

**Changes**
1. Restore the first-time teams of Lorelei, Bruno, Agatha, Lance and the Champion
   (rival, 3 variants) to their Gen 1 versions (`git show cf31fc42:data/trainers/parties.asm`).
   Gym leader rematches keep their GX changes (already post-League).
2. Add a 2nd party to `LoreleiData`, `BrunoData`, `AgathaData`, `LanceData` and 3 more
   variants to `Rival3Data` (one per starter), levels 76-85 to match the gym rematches
   (64-84).
3. Select it: the gyms use `RematchTeam` (home/trainers2.asm: `wTrainerNo += 1` when
   `EVENT_BEAT_ELITE_FOUR` is set). The League rooms start their battle through trainer
   headers, so call `RematchTeam` in each room's "start battle" script step
   (`scripts/LoreleisRoom.asm`, `BrunosRoom`, `AgathasRoom`, `LancesRoom`). The Champion sets
   `wTrainerNo` from the starter (`scripts/ChampionsRoom.asm`): add 3 when the event is set.
4. Check when `EVENT_BEAT_ELITE_FOUR` is set (Hall of Fame) so the first run never gets
   the rematch teams.

**Proposed rematch teams**

| Trainer | Team (level) |
|---------|--------------|
| Lorelei | Glaceon 76, Cloyster 76, Slowking 77, Jynx 78, Dewgong 78, Lapras 80 |
| Bruno | Hitmontop 76, Steelix 77, Hitmonlee 77, Hitmonchan 78, Annihilape 79, Machamp 80 |
| Agatha | Crobat 77, Arbok 77, Haunter 78, Gengar 79, Gengar 81 |
| Lance | Kingdra 78, Gyarados 78, Salamence 79, Aerodactyl 80, Charizard 80, Dragonite 82 |
| Champion (Squirtle rival) | Pidgeot 80, Alakazam 80, Rhyperior 81, Arcanine 81, Scizor 82, Blastoise 85 |
| Champion (Bulbasaur rival) | Pidgeot 80, Alakazam 80, Rhyperior 81, Gyarados 81, Magmortar 82, Venusaur 85 |
| Champion (Charmander rival) | Pidgeot 80, Alakazam 80, Rhyperior 81, Exeggutor 81, Kingdra 82, Charizard 85 |

**Test:** debug sets `EVENT_BEAT_ELITE_FOUR`: start each League battle with
`wCurOpponent`/`wTrainerNo` and through the room script; first-run check on a save
without the event.

---

## D. Flash prompt

**Goal:** like CUT/SURF/STRENGTH on A, offer FLASH when entering a dark cave.

**Facts:** only Rock Tunnel is dark: `home/overworld.asm` sets `wMapPalOffset = 6` when
warping into `ROCK_TUNNEL_1F`. Map scripts run every frame
([scripts/RockTunnel1F.asm](../scripts/RockTunnel1F.asm), `RockTunnel1F_Script`).

**Design**
- In `RockTunnel1F_Script` and `RockTunnelB1F_Script` (both dark): if `wMapPalOffset != 0`,
  BOULDERBADGE owned and `FindPartyMonWithMove FLASH` (from
  [field_move_prompt.asm](../engine/overworld/field_move_prompt.asm)) succeeds, show
  "It's dark. Want X to use FLASH?" once per entry.
- "Once per entry": reuse `BIT_CUR_MAP_LOADED_1` of `wCurrentMapScriptFlags` (set on map
  load) — check it and reset it.
- YES: same code as the party menu `.flash` (`xor a; ld [wMapPalOffset], a` + text) then
  `GBPalWhiteOutWithDelay3` / reload palette.

**Test:** dungeon-warp is not available for Rock Tunnel → fly to Lavender, walk north
on Route 10 to the entrance (`walk_to`), check `wMapPalOffset` after YES.

---

## B. Physical / special split per move

**Goal:** Gen 4+ rule: each move is physical, special or status regardless of its type.

**Design (no WRAM, no move struct change)**
- New ROM table `MoveCategories`: 1 byte per move id (189 bytes) or a bit array (24 bytes),
  generated from PokeAPI `moves.csv` `damage_class_id` (2 = physical, 3 = special) by
  `tools/gx/update_moves.py` → `data/moves/categories.asm`.
- In `GetDamageVarsForPlayerAttack` and `GetDamageVarsForEnemyAttack`
  ([core.asm](../engine/battle/core.asm), the two `cp SPECIAL`), replace the type test by
  `call IsSpecialMove` (reads `wPlayerMoveNum` / `wEnemyMoveNum`) **when the split option
  is on**; with the option off keep the Gen 1 type test.
- Option: driven by the "Modern rules" option (idea 12): one switch for the special split,
  the move split and the rule fixes; no extra WRAM bit.
- Counter (`HandleCounterMove`) keeps the Gen 1 rule (Normal/Fighting) unless the option
  is on, then "physical moves".
- Trainer AI type checks (`trainer_ai.asm`) only care about effects: no change.
- Battle core bank: ~40 bytes more; there is room since the intro slide moved out.

**Test:** with the option ON, Dark Pulse must use Sp. Atk vs Sp. Def and Fire Punch
Attack vs Defense (compare damage with both options, as done for the special split).
**Doc:** extend `docs/special-split.md`.

---

## C. Move Tutor

**Goal:** the 24 GX moves can be taught to compatible species for money.

**Place:** Saffron City, **Mr. Psychic's house** (`MrPsychicsHouse`, 1 NPC today):
add a "MOVE TUTOR" NPC (sprite `SPRITE_GENTLEMAN` or `SPRITE_SUPER_NERD`, already
loadable indoors). Available after the Silph Co. events like the city itself.

**Compatibility data**
- `TutorCompatibility`: for each GX move, a 25-byte bit array over the 193 Pokédex
  numbers (24 × 25 = 600 bytes, new section), generated by a new
  `tools/gx/gen_tutor.py`: a species is compatible if it can learn the move by any
  method in any game (PokeAPI `pokemon_moves.csv`), same rule as the TM flags.

**Flow** (reuse the TM code path as much as possible)
1. NPC text → `text_asm` → list menu of the tutor moves with prices (reuse the
   `PRICEDITEMLISTMENU` list engine with a custom list, or a simple 2-page text menu
   if the list engine can't print move names → spike first, 1 h).
2. Confirm price (YES/NO), check money (`HasEnoughMoney`).
3. `DisplayPartyMenu` in `TMHM_PARTY_MENU` mode: it prints ABLE / NOT ABLE through
   `CanLearnTM`.
4. Extend `CanLearnTM` ([engine/items/tms.asm](../engine/items/tms.asm)): if
   `[wMoveNum] >= CRUNCH` (GX moves), test `TutorCompatibility` instead of the TM bits.
   The menu then works unchanged.
5. `CheckIfMoveIsKnown`, `predef LearnMove`, take the money (`SubtractAmountOfMoney`).

**Prices:** by power tier, e.g. 1500 ¥ (≤ 60), 3000 ¥ (≤ 85), 5000 ¥ (> 85 or Outrage).

**Test:** teach Moonblast to Clefable (ABLE) and refuse it to Onix (NOT ABLE); money
decreases; move appears in the moveset.
**Doc:** `docs/new-pokemon.md` ("Move Tutor").

---

## E. Gen 3 party icons

**Search result (2026-10-14):** no GSC-style icon set exists for the Gen 3 species.
Available sources are the GBA 32×32 icons (FRLG/RSE, [Bulbagarden archives][bulba]),
Gen 3/4/5-style packs for Gen 6+ only, and HOME 128×128 renders.

**Plan**
1. Generate 3 candidates per species with `tools/gx/convert_icons.py`: GBA icon
   (current), Gen 4 DS icon (cleaner outlines), and a 4-color reduction of the HOME
   render; preview sheet `icons_gen3_candidates.png`.
2. User picks one per species; I then retouch by hand (pixel edits in the PNG with a
   small script or an editor) to fix outlines, eyes and silhouette at 16×16, keeping
   the Polished Crystal style (1-px black outline, 2 shades).
3. Optional: ask on PokéCommunity / Polished Crystal Discord if someone has these icons.

[bulba]: https://archives.bulbagarden.net/wiki/Category:Generation_III_menu_sprites

---

## F+. Ideas — selection (2026-10-14)

The user kept **1, 2, 3, 4, 7, 8, 9, 11, 12** and dropped 5 (Alpha Pokémon),
6 (field moves without HMs) and 10 (Mega Evolution).

### Kept

| # | Idea | Effort | Design notes |
|---|------|--------|--------------|
| 11 | **Modern type chart audit** — **done 2026-10-14**, see [type-chart.md](type-chart.md) | S | diff `data/types/type_matchups.asm` against the Gen 6+ chart (Steel no longer resists Ghost/Dark, Ghost hits Psychic 2×, Bug vs Poison 1×, Ice vs Fire 0.5×…); generate it from PokeAPI `type_efficacy.csv` for the 18 types |
| 12 | **"Modern rules" option** grouping the battle-rule changes — **done 2026-10-14** ([battle-rules.md](battle-rules.md)) | S | page 3 row "BATTLE RULES: GEN 1 / MODERN" replaces SPECIAL SPLIT (same bit 4, inverted meaning kept: 0 = modern). Covers: special split, move split (B), and the fixes of the next table |
| 2 | **Reusable TMs** — **done 2026-10-14** ([quality-of-life.md](quality-of-life.md)) | S | `ItemUseTMHM`: don't call `RemoveItemFromInventory` for TMs (HMs already stay); TM prices ×2 in `data/items/tm_prices.asm`; marts list TMs once |
| 8 | **"Use another Repel?"** — **done 2026-10-14** | S | `DisplayRepelWoreOffText` (home/text_script.asm): if the bag still has the same repel, YES/NO → reuse `ItemUseRepel` logic (set `wRepelRemainingSteps`) |
| 9 | **Catch experience** — **done 2026-10-14** | S | after a successful capture (`ItemUseBall` end), run the same exp routine as a KO (`GainExperience` with the caught mon as defeated enemy) |
| 7 | **Box Link** — **done 2026-10-14** | S | new key item "BOX LINK" (from Bill after the S.S. Anne ticket) opening `BillsPC_` from the bag; or a START-menu entry if room |
| 3 | **Exp. Share for the whole party** (option) — **done 2026-10-14** (quality-of-life.md) | S-M | option row on page 2 or 3; when ON, every non-fainted party mon gets 50 % (Gen 6+: 100 % active / 50 % others) by reusing the Exp. All split in `engine/battle/experience.asm` |
| 4 | **Move info in battle** — **done 2026-10-14** (category letter + effectiveness marks; type/power/accuracy were already shown) | M | in the move menu, the bottom-right box already shows TYPE / PP: add power, accuracy and a category letter (P/S/–); "super effective" arrow next to the move name computed with the type chart and the enemy types |
| 1 | **Shiny Pokémon** — **done 2026-10-14** ([shiny.md](shiny.md); status-screen star added in batch 3 with a new font glyph) | M | Gen 2 DV rule (Def/Spd/Spc = 10, Atk ∈ {2,3,6,7,10,11,14,15}); shiny colors from pokecrystal / Polished Crystal `shiny.pal` in a 2nd palette table (RGB pairs, not PAL IDs, so no ID limit); sparkle animation on send-out; star on the status screen |

### Rules bundled in "Modern rules" (12) — validated

| Rule | Gen 1 | Modern | Effort |
|------|-------|--------|--------|
| Critical hits | Speed-based (up to 25 %), Focus Energy bug divides by 4 | 1/24, Focus Energy ×2 stages | S |
| 1/256 miss | 100 % moves can miss | never miss | S |
| Sleep | 1-7 turns, can't attack on wake-up turn | 1-3 turns, acts on wake-up | S |
| Freeze | permanent until hit by Fire | 20 % thaw per turn | S |
| Paralysis | speed ×0.25 | speed ×0.5 (25 % full paralysis kept) | S |
| Burn / poison damage | 1/16 | burn 1/16, poison 1/8 | S |
| Catch formula | Gen 1 (status adds a flat bonus) | Gen 3+ (status ×1.5 / ×2.5, HP ratio) | M |

### Extra proposals (validated 2026-10-14; 13 and 14 = G4, 16 = G6)

| # | Idea | Effort | Why |
|---|------|--------|-----|
| 13 | **Move Relearner** next to the Move Tutor (Saffron) | S-M | re-teach level-up moves skipped or forgotten; reuses the tutor menu |
| 14 | **Move Deleter** (forget HMs) | S | Gen 1 cannot forget HMs; same house |
| 16 | **Pokédex: show evolution method / where to find it** on the data page (2nd page) — evolution method **done** with G6 | M | the GX evolutions use new items; players need the info in game |
| 17 | **In-game GX guide NPC** — **done 2026-10-14** ([gx-guide.md](gx-guide.md)) (Celadon Dept. Store 4F) explaining the new items | S | discoverability without the docs |

## G. Community-inspired features (validated 2026-10-14)

Sources: [Shin Pokémon Red/Blue](https://github.com/jojobear13/shinpokered) (closest
pokered fork: bug fixes, trainer AI, QoL), [Polished Crystal](https://github.com/Rangi42/polishedcrystal)
(modernized Crystal), [Pokémon Yellow Legacy](https://github.com/cRz-Shadows/Pokemon_Yellow_Legacy).
Already done or declined here: running shoes, quick HM use, quick bike, per-move split,
Alpha, Mega, toggle run. "Value" = what it adds to *this* fork (Gen 1 brought up to date,
193 species, GBC look).

| # | Idea | Seen in | Value | Effort | Design notes |
|---|------|---------|-------|--------|--------------|
| G1 | **Complete the 193 Pokédex alone** — **done 2026-10-14**: only the 2nd fossil was missing, see [pokedex-completion.md](pokedex-completion.md);: Blue/Yellow exclusives in the wild, one-of-two gifts (fossils, Hitmonlee/Hitmonchan, starters, Eevee) buyable after the League | Shin (post-game vendor), Yellow Legacy | high — the Diploma needs 192 species and there is no trade partner on an emulator | M | audit script from PokeAPI + the wild tables; a "collector" vendor in Celadon after `EVENT_BEAT_ELITE_FOUR` |
| G2 | **Difficulty setting at New Game** — **done 2026-10-14**, see [difficulty.md](difficulty.md);: NORMAL / HARD (trainers +levels, AI switching, SET battle style, no items in battle) + optional **level cap** by badge | PC (new game setup), Shin (hard mode) | high | M | new-game menu page before Oak; stored in a free `wOptions2`-like byte in SRAM (WRAM is full: store in the save block padding) |
| G3 | **Smarter trainer AI** — **done 2026-10-14**, see [trainer-ai.md](trainer-ai.md);: type-aware move choice, no status on statused targets, switch out of bad matchups | Shin | high (makes rematches and the GX movesets matter) | M-L | extend `engine/battle/trainer_ai.asm` layers; reuse the type chart (step 11) |
| G4 | **Move Relearner + Move Deleter** (= proposals 13 / 14) in the Move Tutor house | Shin (Saffron), PC | high with the tutor | S-M | shares the tutor list menu; relearner reads the learnset up to the current level |
| G5 | **PC storage QoL** — **done 2026-10-14** (no question, deposit/withdraw several; the save stays, see quality-of-life.md): change box without saving, deposit / withdraw several | PC (storage redesign) | high (Gen 1's save-to-switch-box is the #1 annoyance) | M | keep box data in SRAM banks, swap on box change without the save prompt |
| G6 | **HGSS-style Pokédex page** — **done 2026-10-14** (base stats + evolutions, [pokedex-pages.md](pokedex-pages.md); AREA: super rod spots added, gifts not shown);: base stats, evolution method, area for every method (grass / water / fishing / gift) (= proposal 16) | PC | high for 41 new species and new items | M | 3rd Pokédex page; data generated with the GX tools |
| G7 | **Color correction option** — **not done, to decide**: emulators (mGBA, SameBoy, the Retroid's) already offer GBC color correction, so an in-ROM curve would correct twice; it would also cost ~6000 cycles per palette change in the pre-VBlank palette build; for backlit screens (GBC colors are too saturated on emulator / Retroid) | Shin | medium-high (fits the palette options already done) | S-M | option row: apply a CGB→sRGB curve when writing palettes (`LoadSGBPaletteInto`) |
| G8 | **Post-game trainers** — **done 2026-10-14** ([post-game-battles.md](post-game-battles.md));: random-trainer generator NPC (GX species, scaled levels) and mirror match | Shin (underground paths) | high replay value after the League rematches | M | reuse trainer party loading with a generated party buffer |
| G9 | **Daycare upgrades** — **done 2026-10-14** ([daycare.md](daycare.md)): exp scaled to badges, evolve + learn missed moves on retrieval, choose moves to forget | Shin | medium | S-M | `engine/events/daycare` / retrieval script |
| G10 | **DV / stat-exp viewer** — **done 2026-10-14** ([status-screen.md](status-screen.md)) on the status screen (SELECT toggles a panel) | Shin | medium (with Sp. Def now shown) | S | 2nd status page or overlay |
| G11 | **Owned indicator in wild battles** — already in the pokered-gbc base (Poké Ball icon next to the enemy name) | Gen 3+, Shin (owned check) | medium | S | HUD tile + `wPokedexOwned` test |
| G12 | **TM item names show the move** — **done 2026-10-14** (second row in the bag) (e.g. "TM24 TBOLT") | Shin | medium | S | `GetMachineName` |
| G13 | **Low HP alarm stops after 3 beeps** — **done 2026-10-14** | Shin | medium (comfort) | S | low-health alarm counter |
| G14 | **Fishing tables with the GX water species** — **done 2026-10-14** (see new-pokemon.md, Fishing); (Horsea/Kingdra line, Politoed line) | Shin (expanded rod lists) | medium | S | `data/wild/` super rod / good rod tables |
| G15 | **Running speed on Surf** — **done 2026-10-14** (B while surfing) | Shin | low-medium | S | `DoBikeSpeedup`: allow the surf state |
| G16 | **60 fps overworld** | PC, Shin (experimental) | medium | L, risky | long-term only |

---

## Final roadmap (validated 2026-10-14)

Everything above is validated. Declined: 5 (Alpha), 6 (field moves without HMs),
10 (Mega Evolution), 15 (toggle run). Done: A, D.

| Phase | Steps | Notes |
|-------|-------|-------|
| 1. Content | **A2** League rematches → **C + G4** Move Tutor, Relearner, Deleter (Saffron) → **E** Gen 3 icons → **G1** complete Pokédex alone → **G14** fishing tables | A2 restores the first-run League teams first |
| 2. Battle rules | **11** type chart Gen 6+ → **12 + B** "BATTLE RULES: GEN 1 / MODERN" option (special split, per-move split, crits, 1/256 miss, sleep, freeze, paralysis, poison, catch formula) → **G3** trainer AI → **G2** difficulty / level cap | 12 replaces the SPECIAL SPLIT row (same bit) |
| 3. Quality of life | **2** reusable TMs → **8** Repel prompt → **9** catch exp → **G5** PC boxes without saving → **G13** low HP alarm → **G12** TM names → **G11** owned icon → **G15** run on Surf → **7** Box Link | small, independent |
| 4. Bigger features | **3** party Exp. Share option → **4** move info in battle → **G6** HGSS Pokédex (+16) → **1** shiny Pokémon + **G7** color correction → **G8** post-game random trainers → **G9** daycare → **G10** DV viewer → **17** guide NPC | 1 and G7 share the palette work |
| 5. Long-term | **G16** 60 fps overworld | risky, only if everything else is done |

Working rules for every step: build both ROMs, PyBoy test on a scratchpad copy of the
ROM (never next to the repo ROM), screenshots in `~/Images/pokemon-gx-tests/`, update the
matching doc in `docs/`, one commit per step on a feature branch.

---

## Batch 3 (validated 2026-10-14)

The user accepted the proposals given at the end of the roadmap ("vas-y avec ta
recommandation"), including two ideas declined in the first selection (5 Alpha
Pokémon, 6 field moves without HMs), picked **C** (Gen 8 icons) for E, and asked
for three changes: the Box Link as a START menu entry instead of an item, the TM
move shown under the list with its type / power / accuracy, and the test scripts
and screenshots sorted by feature. Everything must be pixel perfect.

| # | Step | Design |
|---|------|--------|
| T | **Tests by feature** — **done 2026-10-14** | `tools/gx/tests/<feature>/` (folder names = the `docs/` page of the feature); the harness writes PNG / MP4 to `~/Images/pokemon-gx-tests/<feature>/` (folder of the running script). Existing screenshots sorted the same way; files no current test produces go to `<feature>/archive/` |
| 7b | **PC BOX in the START menu** — **done 2026-10-14** | entry "PC BOX" under POKéMON once Bill has linked his PC (`EVENT_GOT_BOX_LINK`), hidden in Cable Club rooms; opens Bill's PC over the map (not over the START menu) and returns to the START menu. The `BOX_LINK` item is removed (its ID is reused by the Shiny Charm) |
| G12b | **Move info box under lists** — **done 2026-10-14** ([move-info-box.md](move-info-box.md)) | in item lists (bag, PC, marts) on a TM / HM, and in move lists (tutor, reminder): a text box under the list (rows 12-17, drawn like the mart's) with the move name, TYPE, PWR / ACC and PP / category. The TM entry no longer shows the move on its 2nd row. Tiles under the box are saved in WRAM bank 3 and restored when the cursor leaves a machine or the list closes |
| E | **Hoenn icons (C)** — **done 2026-10-14** | Gen 8 box icons reduced by hand to 16x16 (`tools/gx/hoenn_icons.py` holds the grids) |
| 6 | **Field moves without teaching HMs** — **done 2026-10-14** | a party mon that *can learn* an HM the player owns can use it in the field (party menu list, A-button prompts, Flash prompt) like Polished Crystal / Let's Go; badges still required |
| 5 | **Alpha Pokémon** — **done 2026-10-14** ([alpha-pokemon.md](alpha-pokemon.md)) | ~1 % of random wild encounters: level +5, all DVs 15, "An ALPHA X appeared!", deeper cry, EXP ×1.5. Alpha = wild mon with DVs $FFFF, nothing new saved |
| G17 | **Shiny Charm** — **done 2026-10-14** ([shiny.md](shiny.md#shiny-charm-batch-3)) | key item from the Game Designer (Celadon Mansion) with the Diploma: wild DVs are re-rolled twice when not shiny (3 / 8192) |
| Q1 | **Text width linter** — **done 2026-10-14** ([tooling.md](tooling.md)) | `tools/gx/check_text.py`: every text line ≤ 18 tiles, ≤ 17 before a ▼ wait (`#` = 4 tiles, `<PLAYER>` = 7) |
| Q2 | **Bank space report** — **done 2026-10-14** ([tooling.md](tooling.md)) | `tools/gx/bank_space.py`: free bytes per bank from `pokered.map`, warning under a threshold; `make check` runs Q1 + Q2 |

### Follow-ups done without a request (2026-10-14)

The user asked to keep looking for things to do once batch 3 was finished.

| Change | Why |
|--------|-----|
| DV panel: DVs only | user request during the batch (stat exp was not useful; vitamins raise stat exp, not DVs — explained, the user kept DVs only) |
| FIGHT box matches the list box (`---`, Night Shade damaging, no write over `wPlayerMoveEffect`) | consistency found while writing the list box |
| Second GX guide in Viridian City's Pokémon Center, TM info mentioned by the guide | discoverability from the first town |
| README lists every GX feature with its doc | the list stopped at the first expansion |
| Shiny ★ on the status screen | the old blocker (no glyph) solved: `$c0-$df` are blank in the English font |
| α after the level of an alpha in the enemy HUD | the alpha status was only in the intro text |
| Harness reads game RAM in WRAM bank 1 | a battle test failed when a frame ended with bank 2 mapped |

---

## Batch 4 (validated 2026-10-14)

User request: do the recommendation (TM case, PC with items, CI), the 60 fps
overworld, and both big projects (follower Pokémon **and** Mega Evolution); keep
this plan up to date so that work can resume on another day. Added during the
request: a showcase video with a shiny wild Pokémon and a shiny player Pokémon.

### How to resume

1. Read this section; the first step whose status is not **done** is the next one.
2. `make -j8 && make check`, then run the tests of the last done step:
   `GX_PYTHON=<venv>/bin/python GX_WORKDIR=<scratch dir> tools/gx/run_tests.sh [tests...]`
   (a venv with `pip install pyboy pillow numpy`; `/tmp` may be wiped between sessions).
3. Each step = one commit (sometimes a few for the big ones), its doc page, its
   test in `tools/gx/tests/<feature>/`, then its status updated here.
4. Decisions taken without the user are marked **(default)**: they can be changed.

### Steps

| # | Step | Size | Status |
|---|------|------|--------|
| B4.0 | Shiny showcase video | S | **done** (`s2_shiny_showcase.mp4`) |
| B4.0b | Gen 2 shiny animation and sound | S-M | **done** |
| B4.1 | PC (Bill + items) from the START menu | S | **done** |
| B4.2 | TM case | M | **done** |
| B4.3 | CI on GitHub Actions | M | **done** (checked with actionlint and a local run; first GitHub run after the user pushes) |
| B4.4 | 60 fps overworld (option) | L, risky | **done** (60 Hz while walking only, see docs/overworld-60fps.md) |
| B4.5 | Follower Pokémon | L | **done** (own OAM engine, not a Yellow port: see docs/follower.md) |
| B4.6 | Mega Evolution | L | **done** (see docs/mega-evolution.md) |

### B4.0 Shiny showcase video

One battle where both sides are shiny: wild shiny mon (sparkle + colors), then the
player's shiny lead (sparkle on send-out), a turn, then the status screen with the
★. Captions and pauses so the video reads well; sound on.
Test/video: `tools/gx/tests/shiny/s2_shiny_showcase.py`.

### B4.0b Gen 2 shiny animation and sound (user request)

The send-out sparkle is the X item stars with a shooting star sound. Replace it with
Crystal's: `BattleAnim_Shiny` (pret/pokecrystal `data/battle_anims/anims.asm`: the
`ANIM_OBJ_SHINY` sparkles around the Pokémon, `SFX_SHINE`). The audio engine is
already Crystal's (crysaudio), so check that `SFX_SHINE` exists there first; the
battle animation engine is Gen 1's, so the sparkle objects are rebuilt with Gen 1
animation frames / subanimations (tiles from pokecrystal `gfx/battle_anims/shine.png`
or the existing star tiles), same timing and positions as Crystal. Polished Crystal
uses the same animation (reference for its timing). Test: the showcase video shows
it on both sides.

### B4.1 PC from the START menu

- Entry renamed **PC**; it opens the same main menu as a Pokémon Center PC (BILL's PC,
  `<PLAYER>`'s PC for items, PROF.OAK's PC, PKMN LEAGUE), without the "turned on the
  PC" text, then comes back to the START menu. **(default: the whole PC, as in a
  Pokémon Center; the alternative is a two-entry submenu)**
- Same gating as PC BOX (Bill's link, not in Cable Club rooms).
- Test: `quality-of-life/q7_pc_box.py` extended (deposit / withdraw an item).

### B4.2 TM case

Problem: the bag has 20 slots; GX has 50 reusable TMs, 5 HMs and 11 evolution items.

- **Storage**: one bit per TM / HM (55 bits) in 7 saved bytes, the `ds 7` after
  `wToggleableObjectFlags` (unused in the original game, zero in old saves).
- **Getting a TM / HM** (`GiveItem`, marts, gifts, PC withdraw): `AddItemToInventory`
  on the bag redirects machines to the case and returns success; the key item
  **TM CASE** (new item ID) is added to the bag the first time **(default: like
  FireRed, which gives the case with the first TM)**.
- **Old saves / debug**: when the bag opens, TMs / HMs still in the bag move to the
  case and the TM CASE is added if missing.
- **Queries**: `GetQuantityOfItemInBag` answers from the case for machines, so the
  mart's "already have that machine", the HM-free field moves and scripts keep
  working.
- **Using it**: TM CASE > USE lists the owned machines (`DisplayListMenuID` on a list
  built in a buffer, with the move info box), then the usual teach flow
  (`ItemUseTMHM`). Not usable in battle. Machines cannot be tossed or sold (one
  reusable copy each).
- Test: `quality-of-life/b42_tm_case.py`; doc `docs/tm-case.md`.

### B4.3 CI

- The repository already has `.github/workflows/main.yml` (pret's: builds with RGBDS
  v1.0.4, `.github/checkdiff.sh`). Add to it, for this fork: `make check`, then a
  `tests` job: Python (current stable, checked on python.org when writing), `pip
  install pyboy pillow numpy`, `ffmpeg`, the fast scripted tests (all but
  `t12_battle_rules`), videos and screenshots uploaded as artifacts.
- Versions are checked at writing time (rule: never from memory); actions pinned like
  the existing file. Nothing is pushed: the user pushes.
- Doc: `docs/tooling.md` (CI section), explained step by step (the user wants to learn
  CI/CD).

### B4.4 60 fps overworld

Findings so far: `OverworldLoop` waits two frames per iteration (`DelayFrame` x2)
and `AdvancePlayerSprite` moves 2 px per iteration over `wWalkCounter` = 8: the map
and the sprites move at 30 fps.

Plan, in this order (stop and document if a step shows too much risk):
1. Research: how Shin Pokémon (pokered fork) and Polished Crystal do it, what depends
   on the iteration rate (NPC movement and animation counters, scripted movement,
   spinners, ledges, fishing, warps, bike speedup, the step counter).
2. Option **OVERWORLD FPS: 30 / 60** on page 3 **(default: an option, 30 kept as
   default until the tests are green everywhere)**.
3. 60 mode: one `DelayFrame` per iteration, 1 px per iteration, `wWalkCounter` 16,
   NPC delays and animation counters doubled where they count iterations.
4. Tests: frames per step identical in both modes (walking, bike, surf, running),
   NPC walking, a scripted escort (Oak), ledges, spinners, warps; video side by side.

Research (2026-10-16), from Shin Pokémon (jojobear13/shinpokered, `master` at
a7a9b13, option "60FPS" stored in bit 4 of a free WRAM byte):
- `OverworldLoop`: the first `DelayFrame` is skipped in 60 mode (`call Check60fps /
  call z, DelayFrame`).
- Player: `wWalkCounter` starts at 16 instead of 8, the "first iteration" test of
  `AdvancePlayerSprite` compares with 15 instead of 7, and the scroll / sprite shift
  deltas are not doubled (`sla b / sla c` skipped): 1 px per iteration.
- NPCs (`UpdateNPCSprite` and friends, engine/overworld/movement.asm): a per-sprite
  toggle in the free byte `C2xA` (`sprite60fps`) makes the animation counter, the
  walk counter, the position update and the "delay until next movement" counter
  advance every other iteration, so NPCs keep their 30 fps timing.
- Scripted NPC movement (`DoScriptedNPCMovement`, Oak's escort...): deltas ±1
  instead of ±2 and `wScriptedNPCWalkCounter` decremented every other iteration.
- Ledge jump (`HandleMidJump`): `wPlayerJumpingYScreenCoordsIndex` advances every
  other iteration.
- Spinner tiles: no extra delay on the frame the spinner arrows are redrawn.
- CPU: Shin switches to double speed for 60 mode; the pokered-gbc base already runs
  in double speed (`InitGbcMode`, color/init.asm), so the CPU budget is there.
To check in GX: bike / Surf run speedup (`DoBikeSpeedup` calls `AdvancePlayerSprite`
again), the GX field move prompts, wild encounter steps (counted per step, not per
iteration), warps, fishing, the Safari step counter, follower Pokémon (B4.5 will
reuse the toggle).

### B4.5 Follower Pokémon

- Base: **pret/pokeyellow** (Pikachu follows the player). Study its follower engine
  and port the movement core (follow the player's previous position, hide on
  warps / bike / surf / scripted moves, reappear) **(default: no emotions, no Pikachu
  happiness)**.
- Sprite: the lead party mon's 16x16 icon (both frames), flipped for left / right
  **(default: the icons we already have; real 4-direction sprites would need 192
  sprite sheets)**.
- Talking to it: its name and a cry. Option FOLLOWER: ON / OFF.
- Risks: sprite slots (16 per map), VRAM tiles for sprites, scripted scenes that move
  every sprite, maps with all slots used. Hidden where it cannot fit.

Decision after studying pokeyellow (2026-10-16) **(default, changes the plan)**: no
port of Yellow's engine. Pikachu is map sprite 15 there, and the engine touches
about 100 places (spawn state per warp type, collisions, scripted scenes, Pokémon
Center, surfing Pikachu); its maps were edited to keep slot 15 free. GX draws the
follower itself instead, in 4 OAM entries after the map sprites (`PrepareOAMData`):
no sprite slot, no collision, scripts never move it. It walks one cell behind the
player on the cell the player just left (always walkable), with the player's step
timing (30 / 60 fps), and is hidden on the player's cell (after a warp, until the
first step), on the bike / Surf, during a ledge jump or fishing, behind text boxes,
and when the lead is fainted. Crossing into a connected map keeps it behind the
player. Its icon tiles live in VRAM bank 1 (unused by the game), its colors in
object palette 6 (the overworld "tree" palette, which no map sprite uses). A in
front of it: cry + "<NICK> is happy to walk with you!". Option FOLLOWER #MON on
page 4 (ON by default).

### B4.6 Mega Evolution

- **Forms, not species**: species indexes are full (`$c4` used, `$c8+` are trainers).
  A mega is a battle form of its species: own base stats, types, pics, palette and
  name, swapped in for the battle mon only; the party data never changes.
- **Rules (default, Gen 1 has no held items)**: KEY STONE (key item) + the species'
  MEGA STONE in the bag; once per battle, in the FIGHT menu (SELECT toggles MEGA, as
  in X / Y). Abilities do not exist in Gen 1: ignored.
- **Forms (20)**: Venusaur, Charizard X / Y, Blastoise, Beedrill, Pidgeot, Alakazam,
  Slowbro, Gengar, Kangaskhan, Pinsir, Gyarados, Aerodactyl, Mewtwo X / Y, Steelix,
  Scizor, Tyranitar, Aggron, Salamence. Data from PokeAPI; sprites from
  pokeemerald-expansion (Gen 3 style, converted like the GX Gen 3 sprites), credited.
- **Getting them**: KEY STONE and stones post-game (exact places decided in the step,
  documented); a few post-game trainers mega evolve (Lance, the Champion).
- Steps: data + sprites, battle swap (stats, types, pic, palette, HUD name), menu
  toggle and animation, items and places, AI use, tests, doc `docs/mega-evolution.md`.

#### B4.6 resume notes (2026-10-16)

Done (committed, not included in the build yet):
- `tools/gx/gen_megas.py` (run with `python -I`, input: one folder per form with
  pokeemerald-expansion `anim_front.png`/`front.png`, `back.png`, `normal.pal`,
  `shiny.pal` and PokeAPI `pokeapi.json`): writes `gfx/pokemon/gsfront/mega_*.png`,
  `gfx/pokemon/gsback/mega_*b.png` and `data/pokemon/mega_forms.asm`.
- Colors: base species GX colors (normal + shiny), except Mega Charizard X (own
  colors); GBA indexes mapped to the nearest base color; override for Pidgeot.
  Sprites reviewed on a contact sheet: all 20 forms acceptable.

Next, in order:
1. **B4.6a wiring**: item constants after TM_CASE: `KEY_STONE` $62, then the 20 stones
   (VENUSAURITE, CHARIZITE_X, CHARIZITE_Y, BLASTOISITE, BEEDRILLITE, PIDGEOTITE,
   ALAKAZITE, SLOWBRONITE, GENGARITE, KANGASKHITE, PINSIRITE, GYARADOSITE,
   AERODACTITE, MEWTWONITE_X, MEWTWONITE_Y, STEELIXITE, SCIZORITE, TYRANITARITE,
   AGGRONITE, SALAMENCITE; NUM_ITEMS reaches the KeyItemFlags limit of 15 bytes),
   all key items, `UnusableItem`; `NUM_MEGA_FORMS` (20) and `MEGA_FORM_SIZE`; make
   the generator add the front dims byte (`INCBIN ... .pic, 0, 1`) and a bank byte
   shared by front and back; `gfx/pics_mega.asm` (2 ROMX sections, front + back of a
   form in the same bank) included from `gfx/pics.asm`.
2. **B4.6b player mega**: FIGHT menu **START** toggles / cycles the forms (SELECT
   already reorders moves); KEY STONE + stone in the bag; once per battle; before
   both moves: patch `wMonHeader` (base stats, pics, bank), `CalcStat` for atk / def /
   spd / spa, the Sp. Def as `CalcSpDef` does (swap `wMonHBaseSpecial`), write the
   unmodified stats, recompute the modified ones (stages, burn / paralysis), types,
   back pic, colors 1-2 (like `LoadShinyColors`), HUD mark (a font glyph, e.g. $DD),
   then `GetMonHeader` again. Re-apply on send-out of the mega's party slot, after an
   in-battle level-up; clear on faint and at battle start.
3. **B4.6c**: enemy megas (post-game Lance: Gyarados / Aerodactyl, the Champion's
   starter / Pidgeot / Alakazam), KEY STONE and stones post-game (place to decide and
   document), guide text, `docs/mega-evolution.md`, test
   `tools/gx/tests/mega-evolution/b46_mega.py`.


## Batch 5 (validated 2026-11-16)

User request: switch the whole game to **French** (English dropped; option A), add
Gen 2 **happiness** exactly as in Crystal (friendship evolutions restored) and the Gen 2
**day / night cycle** exactly as in Crystal (MBC3 real-time clock, clock set at new
game, morning / day / night, time-based wild encounters, Espeon by day / Umbreon by
night). Choices: time-of-day colors by a **computed filter** (not hand-drawn palettes);
extras: Return / Frustration, happiness rater, haircut brothers + Daisy's grooming,
day and time on the trainer card. User request during planning: **many tests** to
check that everything works (see "Testing" below).

Community sources: einstein95/pokered-fr (French Red/Blue disassembly, same 211
`text/` files and labels as pret), pret/pokecrystal (`home/time.asm`, `engine/rtc/*`,
`home/time_palettes.asm`, `data/events/happiness_changes.asm`,
`engine/events/happiness_egg.asm`, `data/wild/kanto_grass.asm`), pret/pokeyellow
(`engine/events/pikachu_happiness.asm`: happiness hooks in a Gen 1 engine).

### How to resume

Same as Batch 4: the first step whose status is not **done** is the next one; one
commit per step, its doc, its tests in `tools/gx/tests/<feature>/`, status updated
here. Order matters: French first, so every later text is written once, in French.
Docs and commit messages stay in English.

### Steps

| # | Step | Size | Status |
|---|------|------|--------|
| B5.0 | This plan | S | **done** |
| B5.1 | French charmap + font glyphs | M | **done** |
| B5.2 | Import official French text from pokered-fr | L | **done** |
| B5.3 | Translate GX-added text (~800 strings) | L | **done** (3 agents: data, ui, scripts) |
| B5.4 | Tests in French | M | **done** |
| B5.5 | Happiness core | M | **done** |
| B5.6 | MBC3 RTC clock (+ Opus review) | L, risky | **done** (reviewed at the merge) |
| B5.7 | Time-of-day palette filter | M | **done** |
| B5.8 | Time-based wild encounters | M | **done** |
| B5.9 | Happiness evolutions (+ Espeon / Umbreon by time) | M | **done** (`EVOLVE_HAPPINESS`, 3-byte `TR_*` entries; Pokédex page BONHEUR / JOUR / NUIT) |
| B5.10 | Return / Frustration (move tutor) | S-M | **done** (moves `$BE` / `$BF`, tutor with 26 moves; Return min power 1, Crystal gives 0 (default)) |
| B5.11 | Rater, haircut brothers, grooming, follower talk, clock on trainer card | M | **done** (`wDailyFlags` / `wDailyFlagsDay` in the saved `ds 3`, 1 byte left) |
| B5.11b | Extra: default English nicknames become French (save version 2) | S | **done** (`RenameEnglishNicks` on CONTINUE for older saves) |
| B5.12 | Docs, Opus review, full verification | M | **done** (polish pass: five review / QA agents, then the final integration; see below) |

### B5.1 French charmap and font

- Accents à â ç è é ê ë î ï ô ù û and pokered-fr's single-tile elisions (c' d' j' l'
  m' n' s' t' qu'…). Code points are ours (text is UTF-8, `constants/charmap.asm` maps
  it): reuse the tiles of the English contractions ('d 'l 's 't 'v 'r 'm). Never touch
  `$c0-$c8` (EXP bar, `color/load_hp_and_exp_bar.asm`) nor `$dd-$df` (◆ α ★).
- Glyphs drawn in `gfx/gs/font.png` (GS font, the one we build), preview sheet in
  `~/Images/pokemon-gx-tests/french/`.

**Result (done).** Scan of pokered-fr's `text/`, `data/`, `engine/`, `home/`, `scripts/`
(every quoted string): the French text uses `à â ç è é ê î ï ô ù û` (no `ë`, no German
letters `ß Ä Ö Ü ä ö ü`), the elisions `c' d' j' l' m' n' p' s' t' u' y'` and `'s`
(`J'suis` is `J` + `'s`), `+` (`ATTAQUE +`), `¥`, `×`, `…`, `♂ ♀`, `<DOT>`, the Pokédex
units `<M> <K> <G>` (`TAI ???<M>` / `PDS ???<K><G>`). Uppercase `J'`, `L'`, `D'`, `Y'`...
are not tokens (letter + `$e0`, 2 tiles), as in pokered-fr. `ë` is not used by the
official text but is drawn for B5.3.

Code points (`constants/charmap.asm`, glyphs generated by `tools/gx/gen_french_glyphs.py`
in `gfx/gs/font.png`: GS letter + accent, or a narrow letter + apostrophe in one tile):

| Tile | Token | Tile | Token | Tile | Token | Tile | Token |
|------|-------|------|-------|------|-------|------|-------|
| `$ba` | é (existing) | `$c9` | à | `$d3` | c' | `$da` | s' |
| `$bb` | + (was `'d`) | `$ca` | è | `$d4` | d' | `$db` | t' |
| `$bd` | 's (kept) | `$cb` | ù | `$d5` | j' | `$dc` | u' |
| `$bc` | ë | `$cc` | ç | `$d6` | l' | `$eb` | y' |
| `$60` | `<M>` (Pokédex) | `$cd` | â | `$d7` | m' | `$61` | `<K>` |
| `$62` | `<G>` | `$ce` | ê | `$d8` | n' | | |
| | | `$cf` | î | `$d9` | p' | | |
| | | `$d0` | ô | | | | |
| | | `$d1` | û | | | | |
| | | `$d2` | ï | | | | |

Decisions and facts for the next steps:

- Tiles `$c0-$c8` (EXP bar) and `$dd-$df` (◆ α ★) untouched. `$d6-$df` are overwritten
  by the trainer card (no French text there uses them; the test lists what it
  overwrites); `$c9-$d5`, `+`, `ë`, `y'` stay intact in every screen tested (START
  menu, party, bag, Pokédex, status screen, trainer card, battle).
- The English contractions are **kept** until B5.2 (English text still prints them:
  `'s` 391 lines, `'t` 239, `'m` 149, `'r` 100, `'l` 59, `'v` 22), except `'d` (14
  lines), whose tile became `+`: the token is removed, `I'd` prints `I`, `'`, `d` (one
  tile wider). When B5.2 drops the English text, remove `'l 't 'v 'r 'm` from the
  charmap: tiles `$bc $be $bf $e4 $e5` are then **free** (keep `'s`, French needs it).
  The new elision tokens already take the apostrophe of English words (`don't` is `n'`
  + `t`, same width, same look).
- The kana glyphs at `$e9` / `$eb` were overwritten (`ァ ェ` removed from the Latin
  charmap; the Japanese table is unchanged). Correction in B5.2: `$e9` is not unused, it is
  the "owned" Poke Ball of the wild enemy HUD; the ball is back and `ë` lives at `$bc`.
- Pokédex units: pokered-fr draws `m`, `k` and `g` in `gfx/pokedex/pokedex.png`; here
  tiles 0 / 1 of that image (`$60` / `$61`, formerly `′ ″`) became the GS `m` / `k` and
  `$62` was already a `g`. `′ ″` stay in the charmap for the English height until B5.2
  (feet and inches shown as `m` / `k` meanwhile). The French dex stores height in
  decimetres and weight in hectograms (`data/pokemon/dex_entries.asm`, the print code
  in `engine/menus/pokedex.asm` changes accordingly): part of B5.2, with the 41 GX
  species' data converted from feet / inches / pounds.
- `tools/gx/check_text.py` counts `<M> <K> <G>` as one tile; it and `harness.screen_text`
  read the charmap longest token first, so the new tokens need nothing else
  (`screen_text` does not decode `<...>` tokens: `$60-$62` read `′ ″` / `?`).
- Test: `tools/gx/tests/french/b51_french_glyphs.py` (table and previews in
  `~/Images/pokemon-gx-tests/french/`).

### B5.2 Official French text

- `tools/gx/import_fr.py`: label-for-label replacement from pokered-fr (`text/`,
  `data/text/`, names of Pokémon / moves / items / trainer classes / maps / types, dex
  entries, engine strings); strings GX changed are listed for manual translation.
- Port the French engine layout changes, ignoring pret version noise: battle menu 2
  columns left and `USE_TOSS`, "¥" after amounts (`CurrencyString`), save / PC / player
  info boxes, "ennemi" after the name, CT / DRES., default names (SACHA, REGIS…),
  credits, `'s` possessives. `engine/events/evolve_trade.asm` compares English name
  initials: use species IDs.

**Result (done).**

- **Method**: a 3-way `git merge-file` per file with base = pret at `fbcf7d0e` (the
  ancestor of the pokered-fr snapshot, found from its last commit message), theirs =
  pokered-fr, ours = this repo (`tools/gx/import_fr.py` documents it). The French changes
  land wherever GX did not touch the same lines: 274 files merged cleanly (all 209 `text/`
  files), 19 had conflicts, resolved by hand (GX deletions kept, pret-version noise
  dropped, the label typos of the French snapshot kept out: `_SilphCo10FPorygonText`...).
  Name tables (Pokémon, moves, items) are aligned with `difflib` against the English base
  because GX inserted entries (species in the MISSINGNO slots, 24 moves, 36 items at the
  end): GX entries stayed English until B5.3 (tracked in `tools/gx/fr_todo.txt`, now deleted).
- **Engine ported** (all merged from pokered-fr): battle menu in 2 columns and `USE_TOSS`,
  "¥" after amounts (`CurrencyString`, list menu, hall of fame, vending machine, trainer
  info, game corner), save-info box, BOX labels, PC box width, trade menu, "CT", "DRES.",
  " ennemi" after the name, town map "NID DE", `'s` possessives gone, diploma, credits
  (order and constants) and "THE END" -> "FIN" (`gfx/credits/the_end.png`), "Version
  Rouge" (`gfx/title/red_version.png`), default names SACHA / PAUL / REGIS / JEAN, player
  names menu "NOM:". Pokédex: `dex_entries.asm` are in decimetres and hectograms (the 41
  GX species converted from PokeAPI `height` / `weight`, which are already dm / hg;
  `gen_mons.py` writes them that way).
- **Not ported on purpose** (code changes of the French ROM that are not text): sprite
  screen position fix in `movement.asm`, Safari blackout fix in `text_script.asm`, the
  `PlayerPC` text-delay move, `LoadEDTile`, title copyright "1995-1999" and its graphics, the
  `wram.asm` changes (save layout untouched: a save of the previous build keeps loading),
  Makefile (MBC5 header: the GX ROM stays MBC3), `vc/` and `vc_hook` lines.
- **`evolve_trade.asm`** compares the received species (`GRAVELER`, `HAUNTER`) instead of
  the English name initials.
- **Charmap**: `'l 't 'v 'r 'm` and `′ ″` removed; the tile `$e9` is the "owned" Poke Ball of
  the wild enemy HUD (`color/draw_hud_pokeball_gfx.asm`), which B5.1 had overwritten by mistake
  (found by the tour: a `ë` on the HUD): the ball is restored and `ë` moved to `$bc`.
  Letters, digits and the usual symbols keep their code points (saved names unchanged).
- **Left for B5.3** (all done there): everything that was in `tools/gx/fr_todo.txt` (GX text, GX options pages, status
  screen DV panel and split labels `ATK / DEF / SPE / SPA / SPD`, Steelix dex text, the
  "NORMAL / HARD" menu), plus the GX stat names `ATQ.SPE` / `DEF.SPE` (done) and the type
  names `ACIER` / `TENEBRES` / `FEE` (done, no PokeAPI list). The options screen keeps its
  English labels: its layout is GX's (3 pages), B5.3 translates it with the cursor columns.
- **Tests**: `french/b52_french_tour.py` (screen tour, captures in
  `~/Images/pokemon-gx-tests/french/`), `french/b52_english_scan.py` (English words in the
  sources, B5.4 dropped the todo list). Existing tests updated to the French labels
  (`start_menu("OBJET")`, "ATTAQ", "Sélectionnez", CT, PC DE...). The linter
  baseline was regenerated (3 dynamic-name lines).

### B5.3 GX text

Official French names (PokeAPI CSV, `language_id` 5) for the 41 species, 24 moves,
36 items; dex texts adapted from official French flavor texts; guide, tutor, options,
mega, Indigo lobby, field move prompts, trades, modified scripts. Done by three agents on
separate worktrees (data, ui, scripts), merged into `feat-gx-expansion`. Names that do not
fit their field are abbreviated: dex categories COURROUSIN, MAISONJEU, SINGEFURAX, TETEDEROC;
moves POUV.LUNAIRE, POINGMETEORE, ECLATMAGIQUE, VENTFEERIQUE, DRACOSOUFFLE, PSYKOUD'BOUL,
BALL'OMBRE; items PIERRESOLEIL, ECAIL. DRACO, BOITE CT, CHARMECHROMA (12 tiles). The HUD
`PV:` / `:N` tiles come from pokered-fr.

### B5.4 Integration and tests in French

Merged tree green (`make check`, full suite). Findings and fixes:

- **`fr_todo.txt` deleted.** The 41 lines still present were checked in the source: all
  legitimately identical in French (PP, PC, TOTAL, EVOLUTION, NORMAL, DEF, DV, ◆MEGA, ALPHA,
  CABLE LINK, STEELIX / PICHU / ELEKID / MAGBY / MIME JR. / PORYGON-Z..., dex categories
  DRAGON, ROYAL, MIME). Only the guide topic `OPTIONS` became `OPTION` (the menu name).
  `french/b52_english_scan.py` now scans upper-case strings too and has an allowlist of strings
  that are the same in French (`FOR`, `SPECIAL THANKS`).
- **Item names in dialogues**: the Game Designer and the GX guide said "CHARME CHROMA", the
  item is CHARMECHROMA. New `french/b54_names_consistency.py` finds every place the text spells a
  table name with other spaces / dots / dashes, and any pre-French English item name.
- **Pokédex final period**: the `dex` macro printed a "." (`<DEXEND>` /
  `PlaceDexEnd`) while the official French texts already end with one: vanilla entries showed "..".
  As in pokered-fr, `dex` is now `db "@@"` and the text carries its period; the 42 GX
  entries got theirs (3 were reflowed to keep 18 tiles). `PlaceDexEnd`, its dict entry and the
  `<DEXEND>` charmap entry are removed. Test: `french/b54_dex_period.py` (193 entries, rendered
  last page of vanilla and GX entries, no "..").
- **Save box**: the OUI/NON box border covers column 5 of the TEMPS row (the T was hidden;
  pokered-fr has the same flaw). `PrintSaveScreenText` now prints " TEMPS" there: TEMPS starts at
  column 6. Asserted in `french/b52_french_tour.py`.

### B5.5 Happiness

- The box / party / battle struct `CatchRate` byte becomes `Happiness` (Gen 1 only
  wrote it at capture; no save layout change). Base 70 (`BASE_HAPPINESS`) in
  `AddPartyMon` and for the wild battle mon.
- `ChangeHappiness` + Crystal's table (thresholds 100 / 200, saturating) in a floating
  ROMX section (`callfar`). Hooks: level up (battle, Rare Candy), vitamins, X items,
  gym leader win, TM / HM / tutor move learned, faint, poison faint, beaten by a foe
  30+ levels higher, +1 every 512 steps. No "level up at the catch place" bonus (Gen 1
  has no catch location): documented.
- Save version byte; an older save sets every mon (party, boxes, daycare) to 70.

**Result (done).** [docs/happiness.md](happiness.md), tests `tools/gx/tests/happiness/` (h1-h6).
`Happiness` = struct byte 7, `ChangeHappiness` (d = party index, e = event) with Crystal's
table, every hook above; `wGXSaveVersion` (version 1, bit 7 = 512-step phase) and
`UpgradeGXSave` (party, box, Day Care, SRAM boxes + checksums; idempotent). Rare Candy
read the wrong mon after `GetLevelCapFar` (fixed). Decisions:
- the gym bonus at the start of the battle, as Crystal, for the gym leaders, **the Elite
  Four and the Champion** (`RIVAL3`), as Crystal's `GymLeaders` list (the first build left
  them out; fixed at the merge review); Giovanni only in his gym (default);
- the 512-step phase in bit 7 of the version byte, no new saved byte (default);
- the free Move Reminder gives nothing, HMs give nothing (Crystal) (default).

### B5.6 RTC

Header `MBC3+TIMER+RAM+BATTERY`; drop the `rBMODE` writes (a `$6000` write latches
the MBC3 clock). Port `GetClock`, `FixDays` (140-day cycle), `FixTime`,
`GetTimeOfDay` (morning 4-10, day 10-18, night 18-4), `StartClock`, `SetClock`,
`StageRTCTimeForSave` / `SaveRTC`; the start offset lives in `wMainData` (checksummed).
Clock-set screen before Oak's speech (hours, minutes, weekday, as Crystal's
`InitClock`); an older save asks once on CONTINUE; Down+Select+B on the title screen
resets the clock (no password). Harness: `gx.set_rtc(day, h, m)` (PyBoy enables the
RTC for cart types `$0F` / `$10` only).

**Result (done).** [docs/day-night.md](day-night.md), tests `tools/gx/tests/day-night/` and
`save-compat/b5_old_save.py` (the one old-save test: clock asked once, file written at
once, happiness 70, version raised). Header `$10`, zero `$6000` write but the latch (also
in `UpgradeGXSave`), PyBoy 2.9.0 (latest on PyPI, 2026-11-16; 2.8.1 mis-ran the end of ROM0).
Decisions:
- saved clock bytes in the old `ds` filler of `wMainData` (old saves load unchanged),
  `hHours` / `hMinutes` / `hSeconds` in the last 3 HRAM bytes, `wCurDay` /
  `wRTCBootStatus` under the stack (4 WRAM0 bytes left) (default);
- CONTINUE on a save without a clock asks the time and writes the save at once, so it
  is asked once (default); default answer Monday 10:00 (default); the debug ROM skips
  the clock screens (default);
- review fixes: a lost clock (halted, overflowed, or impossible values) is reset to 0 and
  **kept halted until the time is set**, so turning off before answering still asks next
  time (replaces Crystal's SRAM `RTC_RESET` flag) (default); `LatchClock` waits 4 µs
  between its writes (CGB double speed), checked from the machine code by
  `b56_rtc_timing.py`;
- left as is: the debug ROM never sets the clock, so on a real cartridge with a lost clock
  its time stays frozen (developer build only); Battle Core has 13 bytes left, ROM0 76.

### B5.7 Time-of-day colors

A routine tints the BG and OBJ palette buffers at the end of `SetPal_Overworld`:
morning slightly warm, day unchanged, night dark and blue; palette 7 (text) untouched;
all 3 styles and the follower palette. Outdoor maps only (`CheckIfInOutsideMap`); an
overworld-loop check fades in 7 steps when the time of day changes.

Done (`color/time_of_day.asm`, `docs/day-night.md` "Colors"). Decisions (default): tinted tilesets
are OVERWORLD, FOREST (Viridian Forest, open air) and PLATEAU; houses, shops,
gyms and caves stay at day colors; the other palette commands clear the tint. `UpdateTimeAndPals`
replaces `UpdateTime` in `OverworldLoopDelay`: it fades only between two steps, on a tinted map.

### B5.8 Time-based encounters

`def_grass_wildmons` takes 3 rates and 3 tables of 10 slots (morning, day, night);
the engine picks by `wTimeOfDay`. Data from `tools/gx/gen_timed_wild.py`, derived from
pokecrystal's `kanto_grass.asm` (same route, filtered to our species). GX 4 % slot and
alphas unchanged; Surf and fishing are not time-based (as in Crystal).

Done (`ReloadGrassWildData`, called by `UpdateTime` when `wTimeOfDay` changes, so the fade of
B5.7 and the table reload happen once, in that order: reload inside `UpdateTime`, then fade).
Wild records moved to a "Wild Data" ROMX section. Decisions (default): the Pokédex AREA page
shows the tables of the current period; `SeaRoutes.asm` had lost its surf table in the 2023
commit `bf49a3d3`, so it was restored with rate 7, the value the file had before that commit.

### B5.9 – B5.11

- `EVOLVE_HAPPINESS` + time byte (`TR_ANYTIME` / `TR_MORNDAY` / `TR_NITE`), 220,
  checked on level up; party menu ABLE check and `wEvoDataBuffer` handle it. Restored:
  Crobat, Blissey, Pichu, Cleffa, Igglybuff, Munchlax, Espeon (day) / Umbreon (night);
  Sun / Moon Stone no longer evolve Eevee. Move-based ones (Mime Jr., Lickilicky,
  Tangrowth, Annihilape) and Happiny stay as they are.
- Return (`happiness * 10 / 25`) and Frustration (`(255 - happiness) * 10 / 25`)
  through the move tutor (item IDs are full: no new TM).
- Happiness rater (Vermilion Fan Club, Crystal's 6 tiers), haircut brothers in the
  Kanto underground paths (Crystal days and gains), Daisy's grooming (Blue's house,
  3-4 PM, once a day), follower talk text by happiness, weekday + HH:MM on the trainer
  card.

Done in B5.9 to B5.11 (merged from four parallel branches; `b5_merge_interactions.py`
checks the steps together). Decisions (default): Day Care withdrawal evolves the mon (Gen 1
behavior, as the Day Care level-up already did); Return has a minimum power of 1 (Crystal
gives 0); Move Tutor prices 5000 for Return / Frustration and 1500 for the others; the FIGHT
menu shows "---" for a power of 1; the haircut brothers stay visible on their closed days
(they only say so); Daisy always gives the gain; one daily bit per brother. The nickname
migration (save version 2, `engine/pokemon/rename_english_nicks.asm`) renames a party, box
or Day Care nickname that is exactly its species' English name, so a pre-French save does not
keep "PIKACHU" next to French names; see [happiness.md](happiness.md#version-scheme).

### B5.12 Polish pass and final integration

Five agents each reviewed one area on its own branch from `c51dcce8`; the merges and the
extra fixes below were made in that order, with the full suite green at the end.

| Area | Defects fixed |
|------|---------------|
| Docs sweep | New [french.md](french.md) (charmap, import method, vocabulary, guards, nickname migration); every page quotes the labels as the French game prints them; the saved byte map stated once; tooling and progress pages brought to Batch 5 |
| French proofreading | English species names left in the guide, CELADON (the mansion) used for the city CELADOPOLE, a broken sentence in Oak's mega hint, "…" instead of "..." in dialogues, words cut before a pronoun, MULTI EXP spelled as the item (option label too), the DMG error text ("Game Boy Color"); the rater and Daisy now use the official Or / Argent / Cristal wording (Poképédia). Guard: `french/b5p_proofread.py` |
| Battle texts | Gym leader rematches replayed the first speech, the badge and TM texts and gave the TM again: `GymLeaderRematch` (short challenge and end text, default map script); the alpha intro "Un X ALPHA apparaît!" (adjective after the name); Oak's mega hint names CELADOPOLE. Test: `post-game-battles/b512_gym_rematch.py` |
| Happiness in battle | Transform copied the target's happiness byte (Return used the foe's value; a transformed mon caught kept the player's); a double faint seen foe-first skipped the faint event Crystal applies (hook moved to `RemoveFaintedPlayerMon`). Tests: `happiness/r4_return_transform.py`, `h7_double_faint.py` |
| Menus | Save and CONTINUE boxes one column wider ("POKéDEX 193/193"), clock-set boxes centered with the arrows on the value, Red's picture slides aside for the NORMAL / DIFFICILE menus (it was half hidden) |

Merge conflicts: Oak's hint keeps the proofread wording "Dans le menu ATTAQ, appuie sur
START. Une seule fois par combat!" (START is read in the move list opened by ATTAQ,
`MoveSelectionMenu`), with the battle branch's CELADOPOLE check; the alpha intro keeps the
battle branch's text; the clock-set doc keeps the centered layout with OUI / NON.

Extra fixes of the integration:

- **Cable trade**: the received mon starts at happiness 70 (`_AddEnemyMonToPlayerParty`),
  as Crystal's Time Capsule; the partner's byte is a catch rate on another version. A
  trade between two GX games resets it too (default). In-game trades already got 70
  (`AddPartyMon`). Test: `happiness/h8_link_trade.py`.
- **Hall of Fame**: the save version 2 nickname migration also renames the default
  English nicknames of the Hall of Fame records (SRAM bank 0, recorded teams only);
  `GX_SAVE_VERSION` stays 2 (v2 was never released). Test: `save-compat/b5_nick_rename.py`.
- **In-game trade dialogue** asserted in French with the Route 2 trader:
  `french/b5p_trade_dialogue.py`.
- **CI**: the workflow comment on Python 3.14 named PyBoy 2.8.1 (2.9.0 is pinned).
- Known limits left are listed in [next-ideas.md](next-ideas.md#known-limits-after-batch-5).

### Testing (user request: many tests)

Every step adds its own scripts in `tools/gx/tests/<feature>/` (videos and captures
in `~/Images/pokemon-gx-tests/<feature>/`) and the **whole suite** runs green before
its commit, so regressions from the French switch or the header change show at once.
Minimum coverage:

- **French**: font sheet; a screen tour (title, START menu, bag, party, status, dex,
  battle menu and messages, PC, save box, shop with "¥", naming screen, trainer card,
  options, guide, tutor, TM case, mega); linter clean on every text; no English string
  left (a scan of the ROM text for common English words); trade evolutions by species.
- **Happiness**: each hook with its exact Crystal delta at < 100, < 200 and ≥ 200;
  saturation at 0 / 255; 512-step gain; base 70 for wild, gift, trade, box; value kept
  through PC, daycare, evolution, save / load; old save migration.
- **RTC**: clock-set screen (new game and old save), each hour boundary (3:59 / 4:00,
  9:59 / 10:00, 17:59 / 18:00), day rollover and weekday, 140-day wrap, save / load
  keeps the time, title-screen reset.
- **Colors**: captures morning / day / night in the 3 styles, indoor unchanged, fade
  on the boundary, follower tinted, text palette untouched.
- **Encounters**: table chosen per time of day, statistical check on a route at night
  (loose bounds, RNG reads `rDIV`), water and fishing unchanged, 4 % slot and alphas
  still appear.
- **Evolutions and extras**: Golbat at 219 / 220, Eevee at noon / 10 PM, Sun Stone no
  longer evolves Eevee, Return / Frustration power at 0, 70, 255, rater tiers, haircut
  days and once-per-day limit, grooming window, follower text tiers, trainer card
  clock.

## Batch 6 (validated 2026-11-17)

User request: (1) **gender as in Gen 2**, (2) a **Day Care that produces eggs as in Gen 2**,
(3) a **follower Pokémon with a real view per direction**, as Pikachu in Yellow: back view
walking up, front view walking down, left / right by mirroring (the mirroring already exists
and works).

Quality requirement: **perfect rendering**. Every visible element goes through a review of
captures in `~/Images/pokemon-gx-tests/<feature>/` and is redone until the result is more than
average.

### Decisions

| Topic | Choice |
|-------|--------|
| Day Care | Faithful to Gen 2: an old woman inside keeps the 2nd Pokémon; an old man outside, in front of the door on Route 5, announces and gives the egg |
| Hatching | Gen 2 rhythm: 256 steps per cycle, number of cycles per species |
| Gender of alphas | Random (a female alpha gets the highest female Attack DV) |
| Follower back view | 2 animation frames; ROM grown from 1 MB to 2 MB |
| Back view graphics | pokeemerald-expansion overworld sprites, reduced to 16x16 and retouched by hand, no choice round beforehand |
| Link cable | Cable Club refused while an egg is in the party |

Defaults taken for the rest:

- breeding data taken from the most recent games (PokeAPI, like the rest of the hack);
- inherited moves: TMs and HMs;
- the old man without an egg gives Crystal's compatibility hint;
- gender shown in the party menu only when depositing at the Day Care;
- a corrupted extension block is cleared and the game goes on;
- the follower does not turn toward the player when talked to.

Rules verified in pret/pokecrystal (`engine/pokemon/breeding.asm`,
`engine/events/daycare.asm`, `happiness_egg.asm`):

- **Egg test:** `sGXStepsToEgg` (Crystal: `wStepsToEgg`) is drawn between 150 and 255, then between 1 and 256 after each try.
- **Chance per try:** 80, 40, 30 or 10 out of 256 depending on the compatibility (254, 177,
  128, 51); 255 (inbreeding) or 0 block it.
- **Hatching:** one cycle every 256 steps, offset by 128 steps from happiness.
- **Gender:** female if `(AtkDV<<4 | SpdDV) <= ratio`.
- **Egg DVs:** it inherits the Defense DV and the 3 low bits of the Special DV of the parent of
  the opposite sex, or of the Ditto; a shiny parent gives about 1 egg in 64.
- **Moves:** those of the **father** (egg moves, level-up moves the mother also knows, learnable
  TMs and HMs), plus the level-up moves up to level 5.
- **On hatching:** happiness 120, full HP, OT = player, Pokédex seen and caught.

### How to resume

Same as Batches 4 and 5: the first step whose status is not **done** is the next one. One
commit per step, with its docs (in English), its tests in `tools/gx/tests/<doc>/` and its
status updated in the table below. Before each commit, `make check` and the full suite
(`tools/gx/run_tests.sh`, `GX_VIDEO=0`) pass. Risky steps (B6.0c, B6.3, B6.4) get an Opus
`xhigh` review. Nothing is pushed.

### Steps

| # | Step | Size | Status |
|---|------|------|--------|
| B6.0 | Batch 6 section in this file (this plan, with the resume procedure) | S | **done** |
| B6.0c | 2 MB ROM: MBC3 with banks up to `$7F` (`rgbfix -p`, header size byte, `layout.link`, `docs/tooling.md`; `roms.sha1` and CI turned out to need no change); boot and old-save test | S-M, risky | **done** (section `"ROM size"` in bank `$7f`, `bank_space.py`, `tooling/b60c_rom_size.py`; see [tooling.md](tooling.md#rom-size--2-mb-batch-6-b60c)) |
| B6.1 | Breeding data: `tools/gx/gen_breeding.py` (re-runnable, writes only its own files) -> `data/pokemon/breeding.asm` | M | **done** (section `"Breeding Data"`, 1.4 KiB, `constants/breeding_constants.asm`; 0 differences from pokecrystal for the 173 Gen 1-2 species; see [breeding.md](breeding.md#data-b61)) |
| B6.2 | Gender: rule, displays, alphas | M | **done** (`engine/pokemon/gender.asm` in section `"Breeding Data"`, `PlaceEnemyHUDMarks`, status in columns 6 / 14, alphas with a gender; the party-menu gender waits for B6.5; see [breeding.md](breeding.md#gender-b62)) |
| B6.3 | Save v3: GX extension block in SRAM | M, risky | **done** (`sGXExtPlay` / `sGXExtSaved` / `sGXExtChecksum` at `$b530`-`$b630`, bank 1, in `engine/menus/save.asm`; `GX_SAVE_VERSION` 3; a corrupted block is cleared silently; see [breeding.md](breeding.md#save-v3-b63)) |
| B6.4 | EGG pseudo-species, graphics, exclusions everywhere | L, risky | **done** (`EGG` `$C5`, struct keeps the species, list holds EGG, hatch counter in the happiness byte, `PAL_EGG`, 48x48 picture and icon, `IsPartyMonEgg` in ROM0 + `engine/pokemon/egg.asm`; hatching tiles move to B6.7; Opus review fixes: Fan Club rater and Repel skip eggs, `LoadMonData` header of an egg from its struct, `HealParty` PP Up pass, shiny egg lead, PC lists without a level and no release of an egg, `EggListToSpecies` / `EggRestoreInList` removed; see [breeding.md](breeding.md#eggs-b64)) |
| B6.5 | Day Care 2nd slot (old woman) | M | **done** (`daycare_keeper` macro in `scripts/Daycare.asm` assembled for both keepers, `SwapDayCareSlots` / `EnterGrannySlot` / `DayCareStep` in `engine/overworld/daycare_exp.asm`, `DAYCARE_PARTY_MENU` with the gender, an impossible slot 2 is emptied; the compatibility remark stays in B6.6; see [breeding.md](breeding.md#day-care-second-slot-b65)) |
| B6.6 | Breeding engine, old man on Route 5 | L | **done** (`engine/pokemon/breeding.asm` in `"Breeding Data"`: `CheckBreedmonCompatibility`, `BreedingUpdate`, `BreedEggDraw` from `DayCareStep`, `CreateEgg` at hand-over, egg moves; the old man `SPRITE_GRAMPS` at (11, 22) with `SPRITESET_ROUTE_5`; the keepers refuse a withdrawal while an egg waits; `SFX_GET_EGG` added to the audio tables; see [breeding.md](breeding.md#breeding-engine-b66)) |
| B6.7 | Hatching: steps, scene, nickname | M-L | **done** (`EggStep` at `wHappinessStepCount == $80`, the scene as a text predef in its own bank, 3 wobble pictures with shared tiles, 4 crack sprites and 8 shell pieces, `AskName`, happiness 120; `SFX_EGG_CRACK` / `SFX_EGG_HATCH` added to the audio tables; the B6.6 review fixes in `1b09ca16`; Opus review fixes: surf/bike state kept through the scene, egg moved to rows 6-11 so the wobble never tears, sprites updated on the restored map, `ExtraWalkAdvancement` guard against a speed change mid-step; see [breeding.md](breeding.md#hatching-b67)) |
| B6.8 | Follower views: engine, then graphics by batches | M + L | **done**: B6.8: back view, 4 batches, all 193 species (14 hand-drawn backs), `BIT_FOLLOWER_UP` from the follower's own step and the connection. **B6.8b** (decided 2026-11-29): front and side views from the same upstream source, so the follower has a picture in the 4 directions (`BIT_FOLLOWER_SIDE`, the side mirrored for right, VRAM bank 1 tiles 0-7 front / 8-15 back / 16-23 side, `FollowerViewPointers`, 384 bytes per species in sections `"Follower Views 1-5"` pinned to banks `$40-$44`, `tools/gx/follower_views.py` with the table colours of B6.9a; 58 fronts use the party icon where the face does not survive 16 pixels; party icons untouched; `b68b_four_views.py` (82 checks); full suite 150 scripts passed; see [follower.md](follower.md#views-b68-b68b)) |
| B6.9 | Docs, Opus review of the whole, visual polish pass, full suite, delivery | M | **done** (final review fixes, releases 6.8 and 6.9 and the release page; 6.9 is `14480da6`, the build of the Batch 7 v3 save fixture, see [release.md](release.md#version-scheme); follower colours: `FollowerPalettes` per species from the upstream overworld art, shared by the follower and the party menu icons, generated by `tools/gx/gen_follower_palettes.py`; see [follower.md](follower.md#colours-b69)) |

### B6.1 Data

`data/pokemon/breeding.asm` holds five tables, in Pokédex order, 193 entries each:

| Table | Content |
|-------|---------|
| `BaseGender` | 1 byte, thresholds `$00/$1F/$3F/$7F/$BF/$FE/$FF` |
| `BaseEggGroups` | 1 byte, group 1 in the high nibble, group 2 in the low one; PokeAPI ids 1-15 = Crystal's `EGG_*` |
| `BaseEggCycles` | 1 byte |
| `EggSpecies` | lowest stage, 0 if the species does not breed; no incense needed: Chansey gives Happiny, Snorlax gives Munchlax |
| `EggMovePointers` | pointer to a `db move..., -1` list, filtered to the moves present in the ROM |

The generator prints the differences from pokecrystal for the Gen 1 and 2 species.

Test `breeding/b61_data.py`:

- the ROM bytes are those of the sources;
- every `EggSpecies` leads to its species through the evolutions of the ROM;
- Undiscovered group: babies, legendaries, Nidorina and Nidoqueen;
- Ditto is in group 13;
- the genderless and single-gender lists are right.

### B6.2 Gender

**Routines** (floating section "Gender"):

- `GetGenderRatio`;
- `GetGender`: a = species, hl = DVs; carry = genderless, z = female;
- `PlaceGenderChar`, with the existing glyphs male `$ef` and female `$f5`.

**Display:**

- **Enemy HUD:** status in column 6 as Crystal (remove the `inc hl` at `core.asm:1841`), gender
  at (9,1). The routine `PlaceAlphaMark`, renamed `PlaceEnemyHUDMarks`, places the gender; alpha
  and shiny marks stay at (10,1). This fixes the known limit "alpha stuck to the status".
- **Player HUD:** status in column 14 (`core.asm:1786`), gender at (17,8) through
  `PlacePlayerHUDTilesMega`. The gender is read from the party struct, so Transform / Morphing
  does not change it. Net gain of 2 bytes in the Battle Core.
- **Status screen:** gender at (18,0), next to the star.
- **Party menu:** gender shown only when depositing at the Day Care.

**Alphas:**

- a female alpha gets the highest female Attack DV of its species;
- `IsAlphaWildMon` becomes: Defense, Speed and Special DVs = 15, and Attack DV = 15 or that
  female maximum.

**Tests:**

- `gender/b62_gender_unit.py`: every species x 256 pairs (Attack DV, Speed DV), compared with a
  Python model;
- `gender/b62_hud.py`: each status, level 100, alpha and shiny marks, Transform, captures;
- `gender/b62_status_screen.py`;
- `alpha-pokemon/b62_alpha_gender.py`.

**Visual review:** a sheet of captures of both HUDs and the status screen.

### B6.3 Save v3

The block `SECTION "GX Save Data", SRAM` lives in bank 1 at `$b530` (2,768 bytes free). It is
128 bytes:

| Bytes | Field |
|-------|-------|
| 1 + 11 + 11 + 33 | Day Care 2nd slot (same order as `wDayCare*`) |
| 1 | flags: egg ready, compatible, old woman met |
| 1 | `StepsToEgg` |
| 1 | cached compatibility |
| rest | reserved |

- **Two copies:** a play copy, and a saved copy with a checksum.
- **Write and read:** `SaveMainData` calls `SaveGXExtData` (moved to the end of `SaveGameData`, see
  below); `TryLoadSaveFile` calls `LoadGXExtData`.
- **Migration:** an idempotent step in `UpgradeGXSave` (`engine/pokemon/happiness.asm`) zeroes
  both copies; `GX_SAVE_VERSION` becomes 3.
- **Why two copies:** a reset without saving reloads the saved copy, so a deposited Pokémon
  cannot be duplicated.
- **SRAM access:** each routine sets `rRAMB` itself, because the RTC latch uses it too.

**Done as planned, plus:**

- the routines live in `engine/menus/save.asm` (they need `CalcCheckSum`, which is not in the home
  bank); `ResetGXExtData` zeroes both copies in one fill, which is why the saved copy follows the play
  copy (asserted in `ram/sram.asm`);
- **New Game** clears the play copy (`ClearGXExtPlay` in `InitPlayerData`): the block of a previous
  game must not leak into a new one;
- `UpgradeGXSave` steps now run only for the versions below their own (the nickname rename ran for
  every older version, which would have renamed a nickname typed in a version 2 save);
- on a bad checksum `LoadGXExtData` clears both copies silently;
- review fix: `SaveGXExtData` runs at the **end of `SaveGameData`**, after the party, not at the end of
  `SaveMainData`: written before the party, a power cut in between loaded the old party (still holding a
  Pokémon just deposited) with the new block (holding it too), a duplicate
  ([breeding.md](breeding.md#limits-1)).

**Tests:**

- `save-compat/b63_layout.py`;
- `save-compat/b63_v3_migration.py`, with the `b54ff977.sav` fixture (version 0), a version 1 save
  crafted from the new v2 fixture (`v2_205ed4d4.sav`, made from `205ed4d4` by `make_v2_save.py`)
  and the v2 fixture itself, with and without noise in the block's place;
- `save-compat/b63_corruption.py` (8 damaged files), `save-compat/b63_new_game.py` and
  `save-compat/b63_power_cut.py` (SRAM captured in the middle of a save);
- update of `save-compat/b5_old_save.py`, `save-compat/b5_nick_rename.py` (version 3) and `happiness/b5_merge_interactions.py`.

### B6.4 Eggs (tests inject them, breeding comes later)

**Constant and safety net:**

- `EGG = NUM_POKEMON_INDEXES + 1` (`$C5`), with an assertion `< OPP_ID_OFFSET`.
- "OEUF" is added to the names, as a safety net if a reader forgets the egg.
- As in Gen 2: the struct keeps the real species, the hatch counter lives in the happiness
  byte, and the egg has 0 HP, so it counts as fainted for battle.

**Graphics:** the egg picture, the icon, the hatching tiles and a palette.

**Places to adapt**, through an `IsPartyMonEgg` helper:

| Area | Behavior for an egg |
|------|---------------------|
| Healing (`heal_party.asm`) | skipped, critical: otherwise the egg would gain HP and could fight |
| `HappinessStep`, happiness crier, haircut brothers, Daisy | skipped |
| Follower | hidden |
| Field moves | skipped |
| Party menu | egg name and icon only |
| Submenu | STATS, ORDRE and RETOUR only |
| Status screen | egg page with one of 4 notes depending on the counter |
| Items (Revive, Rare Candy, stones, TM case...) | "Ça ne s'utilise pas sur un OEUF." |
| Battle switch | "Un OEUF ne peut pas se battre!", with no Battle Core cost |
| Hall of Fame, mirror match | skipped |
| Cable Club | refused |
| Tutor, Move Reminder, Deleter, Name Rater | refused |
| PC and Day Care | deposit refused if no non-egg would remain |

**Tests:**

- `breeding/b64_egg_matrix.py`;
- `b64_egg_screens.py`;
- `b64_egg_battle.py`;
- `b64_reader_audit.py`, a static audit: every reader of `wPartySpecies` / `wBoxSpecies` must
  appear in a reviewed list.

### B6.5 Second slot

- **Old woman:** `SPRITE_GRANNY` in `data/maps/objects/Daycare.asm`.
- **Slot swap:** `SwapDayCareSlots` swaps the 56 bytes between slot 1 (WRAM) and slot 2 (SRAM).
  The woman's script swaps the slots, reuses the gentleman's logic with her own texts, then
  swaps back. Slot 2 therefore has everything slot 1 has: price, level cap, missed moves,
  evolution.
- **`DayCareStep`:** replaces `IncrementDayCareMonExp` and gives experience to both slots.

**Done as planned, plus:**

- the shared logic is a macro assembled twice (about 530 bytes of ROMX each), not a shared routine: a shared one
  would need a WRAM pointer to the texts and none is free;
- `EnterGrannySlot` = the swap + a range check of slot 2 (B6.3 left that to the reader: the block's 8-bit checksum
  lets a damaged one through 1 time in 256);
- the party-menu gender of B6.2 lands here: a new menu type, `DAYCARE_PARTY_MENU` (`$08`), shows the gender at
  column 3 of the HP line; the compatibility remark is B6.6;
- the tests are in `breeding/` (the helpers in `tools/gx/daycare_tools.py`): `b65_two_slots.py`,
  `b65_edge_cases.py`, `b65_npc_layout.py`, `b65_screens.py`, `b65_old_save.py`, `b65_power_cut.py`;
  `daycare/g9_daycare.py` stays green.

### B6.6 Breeding

- **Crystal's logic ported as is:** `CheckBreedmonCompatibility`, `BreedingUpdate` (Crystal: `InitBreeding`) and the draw in
  `DayCareStep`.
- **`CreateEgg`:** creates the egg when it is handed over, not at deposit as in Crystal. The
  odds are identical and it saves 55 bytes; the difference is documented.
  - It reuses `_AddPartyMon` without asking for a nickname, then restores the Pokédex bits.
  - It then fixes the displayed species (EGG), the name OEUF, HP to 0, the cycles, the
    inherited DVs, the moves and the PP.
  - Moves: `GetHeritableMoves` and `GetEggMove`, ported.
- **Old man:**
  - `SPRITE_GRAMPS` on Route 5, next to the door, at (11, 22) in the end (planned at (10, 21)), without blocking it.
  - His sprite replaces an unused sprite of the Pewter / Cerulean spriteset; first check that
    the slot accepts a walking sprite.
- **French texts:**
  - official wording of Crystal FR (Poképédia), to be verified;
  - text width linter;
  - the `SFX_GET_EGG` sound is already present in `crysaudio`.

**Done as planned, plus:**

- the egg is created at hand-over from the two mons still in their slots, so the keepers **refuse to give a Pokémon back
  while an egg waits** (two new texts, a `callfar` in the shared macro); Crystal lets the egg outlive the withdrawal;
- the compatibility lives in the extension block (`sGXCompatibility`) and `BreedingUpdate` (end of each keeper's script) is
  idempotent: it starts a draw for a new pair and stops it for an emptied slot;
- the old man's sprite did not fit any existing set (every set uses its 9 walking slots, and Route 5 loaded the Saffron set when
  entered from the south): Route 5 has its own `SPRITESET_ROUTE_5` and `SPLITSET_ROUTE_5` is removed;
- `SFX_GET_EGG` was **not** in the audio tables (only the data in `crysaudio/sfx.asm`): a constant and a pointer were added;
- the parents are copied to `wEnemyMon` (free outside a battle) so Crystal's code can be ported with little change;
- a text linter rule: `text_end` after a string without `@` runs on into the next text (found by a capture of the old man's
  jingle: "reçoit un OEUF!" and the next text were printed over each other).

**Tests** (`breeding/`, helpers in `tools/gx/breeding_tools.py`): `b66_compat_unit.py` (22,743 pairs against a model of the rules),
`b66_egg_roll.py` (the draw with `Random` forced, every roll at every boundary), `b66_egg_creation.py` (the egg in full, the DV grid,
Nidoran, Ditto, shiny 1/64, 834 move sets), `b66_old_man.py` (the real scripts, review sheet `b66_review_sheet.png`),
`b66_old_save.py` (the version 2 save, START > SAVE with the draw and with the egg pending, a reset without saving).

### B6.7 Hatching

**Step counting:**

- `EggStep` (Crystal: `DoEggStep`) runs when `wHappinessStepCount == $80`. That counter is already saved and is not
  reset on a map change: no new counter is needed.
- The scene is started by a new `TextPredefs` entry, after the general faint test in
  `poison.asm`. Cost in ROM0: 0 bytes.

**Scene ported from Crystal:**

1. "Hein?"
2. The egg wobbles, with the cracking sounds.
3. Evolution music and shell fragments in OAM.
4. The Pokémon appears, then its cry.
5. "... sort de l'OEUF!", then the nickname question.
6. The map is restored.

**Tests:**

- `breeding/b67_hatch_steps.py`: cycles x 256 exactly, several eggs, eggs in a box untouched,
  save and reload, bike and surf;
- `b67_hatch_scene.py`: video with sound, texts, nickname yes and no, Pokédex, happiness 120,
  HP, follower reload.

**Visual review:** the hatching video frame by frame, compared with Crystal.

**Done as planned, plus:**

- the scene is `HatchEggsText`, entry `$48` of `TextPredefs` (the text box's own end puts the map back), the code in
  `engine/pokemon/hatch.asm` (its own ROMX section: the "Breeding Data" bank had no room); ROM0 +2 bytes (the table entry);
- the step hook is `HappinessStep` returning carry (`farjp EggStep` at `$80`), so `poison.asm` grew by one `jr nc` and the call;
- the wobble is three pictures with shared tiles (86 tiles, `gen_hatch_gfx.py`) switched by tile map, not a scroll: the text box
  is the window and covers the screen;
- `SFX_EGG_CRACK` / `SFX_EGG_HATCH` were not in the audio tables (as `SFX_GET_EGG`): constants and pointers added;
- the flower / water tile animations had to be stopped during the scene (they overwrote a tile of the egg);
- the tests are `b67_hatch_steps.py`, `b67_hatch_result.py`, `b67_hatch_scene.py` (with the review sheet and a clip) and
  `b67_hatch_save.py`; no `b67_hatch_video`: the clip `b67_hatch.gif` comes from `b67_hatch_scene.py`.

### B6.8 Follower back view (Yellow)

*Extended by B6.8b to the 4 directions: see the row of the table above and [follower.md](follower.md#views-b68-b68b); the text below is the B6.8 plan (back view only, `follower_backs.py`, "Follower Backs" sections).*

**Direction:**

- It comes from the follower's own step, as Pikachu.
- `FollowerTrack` (`engine/overworld/follower.asm` l.156-165) adds `BIT_FOLLOWER_UP`. After a
  map connection, the direction comes from the player's last step.

**Display:**

- `FollowerWriteOAM` uses the back tiles (VRAM bank 1, tiles 8-15, 2 frames) without mirroring
  when the follower goes up.
- In the other three directions nothing changes: front view going down, icon on the left,
  mirrored icon on the right.

**Loading:**

- `FollowerLoadIcon` copies the back view too.
- A species without a back view gets a copy of its icon instead, so there is no special branch.

**Data:**

- Section "Follower Backs", 128 bytes per species, about 25 KiB, in the new banks of the 2 MB
  ROM.

**Graphics:**

- Source: `graphics/pokemon/*/overworld.png` of pokeemerald-expansion, to be credited in the
  docs like the other borrowings.
- A script `tools/gx/follower_backs.py` reduces each sprite to 16x16 in 4 colors, taking the
  icon's palette to stay consistent.
- The result is then retouched by hand on a grid, as for `hoenn_icons.py`.
- Work goes by batches of about 30 species, each with a review sheet (back, front and icon side
  by side, enlarged) in `~/Images/pokemon-gx-tests/follower/`. A back view that is unreadable
  or inconsistent with the icon is redone before the next batch.

**Tests:**

- `follower/b68_back_view.py`: tiles, no mirroring, alternation of the 2 frames, direction kept
  when stopped, fallback to the icon, VRAM identical to the `.2bpp`, tall grass, 30 and 60 fps;
- update of `b45_follower.py`.

**Video:** the follower in the 4 directions, for several species.

### Budget and risks

| Resource | Consumption |
|----------|-------------|
| ROM0 | not 0: `IsPartyMonEgg` (`home/egg.asm`, 11 bytes), the `PlayCry` guard (3), the predef entry of the hatch scene (2) and `ExtraWalkAdvancement`. Free ROM0: 76 bytes on 2026-11-17 (before Batch 6), 100 on 2026-11-30 (`bank_space.py`; the net figure was not itemised per step) |
| Battle Core | -2 bytes (room gained); 19 bytes free on 2026-11-30 |
| WRAM0 | 0 bytes (4 free, as before) |
| SRAM bank 1 | 257 bytes (`$b530-$b630`), 2 511 bytes left |
| ROMX | about 8 KiB of code and data, plus **72.4 KiB** of follower views (193 species x 384 bytes: front, back and side, B6.8b; B6.8 alone was 24 KiB of backs), in banks `$40-$44` of the 2 MB ROM |

**Risks:**

- **Main:** a reader of the species list that forgets the egg. The `b64_reader_audit.py` audit
  covers it.
- **No way back:** a v3 save cannot be read again by an older build.
- **The 2 MB ROM** changes the header size byte, not `roms.sha1` (it holds the hashes of pret's original ROMs and is read only by `make compare`, run by CI for `pret` only: [tooling.md](tooling.md#rom-size--2-mb-batch-6-b60c)). The B6.0c row above predates that decision.
- **The harness** needed `sram(bank, addr)` (in `harness.py`); the egg and step helpers are `add_egg`, `set_dvs`, `steps_to_boundary` (`tools/gx/hatch_tools.py`) and `put_slot`, `set_flags`, `call_forced` (`tools/gx/breeding_tools.py`); there is no `give_egg` or `walk_steps`.

### Docs (in English)

- **New page:** `docs/breeding.md` (gender is its [first section](breeding.md#gender-b62): there is
  no `docs/gender.md`, the rule, the table and the displays live next to the breeding they serve).
  Its Mermaid diagrams: the old woman's slot swap and the state of the breeding flags; **not
  delivered:** a sequence diagram of the whole egg flow (deposit, draw, hand-over, steps, hatching).
- **Updated pages:** `daycare.md`, `follower.md`, `happiness.md`, `shiny.md`, `alpha-pokemon.md`,
  `status-screen.md`, `tooling.md`, `tests/README.md`, `next-ideas.md`, the progress page
  (`gx-expansion-progress.md`, Batch 6 section added in the B6.9 review pass) and this plan.
  `french.md` and `new-pokemon.md` are untouched on purpose: every Batch 6 text was written in French
  from the start (checked by the text linter and the French tests) and Batch 6 adds no species.

### Verification

- At each step: `make check`; the full suite
  (`GX_PYTHON=<venv>/bin/python GX_WORKDIR=<scratch> tools/gx/run_tests.sh`); the new tests, as
  video for the visible steps.
- At the end: Opus review of the whole diff; old-save test; delivered videos (full egg flow:
  deposit of two Pokémon, old man, hatching; follower in the 4 directions); capture sheets for
  gender; delivery of the ROM in `~/Pokemon-GX/` with an update of `NOUVEAUTES.md`.

---

## Batch 7 (validated 2026-11-29)

User request: **natures** and **modern EVs** (round-1 proposals #9 and #12), option b of the "Natures:
3 options" table: the Stat Exp (5 x 2 bytes per Pokémon) become Gen 3-style EVs (1 byte per stat) and a
freed byte holds a nature drawn at random, **the 25 natures of the modern games**. Full design, formulas,
migration and link-cable protocol: [batch7-natures-plan.md](batch7-natures-plan.md) (the page this section
summarises; the decisions and the table below are the ones to keep up to date).

Validated by the user: the decisions below; Q2 (show the EVs: yes), Q4 (vitamin cap 252), Q5 (any of the
25 natures for existing Pokémon) and the balance point (accepted); every other open question follows the
plan's recommendation unless the user objects.

### Decisions

| Topic | Choice |
|-------|--------|
| Natures | option b: stored nature byte, room made by modern EVs; save v4 with migration |
| The natures | exactly the 25 natures of the modern games, official French names (capitals, no accents, 8 tiles), Gen 3+ effects (+10 % / -10 %, 5 neutral) |
| Order | after the whole of Batch 6; the migration covers eggs and both Day Care slots; the Everstone inheritance is added to breeding in B7.7 |
| EVs | 6 (HP, Atk, Def, Spe, SpA, SpD), 1 byte each, caps 252 per stat / 510 total |
| EV display | the DV panel becomes a DV / EV panel with the total |
| Nature display | last row of the stats box on page 1, raised stat label in red, lowered in blue |
| Vitamins | +10 EVs, cap 252 per stat, within 510; new ZINC for Sp. Def |
| Existing Pokémon | EVs converted so that every stat keeps its stat-exp bonus exactly; nature derived from DVs + OT ID |
| Trainer Pokémon | 0 EVs, nature from a deterministic hash of the trainer and the slot |
| Everstone | PIERRE STASE from the Day Care old woman; the player picks which parent holds it; the egg always takes that parent's nature |
| Link cable | Gen 1 wire format + GX side channel: lossless between v4 games, correct stat exp for Red / Blue / Yellow and older GX |
| Balance | modern EVs give fewer bonus stat points than Gen 1 stat exp, trainers unchanged: accepted, no compensation |
| Save safety | v4 file written at once after the migration (party first); main checksum keyed so older builds refuse a v4 file |

### How to resume

Same as Batches 4-6: the first step whose status is not **done** is the next one. One commit per step, with
its docs (in English), its tests in `tools/gx/tests/<doc>/` (`natures/`, `save-compat/`, `status-screen/`,
`breeding/`) and its status updated in the table below. Before each commit: `make check` and the full suite
(`GX_PYTHON=<venv>/bin/python GX_WORKDIR=<scratch> GX_VIDEO=0 tools/gx/run_tests.sh`). The risky steps get an
Opus `xhigh` review before the commit. Nothing is pushed. Between B7.3 and B7.6 the cable link with a non-v4
partner is wrong: no delivery in between.

### Steps

| # | Step | Size | Risk | Review | Status |
|---|------|------|------|--------|--------|
| B7.0 | Plan validated, this section, `make_v3_save.py` and the v3 fixture from the B6.9 build | S | none | | **done** (`fixtures/v3_14480da6.sav` / `.rtc` / `.json`: 87 Pokémon in the party, the current box, the 12 PC boxes and both Day Care slots, 9 eggs, 2 Hall of Fame teams; checked by `save-compat/b70_v3_fixture.py`) |
| B7.1 | Data: EV yields, nature tables and names, ZINC and PIERRE STASE items (no effect yet) | S-M | none | | **done** (section `"Nature Data"`, 611 bytes; `tools/gx/gen_ev_yields.py` from PokeAPI at commit `2829e849`; `constants/nature_constants.asm`; ZINC `$77` and EVERSTONE `$78` with no effect; `natures/b71_data.py`) |
| B7.2 | `CalcStat` / `CalcStats` to ROMX, `CeilSqrt16`, no behaviour change | S | low | | **done** (section `"Stats"`, `engine/pokemon/stats.asm`, two 20-byte `homecall` stubs in `home/move_mon.asm`; **ROM0 100 -> 345 bytes free**; `natures/b72_calcstat_golden.py`: 6 176 `CalcStats` calls, 200 `CalcStat`, 386 `CalcSpDef`, 20 Megas, a wild battle and the 65 536 values of `CeilSqrt16`, plus a before / after comparison with the B7.1 build) |
| B7.3 | Save v4: struct, EVs, EV gain, vitamins and ZINC, natures stored (no stat effect yet), migration, migration save, checksum key | L | **high** | Opus xhigh | **done** (save format `GX_SAVE_VERSION` 4, keyed main checksum `GX_V4_CHECKSUM_KEY`; `engine/pokemon/natures.asm`: `GainEVs`, `AddVitaminEVs`, `MigrateToV4`, `ConvertBoxMon`, the nature generators; `FinishMigration` in `save.asm`; ZINC in the Celadon mart; ROM0 345 -> 344, Battle Core 19 -> 41 free, floating ROMX -640 bytes; 9 new tests `b73_*`, see [natures.md](natures.md); the plan's slot 2 conversion and the order of the migration save changed, listed in natures.md); **Opus review done** (0 blocker, 1 important and 5 nits, all fixed in the follow-up commit: the EXP. ALL item gave the fighters the yield twice, `ConvertBoxMon` write order, `IsV4BoxMon` keeps `de`, `EVYields` shares the section of `GainEVs`, the checksum is sealed before the first PC box, the B7.4 nature readers range-check; see [natures.md](natures.md#after-the-opus-review-of-b73)) |
| B7.4 | Natures in the stats: `CalcStat` modes, enemy paths, Sp. Def EV, Megas, trainer hash, mirror match, party recomputed at migration | M | medium-high | Opus xhigh | **done**, reviewed, fixes done (`wExpAllFighters` and the MULTI EXP. scratch out of `wBuffer`, see [natures.md](natures.md#after-the-opus-review-of-b74)); `_CalcStat` applies the nature, floor(s * 11 / 10) / floor(s * 9 / 10) after the +5 and before the cap, `NatureEffectOnStat` range-checks the byte; `RecalcPartyStats` at the migration; the nature tables moved to the `"Stats"` section, `EVYields` to `"Natures"`; ROM0 unchanged at 344; 3 new tests `b74_*` and 13 updated, see [natures.md](natures.md#natures-in-the-stats)) |
| B7.5 | Status screen: nature, colours, DV / EV panel, GEN 1 layout, GX guide text | M | low (visual) | review sheet | **done** (07d4ac8f, merged; `StatusScreenPrintNature`, colours on two copies of palette 1, panel with the total up to 1 512; floating ROMX +448 bytes, ROM0 unchanged; `status-screen/b75_nature_screen.py`; see [natures.md](natures.md#status-screen)) |
| B7.6 | Link cable: wire format, side channel, scripted partner | M-L | **high** | Opus xhigh | **done** (209645b8, merged: `engine/link/link_gx.asm`, EV² in the Gen 1 wire format, a 35-byte side channel after the patch list; 3 tests `b76_*`, no hardware test; see [natures.md](natures.md#link-cable-b76)); Opus review running, its fixes follow |
| B7.7 | Everstone: the stone, the holder, `CreateEgg` | M | medium | Opus high | done (862de389, merged), reviewed, fixes done (a full bag no longer hides the egg, a stale holder bit is cleared at a deposit, the nature range check as `NatureEffectOnStat`, docs; see [breeding.md](breeding.md#everstone-b77)) |
| B7.8 | Docs, Opus review of the whole diff, full suite, old-save run, delivery | M | - | Opus xhigh | docs **done** ([natures.md](natures.md) restructured as the as-built page, the pages the batch touched checked against the code); Opus review of the whole diff **done**, its blocker (the Cable Club exchange overwrote the save version, so 7.0 refused the file of anyone who saved after a link session) and the release-notes finding **fixed** ([natures.md](natures.md#after-the-final-review-of-batch-7)), full suite run (173 scripts green) and **delivered as release 7.0** ([release.md](release.md)); the old-save run was covered by the `save-compat/` fixtures, not by a copy of the real save |

The step details (files, tests, review points), the budget and the risks are in
[batch7-natures-plan.md](batch7-natures-plan.md#7-steps); the progress notes of each step go in the
Status column above.

## Batch 8 (validated 2026-12-01)

User request: the small things before Johto (13-letter names, Hidden Power, Aromates, boss natures, Giovanni
rematch, happiness over a GX trade, a new evolution screen). Save stays **v4**. Plan, decisions, budgets and the
roadmap to Johto (Batches 9 to 16): [batch8-plan.md](batch8-plan.md).

| # | Step | Review | Status |
|---|------|--------|--------|
| B8.0 | Plan, docs after the GitHub push of the squashed history | - | **done** |
| B8.1 | "X used Y" text out of the Battle Core (35 -> 262 bytes free) | Opus high | **done** |
| B8.2 | Real 13-letter names, FIGHT menu shifted | Opus high + sheet | **done**, reviewed |
| B8.3 | HIDDEN POWER | Opus xhigh | **done**, reviewed |
| B8.4 | 21 Aromates (nature mints) | Opus high | **done**, reviewed |
| B8.5 | Giovanni rematch, hand-picked boss natures, Mega lines | Sonnet | **done** |
| B8.6 | Happiness kept over a GX-to-GX trade | Opus xhigh | **done** |
| B8.7 | 3rd-generation evolution screen | sheet + video | **done** |
| B8.8 | Docs, final review, release 8.0 | Opus xhigh | **done**: release 8.0, commit `31cd4f91`, tag `gx-8.0` ([release.md](release.md)) |

## Batch 9 (proposed 2026-12-02)

User request (roadmap Lot 9): held items, abilities, the capture ball, save v5. Plan, decisions with their options,
budgets, the per-species ability table and the step lanes: [batch9-plan.md](batch9-plan.md). The cable keeps the v4
side channel and grows the 8.0 extension block to 4 bytes; save v5 is a one-way upgrade from v4.

| # | Step | Lane | Review | Status |
|---|------|------|--------|--------|
| B9.0 | Plan | - | - | **done** |
| B9.1 | `rst $30` hook dispatcher, room in the tight banks | A | Opus xhigh | todo |
| B9.2 | Battle Core room (4 move effects out) | A | Opus xhigh | todo |
| B9.3 | Save v5, 20 item numbers, struct fields, Day Care Everstone migration | B | Opus xhigh | todo |
| B9.4 | Ability data (generator, 96 names and descriptions, per-species table) | C | Opus high | todo |
| B9.5 | Held items in battle, wild and boss holds | A | Opus xhigh | todo |
| B9.6 | Give / take (OBJET), PC, Day Care, Everstone, item sources | B | Opus high + sheet | todo |
| B9.7 | Capture ball, status page 3 "INFOS" | C | Opus high + sheet | todo |
| B9.8 | Abilities stage I (58) | A | Opus xhigh | todo |
| B9.9 | Cable: GXE payload of 4 bytes, held-item refusal | B | Opus xhigh | todo |
| B9.10 | Abilities stage II (38), hidden-ability sources, field effects | A | Opus xhigh | todo |
| B9.11 | Docs, final review, release 9.0 | - | Opus xhigh | todo |
