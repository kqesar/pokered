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
- For pokémons which evolve by trade, we have a new item named "Cable Link" which can be buy at CeldanMart on the same floor which stone
- Reduce artificial save delay
- Options menu on 3 pages: bike / surf music, Pokémon sprite style and color palette (Red, Yellow or GBC), special split ([docs/options.md](docs/options.md))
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

- **Battles**: BATTLE RULES option, GEN 1 or MODERN (per-move physical / special split, modern critical hits, sleep, freeze, paralysis, poison and catch formula) ([docs/battle-rules.md](docs/battle-rules.md)); Gen 6+ type chart ([docs/type-chart.md](docs/type-chart.md)); smarter trainer AI that switches out ([docs/trainer-ai.md](docs/trainer-ai.md)); the FIGHT menu shows category, power, accuracy and effectiveness marks
- **Difficulty**: NORMAL or HARD, and an optional level cap, chosen at New Game ([docs/difficulty.md](docs/difficulty.md))
- **Post-game**: new Elite Four and Champion teams for rematches, a Battle Maniac and Prof. Oak in the lobby, random trainers ([docs/post-game-battles.md](docs/post-game-battles.md)); the whole Pokédex can be completed alone ([docs/pokedex-completion.md](docs/pokedex-completion.md))
- **Wild Pokémon**: shiny Pokémon with the Gen 2 rule and a Shiny Charm for a complete Pokédex ([docs/shiny.md](docs/shiny.md)); rare alpha Pokémon, stronger with perfect DVs ([docs/alpha-pokemon.md](docs/alpha-pokemon.md)); richer fishing tables
- **Mega Evolution** (post-game): 20 forms, KEY STONE from Prof. Oak, MEGA STONES at Celadon Dept. Store 4F, START in the FIGHT menu; post-game Lance and the Champion mega evolve too ([docs/mega-evolution.md](docs/mega-evolution.md))
- **Follower Pokémon** (option, page 4): the lead party Pokémon walks behind the player; A in front of it plays its cry ([docs/follower.md](docs/follower.md))
- **60 fps overworld** (option, page 4): the map scrolls every frame while walking, at the same speed ([docs/overworld-60fps.md](docs/overworld-60fps.md))
- **Moves**: Move Tutor, Move Reminder and Move Deleter in Saffron ([docs/move-tutor.md](docs/move-tutor.md)); reusable TMs in a TM CASE that takes one bag slot ([docs/tm-case.md](docs/tm-case.md)); a box under the TM case, bag, shop and tutor lists shows a move's type, power, accuracy, PP and category ([docs/move-info-box.md](docs/move-info-box.md)); CUT, FLY, SURF, STRENGTH and FLASH usable by any Pokémon that can learn the HM, without teaching it ([docs/overworld-movement.md](docs/overworld-movement.md))
- **Quality of life**: a PC (Pokémon and items) in the START menu, Repel prompt, experience for catches, EXP. SHARE option, quieter low HP alarm, faster Surf ([docs/quality-of-life.md](docs/quality-of-life.md)); Day Care that trains by badge, teaches missed moves and evolves ([docs/daycare.md](docs/daycare.md))
- **Information**: Pokédex pages with base stats, evolutions and fishing spots ([docs/pokedex-pages.md](docs/pokedex-pages.md)); DVs on the status screen with SELECT ([docs/status-screen.md](docs/status-screen.md)); a GX guide in Viridian City's Pokémon Center and Celadon Dept. Store 4F ([docs/gx-guide.md](docs/gx-guide.md))
- **Tooling**: `make check` (text widths, ROM space) and headless PyBoy tests with videos ([docs/tooling.md](docs/tooling.md), [tools/gx/tests](tools/gx/tests/README.md))

Saves made before the 193-entry Pokédex are not compatible.

## Credits

- Gen 2 sprites, palettes, cries and the shiny animation: [pret/pokecrystal](https://github.com/pret/pokecrystal)
- Gen 4+ sprites and the party menu icons: [Polished Crystal](https://github.com/Rangi42/polishedcrystal) and its artists
- Gen 3 sprites: [pret/pokeemerald](https://github.com/pret/pokeemerald), converted to 4 shades
- Gen 3 party icons: Gen 8 box icons from [PokeAPI/sprites](https://github.com/PokeAPI/sprites), reduced to 16x16 by hand
- Pokémon data: [PokeAPI](https://github.com/PokeAPI/pokeapi)
- Color engine: pokered-gbc


## See also

- [**Wiki of pokered**][wiki] (includes [tutorials][tutorials])

For other pret projects, see [pret.github.io](https://pret.github.io/).

[wiki]: https://github.com/pret/pokered/wiki
[tutorials]: https://github.com/pret/pokered/wiki/Tutorials
