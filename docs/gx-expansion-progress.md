# Pokémon GX — expansion work log

Living checklist for the "bike / run / special split / moves update / new Pokémon" batch.
Updated as work progresses so another session can resume from here. This is the log of the
first batch (2026-10-13): where a later batch changed a decision, the line says so and links the
current page. Batches 5 to 7 (French, happiness, day / night; gender, eggs, follower views; natures and EVs) are summarised at the end.

Legend: `[x]` done · `[~]` in progress · `[ ]` to do

## Decisions (validated with the user, 2026-10-13)

| Topic | Decision |
|-------|----------|
| SELECT | Toggles the Bicycle (mount / dismount) when the player owns it and riding is allowed here. |
| B | Held on foot = run (2× walk speed). Held on bike = 2× bike speed. |
| Scope | Every evolution / pre-evolution of a Gen 1 Pokémon (Gen 2 → Gen 9), **except** those that only exist from a regional form (Sirfetch'd, Mr. Rime, Perrserker). Plus Larvitar, Bagon and Aron lines. |
| Friendship / time-of-day evolutions | Replaced by level or stone (see table below). **Superseded in Batch 5:** friendship and the clock exist, the evolutions are Crystal's again ([happiness.md](happiness.md#evolutions-b59)). |
| Moves | All 165 moves take their latest PP / power / accuracy / type (PokeAPI `moves.csv`). |
| Learnsets | Latest generation available for the species, filtered to moves that exist in this game. TM compatibility = "can learn that move by any method in the latest game". |
| Special split | Special is split into Sp. Atk / Sp. Def, toggleable live from the options (page 3). Off = Gen 1 behaviour. Since batch 3 the toggle is REGLES COMBAT (MODERNE / GEN 1), see [battle-rules.md](battle-rules.md). |

## Technical approach

- **Special split without changing the party struct.** WRAM0 has 26 free bytes, so the
  party/box structs (and therefore save compatibility for parties) stay untouched.
  - The existing `Special` stat becomes Sp. Atk.
  - Sp. Def is **computed** from a new ROM table `BaseSpecialDefense` (1 byte per dex
    number) + the Special DV + Special stat exp (exactly what Gen 2 does). **Batch 7:** the sixth EV
    replaces the shared stat exp and the nature applies ([special-split.md](special-split.md)).
  - Battle-only WRAM: `w{BattleMon,EnemyMon}SpDef`, `w{Player,Enemy}MonUnmodifiedSpDef`,
    `w{Player,Enemy}MonSpDefMod` (10 bytes).
  - Option off → damage uses the defender's Special as in Gen 1.
- **Pokémon indexes** must stay below `OPP_ID_OFFSET` (200): 35 free MissingNo slots +
  `$BF-$C7` = 44 slots for 41 new species.
- **Pokédex flags** grow from 19 to 25 bytes → save layout shifts: **old saves are not
  compatible** after this batch.
- Sprite sources: Gen 2 → pret/pokecrystal; Gen 3 → pret/pokeemerald (converted to 4
  shades, 56×56); Gen 4+ → Rangi42/polishedcrystal (already GBC-style). Palettes from the
  same repos.

## New Pokémon (dex 153-193)

| Dex | Species | Evolution added | Where to get it |
|-----|---------|-----------------|-----------------|
| 153 | Pichu | → Pikachu lv 15 (by happiness since Batch 5) | Viridian Forest (rare) |
| 154 | Cleffa | → Clefairy lv 15 (by happiness since Batch 5) | Mt. Moon (rare) |
| 155 | Igglybuff | → Jigglypuff lv 15 (by happiness since Batch 5) | Route 3 (rare) |
| 156 | Crobat | Golbat lv 35 (by happiness since Batch 5) | evolution |
| 157 | Bellossom | Gloom + Sun Stone | evolution |
| 158 | Politoed | Poliwhirl + King's Rock | evolution |
| 159 | Espeon | Eevee + Sun Stone (by happiness, morning or day, since Batch 5) | evolution |
| 160 | Umbreon | Eevee + Moon Stone (by happiness at night since Batch 5) | evolution |
| 161 | Slowking | Slowpoke + King's Rock | evolution |
| 162 | Scizor | Scyther + Metal Coat | evolution |
| 163 | Kingdra | Seadra + Dragon Scale | evolution |
| 164 | Porygon2 | Porygon + Up-Grade | evolution |
| 165 | Tyrogue | lv 20 → Hitmonlee / Hitmonchan / Hitmontop (Atk vs Def) | Rock Tunnel (rare) |
| 166 | Hitmontop | Tyrogue lv 20, Atk = Def | evolution |
| 167 | Smoochum | → Jynx lv 30 | Seafoam Islands |
| 168 | Elekid | → Electabuzz lv 30 | Power Plant |
| 169 | Magby | → Magmar lv 30 | Pokémon Mansion |
| 170 | Blissey | Chansey lv 40 (by happiness since Batch 5) | evolution |
| 171-173 | Larvitar / Pupitar / Tyranitar | lv 30 / lv 55 | Victory Road (Larvitar), Cerulean Cave (Pupitar) |
| 174-176 | Aron / Lairon / Aggron | lv 32 / lv 42 | Rock Tunnel (Aron), Victory Road (Lairon) |
| 177-179 | Bagon / Shelgon / Salamence | lv 30 / lv 50 | Seafoam Islands B4F (Bagon), Cerulean Cave (Shelgon) |
| 180 | Mime Jr. | → Mr. Mime lv 18 | Route 11 (rare) |
| 181 | Happiny | → Chansey + Oval Stone | Safari Zone |
| 182 | Munchlax | → Snorlax lv 30 (by happiness since Batch 5) | Route 12 (rare) |
| 183 | Magnezone | Magneton + Thunder Stone | evolution |
| 184 | Lickilicky | Lickitung lv 33 | evolution |
| 185 | Rhyperior | Rhydon + Protector | evolution |
| 186 | Tangrowth | Tangela lv 33 | evolution |
| 187 | Electivire | Electabuzz + Electirizer | evolution |
| 188 | Magmortar | Magmar + Magmarizer | evolution |
| 189 | Leafeon | Eevee + Leaf Stone | evolution |
| 190 | Glaceon | Eevee + Ice Stone | evolution |
| 191 | Porygon-Z | Porygon2 + Dubious Disc | evolution |
| 192 | Sylveon | Eevee + Shiny Stone | evolution |
| 193 | Annihilape | Primeape lv 35 | evolution |

The table is the batch-1 plan; the current rules and the French names are in [new-pokemon.md](new-pokemon.md).

New items (Celadon Dept. Store 4F, next to the stones and the Cable Link): Sun Stone,
Ice Stone, Shiny Stone, Oval Stone, King's Rock, Dragon Scale, Up-Grade, Dubious Disc,
Protector, Electirizer, Magmarizer.

## Testing

Headless tests with PyBoy (venv in the session scratchpad: `pip install pyboy pillow numpy`)
through `tools/gx/harness.py`: it copies the ROM to a scratch dir (`$GX_WORKDIR`), resolves
symbols and assembler constants, records an MP4 **with sound** of the run, and provides
`walk_to` (BFS on the tileset collision + NPCs, replans as the screen reveals the map),
`fly_to`, `enter`, `settle` (closes texts until the player is free), `win_battle`
(faints the enemy party after its first send-out) and event helpers.
The debug ROM boots straight into Pallet Town; a wild battle is started by writing
`wCurEnemyLevel` then `wCurOpponent` in RAM. Screenshots and videos go to
`~/Images/pokemon-gx-tests/`.
Trap: faint the enemy party only after the first send-out (`wEnemyMonSpecies` set),
otherwise the game finds no mon to send out and prints garbage.
Measured: walk 16 frames/tile, run (B) 8, bike 8, bike + B 4.

## Pitfalls found on the way (read before touching these areas)

- **ROM banks are nearly full.** Moved out to new sections: `SlidePlayerAndEnemySilhouettesOnScreen`
  (Battle Core), `engine/movie/evolution.asm` (bank1E), base stats (`SECTION "Base Stats"`,
  `evos_moves.asm` now reads them with `FarCopyData`), GX dex texts (`Pokédex Text GX`).
- **WRAM0 has 4 bytes left** (~14 at the end of batch 1; the clock took the rest, see [day-night.md](day-night.md)). Don't grow structs; derive data instead (see special split).
- **GetName** used to return TM names for any list index >= HM01: fixed (items only), which
  allows Pokémon indexes up to $C7 (must stay < OPP_ID_OFFSET = 200).
- **Debug new game** (`PrepareNewGameDebug`) had lost its `ret` in a merge and wrote
  NUM_POKEMON/8 bytes of $ff after `wPlayerStarter` (broke wStatusFlags1/2 once the dex grew).
- **Clean builds** failed on `gfx/pokemon/{front,back}/steelix*.png` (colored PNG): now grayscale.
- **Steelix dex entry** used `dw 30,02` for the height: fixed to `db 30,2`.
- **Save compatibility:** the Pokédex flags grew from 19 to 25 bytes; saves made before this batch are not compatible. Since then a save of the build before Batch 5 (`b54ff977`) must keep loading: no saved layout change, see [happiness.md](happiness.md#saved-data).
- **PyBoy writes the cartridge RAM next to the ROM**: the test harness runs a copy from the
  scratchpad. (It overwrote `pokered_debug.sav` once, before that fix.)

## Checklist

### 1. Overworld
- [x] SELECT toggles the Bicycle (`engine/overworld/bike_shortcut.asm`)
- [x] B = run on foot, 2× speed on bike (`DoBikeSpeedup`, home/overworld.asm)
- [x] doc `docs/overworld-movement.md`

### 1b. Field moves on A (added 2026-10-13)
- [x] A facing a cuttable tree → prompt CUT (tested, Vermilion)
- [x] A facing water → offer SURF (tested, Pallet Town)
- [x] A facing a boulder → offer STRENGTH (tested, Victory Road 2F)
- [x] Flash prompt in dark caves (2026-10-14)

### 2. Moves
- [x] Generate `data/moves/moves.asm` values from PokeAPI (`tools/gx/update_moves.py`, 56 moves changed)
- [x] Check type changes (Bite → Dark, Gust → Flying, Karate Chop → Fighting, Sand-Attack → Ground…)
- [x] Selfdestruct / Explosion no longer halve Defense (Gen 5+ behaviour, goes with 200 / 250 power)

### 2b. New moves (user OK 2026-10-13)
Needed so Steel / Dark / Fairy / Dragon / Ghost types get STAB moves (Sylveon would
have no Fairy move at all). Only moves whose effect already exists in the Gen 1
engine; animations reuse existing ones. Done **before** the new Pokémon so their
learnsets include them.
- [x] 24 moves (`tools/gx/add_moves.py`), IDs $A6-$BD; Metronome excludes STRUGGLE explicitly
- [x] constants, names, data (latest power / acc / PP), animations, sfx; added to Gen 1 learnsets at their latest level
- [x] doc (`docs/new-pokemon.md`)

### 3. Special split
- [x] `BaseSpecialDefense` table (152 species for now; regenerate with `tools/gx/gen_spdef.py <csv> ` once new mons are added)
- [x] Battle WRAM + compute on switch-in (player / enemy)
- [x] Stat mods: Amnesia → Sp. Def, Growth → Sp. Atk, Psychic side effect → Sp. Def, Haze, Transform, badge boost
- [x] Damage calc (+ crits, Light Screen) — tested: Psychic vs Snorlax 51 dmg split ON / 73 OFF
- [x] Status screen shows SPA / SPD (ATK DEF SPE SPA SPD, one per line)
- [x] Option page 3 "SPECIAL SPLIT ON/OFF" (`wOptions2` bit 4, set = OFF); now REGLES COMBAT MODERNE / GEN 1
- [x] doc `docs/special-split.md`

### 4. New Pokémon
- [x] Data generator `tools/gx/gen_mons.py` (one-shot, refuses to run twice; backup of the pre-run tree in the scratchpad)
- [x] Sprites (`tools/gx/convert_sprites.py`, preview `tools/gx/preview_sprites.py`) + palettes (18 new PAL_ IDs $ED-$FE, the rest reuse a close one)
- [x] Constants, names, dex order, menu icons, cries (Gen 2: Crystal cries; others: related cry with pitch/length offsets)
- [x] Evolution methods (new `EVOLVE_STAT` for Tyrogue; party-menu ABLE/NOT ABLE reads entries one by one)
- [x] New items + Celadon 4F (2nd clerk at (2,7) for trade items: wItemList holds 14 items max)
- [x] Wild encounters (slot 9 = 4 % of each area, see the table above; Shelgon: Cerulean Cave 1F slot 10)
- [x] Pokédex shows 193 entries (tested), Diploma = NUM_POKEMON - 1, Oak rating OK; tested: Tyrogue x3, Eevee x5 stones, battles vs new species

### 4b. Per-species menu icons (asked 2026-10-13)
Modern-style party icons: one 16x16 two-frame icon per species instead of the
Gen 1 icon families. Sources: Polished Crystal icons (Gen 1/2/4), Gen 3 to draw or
convert. ROM can grow to 2 MB (emulator / Retroid Pocket only).
- [x] Study party menu icon loading (OAM tiles, VRAM budget, GBC OBJ palettes)
- [x] Icons (`tools/gx/convert_icons.py`, 193 species) + per-slot GBC palettes (tested in PyBoy)
- [x] doc (section in `docs/new-pokemon.md`)

### 5. Wrap-up
- [x] README
- [x] Build both ROMs from a clean copy (identical SHA-1 to the incremental build), smoke test release ROM boot + debug ROM features in PyBoy

**Status (2026-10-13): batch complete.** ROM: 59/63 ROMX banks used (1 MB), WRAM0: 14 bytes free (4 after Batch 5).

### 6. Batch 5 (2026-11-16 / 17): French, happiness, day / night

Steps B5.1 - B5.12 of [next-batch-plan.md](next-batch-plan.md#batch-5-validated-2026-11-16).

- [x] **French** (B5.1 - B5.4): accents and elisions in the font, official pokered-fr text by a 3-way merge, GX text translated (names, dex, guide, tutor, options, Mega), dex units dm / hg, tests that no English is left ([french.md](french.md))
- [x] **Happiness** (B5.5): the struct byte `Happiness` (base 70), `ChangeHappiness` with Crystal's table and every hook, save version byte and migration ([happiness.md](happiness.md))
- [x] **Clock** (B5.6): MBC3 + TIMER cartridge, clock-set screens, 140-day cycle, lost-clock handling, title-screen reset ([day-night.md](day-night.md))
- [x] **Day / night colors** (B5.7): a computed filter with a fade, outdoor maps only ([day-night.md](day-night.md#colors-b57))
- [x] **Time-based encounters** (B5.8): 3 rates and 3 tables per grass map, reloaded when the period changes ([day-night.md](day-night.md#encounters-b58))
- [x] **Happiness evolutions** (B5.9): Crobat, Blissey, Pikachu, Clefairy, Jigglypuff, Snorlax, Espeon by day, Umbreon by night
- [x] **RETOUR / FRUSTRATION** (B5.10): two moves at the Move Tutor, power from the happiness
- [x] **Rater, haircut brothers, Daisy's grooming, follower talk, clock on the trainer card** (B5.11); nickname migration, save version 2 (B5.11b)
- [x] **Docs and verification** (B5.12): this documentation pass; 97 test scripts

### 7. Batch 6 (2026-11-17 / 30): gender, Day Care, eggs, follower views

Steps B6.0 - B6.9 of [next-batch-plan.md](next-batch-plan.md#batch-6-validated-2026-11-17); first release **6.8** ([release.md](release.md)).

- [x] **2 MB ROM** (B6.0c): MBC3 banks up to `$7f`, `bank_space.py` reports the empty banks ([tooling.md](tooling.md#rom-size--2-mb-batch-6-b60c))
- [x] **Gender** (B6.2): from the DVs and the Gen 2 ratios, shown on the status screen, the HUD, the Day Care party menu, alphas included ([breeding.md](breeding.md#gender-b62))
- [x] **Save v3** (B6.3): the 257-byte GX extension block in SRAM, converted from v0 / v1 / v2 at the first CONTINUE ([breeding.md](breeding.md#save-v3-b63))
- [x] **Eggs** (B6.4): `EGG` pseudo-species, picture, icon, every reader of the species list checked ([breeding.md](breeding.md#eggs-b64))
- [x] **Second Day Care slot and breeding** (B6.5 - B6.6): the old woman, Crystal's compatibility and odds, inherited DVs and egg moves, the old man on Route 5 ([breeding.md](breeding.md#breeding-engine-b66))
- [x] **Hatching** (B6.7): egg cycles while walking, the scene, nickname, happiness 120 ([breeding.md](breeding.md#hatching-b67))
- [x] **Follower views** (B6.8 / B6.8b): front, back and side for 193 species, in banks `$40-$44` ([follower.md](follower.md#views-b68-b68b))
- [x] **Colours per species** (B6.9a): the follower and the party menu icons ([follower.md](follower.md#colours-b69))
- [x] **Release pipeline**: BPS patches against the English Red, checked upgrade path from 5.11 ([release.md](release.md))
- Final review of the whole batch (`~/Pokemon-GX/reviews/b6-final-review.md`): its findings are fixed in the commits after the follower views; 150 test scripts.

### 8. Batch 7 (from 2026-11-29): natures and modern EVs

Steps B7.0 - B7.7 of [next-batch-plan.md](next-batch-plan.md#batch-7-validated-2026-11-29); design in [batch7-natures-plan.md](batch7-natures-plan.md), as built in [natures.md](natures.md). Not delivered yet: the run on a real save and the delivery (B7.8); the reviews are done and fixed.

- [x] **Data** (B7.1, B7.2): EV yields from PokeAPI, the 25 natures with French names, ZINC and PIERRE STASE; `CalcStat` moved to ROMX (ROM0 100 -> 345 bytes free)
- [x] **Save v4** (B7.3): six EVs and a nature byte in the struct (same sizes), EV gain with the caps 252 / 510, vitamins and ZINC, migration of every Pokémon of an old save (PC boxes, party, both Day Care slots, eggs), keyed main checksum so older builds refuse the file ([natures.md](natures.md#migration-save-version-4), [happiness.md](happiness.md#version-scheme))
- [x] **Natures in the stats** (B7.4): +10 % / -10 % after the +5, wild, trainer (hash), mirror match, Megas, Sp. Def with its own EV, the party recomputed at the migration
- [x] **Status screen** (B7.5): the nature, red / blue labels, the DV / EV panel with the total ([status-screen.md](status-screen.md))
- [x] **Link cable** (B7.6): the Gen 1 wire format plus a side channel, so Red / Blue / Yellow still trade with GX ([natures.md](natures.md#link-cable-b76))
- [x] **Everstone** (B7.7): PIERRE STASE from the Day Care old woman, the holder's nature goes to the egg ([breeding.md](breeding.md#everstone-b77))
- Reviews: B7.3, B7.4, B7.6, B7.7 and the whole batch reviewed and fixed (the final review found that the Cable Club exchange overwrote the save version: fixed at the source, and a 6.x file is identified by its content, [natures.md](natures.md#version-byte-of-a-plain-file)); 173 test scripts.

## Next batch

Batch 8 shipped as 8.0 ([batch8-plan.md](batch8-plan.md)) and Batch 9 as 9.0: held items, 127 abilities, weather and ATTRACTION, save v5 ([batch9-plan.md](batch9-plan.md), [release.md](release.md)). The next batch is not planned yet; follow-ups: [next-ideas.md](next-ideas.md).

Detailed plan: [next-batch-plan.md](next-batch-plan.md).
