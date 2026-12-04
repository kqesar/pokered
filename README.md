# Pokémon GX

Pokémon Gx have the goal to purpose the more updated version of pokemon 1G

For the moment, the features are:

- Same palette that pokecrystal
- Pokemon uses gen 2 sprites (front and back)
- The fast text is instant
- The debug party is updated
- The specific music for biking and surfing is removed
- The audio use crysaudio and Gen 2 sound
- New types (fairy, steel, dark)
- Pokemons have the new types (exemple magneti become electrik/steel)
- For pokémons which evolve by trade, we have a new item named "Cable Link" (CABLE LINK) which can be bought at the Celadon Dept. Store (CELADOPOLE) on the same floor which stone
- Reduce artificial save delay
- OPTION menu on 4 pages: bike / surf music, Pokémon sprite style and color palette (Red, Yellow or GBC), battle rules, MULTI EXP, 60 fps, follower ([docs/options.md](docs/options.md))
- 41 new Pokémon: every evolution and pre-evolution of a Gen 1 Pokémon (Gen 2 to Gen 9: Crobat, Scizor, Magnezone, Sylveon, Annihilape, the babies…) plus the Larvitar, Aron and Bagon lines, with their latest stats, learnsets and Pokédex entries. The Pokédex now has 193 entries ([docs/new-pokemon.md](docs/new-pokemon.md))
- 11 new evolution items sold at Celadon Dept. Store 4F (Sun / Ice / Shiny / Oval Stone, King's Rock, Dragon Scale, Up-Grade, Dubious Disc, Protector, Electirizer, Magmarizer), with a second clerk for the trade items
- Tyrogue evolves into Hitmonlee, Hitmonchan or Hitmontop depending on its Attack and Defense
- 24 new moves for the Steel, Dark, Fairy, Dragon and Ghost types (Crunch, Iron Tail, Moonblast, Outrage, Shadow Ball…)
- Every move uses its latest power, accuracy, PP and type (Bite is Dark, Gust is Flying…)
- Special split: Special becomes Sp. Atk and a new Sp. Def stat is used against special moves, as in Gen 2. It can be turned off at any time in the options ([docs/special-split.md](docs/special-split.md))
- SELECT gets on / off the Bicycle; hold B to run, or to ride twice as fast ([docs/overworld-movement.md](docs/overworld-movement.md))
- Press A in front of a tree, water or a boulder to use CUT, SURF or STRENGTH directly, as in the modern games
- Every Pokémon has its own colored mini icon in the party menu, as in the modern games

Since then:

- **Battles**: REGLES COMBAT option, GEN 1 or MODERNE (per-move physical / special split, modern critical hits, sleep, freeze, paralysis, poison and catch formula) ([docs/battle-rules.md](docs/battle-rules.md)); Gen 6+ type chart ([docs/type-chart.md](docs/type-chart.md)); smarter trainer AI that switches out ([docs/trainer-ai.md](docs/trainer-ai.md)); the ATTAQ menu shows category, power, accuracy and effectiveness marks
- **Difficulty**: NORMAL or DIFFICILE, and an optional level cap, chosen at New Game ([docs/difficulty.md](docs/difficulty.md))
- **Post-game**: new Elite Four and Champion teams for rematches, a Battle Maniac and Prof. Oak in the lobby, random trainers ([docs/post-game-battles.md](docs/post-game-battles.md)); the whole Pokédex can be completed alone ([docs/pokedex-completion.md](docs/pokedex-completion.md))
- **Wild Pokémon**: shiny Pokémon with the Gen 2 rule and a Shiny Charm for a complete Pokédex ([docs/shiny.md](docs/shiny.md)); rare alpha Pokémon, stronger with the best DVs their gender allows ([docs/alpha-pokemon.md](docs/alpha-pokemon.md)); richer fishing tables
- **Mega Evolution** (post-game): 20 forms, the GEMME SESAME from Prof. Oak (CHEN), the MEGA-GEMMES at Celadon Dept. Store 4F, START in the ATTAQ menu; post-game Lance and the Champion mega evolve too ([docs/mega-evolution.md](docs/mega-evolution.md))
- **Follower Pokémon** (option, page 4): the lead party Pokémon walks behind the player in the four directions (front, back and side views for all 193 species, with each species' own colours, shiny ones included); A in front of it plays its cry and gives a remark by its happiness ([docs/follower.md](docs/follower.md))
- **Gender, Day Care and eggs** (Batch 6): male and female Pokémon (status screen, battle HUD, the Day Care party menu, alphas); a second Day Care slot run by the old woman; the old man on Route 5 hands over an EGG when two compatible Pokémon get on, with inherited moves and DVs, hatching while walking with a short scene and a nickname; save format 3 ([docs/breeding.md](docs/breeding.md))
- **60 fps overworld** (option, page 4): the map scrolls every frame while walking, at the same speed ([docs/overworld-60fps.md](docs/overworld-60fps.md))
- **Moves**: Move Tutor, Move Reminder and Move Deleter in Saffron ([docs/move-tutor.md](docs/move-tutor.md)); reusable TMs in a BOITE CT (TM case) that takes one bag slot ([docs/tm-case.md](docs/tm-case.md)); a box under the TM case, bag, shop and tutor lists shows a move's type, power, accuracy, PP and category ([docs/move-info-box.md](docs/move-info-box.md)); CUT, FLY, SURF, STRENGTH and FLASH usable by any Pokémon that can learn the HM, without teaching it ([docs/overworld-movement.md](docs/overworld-movement.md))
- **Hidden Power** (PUISS. CACHEE): a Special move of power 60 whose type comes from the user's DVs, as in Crystal; taught by the Move Tutor to 186 species, shown with its real type in the FIGHT menu ([docs/hidden-power.md](docs/hidden-power.md))
- **Quality of life**: a PC (Pokémon and items) in the START menu, Repel prompt, experience for catches, MULTI EXP option, quieter low HP alarm, faster Surf ([docs/quality-of-life.md](docs/quality-of-life.md)); Day Care that trains by badge, teaches missed moves and evolves ([docs/daycare.md](docs/daycare.md))
- **Information**: Pokédex pages with base stats, evolutions and fishing spots ([docs/pokedex-pages.md](docs/pokedex-pages.md)); DVs on the status screen with SELECT ([docs/status-screen.md](docs/status-screen.md)); a GX guide in Viridian City's Pokémon Center and Celadon Dept. Store 4F ([docs/gx-guide.md](docs/gx-guide.md))
- **French** (Batch 5): the whole game is in French (the official pokered-fr text, plus the translated GX text, names and Pokédex); English is gone ([docs/french.md](docs/french.md))
- **Happiness** as in Crystal: every Pokémon has a happiness value that grows by walking, levelling up, vitamins and gym battles, and drops when it faints; friendship evolutions are back (Golbat, Chansey, Pichu, Cleffa, Igglybuff, Munchlax, Espeon by day, Umbreon by night), the RETOUR / FRUSTRATION moves at the Move Tutor, the happiness rater in the Vermilion Fan Club, the haircut brothers and Daisy's grooming ([docs/happiness.md](docs/happiness.md))
- **Natures and EVs** (Batch 7): the 25 natures (+10 % / -10 % on two stats, shown on the status screen with coloured labels), EVs instead of stat exp, ZINC for the Sp. Def, the PIERRE STASE at the Day Care; the 21 **AROMATES** (AROM. MODESTE...) sold at Celadon Dept. Store 5F once the League is beaten change a Pokémon's nature ([docs/natures.md](docs/natures.md))
- **Batch 8**: the real 13-letter names (POING METEORE, ECLAT MAGIQUE, DRACO-SOUFFLE, PIERRE SOLEIL, CHARME CHROMA...) with a FIGHT menu shifted one column ([docs/move-info-box.md](docs/move-info-box.md#13-letter-names-b82)); bosses (gym leaders, Elite Four, rival, Champion, Giovanni) have hand-picked natures, and Giovanni is back in his gym after the League for a rematch, while post-game Lance and the Champion say a line before their Mega Evolution ([docs/natures.md](docs/natures.md#boss-natures-b85)); a Pokémon traded between two GX games keeps its happiness ([docs/natures.md](docs/natures.md#happiness-in-a-trade-b86)); evolution and hatching are staged as in Gen 3: a white silhouette on a night-blue screen, spiralling sparkles, a flash, then the new Pokémon in its real (shiny) colours, and B still cancels an evolution ([docs/evolution.md](docs/evolution.md)); Batch 8 plan and as-built notes: [docs/batch8-plan.md](docs/batch8-plan.md)
- **Batch 9** (9.0): held items as in Gen 2 (LEFTOVERS, FOCUS BAND, the berries, LIFE ORB, SHELL BELL... 20 new items; EVERSTONE, KING'S ROCK and METAL POWDER gain their effect), given and taken from the OBJET menu, held by wild and boss Pokémon, active in both rule sets ([docs/held-items.md](docs/held-items.md), [docs/held-items-ui.md](docs/held-items-ui.md)); 127 abilities of the modern games with the hidden ability for alphas and breeding, active under MODERN rules, including the Mega Evolution abilities ([docs/abilities.md](docs/abilities.md)); status page 3 (item, capture ball, ability) ([docs/status-page3.md](docs/status-page3.md)); weather (RAIN DANCE, SUNNY DAY, SANDSTORM, SNOWSCAPE and 15 weather abilities) and ATTRACT, five new moves in all ([docs/weather.md](docs/weather.md)); save format 5 ([docs/save-v5.md](docs/save-v5.md)); Batch 9 plan and as-built notes: [docs/batch9-plan.md](docs/batch9-plan.md)
- **Day and night** as in Crystal: the cartridge's real-time clock (MBC3), set once in Oak's speech, drives morning / day / night; outdoor maps wear Crystal's own morning and night colours (lit windows at night) with a fade, wild Pokémon change with the time of day, and the trainer card shows the day and the time ([docs/day-night.md](docs/day-night.md))
- **Batch 10** (10.0): modern types and base stats for every species, the 151 included (Clefairy and Clefable Fairy, Jigglypuff and Wigglytuff Normal / Fairy, Mr. Mime Psychic / Fairy, Magnemite and Magneton Electric / Steel; 57 species with the stats of today), refreshed in the party at CONTINUE and in boxes and the Day Care when taken out; no save change ([docs/types.md](docs/types.md)); MODERN rules: Steel cannot be poisoned, Electric cannot be paralysed (moves, side effects, abilities), fixed-damage moves respect the type chart ([docs/battle-rules.md](docs/battle-rules.md#modern-type-immunities-of-status-and-fixed-damage-moves-m1)); two 10.0 games keep the modern types in a link battle, older builds and Red / Blue / Yellow get the Gen 1 types for the seven changed species ([docs/link-protocol.md](docs/link-protocol.md#types-and-stats-the-data-level-100)); the Route 22 gate is a four-door hall ([docs/route22-hub.md](docs/route22-hub.md)); Giovanni's rematch has an ending; Crystal's night palettes also reach the Kanto doors and windows ([docs/day-night.md](docs/day-night.md))
- **Release 11.0**: the colours of each species (Crystal's, shiny included) and the trainer palettes by class; Yellow, the healer in the forest; EZ-Flash and Goomba support; the PC items in their own save block (save v6, [docs/save-v6-plan.md](docs/save-v6-plan.md))
- **Tooling**: `make check` (text widths, ROM space) and headless PyBoy tests with videos ([docs/tooling.md](docs/tooling.md), [tools/gx/tests](tools/gx/tests/README.md))

Save v5 (9.0) is a one-way upgrade, like v4: the file is converted at the first start, and an older build then reports it as destroyed ([docs/save-v5.md](docs/save-v5.md)). Saves made before the 193-entry Pokédex are not compatible. A save made by the build just before Batch 5 (English, no clock, no happiness) still loads: CONTINUE asks the time once, every Pokémon starts at happiness 70, and default English nicknames become French ([docs/happiness.md](docs/happiness.md#version-scheme)).

Save v6 (11.0) is one-way too: the file is converted at the main menu, and 10.0 or any older build then reports it as destroyed ([docs/save-v6-plan.md](docs/save-v6-plan.md)).

## Credits

- Gen 2 sprites, palettes (the colours of each species, normal and shiny, included, and the morning and night colours of the outdoor maps, lit windows and roof colour pairs included), cries and the shiny animation, and the layout of the Route 22 hub (after Crystal's `VICTORY_ROAD_GATE`): [pret/pokecrystal](https://github.com/pret/pokecrystal). Its script engine (the commands, the standard scripts, the engine flag table, the trainer and fruit tree scripts) is the model of the script VM ([docs/script-vm.md](docs/script-vm.md))
- Gen 4+ sprites and the party menu icons: [Polished Crystal](https://github.com/Rangi42/polishedcrystal) and its artists
- Gen 3 sprites: [pret/pokeemerald](https://github.com/pret/pokeemerald), converted to 4 shades
- Follower views (front, back, side): reduced from the overworld sprites of [rh-hideout/pokeemerald-expansion](https://github.com/rh-hideout/pokeemerald-expansion) (RHH, Rom Hacking Hideout; commit `f878591`, 1.17.2) and their artists, see [docs/follower.md](docs/follower.md#views-b68-b68b)
- Gen 3 party icons: Gen 8 box icons from [PokeAPI/sprites](https://github.com/PokeAPI/sprites), reduced to 16x16 by hand
- Pokémon data (modern types and base stats included), abilities and held items: [PokeAPI](https://github.com/PokeAPI/pokeapi) (commit `2829e849`)
- French texts of held items, abilities, weather and the standard scripts (Pokémon Center nurse, bookshelves, signs, fruit trees): [gb-mobile/pokecrystal-mobile-fra](https://github.com/gb-mobile/pokecrystal-mobile-fra) (Crystal FR)
- Color engine: pokered-gbc
- French text and layout: [einstein95/pokered-fr](https://github.com/einstein95/pokered-fr)
- Characters of Pokémon Yellow (the game: sprites, scenes, trigger cells, music cue): [pret/pokeyellow](https://github.com/pret/pokeyellow); their French lines: [Narishma-gb/pokeyellow-fr](https://github.com/Narishma-gb/pokeyellow-fr)
- Yellow ("JAUNE"): the straw-hat healer is a character of the manga Pokémon: La Grande Aventure (Pocket Monsters Special) by Hidenori Kusaka and Mato (Shogakukan); her team, powers and story beats follow the manga, the scenes are ours. No official sprite exists: her battle picture is a hand edit of art that is already in the game ([pret/pokered](https://github.com/pret/pokered)'s Gen 2 bug catcher picture), her overworld sprite is drawn by hand after the design of [Skeizerr](https://www.deviantart.com/skeizerr/art/Pokemon-Trainer-Yellow-Sprite-Overworld-777945174)'s manga-faithful overworld sprite (wide straw hat with a green band, tunic; "Free to use"), see [docs/yellow.md](docs/yellow.md)
- Happiness, real-time clock, time-of-day encounters and the clock-set screens: ported from [pret/pokecrystal](https://github.com/pret/pokecrystal); the trainer party format (a flags byte per party, then a level and a species per Pokémon and optional fields) and the trainer class kept apart from the species ids follow its trainer data


## See also

- [**Wiki of pokered**][wiki] (includes [tutorials][tutorials])

For other pret projects, see [pret.github.io](https://pret.github.io/).

[wiki]: https://github.com/pret/pokered/wiki
[tutorials]: https://github.com/pret/pokered/wiki/Tutorials
