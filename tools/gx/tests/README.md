# GX scripted tests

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
| `battle-rules/t12_battle_rules.py [N]` | modern battle rules (unit) | stats, crit / miss / thaw / catch rates over N calls |
| `battle-rules/t12_battle_scenarios.py` | modern battle rules (battles) | option screen, wake-up turn, poison, thaw, capture |
| `trainer-ai/g3_trainer_ai.py` | trainer AI (unit) | move choices, party ratings, switch decisions |
| `trainer-ai/g3_smart_switch_battle.py` | trainer AI (battle) | Bruno withdraws Hitmontop for Steelix |
| `difficulty/g2_new_game.py` | New Game settings (release ROM) | HARD + level cap chosen in Oak's speech |
| `difficulty/g2_difficulty.py` | HARD and level cap | caps, level bonus, Rare Candy, HARD trainer battle |
| `quality-of-life/q3_quality_of_life.py` | phase 3 | reusable TMs, Repel prompt, catch exp, PC, low HP alarm, Surf speed |
| `quality-of-life/q3_bill_and_mart.py` | phase 3 | Bill links the PC, one TM copy in shops (into the TM case) |
| `quality-of-life/p4_exp_share.py` | EXP. SHARE option | exp of a non-fighter with the option OFF / ON |
| `pokedex-pages/g6_pokedex_pages.py` | Pokédex pages | base stats and evolution pages of 4 species (page counts checked) |
| `shiny/s1_shiny.py` | shiny Pokémon | DV rule, shiny colors and sparkle in battle, status screen |
| `post-game-battles/g8_post_game_battles.py` | post-game battles | random trainers and the mirror match |
| `daycare/g9_daycare.py` | Day Care | exp per step with badges, missed moves with the forget dialog, evolution, level cap at withdrawal |
| `status-screen/g10_dv_viewer.py` | DV panel | SELECT on the status screen (menu and battle): values, boxes restored, page 2, battle screen back |
| `gx-guide/t17_gx_guide.py` | GX guide NPC | topic menu, every text page (cursor, no character under the ▼), CANCEL |
| `pokedex-pages/g6_area_fishing.py` | Pokédex AREA | super rod maps listed (unit, every fished species), nests of Horsea / Seadra |
| `quality-of-life/q7_pc_box.py` | PC BOX (START menu) | entries before / after Bill, full-height box, wrap, PC over the map, back to the menu, Cable Club |
| `new-pokemon/e_hoenn_icons.py` | Gen 3 party icons | both frames of the 6 icons in VRAM equal the `.2bpp`, party menu capture |
| `move-info-box/g12b_move_info_box.py` | move info box under lists | box text vs move data (bag, battle bag, TM shop, tutor; GEN 1 / MODERN), frame, tiles restored, FIGHT accuracy rounding |
| `overworld-movement/f6_field_moves_no_hm.py` | field moves without HMs | party menu lists vs learnsets, 4-entry limit, prompt helper, FLY, SURF prompt end to end |
| `quality-of-life/b42_tm_case.py` | TM case | machines to the case, one TM CASE, older-save migration, list order, info box, NO / teach, back to the bag, battle, PC, empty |
| `overworld-movement/b44_overworld_60fps.py` | 60 fps overworld | options page 4, frames per step and scroll per frame (walk, run, bike, bike + B), sprites, map scripts, ledge arc, Pewter escort, spinner, door |
| `overworld-movement/b44b_60fps_side_by_side.py` | 60 fps overworld (video) | 30 and 60 fps side by side at 60 fps, same cell after each run |
| `follower/b45_follower.py` | follower Pokémon | path, facing, per-frame position at 30 / 60 fps, talking, START menu, bike, fainted, option, new and shiny lead, door, connection, grass, ledge, battle |
| `mega-evolution/b46_mega.py` | Mega Evolution | START refused / MEGA X / Y / none, Mewtwo X (stats from the formula, types, HUD, party untouched), once per battle, back in after a switch, Lance's Mega Salamence, Oak's KEY STONE, the 4F stone counters |
| `alpha-pokemon/a5_alpha.py` | alpha Pokémon | intro text, level, DVs, deeper cry, EXP boost, caught DVs, plain and static encounters |
| `french/b51_french_glyphs.py` | French font (B5.1) | code points of the accents / elisions, VRAM tiles = `font.png` in the START menu, party, bag, Pokédex, status screen, trainer card and battle, no clash with the EXP bar, sheet decoded back by `screen_text`, Pokédex m / k / g tiles |
| `shiny/g17_shiny_charm.py` | Shiny Charm | gift with the Diploma (texts, once), 1 roll without / 3 with the charm, shiny roll kept |

Checks without an emulator (`make check`, see [docs/tooling.md](../../../docs/tooling.md)):
`tools/gx/check_text.py` (text widths) and `tools/gx/bank_space.py` (ROM space).
| `gx-guide/t17b_viridian_guide.py` | GX guide in Viridian | same topic menu in Viridian Pokémon Center, CANCEL |
| `shiny/s2_shiny_showcase.py` | shiny showcase | one battle, both sides shiny (2 sparkles, colors), status screen ★ — a video to watch |
| `day-night/b56_layout.py` | MBC3 clock (B5.6) | header `$10`, no `$6000` write left, saved clock bytes inside the old `ds` filler, old save sizes |
| `day-night/b56_time_of_day.py` | clock | 24 hours, boundaries 3:59 / 9:59 / 17:59 / 23:59 crossed by the running clock, offset carries, 30 and 60 fps walking, `UpdateTime` called from a test |
| `day-night/b56_days.py` | clock | midnight, weekday, `wStartDay`, 140-day wrap, 256 bit, day 511 |
| `day-night/b56_clock_set_screen.py` | clock-set screens (video) | New Game: French texts, boxes and arrows, wrap-around, NO, offsets, Oak goes on |
| `day-night/b56_clock_variants.py` | clock-set screens | ~50 scripted answers against awkward RTC values, all weekdays / hours, response text per period |
| `day-night/b56_old_save.py` | old saves | save from `b54ff977` loads, asks the time once, saves it, rest byte for byte identical |
| `day-night/b56_save_reload.py` | save + power cycle | time kept, 4 h off counted, day to night while off, clock keeps running |
| `day-night/b56_title_reset.py` | Down+Select+B | clock set again from the title screen, saved; other combinations do nothing; Up+Select+B unchanged |
| `day-night/b56_rtc_lost.py` | lost clock | halted / overflowed RTC at boot asks again, once; flags cleared by the answer |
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
