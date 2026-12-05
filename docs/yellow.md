# Yellow, the straw-hat healer (Lot 11)

Yellow ("JAUNE") is a character of the manga *Pokémon: La Grande Aventure* (Pocket Monsters Special, Hidenori Kusaka and Mato):
a child in a straw hat who heals Pokémon and feels what they feel, and whom nearly everybody takes for a boy. She is
added to Kanto: a healer in the Viridian Forest, a fisher next to her uncle in Vermilion, a trainer after the League, and a
witness of the PETER (Lance) rematch. The design is the user's (`~/Pokemon-GX/batch8-roadmap-fr.md`, "Yellow"); the facts come
from `~/Pokemon-GX/yellow-manga-research.md`, and nothing it marks "unconfirmed" is used (no ponytail, no name for her uncle).
Code: `engine/events/yellow.asm`. Tests: `tools/gx/tests/yellow/byel_*.py`.

## What the player sees

```mermaid
flowchart TD
    F[Viridian Forest, cell 26,13] -->|League not beaten| B["'garçon au chapeau de paille':<br/>SOIGNER / PENSEES / RETOUR"]
    F -->|League beaten, first talk| R[the secret: she is a girl<br/>EVENT_YELLOW_REVEALED]
    R --> G["SOIGNER / PENSEES / COMBAT / RETOUR"]
    G -->|COMBAT, once a day| W["generated battle: class YELLOW, party 1"]
    V[Vermilion quay, 04:00-09:59] --- U[her uncle, the old-rod fisherman]
    U -->|League beaten| D[DODUO level 30, once]
    L[Lance's after-battle text, League in the Hall of Fame] --> P[EVENT_YELLOW_PETER_WAITING]
    P --> I[Indigo Plateau entrance: she tells her fight against PETER, once]
    M[mother, Viridian girl, forest gate girl] -.->|League beaten, secret not told| F
```

