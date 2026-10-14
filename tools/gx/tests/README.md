# GX scripted tests

Headless PyBoy runs built on [`../harness.py`](../harness.py). Each script drives the
debug ROM through a feature and prints the values it checks; with `video=True` it
records `~/Images/pokemon-gx-tests/<name>.mp4` (with sound) plus PNG snapshots.

```sh
python -m venv /tmp/gxvenv && /tmp/gxvenv/bin/pip install pyboy pillow numpy
make                                   # both ROMs
GX_WORKDIR=/tmp/gxwork /tmp/gxvenv/bin/python tools/gx/tests/c_move_tutor.py
```

| Script | Feature | Checks |
|--------|---------|--------|
| `a2_league.py [rematch\|first]` | Elite Four / Champion teams | enemy party of the 5 League battles, played through the real rooms |
| `c_move_tutor.py` | Move Tutor / Reminder / Deleter | moves and money after each service |
| `g1_other_fossil.py` | post-game second fossil | Helix Fossil given once after the League |
| `g14_fishing.py [casts]` | rod tables | species fished with the Good Rod (Pallet) and the Super Rod (Cerulean Cave) |
| `t11_type_chart.py` | Gen 6+ type chart | multiplier applied in 9 battles |
| `t12_battle_rules.py [N]` | modern battle rules (unit) | stats, crit / miss / thaw / catch rates over N calls |
| `t12_battle_scenarios.py` | modern battle rules (battles) | option screen, wake-up turn, poison, thaw, capture |
| `g3_trainer_ai.py` | trainer AI (unit) | move choices, party ratings, switch decisions |
| `g3_smart_switch_battle.py` | trainer AI (battle) | Bruno withdraws Hitmontop for Steelix |
| `g2_new_game.py` | New Game settings (release ROM) | HARD + level cap chosen in Oak's speech |
| `g2_difficulty.py` | HARD and level cap | caps, level bonus, Rare Candy, HARD trainer battle |
| `q3_quality_of_life.py` | phase 3 | reusable TMs, Repel prompt, catch exp, PC, low HP alarm, Surf speed |
| `q3_bill_and_mart.py` | phase 3 | Bill gives the BOX LINK, one TM copy in shops |
| `p4_exp_share.py` | EXP. SHARE option | exp of a non-fighter with the option OFF / ON |
| `g6_pokedex_pages.py` | Pokédex pages | base stats and evolution pages of 4 species (page counts checked) |
| `s1_shiny.py` | shiny Pokémon | DV rule, shiny colors and sparkle in battle, status screen |
| `g8_post_game_battles.py` | post-game battles | random trainers and the mirror match |
| `g9_daycare.py` | Day Care | exp per step with badges, missed moves with the forget dialog, evolution, level cap at withdrawal |
| `g10_dv_viewer.py` | DV / stat exp panel | SELECT on the status screen (menu and battle): values, boxes restored, page 2, battle screen back |
| `t17_gx_guide.py` | GX guide NPC | topic menu, every text page (cursor, no character under the ▼), CANCEL |
| `g6_area_fishing.py` | Pokédex AREA | super rod maps listed (unit, every fished species), nests of Horsea / Seadra |
