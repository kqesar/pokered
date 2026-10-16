# GX guide NPC

Roadmap item 17. A guide stands behind the counter of **Celadon Dept. Store 4F**, at
(8, 7), next to the two clerks who sell the GX evolution items; the player talks to
her across the counter from (8, 5). She explains what GX adds, for players who never
open the docs. A second guide (batch 3) stands in the hall of **Viridian City's
Pokémon Center**, at (7, 4), so players meet her from the first town on: same
routine, same topics.

| Topic | Covers | Details in |
|---|---|---|
| ITEMS | the stones and held items sold in Celadon, the Cable Link for trade evolutions, the TM CASE (machines and their moves), the Pokédex evolution pages | [new-pokemon.md](new-pokemon.md), [tm-case.md](tm-case.md), [pokedex-pages.md](pokedex-pages.md) |
| BATTLE | P / S / - move categories and the ! / ▼ / × effectiveness marks in the FIGHT menu, alpha Pokémon, the BATTLE RULES option, Mega Evolution (post-game) | [quality-of-life.md](quality-of-life.md), [battle-rules.md](battle-rules.md), [mega-evolution.md](mega-evolution.md) |
| OPTIONS | the four option pages, EXP. SHARE, OVERWORLD FPS, the follower Pokémon | [options.md](options.md), [overworld-60fps.md](overworld-60fps.md), [follower.md](follower.md) |
| STATUS | SELECT on the status screen (DVs), the extra Pokédex pages, shiny sparkle, the Shiny Charm | [status-screen.md](status-screen.md), [shiny.md](shiny.md) |
| EXTRAS | Move Tutor / Reminder / Deleter in Saffron, Day Care, reusable TMs, HMs used without teaching them, the PC in the START menu, faster Surf | [move-tutor.md](move-tutor.md), [daycare.md](daycare.md) |
| LEAGUE | Elite Four rematch teams, the lobby battles, the Cinnabar Lab second fossil | [post-game-battles.md](post-game-battles.md), [pokedex-completion.md](pokedex-completion.md) |

The texts tell where to look, not how the mechanics work: a player who wants the
numbers has the docs.

## Implementation

| Piece | Where |
|---|---|
| NPCs (Beauty sprite, `STAY`) | `data/maps/objects/CeladonMart4F.asm` (`TEXT_CELADONMART4F_GX_GUIDE`, facing up), `data/maps/objects/ViridianPokecenter.asm` (`TEXT_VIRIDIANPOKECENTER_GX_GUIDE`, facing down) |
| Map text: `text_asm`, `farcall GXGuide`, `jp TextScriptEnd` (which reloads the map view, so the menu box needs no cleanup) | `scripts/CeladonMart4F.asm`, `scripts/ViridianPokecenter.asm` |
| Topic menu and texts | `GXGuide` (`engine/events/gx_guide.asm`, section "GX Guide") |

The menu follows the vending machine's pattern (`TextBoxBorder` + `PlaceString` +
`HandleMenuInput`), with three details worth knowing for the next custom menu:

- **Single-spaced items need two flags.** `BIT_SINGLE_SPACED_LINES` makes
  `PlaceString`'s `next` move one row; the cursor of `HandleMenuInput` moves one row
  only with `BIT_DOUBLE_SPACED_MENU` set (the name says the opposite of what the
  code in `PlaceMenuCursor` does; `ChangeBox` uses it the same way).
- **Keep menus on the right half.** The player's sprite covers tiles (8-9, 8-9) of
  the screen and is drawn over background boxes; `UpdateSprites` only hides the
  other sprites. The START menu sits on the right for that reason, and so does this
  menu (columns 10-19).
- **Text lines of 17 characters at most** whenever the line can be the bottom one
  during a wait (`cont`, `para`, `prompt`): the blinking ▼ is drawn on column 18 and
  erases the 18th character for good.

## Placement

Celadon 4F is where the items are sold, which is the topic players need first
there. Most other topics are useful from the start of the game: a second guide in an
early Pokémon Center (Viridian) only needs another `object_event` and a text pointer
calling `GXGuide`.

## Tests

`tools/gx/tests/gx-guide/t17_gx_guide.py` (video `t17_gx_guide.mp4`): talks to the guide,
reads the menu from the tile map, opens each topic, checks the cursor stays on the
chosen topic and that no text line reaches the ▼ column, then CANCEL.

`tools/gx/tests/gx-guide/t17b_viridian_guide.py` (video): the Viridian guide opens
the same topic menu, CANCEL goes back to the overworld.