- **Before the League.** In the Viridian Forest a boy-looking child in a straw hat (`SPRITE_YELLOW`, off the grass lane at
  `(26, 13)`). First talk: a greeting (`EVENT_YELLOW_MET`), then a menu. **SOIGNER** heals the party (fade, the Pokémon Center
  jingle, `HealParty`: HP, status, PP) and she dozes off for a second (her narcolepsy); **PENSEES** reads, for each Pokémon in
  turn, "NAME... Sa nature: TIMIDE." (the status screen's `NatureNames`) and the Fan Club rater's text for the tier of its
  happiness (six tiers, `HappinessRaterTexts`); an egg gets "J'y entends un petit coeur". Her lines are a boy's: no feminine
  agreement before the League.
- **After the League.** On the first talk she tells the player she is a girl (long text, `YellowRevealText`, told once, wherever
  he meets her first: the forest, the quay or the Plateau). The menu gains **COMBAT**: her manga team, evolved, at 55-60
  (Butterfree, Raticate, Omastar, Golem, Dodrio, Pikachu last), natures, items and moves in `data/trainers/parties.asm`
  (`YellowData`), once per in-game day.
- **Her uncle.** The Vermilion old-rod fisherman is her uncle. From 04:00 to 09:59 the two fish on the quay (the south-east
  end of the harbour walk, facing the water) and his house is empty; the rest of the day he is at home. He still gives the
  old rod, on the quay or at home. Before the League he slips ("mon... neveu! Euh... enfin..."); after it he gives a DODUO
  (level 30, two short of Dodrio, the manga's Dodounet) once, to the party or to the box, and only when it can be received.
- **PETER.** When Lance's after-battle text runs while the League is already in the Hall of Fame (a rematch won),
  `EVENT_YELLOW_PETER_WAITING` is set. At the Plateau entrance she stands at `(10, 7)` until she has told her story (the
  island, the legendary Pokémon, her Pokémon evolving during the fight: manga chapters 89-90); then she is gone for good.
- **The invitation.** Nothing brings the player back to the forest, so, after the League and until she has told her secret
  (`EVENT_YELLOW_REVEALED`): the mother adds a text after her healing, the girl of Viridian City and the girl of the forest
  south gate say the rumour instead of their usual line. They say what they said before once the player has seen her.
- **The invitation after the Johto League** (Lot 16a). The same three people say she left for Mahogany ("ACAJOU, à JOHTO", near the old FREDO) once the Johto League is
  won and until `EVENT_L16A_YELLOW_FINAL_DONE`, which Lot 16b sets with her last fight in Mahogany's gym ([johto-postgame.md](johto-postgame.md)); no name and no gender, whether or not the secret was told
  ([johto-league.md](johto-league.md#rumours-and-the-invitation-to-see-yellow)).

## How it works, and why

| Piece | Choice | Why |
|---|---|---|
| The fight | A *generated* battle, as the Indigo lobby's (`wTrainerClass`, `OPPONENT_TRAINER`, party 1, no trainer header; texts through `SaveEndBattleTextPointers`). The forest map script has a state (`SCRIPT_VIRIDIANFOREST_YELLOW_END_BATTLE`) that clears `BIT_TALKED_TO_TRAINER` / `BIT_PRINT_END_BATTLE_TEXT` once back on the map | A trainer header would be one-shot: its flag marks her beaten for good. The state is entered only when the battle was started (`wCurOpponent` set), so a real trainer's flags are never cleared early |
| Once a day | `BIT_DAILY_YELLOW`, bit 3 of `wDailyFlags` (`RefreshDailyFlags`, as the haircuts and Daisy's grooming), set when the fight starts, won or lost | The flag belongs to the in-game day; a new day clears it |
| Class | `YELLOW` `$31` ("JAUNE"), appended after `JESSIE_JAMES`; AI `GenericAI`, move choices 1, 3, 4 (the smart layer), prize 7000 | The picture, name and palette are per class |
| Palette | `PAL_STRAW_HAT` (straw yellow and amber), a new row of `TrainerPalettes` (11.3 gave one palette per class) | The JJ comment "the palette table is full" is out of date since 11.3 |
| Objects by the clock | `YellowSyncVermilion`, `YellowSyncVermilionHouse` and `YellowSyncPlateau` run every frame from the map scripts and `ShowObject` / `HideObject` only when a toggle differs from what it should be | The time of day changes while the player stays on the map; the toggles are saved state, the sync is the rule |
| Toggles | 4 appended (`$F0-$F3`): quay Yellow, quay uncle, the same uncle in his house (default ON), Plateau Yellow. 12 left | A 10.0 save has `EVENT_APPENDED_TOGGLES_INIT`, so the new ones have their own `EVENT_YELLOW_TOGGLES_INIT` (`InitYellowToggleableObjects`; the loop is shared with the 10.3 init) |
| Sprite sets | Vermilion City gets its own set `SPRITESET_VERMILION_CITY` (`$0C`): Routes 6 and 11 share `SPRITESET_VERMILION` and use its super nerd and youngster. The Plateau's set loses a youngster nobody used | Every outdoor map draws the 11 sprites of its set |
| Where the code lives | The `Clock` section, with the happiness code it calls (`GetHappinessTier`, `HappinessRaterTexts`) and the daily flags. No ROM0 byte, no hook, no new bank | |

## Ids (all appended; `byel_data.py` compares them with the gx-10.0 build)

| What | Value |
|---|---|
| Toggles | `TOGGLE_VERMILION_CITY_YELLOW` `$F0`, `TOGGLE_VERMILION_CITY_FISHING_GURU` `$F1`, `TOGGLE_VERMILION_OLD_ROD_HOUSE_FISHING_GURU` `$F2`, `TOGGLE_INDIGO_PLATEAU_YELLOW` `$F3` |
| Events | after `EVENT_GIOVANNI_LEFT_GYM`: `EVENT_YELLOW_TOGGLES_INIT`, `_MET`, `_REVEALED`, `_BATTLED`, `_GOT_DODUO`, `_PETER_WAITING`, `_PETER_TOLD` |
| Sprite | `SPRITE_YELLOW` `$52` (12 tiles, `SPR_PAL_GREEN`: the forest child) |
| Trainer class | `YELLOW` `$31`, `YellowPic` ("Trainer Pics"), `PAL_STRAW_HAT` |
| Daily flag | `BIT_DAILY_YELLOW` (bit 3 of `wDailyFlags`) |
| Objects | appended: forest (object 9), Vermilion City (7 and 8), Indigo Plateau (1); the objects of every 10.0 map keep their index |

## Graphics

No official sprite exists. The **battle picture** is a hand edit of art already in the game (`tools/gx/gen_yellow_gfx.py`, a
test checks the committed PNG against the script): the Gen 2 BUG CATCHER (the boy in the wide straw hat) without the net and
the cage, holding a fishing rod (her weapon in the manga) with its line and bobber.

The **overworld sprite** (16x96: stand down / up / left, then the three walking frames; the engine mirrors the left ones) is
drawn by hand, pixel by pixel, in the script itself (`DOWN_STAND`, `UP_STAND`, ... as 16-character rows: `.` transparent,
`o` light, `#` dark, `@` black), after the design of Skeizerr's manga-faithful overworld sprite (DeviantArt, "free to use";
credited in the README and `CREDITS_FR`): a round straw hat with a green band whose brim spans the whole 16 pixels, a baggy
tunic, bare legs. Only the design is borrowed: Skeizerr's is a true-colour sprite, this one has the game's four shades.
The first version (the safari worker's hat on the youngster's body) was too close to the player's silhouette in the Viridian
Forest; this one is told apart by the brim alone (the player's cap is at most 14 pixels wide, `byel_overworld.py` measures it).

She keeps `SPR_PAL_GREEN` (no object palette is free: 8 of 8, the follower takes the tree one): the light shade (orange) is
the straw and the skin, the dark one the green of the band and the tunic. `SPR_PAL_ROCK`, the only straw-coloured palette, was
tried and rejected: on the quay's brown planks and in the forest's shade the hat vanishes. Checked in
`~/Images/pokemon-gx-tests/yellow/overworld-v2.png` (all frames x3 beside the player, the old version and three official NPCs on
grass and on white, then the real forest by day and by night and the quay). Credits: README and `CREDITS_FR` (Skeizerr, the
manga's authors, pret/pokered).

## Old saves

`byel_old_saves.py` writes real saves with the 10.0 release ROM (before and after the League, in the forest, on the quay, in the
house, at the Plateau) and loads them here: every toggle bit and event bit of 10.0 reads what the save said, the init event
sets the new bits once, and each scene plays. Two things worth knowing:

- A map that gains an object while a save is inside it (the forest) does not restore its NPC state (the count differs), so
  the NPCs are the ROM's: she is there at once. A 10.0 save made standing exactly on her cell puts the player under her sprite;
  one step takes him off it.
- Eggs are not healed by SOIGNER (they have no HP: the same as the Pokémon Center).

## Limits and notes

- Her team is fixed (levels 55-60): no scaling, no second party. The prize is `7000 x 60`.
- Time of day uses the game clock (`wTimeOfDay`, morning 04:00-09:59). A player who never sets the clock lives in the morning
  (the clock reads 0), so he meets them on the quay all day.
- No fishing animation: the two stand and face the water.
- Her Johto side: the Burned Tower and the Lighthouse scenes are built (Lot 14b, [johto-story.md](johto-story.md); no feathers there); Lot 16b adds the feathered sheet for Mahogany, where she waits beside Pryce and fights her last fight, evolved team at 68-72 ([johto-postgame.md](johto-postgame.md)).
