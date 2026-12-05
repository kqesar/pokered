# Johto species import (Lot 13, first slice)

> **Wired in Lot 13a:** the staging data below is now in the real tables ([johto-species-data.md](johto-species-data.md)); `johto_staging/manifest.json` is the input of `tools/gx/johto_species/wire.py`, the staging `.asm` files are no longer the source of anything built (graphics, `cries.asm` and `icons_views.asm` still are, for Lot 13b). The open decisions at the end are resolved there: the 17 abilities are stage V (data, no effect), the relatives' evolutions stay as the table of "Decisions" 4 (4 items added), Kleavor and Unown's forms stay out.

`tools/gx/johto_species/` lifts the data of **94 species** into **staging** folders: the 78 Gen 2 species GX lacks and 16
cross-generation relatives. Nothing is linked into the ROM: the 16-bit species engine arrives in Lot 11
([johto-engine-plan.md](johto-engine-plan.md), "10.5d as built", model H), so the output is GX-format text and PNG files
that Lot 11/13 will wire, and the release ROM is byte-identical (`make check`, SHA-1 unchanged).

```sh
cd tools/gx && python3 -m johto_species --rhh <pokeemerald-expansion checkout at f878591d> [--stats modern|crystal]
GX_WORKDIR=/var/tmp/gx/x python3 tools/gx/tests/johto/b13_species_import.py     # no emulator
```

| Output | What |
|---|---|
| `data/pokemon/johto_staging/` | `base_stats/<species>.asm` (GX layout), `evos_moves.asm`, `names.asm`, `names_english.asm`, `dex_entries.asm`, `dex_text.asm`, `base_special_defense.asm`, `ev_yields.asm`, `abilities.asm`, `wild_items.asm`, `breeding.asm`, `tutor_compat.asm`, `cries.asm`, `palettes.asm`, `follower_palettes.asm`, `pics.asm`, `icons_views.asm`, `constants.asm`, `manifest.json` (every field and its source) |
| `gfx/pokemon/johto_staging/` | `gsfront/`, `gsback/` (4-shade PNGs, built into `.pic` by the Makefile rule when wired), `icons/` (16x32), `follower_views/` (16x96) |
| `~/Images/pokemon-gx-tests/johto/species_import_sheet.png` | contact sheet: front, back, icon, 3 follower views per species |

The lists are in national dex order. Dex numbers and species ids are Lot 11's: the files use constants (`DEX_CHIKORITA`,
`CHIKORITA`) and `Johto`-prefixed table labels.

## What was reused (nothing was rewritten)

