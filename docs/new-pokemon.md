# GX species, moves and items

Pokémon GX adds every evolution and pre-evolution of a Gen 1 Pokémon (Gen 2 → Gen 9),
except those that only come from a regional form (Sirfetch'd, Mr. Rime, Perrserker),
plus the Larvitar, Aron and Bagon lines. The Pokédex goes from 151 (152 with Steelix)
to **193** species.

Names in this page are the English ones, for readability; the game shows the official French names
(Crobat = NOSTENFER, Espeon = MENTALI, Sylveon = NYMPHALI...), listed in
[french.md](french.md#gx-names-english-to-french).

All data (stats, types, learnsets, Pokédex text, size) comes from the latest game the
species appears in, through [PokeAPI](https://github.com/PokeAPI/pokeapi)'s CSV dump.
Gen 1 has a single Special stat: the modern Sp. Atk is stored as Special and Sp. Def
lives in a separate table (see [special-split.md](special-split.md)).

## Species

| Dex | Species | Types | How to get it |
|-----|---------|-------|---------------|
| 153 | Pichu | Electric | Viridian Forest, lv 3 (4 %) → Pikachu by happiness |
| 154 | Cleffa | Fairy | Mt. Moon 1F, lv 8 (4 %) → Clefairy by happiness |
| 155 | Igglybuff | Normal/Fairy | Route 3, lv 4 (4 %) → Jigglypuff by happiness |
| 156 | Crobat | Poison/Flying | Golbat by happiness |
| 157 | Bellossom | Grass | Gloom + Sun Stone |
| 158 | Politoed | Water | Poliwhirl + King's Rock |
| 159 | Espeon | Psychic | Eevee by happiness, morning or day |
| 160 | Umbreon | Dark | Eevee by happiness, at night |
| 161 | Slowking | Water/Psychic | Slowpoke + King's Rock |
| 162 | Scizor | Bug/Steel | Scyther + Metal Coat |
| 163 | Kingdra | Water/Dragon | Seadra + Dragon Scale |
| 164 | Porygon2 | Normal | Porygon + Up-Grade |
| 165 | Tyrogue | Fighting | Rock Tunnel B1F, lv 18 (4 %) → lv 20: Hitmonlee (Atk > Def), Hitmonchan (Atk < Def), Hitmontop (Atk = Def) |
| 166 | Hitmontop | Fighting | Tyrogue |
| 167 | Smoochum | Ice/Psychic | Seafoam Islands 1F, lv 27 (4 %) → Jynx lv 30 |
| 168 | Elekid | Electric | Power Plant, lv 28 (4 %) → Electabuzz lv 30 |
| 169 | Magby | Fire | Pokémon Mansion 1F, lv 29 (4 %) → Magmar lv 30 |
| 170 | Blissey | Normal | Chansey by happiness |
| 171 | Larvitar | Rock/Ground | Victory Road 2F, lv 29 (4 %) → lv 30 |
| 172 | Pupitar | Rock/Ground | Cerulean Cave 1F, lv 54 (4 %) → lv 55 |
| 173 | Tyranitar | Rock/Dark | Pupitar |
| 174 | Aron | Steel/Rock | Rock Tunnel 1F, lv 20 (4 %) → lv 32 |
| 175 | Lairon | Steel/Rock | Victory Road 3F, lv 41 (4 %) → lv 42 |
| 176 | Aggron | Steel/Rock | Lairon |
| 177 | Bagon | Dragon | Seafoam Islands B4F, lv 29 (4 %) → lv 30 |
| 178 | Shelgon | Dragon | Cerulean Cave 1F, lv 49 (1 %) → lv 50 |
| 179 | Salamence | Dragon/Flying | Shelgon |
| 180 | Mime Jr. | Psychic/Fairy | Route 11, lv 12 (4 %) → Mr. Mime lv 18 |
| 181 | Happiny | Normal | Safari Zone center, lv 24 (4 %) → Chansey + Oval Stone |
| 182 | Munchlax | Normal | Route 12, lv 28 (4 %) → Snorlax by happiness |
| 183 | Magnezone | Electric/Steel | Magneton + Thunder Stone |
| 184 | Lickilicky | Normal | Lickitung lv 33 |
| 185 | Rhyperior | Ground/Rock | Rhydon + Protector |
| 186 | Tangrowth | Grass | Tangela lv 33 |
| 187 | Electivire | Electric | Electabuzz + Electirizer |
| 188 | Magmortar | Fire | Magmar + Magmarizer |
| 189 | Leafeon | Grass | Eevee + Leaf Stone |
| 190 | Glaceon | Ice | Eevee + Ice Stone |
| 191 | Porygon-Z | Normal | Porygon2 + Dubious Disc |
| 192 | Sylveon | Fairy | Eevee + Shiny Stone |
| 193 | Annihilape | Fighting/Ghost | Primeape lv 35 |

Friendship and the day / night clock exist since Batch 5 ([happiness.md](happiness.md),
[day-night.md](day-night.md)), so the friendship evolutions are the Crystal ones:
Crobat, Blissey, Pikachu, Clefairy, Jigglypuff, Snorlax and Espeon (day) / Umbreon
(night) by happiness. The move-based ones (Mime Jr., Lickilicky, Tangrowth, Annihilape)
and Happiny stay levels or stones.
Each wild species replaces the 4 % slot of its area (the same species in the morning, day and
night tables, see [day-night.md](day-night.md#encounters-b58)); the species it replaced still
appears in another slot.

## Items

Celadon Dept. Store 4F, with the existing stones:

| Clerk | Items |
|-------|-------|
| left (existing) | Poké Doll, Fire / Thunder / Water / Leaf Stone, **Sun, Ice, Shiny, Oval Stone** (PIERRE SOLEIL, PIERRE GLACE, PIERRE ECLAT, PIERRE OVALE; 2100 ¥) |
| right (new, at (2,7)) | CABLE LINK, PEAU METAL (Metal Coat), **ROCHE ROYALE (King's Rock), ECAILLE DRACO (Dragon Scale), AMELIORATOR (Up-Grade), CD DOUTEUX (Dubious Disc), PROTECTEUR, ELECTRISEUR, MAGMARISEUR** (10000 ¥) |

The second clerk exists because `wItemList` holds at most 14 items per mart.
All the new items use `ItemUseEvoStone`.

## Moves

Steel, Dark and Fairy had almost no move (Sylveon had none of its type), so 24 moves were
added (IDs `$A6-$BD`), all with their latest power / accuracy / PP and an effect that
already exists in the Gen 1 engine. Animations and sounds are borrowed from a Gen 1 move.

| Type | Moves |
|------|-------|
| Dark | Crunch, Dark Pulse, Night Slash (high crit), Feint Attack (never misses) |
| Steel | Iron Tail, Metal Claw, Iron Head, Flash Cannon, Meteor Mash |
| Fairy | Moonblast, Dazzling Gleam, Play Rough, Draining Kiss, Charm, Sweet Kiss, Fairy Wind |
| Dragon | Dragon Claw, Outrage, Dragon Pulse, DragonBreath |
| Ghost | Shadow Ball, Shadow Claw (high crit) |
| Other | X-Scissor, Zen Headbutt |

Secondary effects use the Gen 1 probabilities (10 % / 30 %, 33 % for stat drops).
The physical / special split is still by type, as in Gen 1: in this hack Dark and Steel
are physical, Fairy and Dragon special. Gen 1 species learn these moves by level-up when
their latest learnset does (e.g. Gengar: Shadow Ball 48, Dragonite: Outrage 41).

All 165 original moves also take their latest PP / power / accuracy / type
(`tools/gx/update_moves.py`); Selfdestruct and Explosion no longer halve Defense.

## Party menu icons

Every species has its own 16x16 two-frame icon, like the modern games, instead of
the ten Gen 1 icon families.

| Part | Where |
|------|-------|
| Graphics | `gfx/icons/mon/<species>.png`: Polished Crystal icons; the six Gen 3 species (Aron, Bagon lines) are hand-reduced from the Gen 8 box icons, see below |
| Pointers | `MonIconPointers` (bank + address, Pokédex order) in [data/pokemon/mon_icon_pointers.asm](../data/pokemon/mon_icon_pointers.asm) |
| Loading | `LoadMonIconIntoSlot` ([engine/gfx/mon_icons_gx.asm](../engine/gfx/mon_icons_gx.asm)): party slot N gets VRAM tiles `N*4` (frame 1) and `ICONOFFSET + N*4` (frame 2), the VRAM the icon families used |
| Drawing | `WriteMonPartySpriteOAM` always uses the 4-tile (asymmetric) layout; OAM palette = party slot |
| Colors (GBC) | `SetPal_PartyMenu` loads object palette N with party mon N's palette, and turns `W2_UseOBP1` off so palettes 4-7 follow OBP0 |

### Gen 3 icons (roadmap step E)

No Gen 2-style icon exists for Aron, Lairon, Aggron, Bagon, Shelgon and Salamence.
Three candidates were compared on a sheet (pokeemerald GBA icon shrunk, Gen 7 icon,
Gen 8 icon); the user picked the Gen 8 ones (PokeAPI sprites,
`sprites/pokemon/versions/generation-viii/icons/<dex>.png`, about 16-32 px of pixel
art in a 68x56 canvas).

An automatic shrink blurred the eyes and broke the outlines, so the icons are drawn
by hand: rows and columns of the source were dropped (nearest neighbour keeps the
1-px outlines and the eye clusters), then outlines and details were fixed pixel by
pixel. [tools/gx/hoenn_icons.py](../tools/gx/hoenn_icons.py) holds the six 16x16 grids
as text and writes the PNGs; edit the grids, not the PNGs.

| Shade | Meaning with the species palette |
|-------|----------------------------------|
| `.` | transparent (white) |
| `-` / `+` | light / dark color of the battle palette: grey steel (Aron line), lavender crest and blue body (Bagon), white shell (Shelgon), blue body and red wings (Salamence) |
| `#` | black outline, eyes |

Frame 2 is frame 1 one pixel higher (the hop of the party menu), so each grid keeps
its top row empty. `tools/gx/tests/new-pokemon/e_hoenn_icons.py` checks both frames
in VRAM against the `.2bpp` files and captures the party menu.

The icon is loaded when its OAM is written (`WriteMonPartySpriteOAMByPartyIndex` /
`...BySpecies`), so swapping party members, the naming screen and trades always
show the right species. With the LCD on, a load costs two frames per party member
(`CopyVideoData`), about 0.2 s for a full party.

## Fishing

The rod tables give more variety and a late-game source of the GX water evolutions
(`data/wild/good_rod.asm`, `data/wild/super_rod.asm`).

| Rod | Gen 1 | Now |
|-----|-------|-----|
| Good Rod (everywhere) | Goldeen, Poliwag (lv 10) | Goldeen, Poliwag, Horsea, Krabby (lv 10) — `ItemUseGoodRod` picks 1 of 4 instead of rerolling to 1 of 2 |
| Super Rod, groups 1-5 | 2-3 species | 4 species each (Horsea, Psyduck, Poliwag or Tentacool added) |
| Super Rod, Cerulean Cave (new group 11, post-game) | Slowbro, Seaking, Kingler, Seadra lv 23 (shared with Route 23) | **Kingdra, Politoed, Slowking**, Seadra lv 60 |

A group holds 1 to 4 species with equal odds (the game draws a 2-bit number and
rerolls above the count). Kingdra, Politoed and Slowking otherwise need an evolution
item (Dragon Scale, King's Rock); the cave levels match its wild Pokémon (60-67).

Test: `tools/gx/tests/new-pokemon/g14_fishing.py` (10 casts per rod, video `g14_fishing.mp4`).

## Trainers

Trainers use the GX species once they are obtainable at their level. Their moves come
from the learnsets, so they also use the GX moves.

| Trainer | Changes |
|---------|---------|
| Giovanni (rematch) | Rhydon → Rhyperior, Dugtrio → Tyranitar |
| Brock (rematch) | Golem → Aggron, Rhydon → Rhyperior |
| Misty (rematch) | Seadra → Kingdra, Vaporeon → Politoed |
| Lt. Surge (rematch) | Electabuzz → Electivire, Magneton → Magnezone |
| Erika (rematch) | Scyther → Leafeon, Vileplume → Bellossom, Tangela → Tangrowth |
| Koga (rematch) | Venomoth → Crobat |
| Blaine (rematch) | Magmar → Magmortar |
| Sabrina (rematch) | Slowbro → Slowking, Kadabra → Espeon |
| Rocker (Route 12) | Voltorb → Elekid |
| Black Belt (Fighting Dojo) | Primeape → Hitmontop |
| Cooltrainers (Victory Road 3F) | Cloyster → Pupitar, Dewgong → Shelgon |

### Elite Four and Champion rematches

The first League run keeps the Gen 1 teams. Once the player has entered the Hall of
Fame (`EVENT_BEAT_ELITE_FOUR`), every League member uses a second, stronger party, like
the gym leaders do after the League.

| Trainer | Rematch party (level) |
|---------|-----------------------|
| Lorelei | Glaceon 76, Cloyster 76, Slowking 77, Jynx 78, Dewgong 78, Lapras 80 |
| Bruno | Hitmontop 76, Steelix 77, Hitmonlee 77, Hitmonchan 78, Annihilape 79, Machamp 80 |
| Agatha | Crobat 77, Arbok 77, Haunter 78, Gengar 79, Gengar 81 |
| Lance | Kingdra 78, Gyarados 78, Salamence 79, Aerodactyl 80, Charizard 80, Dragonite 82 |
| Champion (rival chose Squirtle) | Pidgeot 80, Alakazam 80, Rhyperior 81, Arcanine 81, Scizor 82, Blastoise 85 |
| Champion (rival chose Bulbasaur) | Pidgeot 80, Alakazam 80, Rhyperior 81, Gyarados 81, Magmortar 82, Venusaur 85 |
| Champion (rival chose Charmander) | Pidgeot 80, Alakazam 80, Rhyperior 81, Exeggutor 81, Kingdra 82, Charizard 85 |

How the party is picked (`data/trainers/parties.asm` lists the rematch party right
after the first one):

- **Elite Four**: the rooms start their battle through the trainer-header engine, by
  sight or by talking; both paths end in `InitBattleEnemyParameters`, which now jumps
  to `EliteFourRematchTeam` (`home/trainers2.asm`). It adds 1 to `wTrainerNo` for the
  four Elite Four classes when the event is set. One hook covers both paths and all
  four rooms.
- **Champion**: `ChampionsRoom.asm` picks the party from the rival's starter (1-3) and
  adds 3 when the event is set (4-6).
- **Gym leaders**: once `EVENT_BEAT_ELITE_FOUR` is set, the leader's text script jumps to
  `GymLeaderRematch` (`engine/events/gym_leader_rematch.asm`): a short French challenge
  ("Te revoilà, ... En garde!"), `EngageMapTrainer`, `InitBattleEnemyParameters`,
  `RematchTeam` (adds 1 to `wTrainerNo`), and a short end text ("<LEADER>: Bravo! Tu mérites
  bien ton titre de CHAMPION!"). The caller sets `wGymLeaderNo` (gym music, happiness
  bonus) and leaves its map script at the default one, so the post-battle script (badge,
  TM) does not run again. The first version called the first-battle branch with `call`
  and fell back into the rest of the text script: the first speech and the advice text
  before the battle, then the badge and TM texts (and the TM) after it.
  `RematchTeam` had no `ret` and fell through into `HasEnoughMoney`; it now returns.
  Giovanni (B8.5): he leaves the gym after his first defeat (his object is hidden), so
  `ViridianGym_Script` shows him again (`ViridianGymShowGiovanni`: `ShowObject` once, when the
  League is beaten, he was beaten and his "removed" flag is still set; it also covers saves made
  before 8.0). He stands at his original tile (2, 1) facing down, reached from (2, 2) like the first
  time. He has his own texts (`GiovanniRematch`, same battle flow as `GymLeaderRematch`): a retired
  boss who is not "back from training" ("Retiré, mais pas fini!"), and "Superbe! Tu es bien le
  meilleur dresseur que j'aie connu." after his name. His rematch is the 4th party (number 3 + 1).
  B10.4: the first rematch won ends it: he says goodbye (a son who went west), the screen fades, he is gone for good
  (`EVENT_GIOVANNI_LEFT_GYM`); see [johto-engine-plan.md](johto-engine-plan.md#104-as-built), test `b104_giovanni_leaves.py`.
  Test: `tools/gx/tests/post-game-battles/b512_gym_rematch.py` (the seven other leaders, then Giovanni: hidden before the League, shown after it, texts, party, no second badge).

## How the data is generated

```mermaid
flowchart LR
    api[(PokeAPI CSV)] --> um[update_moves.py] --> moves[data/moves/*]
    api --> am[add_moves.py] --> moves
    sprites[(pokecrystal / Polished Crystal / pokeemerald sprites)] --> cs[convert_sprites.py]
    cs --> pics[gfx/pokemon/gsfront, gsback]
    cs --> pals[palettes.json]
    api --> gm[gen_mons.py]
    pals --> gm
    gm --> tables[constants, names, base stats, evos & learnsets,<br>Pokédex, palettes, icons, cries, pics tables]
    api --> sd[gen_spdef.py] --> spdef[base_special_defense.asm]
```

The scripts live in [tools/gx/](../tools/gx). `gx_dex.py` holds the GX Pokédex order.
`add_moves.py` and `gen_mons.py` are **one-shot**: they edit existing tables and refuse
to run twice. To change a species afterwards, edit the generated files directly.

### Sprite sources

| Species | Source | Notes |
|---------|--------|-------|
| Gen 2 | [pret/pokecrystal](https://github.com/pret/pokecrystal) | first frame of the animated front |
| Gen 4+ | [Rangi42/polishedcrystal](https://github.com/Rangi42/polishedcrystal) | fan-made GBC-style sprites, credit to their artists |
| Gen 3 (Aron, Bagon lines) | [pret/pokeemerald](https://github.com/pret/pokeemerald) | GBA sprites reduced to 4 shades with a hand-made per-index mapping, cropped (never scaled) to keep 1-px outlines; colors taken from the GBA palettes |

## Constraints met on the way

| Limit | Value | Consequence |
|-------|-------|-------------|
| Pokémon index | < `OPPONENT_TRAINER` (`$FF`; 200 before 11.2) | 35 MissingNo slots + `$BF-$C4`; `GetName` fixed so indexes ≥ `HM01` work |
| Palette IDs | 1 byte, `$FF` reserved | (Batch 5: 18 new palettes, the others reusing a family's.) Since 11.3 a species has no palette id: two colours in `mon_colors.asm`, [mon-colors.md](mon-colors.md) |
| WRAM0 | 4 bytes left (B5.6; ~14 before) | Pokédex flags grew by 12 bytes; saves made before the 193-entry Pokédex are not compatible (those of the build before Batch 5 are) |
| ROM banks | most banks full | base stats, evolution movie, battle intro slide and GX dex texts moved to their own sections |
| `wEvoDataBuffer` | 3 evolutions | the party menu "APTE" / "PAS APTE" check reads entries one at a time (Eevee has 8) |

Two evolution types were added to the three of Gen 1. The entry size decides how every
parser walks the data:

| Type | Entry | Bytes |
|------|-------|-------|
| `EVOLVE_LEVEL` | `db EVOLVE_LEVEL, level` + `evo_species SPECIES` | 4 |
| `EVOLVE_ITEM` | `db EVOLVE_ITEM, item, 1` + `evo_species SPECIES` | 5 |
| `EVOLVE_TRADE` | `db EVOLVE_TRADE, 1` + `evo_species SPECIES` | 4 |
| `EVOLVE_STAT` (Tyrogue) | `db EVOLVE_STAT, level, ATK_GT_DEF / ATK_LT_DEF / ATK_EQ_DEF` + `evo_species SPECIES` | 5 |
| `EVOLVE_HAPPINESS` (B5.9) | `db EVOLVE_HAPPINESS, TR_ANYTIME / TR_MORNDAY / TR_NITE` + `evo_species SPECIES` | 4 |

Since 11.4 (d) the species of an entry is a word (`evo_species`: the low byte, then the high byte **plus one**, so that
the high byte of a Kanto species is not a 0 byte; `TryEvolvingMon` and the Pokédex page take the one back). The sizes
above include it; before 11.4 they were 3 and 4.

`EVOLVE_STAT` and `EVOLVE_HAPPINESS` are handled in `engine/pokemon/evos_moves.asm`; the
party menu check, the Pokédex evolution page and the tools know the sizes. The learnset
code (level-up moves, `WriteMonMoves`, Day Care, Move Tutor) skips the evolutions up to
the first 0 byte, so **no byte of an entry may be 0**: the types start at 1 and so do the
`TR_*` values (checked on the whole ROM by `b59_evolution_data.py`). See
[happiness.md](happiness.md#evolutions-b59) for the rules.
