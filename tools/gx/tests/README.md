# GX scripted tests

The game is French (Batch 5): the tests assert the labels and texts the game prints, quoted below as
they appear ([docs/french.md](../../../docs/french.md)).

Headless PyBoy runs built on [`../harness.py`](../harness.py). Each script drives the
debug ROM through a feature and prints the values it checks; with `video=True` it
records `~/Images/pokemon-gx-tests/<feature>/<name>.mp4` (with sound) plus PNG
snapshots. `GX_OUT` replaces `~/Images/pokemon-gx-tests`, `GX_VIDEO=0` turns the
videos off (the CI does both).

Scripts live in one folder per feature, named after the `docs/` page that describes
it (`daycare/` → [docs/daycare.md](../../../docs/daycare.md)); the harness writes the
screenshots and videos of a script to the folder of the same name.

```sh
python -m venv /tmp/gxvenv && /tmp/gxvenv/bin/pip install -r tools/gx/requirements.txt
make                                   # both ROMs
GX_WORKDIR=/tmp/gxwork /tmp/gxvenv/bin/python tools/gx/tests/move-tutor/c_move_tutor.py
GX_PYTHON=/tmp/gxvenv/bin/python GX_WORKDIR=/tmp/gxwork tools/gx/run_tests.sh   # every test, 4 at a time (GX_JOBS), summary with times
tools/gx/video_sheet.py ~/Images/pokemon-gx-tests/shiny/s2_shiny_showcase.mp4 sheet.png 0 30 1
```