| Data | Lifted from | Through |
|---|---|---|
| Base stats (hp, atk, def, spd, **sat -> GX Special**, **sdf -> BaseSpecialDefense**), catch rate, base exp, growth, gender, egg cycles, egg groups | PokeAPI at the pin of `gen_modern_stats.py` (decision: modern for every species); pokecrystal `data/pokemon/base_stats` stays the cross-check (`--stats crystal`) | `build.py` (`crystal.py` for the 78 species' other data) |
| Level-up learnsets, evolutions, egg moves | pokecrystal `evos_attacks.asm`, `egg_moves.asm` | `crystal.py`, GX evolution formats (`EVOLVE_ITEM` carries the min level 1, `EVOLVE_TRADE` too) |
| Cries | pokecrystal `cries.asm` (a header over base cries GX has since crysaudio) | `crystal.py` |
| Pictures and normal / shiny colours | pokecrystal `gfx/pokemon/*/front.png`, `back.png`, `shiny.pal` | `convert_sprites.py` functions (`strip_first_frame`, `gray_from_indexed4`) |
| French names, categories, heights, weights, Pokédex texts | pokecrystal-mobile-fra (`names.asm`, `dex_entries/`) | `crystal.py`; the text is copied verbatim |
| English names | pokecrystal `names.asm` | `crystal.py` |
| Abilities (slot 1, slot 2, hidden), EV yields, wild held items, TM / HM and tutor compatibility | PokeAPI at the pin of Batches 7-9 (`2829e849`) | `pokeapi.py`, the same rules as `gen_abilities.py`, `gen_ev_yields.py`, `gen_wild_items.py`, the TM flags and `gen_tutor.py` |
| Types | PokeAPI latest | GX's chart is the modern one, and every species added after Kanto has its modern types |
| Relatives: stats, learnset, French name and text | PokeAPI latest (`gen_mons.py`'s rules) | `build.py` |
| Relatives: pictures | Polished Crystal (15 of 16), pokecrystal16-danielolivaw (Ursaluna) | `convert_sprites.py` functions |
| Party icons | Polished Crystal `gfx/icons` (as `convert_icons.py` did for Kanto); Dudunsparce from pokeemerald-expansion | `convert_icons.gen3_icon` |
| Follower views and colours | pokeemerald-expansion (RHH) at `f878591d`, as for Kanto | `follower_views.auto_views`, `gen_follower_palettes` (redirected to the staging icons) |
| Text-width check | `tools/gx/check_text.py` | `make check` scans the staging text too |

## The 94 species

**78 Gen 2 species** (national #152-251 minus the 22 GX already has: Pichu, Cleffa, Igglybuff, Crobat, Bellossom,
Politoed, Espeon, Umbreon, Slowking, Scizor, Kingdra, Porygon2, Tyrogue, Hitmontop, Smoochum, Elekid, Magby,
Blissey, Larvitar, Pupitar, Tyranitar, Steelix) and **16 relatives**, by the rule of `new-pokemon.md` (every
evolution and pre-evolution of a Gen 2 species, except the ones that only exist as a regional form): Azurill, Wynaut, Ambipom, Mismagius, Honchkrow, Bonsly, Mantyke, Weavile, Togekiss, Yanmega, Gliscor, Mamoswine, Wyrdeer, Ursaluna, Farigiraf, Dudunsparc.

Left out on purpose: cursola (Galarian Corsola), sneasler (Hisuian Sneasel), overqwil (Hisuian Qwilfish), clodsire (Paldean Wooper) (regional forms only), and Kleavor, a relative of Scyther (Gen 1), which the Gen 1 rule of Batch 5 did not add either. Both are one line each to add if wanted.

| # | FR | EN | Types | HP/Atk/Def/Spe/SpA/SpD | Abilities | EV (HP..SpD) | Moves missing in GX | Pics |
|---|---|---|---|---|---|---|---|---|
| 152 | GERMIGNON | CHIKORITA | Grass | 45/49/65/45/49/65 | Overgrow/Leaf Guard | 000001 | 4 | pokecrystal |
| 153 | MACRONIUM | BAYLEEF | Grass | 60/62/80/60/63/80 | Overgrow/Leaf Guard | 001001 | 2 | pokecrystal |
| 154 | MEGANIUM | MEGANIUM | Grass | 80/82/100/80/83/100 | Overgrow/Leaf Guard | 001002 | 2 | pokecrystal |
| 155 | HERICENDRE | CYNDAQUIL | Fire | 39/52/43/65/60/50 | Blaze/Flash Fire | 000100 | 3 | pokecrystal |
| 156 | FEURISSON | QUILAVA | Fire | 58/64/58/80/80/65 | Blaze/Flash Fire | 000110 | 1 | pokecrystal |
| 157 | TYPHLOSION | TYPHLOSION | Fire | 78/84/78/100/109/85 | Blaze/Flash Fire | 000030 | 1 | pokecrystal |
| 158 | KAIMINUS | TOTODILE | Water | 50/65/64/43/44/48 | Torrent/Sheer Force | 010000 | 2 | pokecrystal |
| 159 | CROCRODIL | CROCONAW | Water | 65/80/80/58/59/63 | Torrent/Sheer Force | 011000 | 1 | pokecrystal |
| 160 | ALIGATUEUR | FERALIGATR | Water | 85/105/100/78/79/83 | Torrent/Sheer Force | 021000 | 1 | pokecrystal |
| 161 | FOUINETTE | SENTRET | Normal | 35/46/34/20/35/45 | Run Away/Keen Eye/Frisk | 010000 | 2 | pokecrystal |
| 162 | FOUINAR | FURRET | Normal | 85/76/64/90/45/55 | Run Away/Keen Eye/Frisk | 000200 | 0 | pokecrystal |
| 163 | HOOTHOOT | HOOTHOOT | Normal/Flying | 60/30/30/50/36/56 | Insomnia/Keen Eye/Tinted Lens | 100000 | 2 | pokecrystal |
| 164 | NOARFANG | NOCTOWL | Normal/Flying | 100/50/50/70/86/96 | Insomnia/Keen Eye/Tinted Lens | 200000 | 2 | pokecrystal |
| 165 | COXY | LEDYBA | Bug/Flying | 40/20/30/55/40/80 | Swarm/Early Bird/Rattled | 000001 | 2 | pokecrystal |
| 166 | COXYCLAQUE | LEDIAN | Bug/Flying | 55/35/50/85/55/110 | Swarm/Early Bird/Iron Fist | 000002 | 2 | pokecrystal |
| 167 | MIMIGAL | SPINARAK | Bug/Poison | 40/60/40/30/40/40 | Swarm/Insomnia/Sniper | 010000 | 4 | pokecrystal |
| 168 | MIGALOS | ARIADOS | Bug/Poison | 70/90/70/40/60/70 | Swarm/Insomnia/Sniper | 020000 | 3 | pokecrystal |
| 170 | LOUPIO | CHINCHOU | Water/Electric | 75/38/38/67/56/56 | Volt Absorb/Illuminate/Water Absorb | 100000 | 3 | pokecrystal |
| 171 | LANTURN | LANTURN | Water/Electric | 125/58/58/67/76/76 | Volt Absorb/Illuminate/Water Absorb | 200000 | 2 | pokecrystal |
| 175 | TOGEPI | TOGEPI | Fairy | 35/20/65/20/40/65 | Hustle/Serene Grace/Super Luck | 000001 | 5 | pokecrystal |
| 176 | TOGETIC | TOGETIC | Fairy/Flying | 55/40/85/40/80/105 | Hustle/Serene Grace/Super Luck | 000002 | 2 | pokecrystal |
| 177 | NATU | NATU | Psychic/Flying | 40/50/45/70/70/45 | Synchronize/Early Bird/Magic Bounce | 000010 | 3 | pokecrystal |
| 178 | XATU | XATU | Psychic/Flying | 65/75/70/95/95/70 | Synchronize/Early Bird/Magic Bounce | 000110 | 1 | pokecrystal |
| 179 | WATTOUAT | MAREEP | Electric | 55/40/40/35/65/45 | Static/Plus | 000010 | 2 | pokecrystal |
| 180 | LAINERGIE | FLAAFFY | Electric | 70/55/55/45/80/60 | Static/Plus | 000020 | 1 | pokecrystal |
| 181 | PHARAMP | AMPHAROS | Electric | 90/75/85/55/115/90 | Static/Plus | 000030 | 1 | pokecrystal |
| 183 | MARILL | MARILL | Water/Fairy | 70/20/50/40/20/50 | Thick Fat/Huge Power/Sap Sipper | 200000 | 1 | pokecrystal |
| 184 | AZUMARILL | AZUMARILL | Water/Fairy | 100/50/80/50/60/80 | Thick Fat/Huge Power/Sap Sipper | 300000 | 1 | pokecrystal |
| 185 | SIMULARBRE | SUDOWOODO | Rock | 70/100/115/30/30/65 | Sturdy/Rock Head/Rattled | 002000 | 2 | pokecrystal |
| 187 | GRANIVOL | HOPPIP | Grass/Flying | 35/35/40/50/35/55 | Chlorophyll/Leaf Guard/Infiltrator | 000001 | 3 | pokecrystal |
| 188 | FLORAVOL | SKIPLOOM | Grass/Flying | 55/45/50/80/45/65 | Chlorophyll/Leaf Guard/Infiltrator | 000200 | 3 | pokecrystal |
| 189 | COTOVOL | JUMPLUFF | Grass/Flying | 75/55/70/110/55/95 | Chlorophyll/Leaf Guard/Infiltrator | 000300 | 3 | pokecrystal |
| 190 | CAPUMAIN | AIPOM | Normal | 55/70/55/85/40/55 | Run Away/Pickup/Skill Link | 000100 | 4 | pokecrystal |
| 191 | TOURNEGRIN | SUNKERN | Grass | 30/30/30/30/30/30 | Chlorophyll/Solar Power/Early Bird | 000010 | 2 | pokecrystal |
| 192 | HELIATRONC | SUNFLORA | Grass | 75/75/55/30/105/85 | Chlorophyll/Solar Power/Early Bird | 000020 | 0 | pokecrystal |
| 193 | YANMA | YANMA | Bug/Flying | 65/65/45/95/75/45 | Speed Boost/Compound Eyes/Frisk | 000100 | 3 | pokecrystal |
| 194 | AXOLOTO | WOOPER | Water/Ground | 55/45/45/15/25/25 | Damp/Water Absorb/Unaware | 100000 | 2 | pokecrystal |
| 195 | MARAISTE | QUAGSIRE | Water/Ground | 95/85/85/35/65/65 | Damp/Water Absorb/Unaware | 200000 | 0 | pokecrystal |
| 198 | CORNEBRE | MURKROW | Dark/Flying | 60/85/42/91/85/42 | Insomnia/Super Luck/Prankster | 000100 | 3 | pokecrystal |
| 200 | FEUFOREVE | MISDREAVUS | Ghost | 60/60/60/85/85/85 | Levitate | 000001 | 5 | pokecrystal |
| 201 | ZARBI | UNOWN | Psychic | 48/72/48/48/72/48 | Levitate | 010010 | 0 | pokecrystal |
| 202 | QULBUTOKE | WOBBUFFET | Psychic | 190/33/58/33/33/58 | Shadow Tag/Telepathy | 200000 | 3 | pokecrystal |
| 203 | GIRAFARIG | GIRAFARIG | Normal/Psychic | 70/80/65/85/90/65 | Inner Focus/Early Bird/Sap Sipper | 000020 | 4 | pokecrystal |
| 204 | POMDEPIK | PINECO | Bug | 50/65/90/15/35/35 | Sturdy/Overcoat | 001000 | 4 | pokecrystal |
| 205 | FORETRESS | FORRETRESS | Bug/Steel | 75/90/140/40/60/60 | Sturdy/Overcoat | 002000 | 3 | pokecrystal |
| 206 | INSOLOURDO | DUNSPARCE | Normal | 100/70/70/45/65/65 | Serene Grace/Run Away/Rattled | 100000 | 3 | pokecrystal |
| 207 | SCORPLANE | GLIGAR | Ground/Flying | 65/75/105/85/35/65 | Hyper Cutter/Sand Veil/Immunity | 001000 | 1 | pokecrystal |
| 209 | SNUBBULL | SNUBBULL | Fairy | 60/80/50/30/40/40 | Intimidate/Run Away/Rattled | 010000 | 4 | pokecrystal |
| 210 | GRANBULL | GRANBULL | Fairy | 90/120/75/45/60/60 | Intimidate/Quick Feet/Rattled | 020000 | 1 | pokecrystal |
| 211 | QWILFISH | QWILFISH | Water/Poison | 65/95/85/85/55/55 | Poison Point/Swift Swim/Intimidate | 010000 | 2 | pokecrystal |
| 213 | CARATROC | SHUCKLE | Bug/Rock | 20/10/230/5/10/230 | Sturdy/Gluttony/Contrary | 001001 | 3 | pokecrystal |
| 214 | SCARHINO | HERACROSS | Bug/Fighting | 80/125/75/85/40/95 | Swarm/Guts/Moxie | 020000 | 4 | pokecrystal |
| 215 | FARFURET | SNEASEL | Dark/Ice | 55/95/55/115/35/75 | Inner Focus/Keen Eye/Pickpocket | 000100 | 4 | pokecrystal |
| 216 | TEDDIURSA | TEDDIURSA | Normal | 60/80/50/40/50/50 | Pickup/Quick Feet/Honey Gather | 010000 | 2 | pokecrystal |
| 217 | URSARING | URSARING | Normal | 90/130/75/55/75/75 | Guts/Quick Feet/Unnerve | 020000 | 2 | pokecrystal |
| 218 | LIMAGMA | SLUGMA | Fire | 40/40/40/20/70/40 | Magma Armor/Flame Body/Weak Armor | 000010 | 0 | pokecrystal |
| 219 | VOLCAROPOD | MAGCARGO | Fire/Rock | 60/50/120/30/90/80 | Magma Armor/Flame Body/Weak Armor | 002000 | 0 | pokecrystal |
| 220 | MARCACRIN | SWINUB | Ice/Ground | 50/50/40/50/30/30 | Oblivious/Snow Cloak/Thick Fat | 010000 | 3 | pokecrystal |
| 221 | COCHIGNON | PILOSWINE | Ice/Ground | 100/100/80/50/60/60 | Oblivious/Snow Cloak/Thick Fat | 110000 | 4 | pokecrystal |
| 222 | CORAYON | CORSOLA | Water/Rock | 65/55/95/35/65/95 | Hustle/Natural Cure/Regenerator | 001001 | 3 | pokecrystal |
| 223 | REMORAID | REMORAID | Water | 35/65/35/65/65/35 | Hustle/Sniper/Moody | 000010 | 2 | pokecrystal |
| 224 | OCTILLERY | OCTILLERY | Water | 75/105/75/45/105/75 | Suction Cups/Sniper/Moody | 010010 | 1 | pokecrystal |
| 225 | CADOIZO | DELIBIRD | Ice/Flying | 45/55/45/75/65/45 | Vital Spirit/Hustle/Insomnia | 000100 | 3 | pokecrystal |
| 226 | DEMANTA | MANTINE | Water/Flying | 85/40/70/70/80/140 | Swift Swim/Water Absorb/Water Veil | 000002 | 0 | pokecrystal |
| 227 | AIRMURE | SKARMORY | Steel/Flying | 65/80/140/70/40/70 | Keen Eye/Sturdy/Weak Armor | 002000 | 2 | pokecrystal |
| 228 | MALOSSE | HOUNDOUR | Dark/Fire | 45/60/30/65/80/50 | Early Bird/Flash Fire/Unnerve | 000010 | 5 | pokecrystal |
| 229 | DEMOLOSSE | HOUNDOOM | Dark/Fire | 75/90/50/95/110/80 | Early Bird/Flash Fire/Unnerve | 000020 | 1 | pokecrystal |
| 231 | PHANPY | PHANPY | Ground | 90/60/60/40/40/40 | Pickup/Sand Veil | 100000 | 4 | pokecrystal |
| 232 | DONPHAN | DONPHAN | Ground | 90/120/120/50/60/60 | Sturdy/Sand Veil | 011000 | 3 | pokecrystal |
| 234 | CERFROUSSE | STANTLER | Normal | 73/95/62/85/85/65 | Intimidate/Frisk/Sap Sipper | 010000 | 1 | pokecrystal |
| 235 | QUEULORIOR | SMEARGLE | Normal | 55/20/35/75/20/45 | Own Tempo/Technician/Moody | 000100 | 10 | pokecrystal |
| 241 | ECREMEUH | MILTANK | Normal | 95/80/105/100/40/70 | Thick Fat/Scrappy/Sap Sipper | 002000 | 5 | pokecrystal |
| 243 | RAIKOU | RAIKOU | Electric | 90/85/75/115/115/100 | Pressure/Inner Focus | 000210 | 1 | pokecrystal |
| 244 | ENTEI | ENTEI | Fire | 115/115/85/100/90/75 | Pressure/Inner Focus | 120000 | 1 | pokecrystal |
| 245 | SUICUNE | SUICUNE | Water | 100/75/115/85/90/115 | Pressure/Inner Focus | 001002 | 1 | pokecrystal |
| 249 | LUGIA | LUGIA | Psychic/Flying | 106/90/130/110/90/154 | Pressure/Multiscale | 000003 | 4 | pokecrystal |
| 250 | HO-OH | HO-OH | Fire/Flying | 106/130/90/90/110/154 | Pressure/Regenerator | 000003 | 4 | pokecrystal |
| 251 | CELEBI | CELEBI | Psychic/Grass | 100/100/100/100/100/100 | Natural Cure | 300000 | 6 | pokecrystal |
| 298 | AZURILL | AZURILL | Normal/Fairy | 50/20/40/20/20/40 | Thick Fat/Huge Power/Sap Sipper | 100000 | 5 | polishedcrystal |
| 360 | OKEOKE | WYNAUT | Psychic | 95/23/48/23/23/48 | Shadow Tag/Telepathy | 100000 | 1 | polishedcrystal |
| 424 | CAPIDEXTRE | AMBIPOM | Normal | 75/100/66/115/60/66 | Technician/Pickup/Skill Link | 000200 | 1 | polishedcrystal |
| 429 | MAGIREVE | MISMAGIUS | Ghost | 60/60/60/105/105/105 | Levitate | 000011 | 1 | polishedcrystal |
| 430 | CORBOSS | HONCHKROW | Dark/Flying | 100/125/52/71/105/52 | Insomnia/Super Luck/Moxie | 020000 | 1 | polishedcrystal |
| 438 | MANZAI | BONSLY | Rock | 50/80/95/10/10/45 | Sturdy/Rock Head/Rattled | 001000 | 1 | polishedcrystal |
| 458 | BABIMANTA | MANTYKE | Water/Flying | 45/20/50/50/60/120 | Swift Swim/Water Absorb/Water Veil | 000001 | 1 | polishedcrystal |
| 461 | DIMORET | WEAVILE | Dark/Ice | 70/120/65/125/45/85 | Pressure/Pickpocket | 010100 | 1 | polishedcrystal |
| 468 | TOGEKISS | TOGEKISS | Fairy/Flying | 85/50/95/80/120/115 | Hustle/Serene Grace/Super Luck | 000021 | 0 | polishedcrystal |
| 469 | YANMEGA | YANMEGA | Bug/Flying | 86/76/86/95/116/56 | Speed Boost/Tinted Lens/Frisk | 020000 | 2 | polishedcrystal |
| 472 | SCORVOL | GLISCOR | Ground/Flying | 75/95/125/95/45/75 | Hyper Cutter/Sand Veil/Poison Heal | 002000 | 1 | polishedcrystal |
| 473 | MAMMOCHON | MAMOSWINE | Ice/Ground | 110/130/80/80/70/60 | Oblivious/Snow Cloak/Thick Fat | 030000 | 5 | polishedcrystal |
| 899 | CERBYLLIN | WYRDEER | Normal/Psychic | 103/105/72/65/105/75 | Intimidate/Frisk/Sap Sipper | 010010 | 1 | polishedcrystal |
| 901 | URSAKING | URSALUNA | Ground/Normal | 130/140/105/50/45/80 | Guts/Bulletproof/Unnerve | 030000 | 3 | pokecrystal16-danielolivaw |
| 981 | FARIGIRAF | FARIGIRAF | Normal/Psychic | 120/90/70/60/110/70 | Cud Chew/Armor Tail/Sap Sipper | 300000 | 1 | polishedcrystal |
| 982 | DEUSOLOURD | DUDUNSPARC | Normal | 125/100/80/55/85/75 | Serene Grace/Run Away/Rattled | 200000 | 4 | polishedcrystal |

EV digits: HP, Atk, Def, Spe, SpA, SpD. "Moves missing" counts the level-up and egg moves GX lacks (they are emitted by name and marked `MISSING in GX`).

## What is missing

### Moves

GX lacks **72 of Crystal's 251 moves** (the plan's 70 counts the move ids; the table below is what the 94 species actually use). The species' learnsets and egg lists name them; step 11.5 adds them as 9-bit moves (`$100-$145`), after which the staging data assembles unchanged. **49 of them are used** (species using each in brackets):

`AEROBLAST` (1), `ANCIENTPOWER` (12), `BATON_PASS` (8), `BEAT_UP` (4), `BELLY_DRUM` (1), `COTTON_SPORE` (6), `DESTINY_BOND` (3), `DETECT` (2), `ENCORE` (4), `ENDURE` (5), `FAINT_ATTACK` (11), `FLAIL` (12), `FLAME_WHEEL` (3), `FORESIGHT` (8), `FURY_CUTTER` (1), `FUTURE_SIGHT` (9), `GIGA_DRAIN` (1), `HEAL_BELL` (3), `ICY_WIND` (2), `LOCK_ON` (1), `MEAN_LOOK` (2), `MEGAHORN` (2), `MILK_DRINK` (1), `MIRROR_COAT` (3), `MUD_SLAP` (2), `OCTAZOOKA` (2), `PAIN_SPLIT` (1), `PERISH_SONG` (3), `POWDER_SNOW` (3), `PRESENT` (5), `PROTECT` (2), `PURSUIT` (7), `RAPID_SPIN` (4), `REVERSAL` (6), `ROLLOUT` (6), `SACRED_FIRE` (1), `SAFEGUARD` (15), `SCARY_FACE` (8), `SKETCH` (1), `SNORE` (3), `SPARK` (3), `SPIDER_WEB` (2), `SPIKES` (3), `SPITE` (7), `STEEL_WING` (2), `SWAGGER` (2), `SWEET_SCENT` (2), `SYNTHESIS` (7), `TWISTER` (1).

Unused by any of the 94: `ANIM_SWEET_SCENT_2`, `BONE_RUSH`, `CONVERSION2`, `CROSS_CHOP`, `CURSE`, `DYNAMICPUNCH`, `EXTREMESPEED`, `FALSE_SWIPE`, `MACH_PUNCH`, `MAGNITUDE`, `MIND_READER`, `MOONLIGHT`, `MORNING_SUN`, `NIGHTMARE`, `PSYCH_UP`, `ROCK_SMASH`, `SLEEP_TALK`, `SLUDGE_BOMB`, `THIEF`, `TRIPLE_KICK`, `VITAL_THROW`, `WHIRLPOOL`, `ZAP_CANNON`.

The relatives' learnsets come from the latest games: 104 level-up entries are **dropped** because the move is newer than Gen 2 and will not exist in GX (as `gen_mons.py` did for the 42 earlier extras); Gen 2 moves GX lacks are kept by name. A level 1 list keeps 4 moves.

### Items

Evolution items GX lacks (named in `evos_moves.asm`, marked `item MISSING in GX`; the item list is step 11.5's): `DUSK_STONE` (for HONCHKROW, MISMAGIUS), `PEAT_BLOCK` (for URSALUNA), `RAZOR_CLAW` (for WEAVILE), `RAZOR_FANG` (for GLISCOR).

Wild held items: 8 species hold one of GX's 23 items (MIRACLEBERRY 4, BERRY 4, GOLD_BERRY 3, QUICK_CLAW 2 slots). Crystal's own held items (Miracle Seed, Charcoal, Mystic Water, Hard Stone, ...) have no GX item, so 19 PokeAPI items are dropped, as the Kanto table does.

### Abilities

The 127 abilities of Batch 9 cover every Kanto and extra species. The Johto species use **17 more** (the games' abilities, same rule as `gen_abilities.py`). The files name them, so the assembly fails until a decision is taken: implement them (each is an effect, 127 -> 144), or fall back to the other slot for the species concerned.

| Ability | Species | Used by |
|---|---|---|
| Sap Sipper | 8 | AZUMARILL, AZURILL, FARIGIRAF, GIRAFARIG, MARILL, MILTANK, STANTLER, WYRDEER |
| Super Luck | 5 | HONCHKROW, MURKROW, TOGEKISS, TOGEPI, TOGETIC |
| Plus | 3 | AMPHAROS, FLAAFFY, MAREEP |
| Huge Power | 3 | AZUMARILL, AZURILL, MARILL |
| Moody | 3 | OCTILLERY, REMORAID, SMEARGLE |
| Speed Boost | 2 | YANMA, YANMEGA |
| Telepathy | 2 | WOBBUFFET, WYNAUT |
| Pickpocket | 2 | SNEASEL, WEAVILE |
| Magma Armor | 2 | MAGCARGO, SLUGMA |
| Prankster | 1 | MURKROW |
| Contrary | 1 | SHUCKLE |
| Honey Gather | 1 | TEDDIURSA |
| Suction Cups | 1 | OCTILLERY |
| Poison Heal | 1 | GLISCOR |
| Bulletproof | 1 | URSALUNA |
| Cud Chew | 1 | FARIGIRAF |
| Armor Tail | 1 | FARIGIRAF |

### Art

No art is missing: every species has a front pic, a back pic, an icon and follower views. Quality limits are under [Pictures](#pictures-and-followers).

## Decisions and open points

1. **Modern numbers (decided).** Base stats, catch rate, base exp, growth, gender, egg cycles and egg groups of every species are PokeAPI's, at the pin of `gen_modern_stats.py` / `gen_ev_yields.py` (same as Kanto and the 42 earlier extras). `--stats crystal` still builds Crystal's numbers for comparison. Crystal's differ for: base stats of 9 species (NOCTOWL, ARIADOS, AMPHAROS, AZUMARILL, JUMPLUFF, QWILFISH, MAGCARGO, CORSOLA, MANTINE), egg cycles of 2, and base exp of 76 (Crystal's scale is Gen 1-4; PokeAPI's is the Gen 5+ one).
2. **Types are modern (decided)**, not Crystal's, because GX's type chart has Fairy and every species added after Kanto is typed by the latest games. 6 species changed: TOGEPI (NORMAL -> FAIRY), TOGETIC (NORMAL/FLYING -> FAIRY/FLYING), MARILL (WATER -> WATER/FAIRY), AZUMARILL (WATER -> WATER/FAIRY), SNUBBULL (NORMAL -> FAIRY), GRANBULL (NORMAL -> FAIRY). Kanto uses modern types too since step 10.6c, so the whole dex is consistent.
3. **Eggs.** `EggSpecies` follows GX's rule (lowest stage of the chain, 0 for the undiscovered group), which Crystal does not: Marill, Sudowoodo, Wobbuffet and Mantine now hatch Azurill, Bonsly, Wynaut and Mantyke, as Pikachu gives Pichu. A baby takes the egg moves of the species that evolves from it (that is where Crystal wrote them).
4. **Evolutions of the relatives are simplified**, as Tangrowth (level 33) and Annihilape (level 35) were: GX has no "holds an item at night", "knows a move" or "with a Pokémon in the party" condition. A proposal, to confirm:

| From | To | The games | GX (staging) |
|---|---|---|---|
| Azurill | Marill | happiness | happiness TR_ANYTIME |
| Wynaut | Wobbuffet | level 15 | level 15 |
| Bonsly | Sudowoodo | level up knowing Mimic | level 16 |
| Mantyke | Mantine | level up with a Remoraid in the party | level 32 |
| Sneasel | Weavile | level up holding a Razor Claw at night | item RAZOR_CLAW |
| Piloswine | Mamoswine | level up knowing Ancient Power | level 33 |
| Yanma | Yanmega | level up knowing Ancient Power | level 33 |
| Murkrow | Honchkrow | Dusk Stone | item DUSK_STONE |
| Misdreavus | Mismagius | Dusk Stone | item DUSK_STONE |
| Togetic | Togekiss | Shiny Stone | item SHINY_STONE |
| Gligar | Gliscor | level up holding a Razor Fang at night | item RAZOR_FANG |
| Aipom | Ambipom | level up knowing Double Hit | level 32 |
| Ursaring | Ursaluna | Peat Block at full moon | item PEAT_BLOCK |
| Stantler | Wyrdeer | Psyshield Bash used 20 times | level 36 |
| Dunsparce | Dudunsparce | level up knowing Hyper Drill | level 32 |
| Girafarig | Farigiraf | level up knowing Twin Beam | level 32 |

5. **The 22 Gen 2 species GX already has** are untouched. Their French names agree with pokecrystal-mobile-fra (0 differences); their Pokédex texts are GX's own (Poképédia, Gen 4), the mobile-fra ones would be Crystal's. No chain links a staging species to a GX species except through names already in GX, so no GX table needs a new evolution when this lands.
6. **Unown** is one species with picture A (pokecrystal has 26 letter pictures; Crystal derives the letter from the DVs, which GX's Pokédex and battle do not do). Forms are the plan's "+16 if kept", left out.
7. **Names and categories too long for the 10-tile field**, shortened by hand: AZURILL: category POINT POLKA -> POLKA, TOGEKISS: category CELEBRATION -> FETE, MAMOSWINE: category DEUDEFENSES -> DEUDEFENSE, DUDUNSPARCE: DUDUNSPARCE -> DUDUNSPARC, DUDUNSPARCE: DEUSOLOURDO -> DEUSOLOURD.
8. **Cries of the relatives are provisional**: the header of the related Johto species with a pitch / length shift ("evolution: pitch goes down, length goes up"). The memory rule asks for an audio check, which only a ROM can do: part of the wiring slice. The 78 Crystal cries are exact.

## French text checks

- **Names**: 78 from pokecrystal-mobile-fra, verbatim; 16 from PokeAPI's French names, upper-cased without accents like every GX name. All fit the 10-tile field (`NAME_LENGTH - 1`); two are shortened (item 7 above).
- **Pokédex texts**: the 78 are copied verbatim (3 lines per page, 2 pages, `#MON` for the Pokémon word, hyphenation as in the official text). The 12 relatives with French text in PokeAPI are folded to GX's charmap and re-wrapped to 18 tiles (the most recent text that fits 6 lines; 0 had to be cut to their first sentences); the 4 newest (Wyrdeer, Ursaluna, Farigiraf, Dudunsparce) have no French text yet in PokeAPI: **hand translations of the English text, to be reviewed by a native reader**.
- **Checker**: `python3 tools/gx/check_text.py data/pokemon/johto_staging` reports 0 too-wide lines (the whole-repo run of `make check` includes the folder); the test also checks that every non-ASCII character is in `constants/charmap.asm` (GX prints é à è ù ç â ê î ô û ï ë; `œ` and `ü` are not in it and none is used).
- **Categories** (the "species" word of the dex page): 10 tiles at most; three relatives' official ones are longer (Azurill, Togekiss, Mamoswine) and are shortened by hand.

## Pictures and followers

- **Front and back pics**: 78 from pokecrystal (the first frame of the animation strip, its 4 colours mapped to GX's 4 shades), 15 from Polished Crystal (grey strips, same conversion), 1 from pokecrystal16-danielolivaw (Ursaluna, absent from Polished). All are Gold/Silver/Crystal style (40, 48 or 56 px). Review: every pic was looked at on the contact sheet; none needed a fix.
- **Palettes**: the normal and shiny colours come with the pictures (Crystal's own for the 78: the colours of `front.png` and `shiny.pal`). They are data for Lot 11.3's per-species RGB; GX's `PAL_*` ids are all used.
- **Party icons**: Polished Crystal's, already 16x32 in 4 shades (GX's format). Dudunsparce has none there: reduced from pokeemerald-expansion's icon.
- **Follower views**: all 94 reduced from pokeemerald-expansion's overworld sheets by `follower_views.auto_views` with colours from `gen_follower_palettes` (the same code as Kanto, pointed at the staging icons). The first review showed four wrong colour picks (a Togepi in olive, Houndoom and Houndour in peach, Raikou in teal), fixed with palette overrides (togepi, houndoom, houndour, raikou in `art.py`). The others are automatic reductions, **not hand-retouched like the Kanto ones that needed it** (`RETOUCH_*` in `follower_views.py`): they read well on the sheet at 16x16, but a few (Cyndaquil and Quilava, for instance) lose some body colour; a retouch pass belongs to the wiring slice.
- Space: pics about 640 B, icon 256 B, views 384 B per species, **94 species = about 118 KiB** before the data tables, in line with the plan's 1.37 KiB per species.

## For the next slices

- **Lot 11 (species engine)** gives each species its id (`$0100` and up) and a dex number, merges the tables (the labels carry a `Johto` prefix to avoid clashes), turns `tutor_compat.asm` into bit arrays, and takes the 9-bit moves and the items of step 11.5. Everything marked `MISSING in GX` is the list to close.
- **Wiring checks to write then**: `base_stats` entries assemble, `BANK(...PicFront) == BANK(...PicBack)`, table lengths, and the same text-width check (already in `make check`).
- **Decisions waiting**: the 17 extra abilities, the relatives' evolutions (4), the Unown forms, Kleavor.

## Credits to add (README Credits and `CREDITS_FR` of `tools/gx/release/make_release.py`, kept in step by a test)

Not added by this slice (the staging data is not shipped); they come with the lot that wires it. Already credited today:
pret/pokecrystal (Gen 2 sprites, palettes, cries), Polished Crystal (Gen 4+ sprites, party icons), pokeemerald-expansion
(follower views), and pokecrystal-mobile-fra (French texts of items, abilities and weather). To add or widen:

- **README**: "Johto species data (stats, learnsets, evolutions, egg data, cries): [pret/pokecrystal]; French species
  names and Pokédex texts: [gb-mobile/pokecrystal-mobile-fra]; Ursaluna's sprites:
  [DanielOlivaw/pokecrystal16] (expansion of aaaaaa123456789 and vulcandth's pokecrystal16)."
- **CREDITS_FR**: "Données des espèces de Johto (statistiques, attaques, évolutions, élevage, cris) :
  [pret/pokecrystal]. Noms et textes de Pokédex en français : [gb-mobile/pokecrystal-mobile-fra] (Cristal FR).
  Sprites d'Ursaking : [DanielOlivaw/pokecrystal16]."
- Widen the existing "Gen 4+ sprites and icons" line to say that it covers the relatives (Polished Crystal and its
  artists), and the follower line to the 94 new species.
- PokeAPI (abilities, EV yields, relatives' data) is already the data source of Batches 7-9; no new credit.

## Sources and pins

pokecrystal and pokecrystal-mobile-fra, pokecrystal16-danielolivaw and Polished Crystal: read-only clones in `~/wd` (`REFERENCE-REPOS.md`); PokeAPI CSV `2829e8496ca3bb078b0b80ce1a1bdeda0792efa7`; pokeemerald-expansion `f878591dfb6ae73b1da1eee27115a0461a5c8ffa`.
