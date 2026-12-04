# Mega Evolution

Twenty Mega Evolutions from Pokémon X / Y and Omega Ruby / Alpha Sapphire, for the
species GX has: Venusaur, Charizard X / Y, Blastoise, Beedrill, Pidgeot, Alakazam,
Slowbro, Gengar, Kangaskhan, Pinsir, Gyarados, Aerodactyl, Mewtwo X / Y, Steelix,
Scizor, Tyranitar, Aggron, Salamence.

## For the player

| Step | How |
|------|-----|
| GEMME SESAME (`KEY_STONE`) | post-game: Prof. Oak (CHEN) gives it ("<PLAYER> reçoit une GEMME SESAME!") in the Indigo Plateau lobby the first time you talk to him after the Hall of Fame (then he offers his usual battle) |
| MEGA-GEMMES (the 20 Mega stones, e.g. FLORIZARRITE, DRACAUFITE X / Y) | Celadon Dept. Store 4F (CELADOPOLE), two counters on the left (10 stones each), ¥9800 each, on sale from the start (useless until the GEMME SESAME) |
| Mega evolving | in a battle, with the GEMME SESAME and the battle mon's stone in the bag: **START** in the ATTAQ menu shows "◆MEGA" on the move box (Charizard and Mewtwo: "◆MEGA X", START again "◆MEGA Y", again nothing), then choose a move; the turn then prints "<USER> réagit à la GEMME SESAME!" and "<USER> a MEGA-EVOLUE!" |
| When | before both moves of the turn: the mega's new Speed decides who moves first (Gen 7 rule) |
| Limits | once per battle; not while transformed; not in link battles |
| Duration | until the battle ends or the mon faints; switched out and sent back in, it is mega again |
| Enemies | post-game rematches: Lance's Salamence, the Champion's starter (Charizard X, Venusaur, Blastoise). Each says one line first (`MegaLanceText`, `MegaChampionText`, B8.5), then "réagit à la GEMME SESAME!" |

Gen 1 has no held items, so the stone only has to be in the bag (key items: they
cannot be tossed or sold). Abilities do not exist in Gen 1: Mega Evolution changes
stats, types, picture and colors only.

## What changes in battle

```mermaid
flowchart TD
    M["ATTAQ menu: START<br>CyclePlayerMegaChoice"] --> C[wPlayerMegaChoice]
    C --> T["MainInBattleLoop .noLinkBattle<br>MegaTurnStart (both moves chosen)"]
    T --> P["MegaEvolvePlayer: text, sparkles<br>ApplyPlayerMegaStats / Types"]
    P --> S["CalculateModifiedStats, burn / paralysis,<br>badge boosts (stat stages kept)"]
    S --> G["LoadMonBackPic → MegaPatchBackPic<br>CopyUncompressedPicToTilemap"]
    G --> K["SET_PAL_BATTLE → ApplyBattleMegaColors<br>flash, species cry, HUD ◆, text"]
    T --> E["EnemyMegaChoice (MegaTrainers)<br>→ MegaEvolveEnemy (front pic)"]
    L["LoadBattleMonFromParty / level up<br>LoadBattleMonSpDefMega"] -->|the mega's party slot| P2[ApplyPlayerMegaStats / Types]
```