| Script | Feature | Checks |
|--------|---------|--------|
| `post-game-battles/a2_league.py [rematch\|first]` | Elite Four / Champion teams | enemy party of the 5 League battles, played through the real rooms |
| `move-tutor/c_move_tutor.py` | Move Tutor / Reminder / Deleter | moves and money after each service |
| `pokedex-completion/g1_other_fossil.py` | post-game second fossil | Helix Fossil given once after the League |
| `new-pokemon/g14_fishing.py [casts]` | rod tables | species fished with the Good Rod (Pallet) and the Super Rod (Cerulean Cave) |
| `type-chart/t11_type_chart.py` | Gen 6+ type chart | multiplier applied in 9 battles |
| `type-chart/t11b_type_colors.py` | move animation colours | `TypeColorTable` vs the type constants (source and both ROMs), then Absorb / Mega Drain / Ember / Water Gun and Ember forced to each of the 19 types: OAM palette of the type-coloured sprites |
| `battle-rules/t12_battle_rules.py [N]` | modern battle rules (unit) | stats, crit / miss / thaw / catch rates over N calls |
| `battle-rules/t12_battle_scenarios.py` | modern battle rules (battles) | option screen, wake-up turn, poison, thaw, capture |
| `trainer-ai/g3_trainer_ai.py` | trainer AI (unit) | move choices, party ratings, switch decisions |
| `trainer-ai/g3_smart_switch_battle.py` | trainer AI (battle) | Bruno withdraws Hitmontop for Steelix |
| `difficulty/g2_new_game.py` | New Game settings (release ROM) | DIFFICILE + level cap chosen in Oak's speech |
| `difficulty/g2_difficulty.py` | DIFFICILE and level cap | caps, level bonus, Rare Candy, DIFFICILE trainer battle |
| `quality-of-life/q3_quality_of_life.py` | phase 3 | reusable TMs, Repel prompt, catch exp, PC, low HP alarm, Surf speed |
| `quality-of-life/q3_bill_and_mart.py` | phase 3 | Bill links the PC, one TM copy in shops (into the TM case) |
| `quality-of-life/p4_exp_share.py` | MULTI EXP. option (`BIT_EXP_SHARE`) | exp of a non-fighter with the option NON / OUI |
| `pokedex-pages/g6_pokedex_pages.py` | Pokédex pages | base stats and evolution pages of 4 species (page counts checked) |
| `shiny/s1_shiny.py` | shiny Pokémon | DV rule, shiny colors and sparkle in battle, status screen |
| `post-game-battles/g8_post_game_battles.py` | post-game battles | random trainers and the mirror match |
| `post-game-battles/b512_gym_rematch.py` | gym leader rematches | the 7 leaders after the League: short French challenge, rematch team and leader number, short end text, no badge / TM text nor TM again, default map script |
| `daycare/g9_daycare.py` | Day Care | exp per step with badges, missed moves with the forget dialog, evolution, level cap at withdrawal |
| `status-screen/g10_dv_viewer.py` | DV panel | SELECT on the status screen (menu and battle): values, boxes restored, page 2, battle screen back |
| `gx-guide/t17_gx_guide.py` | GX guide NPC | topic menu, every text page (cursor, no character under the ▼), RETOUR |
| `pokedex-pages/g6_area_fishing.py` | Pokédex AREA | super rod maps listed (unit, every fished species), nests of Horsea / Seadra |
| `quality-of-life/q7_pc_box.py` | PC (START menu) | entries before / after Bill, full-height box, wrap, PC over the map, back to the menu, Cable Club |
| `new-pokemon/e_hoenn_icons.py` | Gen 3 party icons | both frames of the 6 icons in VRAM equal the `.2bpp`, party menu capture |
| `move-info-box/g12b_move_info_box.py` | move info box under lists | box text vs move data (bag, battle bag, TM shop, tutor; GEN 1 / MODERN), frame, tiles restored, ATTAQ accuracy rounding |
| `overworld-movement/f6_field_moves_no_hm.py` | field moves without HMs | party menu lists vs learnsets, 4-entry limit, prompt helper, FLY, SURF prompt end to end |
| `quality-of-life/b42_tm_case.py` | TM case | machines to the case, one BOITE CT, older-save migration, list order, info box, NON / teach, back to the bag, battle, PC, empty |
| `overworld-movement/b44_overworld_60fps.py` | 60 fps overworld | options page 4, frames per step and scroll per frame (walk, run, bike, bike + B), sprites, map scripts, ledge arc, Pewter escort, spinner, door |
| `overworld-movement/b44b_60fps_side_by_side.py` | 60 fps overworld (video) | 30 and 60 fps side by side at 60 fps, same cell after each run |
| `overworld-movement/b44c_speed_change_mid_step.py` | Step end after a speed change (B4.4c) | the bike flag poked at an odd walk counter, at 30 and 60 fps: the step still ends on the next tile (`ExtraWalkAdvancement`), no walk counter wrap, no crash |
| `follower/b45_follower.py` | follower Pokémon | path, facing, per-frame position at 30 / 60 fps, talking, START menu, bike, fainted, option, new and shiny lead, door, connection, grass, ledge, battle |
| `follower/b69_follower_colours.py` | follower and party menu icon colours (B6.9) | ROM table, palette 6 for 193 species normal and shiny, named species' hues, day / morning / night, RED / YELLOW styles, reload after menus / battle / fly / new lead, party menu icon palettes and the egg |
| `follower/b68_back_view.py` | follower back view (B6.8) | ROM table (front, back, side: 384 bytes) for 193 species, VRAM tiles 0-23, back tiles unmirrored going up, 2 frames at 30 / 60 fps and standing, direction kept, egg, tall grass, map connection |
| `follower/b68b_four_views.py` | follower views in 4 directions (B6.8b) | VRAM = the built `.2bpp` for 9 species, tiles / flags / mirroring after each step, standing, 2 frames per direction at 30 / 60 fps, menus / battle / warp, connections in 4 directions, tall grass, party menu icons unchanged; the clip `b68b_walk.gif` |
| `mega-evolution/b46_mega.py` | Mega Evolution | START refused / ◆MEGA X / Y / none, Mewtwo X (stats from the formula, types, HUD, party untouched), once per battle, back in after a switch, Lance's Mega Salamence, Oak's KEY STONE, the 4F stone counters |
| `alpha-pokemon/a5_alpha.py` | alpha Pokémon | intro text, level, DVs, deeper cry, EXP boost, caught DVs, plain and static encounters |
| `french/b51_french_glyphs.py` | French font (B5.1) | code points of the accents / elisions, VRAM tiles = `font.png` in the START menu, party, bag, Pokédex, status screen, trainer card and battle, no clash with the EXP bar, sheet decoded back by `screen_text`, Pokédex m / k / g tiles |
| `french/b52_french_tour.py` | Official French text (B5.2) | screen tour with captures: title, New Game (player names, naming screen), START menu, bag, party, status screen (2 pages), Pokédex entry (TAI / PDS, m / kg tiles), trainer card, save box (TEMPS clear of the OUI/NON border), PC, battle menu and "ennemi" after the name, shop with "¥" after the price |
| `french/b52_english_scan.py` | No English left (B5.2) | every game string of the sources scanned for common English words, (upper-case names included) except a short allowlist of strings that are the same in French; the charmap has no English contraction nor feet / inches tile |
| `french/b54_names_consistency.py` | Item / move / species names in the text (B5.4) | every place the text spells a table name with other spaces, dots or dashes (CHARME CHROMA vs CHARMECHROMA), no pre-French English item name left; no emulator |
| `french/b54_dex_period.py` | Pokédex final period (B5.4) | the 193 entries end with one "." and no "..", last line within 18 tiles; rendered last page of Bulbasaur, Rhydon, Mew, Steelix, Crobat, Munchlax, Lickilicky and Sylveon has a single period |
| `french/b5p_proofread.py` | Proofreading of the GX French text (Batch 5 polish) | no English species name in a dialogue, CELADOPOLE (CELADON only in MANOIR CELADON), "..." not "…" in dialogues, no word cut before a pronoun, no "peut peut-être", MULTI EXP as the item, "dresseur" lower case, GAME BOY brand in the DMG text, Oak's mega hint, official Or / Argent / Cristal wording of the rater and Daisy; no emulator |
| `french/b5p_trade_dialogue.py` | In-game trade dialogue (Batch 5 polish) | the Route 2 trader (ABRA for M.MIME): offer, NON, wrong mon, the trade (cable text, "échange ... contre", thanks), the after-trade line; MARCEL received at happiness 70 |
| `french/b53_scripts_dialogues.py` | French map-script text (B5.3) | Bill's PC link, Game Designer + CHARMECHROMA, Cinnabar fossil, Indigo Plateau lobby (Oak's GEMME SESAME and rematch offer, Battle Maniac), SURF / COUPE prompts, DIFFICILE menu string; key phrases asserted, dialogues captured |
| `french/b53_ui_screens.py` | GX interface in French (B5.3) | captures and French strings of New Game settings (NORMAL / DIFFICILE box), the 4 OPTION pages, party / status (modern split and GEN 1, DV panel), Pokédex GX pages, GX guide, Move Tutor / Reminder / Deleter with the info box, TM case (empty too), Celadon mart, mega prompt, DMG error text; the PV / N / arrow HUD tiles equal the graphics files |
| `happiness/r1_return_unit.py` | Return / Frustration (B5.10, unit) | move data, French names, tables; power for every happiness 0-255 on both sides, minimum 1; loaders; damage formula; physical with GEN 1 / MODERN |
| `happiness/r2_return_battle.py` | Return / Frustration (B5.10, battles) | damage at 0 / 70 / 255, ATTAQ menu power and names, the enemy using them, Mirror Move, forced and random Metronome |
| `happiness/r3_return_tutor.py` | Return / Frustration (B5.10, Move Tutor) | compatibility of every species, prices, 26-entry list, info box, paid flow, refused mon, already known |
| `happiness/r4_return_transform.py` | Return / Frustration and Transform | both sides keep their own happiness; what Transform copies; power right after |
| `french/b53_data.py` | French GX data (B5.3) | names fit their fields (species 10, items and moves 12, Pokédex categories 10), Pokédex texts 2 pages of 3 lines within 18 / 17 tiles, no English left; screens: Pokédex entry (name, category, both pages) of Crobat, Blissey, Espeon, Tyranitar and Annihilape, the bag, a battle against a GX species and the FIGHT menu of a mega-evolved Mewtwo with the GX moves |
| `shiny/g17_shiny_charm.py` | Shiny Charm | gift with the Diploma (texts, once), 1 roll without / 3 with the charm, shiny roll kept |
| `save-compat/b5_old_save.py` | old-save compatibility (B5) | save made by the build before Batch 5 (`fixtures/b54ff977.sav` + `.json`, rebuilt by `make_old_save.py --regenerate`; also the old save of the `day-night` tests): the 12 bytes Batch 5 took are 0 in the file, CONTINUE asks the time exactly once and writes it to the file at once (file = old one but clock, version, happiness), happiness 70 and `wGXSaveVersion` raised, 20 RAM regions byte for byte (happiness byte skipped, play time and event / pokédex bits loose), map and coordinates, a step, START > SAVE, reload RAM + clock: not asked again, time went on, compare again. Release ROM only: the debug ROM has no CONTINUE |
| `save-compat/b5_nick_rename.py` | save version 2 (B5) | default English nicknames of the old fixture (party, box, day care) at version 0, 1 and 2: French after CONTINUE for 0 and 1 (custom, other-species and truncated nicknames untouched), version 2 untouched, SAVE + reload keeps it; Hall of Fame records (SRAM bank 0) renamed the same way in the recorded teams only (50 at most) |
| `save-compat/b63_layout.py` | SRAM extension block layout (B6.3, no emulator) | `sGXExtPlay` `$b530` bank 1, saved copy +128, checksum +256, 257 bytes inside the bank, field offsets (day care slot 1 + 11 + 11 + 33, flags, steps, compatibility, 69 reserved), main save area, Hall of Fame and PC boxes unmoved, the 4 routines and 3 flag bits, both ROMs |
| `save-compat/b63_v3_migration.py` | save version 3 (B6.3) | v0 (`b54ff977.sav`), v1 (crafted), v2 (`fixtures/v2_205ed4d4.sav`, made by `make_v2_save.py --regenerate`) and v2 with noise in the block's place: after CONTINUE version 3, both copies 0, checksum `$ff`, happiness and typed nicknames kept, the 16 regions of the JSON equal; a block saved with START > SAVE (file checks: both checksums, banks 0 / 2 / 3 and the rest of bank 1 unchanged), reloaded, and a play copy changed before a reset is replaced by the saved one |
| `save-compat/b63_corruption.py` | corrupted extension block (B6.3) | a valid version 3 file damaged 8 ways (data, checksum, erased, zeros, noise, last byte, play copy only, control): CONTINUE without the "file data destroyed" text, both copies cleared (play-copy damage: saved copy loaded), rest of the save equal, then a new block saved and reloaded |
| `save-compat/b63_new_game.py` | New Game and the block (B6.3) | NEW GAME over a version 3 save: play copy 0, saved copy still the old block; reset: CONTINUE brings the old game and block back; saved over it: block 0 with checksum `$ff`, main checksum right |
| `save-compat/b63_power_cut.py` | power cut during a save (B6.3) | deposit simulated (party mon removed, slot 2 in use in the play copy), SRAM captured at the entry of `SaveCurrentBoxData` and `SavePartyAndDexData`: main checksum right, old party and old block (never the deposit); CONTINUE on the capture: the mon in the party only; the complete save has the new party and block |
| `happiness/h1_happiness_table.py` | happiness (B5.5, unit) | every Crystal event at 50 / 150 / 220 and at the thresholds, saturation, battle copy, faint and gym events |
| `happiness/h2_battle_hooks.py` | happiness in battle | level up (once per level-up), X item, faint (foe 15 and 45 levels above), gym leader battle, other trainer |
| `happiness/h3_item_hooks.py` | happiness from the bag | Rare Candy (and evolution), vitamins, TM (HM and refusal give nothing) |
| `happiness/h4_field_hooks.py` | happiness on the map | poison faint, step counter (512 / 1024 real steps, map change, saturation), Move Tutor |
| `happiness/h5_base_and_storage.py` | happiness base and storage | base 70 (wild struct, capture, box, gift, in-game trade), catch rate maths, PC, Day Care, Moon Stone |
| `happiness/h6_save_migration.py` | happiness save format | old save (version 0, catch rates, SRAM boxes) migrated to 70 and version 1, checksums, version 1 left alone |
| `happiness/h7_double_faint.py` | happiness, double faint | Self-Destruct of the player (foe seen first) and of the foe: one faint event |
| `happiness/h8_link_trade.py` | happiness, cable trade | the received mon starts at 70 whatever the partner's struct byte (catch rate 45, 220, 0, 255), everything else as sent, full party refused, call order in the Trade Center |
| `happiness/h9_link_battle.py` | happiness, link battle | `ChangeHappiness` leaves everything alone (party and battle copy) while `wLinkState` is `LINK_STATE_BATTLING`, works in every other state, gym hook too |
| `day-night/b58_data.py` | time-based wild data (B5.8) | 3 rates + 3 tables of 10 on every grass map, valid species / levels, the 4 % slot in the 3 tables, the day table = the old one, files = generator output, Crystal patterns, surf single |
| `day-night/b58_layout.py` | wild data in the ROM | wGrassRate / wGrassMons layout and saved size unchanged, the ROM bytes of all 248 maps = the sources, both ROMs |
| `day-night/b58_tables.py` | grass table per period | every grass map at 07:00 / 12:00 / 22:00 / 03:00: map load and `UpdateTime` reload give the period's rate and table, same period untouched, surf data and no-grass maps left alone |
| `day-night/b58_clock_switch.py` | period change in the grass | Route 1 standing and walking across 17:59 / 3:59 / 9:59 / 23:59: the table switches (or not) without a map change |
| `day-night/b58_encounters.py` | encounters by period | 360 engine rolls per period (night: Zubat never Pidgey, day: the reverse), slot shares, rate, real night battles incl. a forced alpha |
| `day-night/b58_dex_area.py` | Pokédex AREA by period | FindWildLocationsOfMon of 12 species at 3 periods vs the tables, Zubat's town map |
| `day-night/b58_water_fishing.py` | surf and fishing | the same surf tables and species at every period, Super / Good Rod |
| `day-night/b58_old_save.py` | old save with time-based tables | a pre-Batch 5 save loads, gets the right table on Route 1; patched as a Route 1 save of the old engine it gets the night table |
| `happiness/b59_evolution_data.py` | happiness evolutions (B5.9, ROM data) | constants, the six restored lines, Eevee's 8 entries, the whole table walked by entry size, learnsets equal to the source |
| `happiness/b59_level_up_evolution.py` | happiness evolutions | Golbat 0-255 by Rare Candy (gain first), the 219 / 220 threshold alone, stones ignore happiness, every restored line, won battles |
| `happiness/b59_eevee_time.py` | Eevee by time of day | Espeon / Umbreon at 12 hours around 04:00, 10:00, 18:00, happiness bands, the six stones at any hour, Sun / Moon Stone doing nothing |
| `happiness/b59_stone_menu.py` | party menu APTE / PAS APTE | every stone on three parties: APTE exactly when the data lists the stone |
| `happiness/b59_dex_pages.py` | Pokédex evolution pages | BONHEUR / BONHEUR JOUR / BONHEUR NUIT for Eevee, Golbat, Chansey and the other lines (captures) |
| `happiness/b59_learnsets.py` | learnsets after the evolutions | moves learned after an evolution, wild move sets of 25 species |
| `happiness/b511_units.py` | rater, haircut and daily-flag code (B5.11, unit) | tiers for 0-255, brothers' data vs Crystal's, `HaircutRoll` on 256 bytes, `RefreshDailyFlags` (new day, 139 -> 0, 140-day blind spot), layout |
| `happiness/b511_rater.py` | happiness rater (B5.11) | Fan Club dialogue at the 12 tier edges, first mon rated, nothing changes |
| `happiness/b511_haircut.py` | haircut brothers (B5.11) | days (two weeks), prices, gains, once a day, NON / B / money edge, 255, day wrap |
| `happiness/b511_daisy.py` | Daisy's grooming (B5.11) | 15:00-15:59 only, per band, once a day, old scripts intact, wrap |
| `happiness/b511_npc_layout.py` | new NPCs (B5.11) | object / text tables of the 4 changed maps, reachable cells |
| `happiness/b511_texts.py` | new French texts (B5.11, static) | glyphs, vocabulary, spacing, endings, tiers, width linter |
| `follower/b511_follower_talk.py` | follower remark (B5.11) | six happiness tiers at their edges, cry, new lead |
| `day-night/b511_trainer_card_clock.py` | trainer card clock (B5.11) | weekday + HH:MM, 7 days, 25 times, offset, wrap, static while open |
| `save-compat/b511_old_save_daily.py` | daily flags on an old save (B5.11) | 3 bytes 0, Daisy grooms, SAUVER, reload keeps flag and day, next day again |
| `happiness/b5_merge_interactions.py` | Batch 5 steps together | Espeon / Umbreon with the colors on (3 palette styles, 4 hours), the old save's Return 28 / Frustration 74 at happiness 70, the trainer card untinted at night / morning, daily flags with a day + period change (and the 139 -> 0 wrap) |
| `gx-guide/t17b_viridian_guide.py` | GX guide in Viridian | same topic menu in Viridian Pokémon Center, RETOUR |
| `shiny/s2_shiny_showcase.py` | shiny showcase | one battle, both sides shiny (2 sparkles, colors), status screen ★ — a video to watch |
| `day-night/b56_layout.py` | MBC3 clock (B5.6) | header `$10`, no `$6000` write left, saved clock bytes inside the old `ds` filler, old save sizes |
| `day-night/b56_rtc_timing.py` | RTC access timing (review) | every RTC access of `GetClock` / `SetClock` 8+ M-cycles after the previous one (4 µs in double speed), from the machine code; no emulator |
| `day-night/b56_time_of_day.py` | clock | 24 hours, boundaries 3:59 / 9:59 / 17:59 / 23:59 crossed by the running clock, offset carries, 30 and 60 fps walking, `UpdateTime` called from a test |
| `day-night/b56_days.py` | clock | midnight, weekday, `wStartDay`, 140-day wrap, 256 bit, day 511 |
| `day-night/b56_clock_set_screen.py` | clock-set screens (video) | New Game: French texts, boxes and arrows, wrap-around, NON, offsets, Oak goes on |
| `day-night/b56_clock_variants.py` | clock-set screens | ~50 scripted answers against awkward RTC values, all weekdays / hours, response text per period |
| `day-night/b56_save_reload.py` | save + power cycle | time kept, 4 h off counted, day to night while off, clock keeps running |
| `day-night/b56_title_reset.py` | Down+Select+B | clock set again from the title screen, saved; other combinations do nothing; Up+Select+B unchanged |
| `day-night/b56_rtc_lost.py` | lost clock | halted / overflowed / impossible (hours 30, seconds 60) RTC at boot: reset to 0 and kept halted (still noted after a power cycle without answer), CONTINUE asks again, once; the answer starts the clock and clears the flags |
| `day-night/b57_filter.py` | time-of-day colours (B5.7) | filters in ROM = the formula, model sanity (night vs Crystal's), buffers at day / morning / night = formula on the data, palette 7 and the data untouched, brightness on screen |
| `day-night/b57_styles.py` | colours, 3 styles | GBC / RED / YELLOW at the 3 periods, style change at night, text palette untouched |
| `day-night/b57_fade.py` | colour fade | every frame sampled: 17:59 / 3:59 / 9:59 crossed by the clock, 23:59 no fade, all 6 period pairs, 7 steps + final each exactly the formula, one per 4 frames, waits for the end of a step |
| `day-night/b57_transitions.py` | colours across warps and battles | house at night = day colours, out = night with no fade, connection, FLY, wild battle untinted, no day colour on any frame |
| `day-night/b57_menus.py` | menus at night | START menu, dialogue, bag and OPTION show only the text palette in the 3 styles; party / Pokédex / card / status untinted; emote and player contrast |
| `day-night/b57_follower.py` | follower colours | object palette 6 tinted at the 3 periods and styles, new and shiny lead, evening fade |
| `day-night/b57_fps60.py` | colours at 60 fps | idle and walking frames never run the filter or rebuild tables, fade at 60 fps, walking at the boundary |
| `day-night/b57_maps.py` | which maps are tinted | 28 maps (town / route / forest / plateau tinted; houses, shops, gyms, caves, gates, tower, ships not), day, indoor boundary, stale clock at load |
| `day-night/b57_palette_commands.py` | palette commands | each SET_PAL_* clears the tint, the overworld one restores it in the 3 styles, `ClearTimeTint` keeps registers, battle default command |
| `day-night/b57_showcase.py` | colours showcase | 45 captures (5 spots x 3 periods x 3 styles) and a contact sheet in `~/Images/pokemon-gx-tests/day-night/` |
| `tooling/b60c_rom_size.py` | 2 MB ROM (B6.0c) | both ROMs: file size 2 MiB, header `$10` / `$06` / `$03`, header and global checksums, `Rom2MBCheck` in bank `$7f`; the map lists 128 banks with >= 1 MB free in `$40-$7f`, `bank_space.py` reports it; both ROMs boot; banks `$40` / `$45` / `$7f` read through the MBC3 register equal the file, and `gx.call` of a routine in bank `$7f` returns that bank |
| `tooling/release_bps.py` | Release patches (B6.8) | BPS round trip on synthetic cases, wrong base / damaged / truncated patch refused; `save_compat` per source from the save versions, a wrong `--save-compat` refused, the English Red base name, every README credit in the release credits; with `GX_BASE_ROM` also the real ROMs ([docs/release.md](../../../docs/release.md)) |
| `save-compat/delivered_upgrade.py` | Delivered save, upgrade and way back (B6.8) | the save of the delivered 5.11 build (`fixtures/v2_ee879cef.sav`, made by `make_delivered_save.py --regenerate`) with the current ROM: CONTINUE, 16 regions identical, upgrade to the current version, SAVE, reload; part B (the old ROM opens the new save, no egg) is skipped without the history of `ee879cef` |
| `save-compat/make_*.py` | Fixture generators, not tests | `make_old_save.py`, `make_v2_save.py` and `make_delivered_save.py` rebuild the save fixtures with `--regenerate` and only print SKIP otherwise |
| `breeding/b61_data.py` | breeding data (B6.1) | static, no emulator: 5 tables of 193 entries in one bank, ROM bytes = `breeding.asm` (and PokeAPI with `GX_POKEAPI=<csv dir>`), Crystal's thresholds / groups / cycles of known species, `EggSpecies` = lowest stage reached through the ROM's evolutions, Undiscovered / Ditto / genderless / single-gender lists, egg move lists |
| `gender/b62_gender_unit.py` | Gender rule (B6.2, unit) | `GetGender` for 256 indexes x 256 (Attack DV, Speed DV) pairs against a Python model (loop run in WRAM), thresholds, registers kept, invalid indexes, glyphs of `PlaceGenderChar` |
| `gender/b62_hud.py` | Gender in the battle HUDs (B6.2) | enemy HUD: status in column 6, gender (9,1), alpha mark (10,1); player HUD: status in column 14, gender (17,8) read from the party struct (Transform ignored); every status, level 100, genderless, enemy Transform; captures |
| `gender/b62_status_screen.py` | Gender on the status screen (B6.2) | ♂ / ♀ at (18,0) next to the shiny star at (19,0) for genderless, female, male, shiny female and shiny male; captures |
| `alpha-pokemon/b62_alpha_gender.py` | Alpha gender (B6.2) | `RollAlphaDVs` / `IsAlphaWildMon` for every ratio class and every species, then real encounters with the alpha and gender rolls forced: DVs, HUD marks, Master Ball catch keeps the gender |
| `breeding/b64_reader_audit.py` | Eggs (B6.4, static) | every source that reads `wPartySpecies` / `wBoxSpecies` is reviewed (file, count, why EGG is safe); the species tables have the EGG entry, `PlayCry` / palette / icon special cases |
| `breeding/b64_egg_matrix.py` | Eggs (B6.4, unit) | `IsPartyMonEgg`, name / dex / evolution entries, healing, happiness, field moves, `PartyMenuChosen` in the 9 menu types, battle text, counts, PC rule, rater happiness and index, Hall of Fame numbers, follower |
| `breeding/b64_egg_screens.py` | Eggs (B6.4, screens) | party menu and submenu of an egg, the 4 status notes and the 7x7 picture, ORDRE, Potion refused, PC deposit refusal / store / take out, review sheet |
| `breeding/b64_egg_fixes.py` | Eggs (B6.4, review fixes) | Fan Club rater names the mon it rates (real scene), Repel threshold (`TryDoWildEncounter`, `GetRepelLevel`), `LoadMonData` header of an egg, `HealParty` PP Up pass, shiny egg lead for the follower; `GX_ROM_DIR=<older build>` shows the failures and names the captures `before` |
| `breeding/b64_egg_pc.py` | Eggs (B6.4, Bill's PC) | no level for an egg in the PC lists, RELACHER refuses an egg, deposit / withdraw loops with eggs and twins (same struct as a real mon), full party / full box |
| `breeding/b64_daycare_eggs.py` | Eggs (B6.4, Day Care) | the gentleman: one mon and eggs is "only one POKéMON", an egg is refused in his menu, a mon is kept with the eggs untouched |
| `breeding/b64_egg_battle.py` | Eggs (B6.4, battle) | first mon out is not an egg, battle submenu, SWITCH refused, STATS, white-out with eggs (isolated, then a real battle), mirror match without eggs, battle sheet |
| `breeding/b65_two_slots.py` | Day Care second slot (B6.5) | the real scripts of both keepers with the roles swapped (KADABRA, PIDGEY): deposit, the other slot byte for byte, `1 + badges` exp per step in both slots, withdrawal (level, fee `(levels + 1) x 100`, full HP, missed move, evolution), level cap on slot 2 |
| `breeding/b65_edge_cases.py` | Day Care second slot (B6.5) | introductions, NON, B, HM move, egg (menu stays), one mon / one mon and eggs, not enough time / money, NON to the price, full party (the mon stays), six impossible slot 2 contents emptied, a name and an OT name without terminator, the move list repaired (bad id dropped, the rest moves up with its PP) or the slot emptied |
| `breeding/b65_npc_layout.py` | Day Care room (B6.5) | `Daycare_Object` bytes in the ROM, sprites, chair tiles, door free, the cell in front of each keeper, the right dialogue per keeper |
| `breeding/b65_screens.py` | Day Care screens (B6.5) | gender under each name in the Day Care party menus (nothing for genderless / egg / START menu), the old woman's dialogue, review sheet `b65_review_sheet.png` |
| `breeding/b65_old_save.py` | Day Care and saves (B6.5, release ROM) | version 2 fixture: slot 2 empty and the gentleman's mon withdrawable, both slots filled, steps, START > SAVE (checksums), reload (slots and exp as saved), withdrawal then reset without saving |
| `breeding/b65_power_cut.py` | Day Care and power cuts (B6.5, release ROM) | RAM captured during the save after a real deposit and a real withdrawal: old party with old block, never both nor neither; complete saves right |
| `breeding/b66_compat_unit.py` | Breeding compatibility (B6.6, unit) | `CheckBreedmonCompatibility` for 57 x 57 species in 7 variants (22,743 pairs: Undiscovered, Ditto, genderless, same gender, inbred DVs, same trainer, order swapped) against a model of Crystal's rules read from the ROM tables, named cases, the chances 80 / 40 / 30 / 10 |
| `breeding/b66_egg_roll.py` | The draw for an egg (B6.6, unit) | `Random` forced (`breeding_tools.ForcedRandom`): `BreedingUpdate` (new pair: 150-255 steps, 254 / 177 cached; incompatible, inbred, egg waiting, draw running, emptied slot), `DayCareStep` (one step less, no draw before 0, new steps, ready, countdown stopped), every roll 0-255 at every boundary of the odds: exactly 80 / 40 / 30 / 10 eggs of 256 |
| `breeding/b66_egg_creation.py` | The egg (B6.6, unit) | `CreateEgg` with the draws forced: species of the line (Pichu, Happiny, Munchlax, Mime Jr., Tyrogue...), level 5, EGG in the list, 0 HP, cycles, OT, OEUF, exp, stats, PP, Pokédex bits, slots untouched, full party; Nidoran 128 / 128; the whole (Attack, Speed) grid of the DVs with the mother in either slot; Ditto in either slot; shiny pairs (8 / 512 = 1/64); 834 move sets of 75 species against a model (egg moves, level-up moves the mother knows, TMs, shifting, PP) |
| `breeding/b66_old_man.py` | The old man and the keepers (B6.6) | Route 5 through the real scripts: no pair, the five remarks, egg ready: NON / full party / OUI (egg in the party, jingle once, draw restarts), a second talk, a damaged block; the keepers refuse while an egg waits; deposits start and withdrawals stop the draw; 3 steps with the draws forced, the egg given; review sheet `b66_review_sheet.png` |
| `breeding/b66_old_save.py` | Breeding and the save (B6.6, release ROM) | the version 2 save: block empty, a pair kept, START > SAVE (draw running), reload, egg ready saved, the egg given then a reset without saving (ready again, not in the party), given again, saved, loaded: the egg byte for byte |
| `breeding/b66_old_man_legacy.py` | Old man on a save without breeding bytes (B6.6 review) | both slots in use, state 0: the remark by compatibility (254 / 128 / 0) and the draw started (150-255 steps), none for an incompatible pair |
| `breeding/b67_hatch_steps.py` | Egg cycle (B6.7) | `EggStep` unit (carry, mon with happiness 1, six eggs, empty party), the `$80` boundary of `HappinessStep`, 272 real steps with the counter checked after each (scene at exactly 16 + 256), two eggs at once, box egg and Day Care untouched, battle and START menu in the middle |
| `breeding/b66_egg_rate_smoke.py` | Egg rate with the real `Random` (B6.6 review) | 1500 `BreedEggDraw` calls at compatibility 254: 25-37 % eggs (31.25 % expected), many distinct step counts |
| `breeding/b67_hatch_modes.py` | Egg cycle at 60 fps and on the bike (B6.7) | each mode in a fresh boot: the counter and the egg after every step, counted from the position |
| `breeding/b67_hatch_result.py` | What an egg becomes (B6.7) | 14 species: struct byte for byte against Python's stat formula (stats scrambled first), HP full, happiness 120, moves, PP, OT, nickname, Pokédex bits, money; shiny and normal colors differ |
| `breeding/b67_hatch_scene.py` | Hatching scene (B6.7) | sounds and music, 4 cracks, 8 shell pieces, every text, no stale box, map and tileset VRAM back, NON / OUI with typed names, follower (egg lead, hatched lead, shiny), PC deposit / withdraw, a battle; `b67_review_sheet.png` and `b67_hatch.gif` |
| `breeding/b67_hatch_save.py` | Egg cycle and the save (B6.7, release ROM) | v2 save with no egg untouched over the boundary; saved in the middle of the countdown, loaded: hatch exactly 256 steps later; reset without saving: the saved state |
| `breeding/b67_hatch_review.py` | B6.7 review fixes | a hatch while surfing or on the bike leaves the walk state, `hTileAnimations` and the music as they were, the wobble never tears (3 poses, matching halves in every frame), the map, the player's sprite and the NPCs are back on the first frame without the window |

Checks without an emulator (`make check`, see [docs/tooling.md](../../../docs/tooling.md)):
`tools/gx/check_text.py` (text widths) and `tools/gx/bank_space.py` (ROM space).