- **Stats**: the form's base Attack, Defense, Speed, Sp. Atk and Sp. Def go through
  the game's own `CalcStat` with the mon's level, DVs, EVs and **nature** (the Sp. Def like
  `CalcSpDef`: the Special DV, the Sp. Def EV and the nature's Sp. Def column), read from the
  party struct ([natures.md](natures.md#natures-in-the-stats)). HP never changes (true of every Mega in
  the main series). The unmodified stats are replaced, then the current stats are
  recomputed from them with the stat stages, burn / paralysis and badge boosts, so a
  boosted mon keeps its boosts.
- **Types, pics, colors**: the form's types; its front / back pic (patched into the
  loaded mon header, the loaders are unchanged); colors 1-2 of the battle palette
  (normal or shiny), applied at the end of `SET_PAL_BATTLE`, after the shiny colors.
- **Mark**: ◆ (font tile $DD) before the player's mon name, next to the enemy's
  level (where the alpha's α goes).
- **Cry**: the species' own cry, after the sparkles' sound has finished.
- **Party data never changes**: the form only exists in the battle mon structures
  and in `wPlayerMegaSlot` / `wEnemyMegaSlot`.

### State

`wPlayerMegaChoice`, `wPlayerMegaForm`, `wPlayerMegaSlot`, `wEnemyMegaForm`,
`wEnemyMegaSlot`, `wMegaFlags` (`BIT_PLAYER_MEGA_USED`, `BIT_ENEMY_MEGA_USED`) and a
temporary word sit in the padding of `wMiscBattleData`, which `InitBattleVariables`
clears at the start of every battle: no reset code. A mega is "on the field" when
its slot + 1 matches `wPlayerMonNumber` / `wEnemyMonPartyPos`; a fainted mega is
forgotten at the next turn start.

### Hooks in the full banks

The Battle Core bank had 66 free bytes. The code lives in its own ROMX section
("Mega Evolution"); Battle Core only got three `callfar` (ATTAQ menu START, turn
start, back pic) and two retargeted ones (`LoadBattleMonSpDef` → `LoadBattleMonSpDefMega`
at send-out and level-up, `PlacePlayerHUDTiles` → `PlacePlayerHUDTilesMega`). The
"◆MEGA" indicator is drawn from `StorePlayerMoveAccuracyPercent`, which the FIGHT
menu (ATTAQ) already calls each time it draws the move box. The two stone counters are in
the map script (`data/items/marts.asm` is in ROM0, which is full).

## Data and graphics

(11.4 c) A `MegaForms` entry starts with the species as a word (`dw`, low byte first), then the stone: `MEGA_FORM_SIZE` is 24 and every offset in
`constants/mega_constants.asm` is one more than before. `MegaTrainers` rows are class, species word, form. Both are read by word, so a form of a 256+ species
(Lot 13) is a row, and a 256+ species whose low byte equals a Kanto one is not offered that Kanto form.

`tools/gx/gen_megas.py` (run with `python -I`) generates
`data/pokemon/mega_forms.asm`, `constants/mega_constants.asm`, `gfx/pics_mega.asm`
and the pics from downloaded sources:

| Data | Source |
|------|--------|
| base stats, types | PokeAPI `pokemon/<species>-mega(-x/-y)` |
| sprites, palettes | rh-hideout/pokeemerald-expansion `graphics/pokemon/<species>/mega*/` (`anim_front.png` / `front.png`, `back.png`, `normal.pal`, `shiny.pal`) |

The 64×64 16-color sprites become 56×56 fronts / 48×48 backs in 4 shades with the
GX Gen 3 converter (`tools/gx/convert_sprites.py`). Each GBA palette index gets a
shade: the darkest colors the outline, near-white white, the others the light or
dark shade of the **base species' GX colors**, by nearest color. A Mega keeps its
species' color scheme, and the base palette gives each shade a role (Salamence: blue
body = light, red wings = dark). Exceptions: Mega Charizard X keeps its own colors
(black and blue); Pidgeot's cream body is white, as in the base GSC sprite. All 20
were reviewed next to their base sprite.

Item IDs: `KEY_STONE` $62, the stones $63-$76 (`FIRST_MEGA_STONE`..`LAST_MEGA_STONE`).
Names are the official French ones and fit 12 characters (`data/items/names.asm`: FLORIZARRITE, DRACAUFITE X / Y, TORTANKITE, DARDARGNITE, ROUCARNAGITE, ALAKAZAMITE, FLAGADOSSITE, ECTOPLASMITE, KANGOUREXITE, SCARABRUITE, LEVIATORITE, PTERAITE, MEWTWOITE X / Y, STEELIXITE, CIZAYOXITE, TYRANOCIVITE, GALEKINGITE, DRATTAKITE).

## Limits

- **Sprite style**: the forms only have GSC-style pics; with SPRITES POKéMON ROUGE or
  JAUNE, they show the same pics.
- **Transform**: a mon that transforms into a mega copies its stats and types, with
  the base species' pic.
- **Enemy switch**: an enemy mega that is withdrawn and sent back is its usual form
  (the AI rarely switches; the player's mega does come back as a mega).
- Gen 6 kept the pre-mega Speed for the turn of the mega evolution; GX uses Gen 7's
  rule (the new Speed counts at once).

## Tests

`tools/gx/tests/mega-evolution/b46_mega.py` (video): START refused without the GEMME
SESAME; "◆MEGA X" / "◆MEGA Y" / none; the mega evolution of Mewtwo X (texts, form,
stats equal to the formula (EVs, nature) on the form's base stats, HP unchanged, types,
HUD ◆, party data untouched); START refused afterwards; switched out and back: mega
again; post-game Lance's Mega Salamence (text, types, ◆, stats from the formula);
the 20 forms with a nature are in `natures/b74_battle.py` ([natures.md](natures.md#tests));
Oak gives the GEMME SESAME once, then offers his battle; the 4F counters (10 + 10
stones, a purchase at ¥9800).
