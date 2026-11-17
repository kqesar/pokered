# Overworld quality of life

Three modern conveniences, all in the overworld loop ([home/overworld.asm](../home/overworld.asm)).

## SELECT: Bicycle shortcut

`OverworldLoop` checks SELECT right after START and calls `BicycleShortcut`
([engine/overworld/bike_shortcut.asm](../engine/overworld/bike_shortcut.asm)).
It mirrors `ItemUseBicycle` but without any text box:

| State | Result |
|-------|--------|
| No Bicycle in the bag, surfing, or the game controls the player | nothing |
| Walking, biking allowed here (`IsBikeRidingAllowed`) | get on |
| Walking, biking not allowed | `SFX_DENIED` |
| Biking, Cycling Road (`BIT_ALWAYS_ON_BIKE`) | `SFX_DENIED` |
| Biking | get off |

The player sprite is reloaded with `LoadPlayerSpriteGraphics` and the music with
`PlayDefaultMusicIfNotPlaying`, so the bike-music option still applies.

## B: running and faster bike

Movement speed is the number of `AdvancePlayerSprite` calls per overworld frame.
A step is 8 calls, so the per-frame count must divide 8.

| State | Calls / frame | Frames / tile |
|-------|---------------|---------------|
| Walking | 1 | 16 |
| Walking + B (run) | 2 | 8 |
| Bike | 2 | 8 |
| Bike + B | 4 | 4 |
| Surfing | 1 | 16 (unchanged) |

`DoBikeSpeedup` adds the extra calls. It does nothing while the game controls the
player (scripted movement, NPC escorts) or during a ledge jump, and keeps the
Cycling Road rule (no speedup when pressing up / left / right there).

Debug builds: holding B also prevents wild encounters, so running in grass is
encounter-free in `pokered_debug.gbc` only.

## A: field moves (CUT / SURF / STRENGTH)

```mermaid
flowchart TD
    A[A pressed] --> H{hidden event,<br>bookshelf, card key?}
    H -->|yes| done[handled as before]
    H -->|no| S{sprite or sign<br>in front?}
    S -->|boulder sprite| B[BoulderText → BoulderStrengthPrompt]
    S -->|other| T[its text]
    S -->|nothing| F[FieldMoveOnA]
    F -->|cut tree| C{party mon with CUT<br>+ CASCADEBADGE?}
    C -->|yes| CP["Utiliser COUPE avec X?" → UsedCut]
    C -->|no| CI["Cet arbre semble pouvoir être coupé!"]
    F -->|water / shore, not surfing| W{SURF + SOULBADGE?}
    W -->|yes| WP["Utiliser SURF avec X?" → UseItem SURFBOARD]
    W -->|no| nothing
    B --> R{STRENGTH not active,<br>party mon + RAINBOWBADGE?}
    R -->|yes| RP["Utiliser FORCE avec X?" → PrintStrengthText]
    R -->|no| RI["Sans FORCE, ça ne bougera pas!"]
```

- The prompts are **predef texts** (`CutTreePromptScript`, `SurfPromptScript`), so
  they run inside `DisplayTextID` exactly like the START menu does. That is why
  the existing `UsedCut` / `UseItem SURFBOARD` code can be reused unchanged.
- The first party mon knowing the move is used, else the first one that *can learn*
  the HM if the player owns it (`FindPartyMonForFieldMove`, see below); the same badge
  checks as the party menu apply.
- No prompt is shown on water when surfing is impossible (Cycling Road, the
  Seafoam Islands B4F current): the party menu still explains why.
- Tall grass is not offered for CUT, only trees.

### FLASH in dark caves

Rock Tunnel is the only dark map (`wMapPalOffset = 6`, set when warping into it).
Both its map scripts call `FlashPromptIfDark` first: if the cave is still dark, the
player has the BOULDERBADGE and a party mon knows FLASH, it shows "Il fait sombre.
Utiliser FLASH avec X?" once. OUI clears `wMapPalOffset` (the overworld loop reloads the
palette). "Once" = once per map entry: `BIT_CUR_MAP_FLASH_OFFERED` (bit 0 of
`wCurrentMapScriptFlags`) is reset in `ResetUsingStrengthOutOfBattleBit`, which runs
on a real map entry but not when coming back from a battle.

Tested in PyBoy: SURF (Pallet Town), CUT (Vermilion gym tree, Route 10 trees),
STRENGTH (Victory Road 2F), FLASH (Rock Tunnel 1F, north entrance).

## Field moves without teaching HMs (batch 3)

Gen 1 makes players spend move slots on CUT, SURF, STRENGTH and FLASH. Like Polished
Crystal and the Let's Go games, a party mon that can **learn** an HM the player
**owns** may now use it in the field without knowing it. Badges are still required,
so the progression gates do not move.

| Where | Rule |
|-------|------|
| Party menu (START > POKéMON > mon) | the field moves the mon knows, then the HMs from the bag it can learn (COUPE, VOL, SURF, FORCE, FLASH order), 4 entries at most (the menu box and `wFieldMoves` hold 4) |
| A-button prompts (CUT tree, water, boulder) and the FLASH prompt | first party mon that knows the move, else the first one able to learn the owned HM |

```mermaid
flowchart LR
    M[field move d] --> K{a party mon<br>knows it?}
    K -->|yes| U[use that mon]
    K -->|no| H{HM in the bag?}
    H -->|no| N[nothing / info text]
    H -->|yes| L{first mon whose<br>learnset has the HM}
    L -->|found| U
    L -->|none| N
```

- `FieldMoveHMs` (engine/overworld/field_move_prompt.asm) pairs each HM move with its
  item; `CanLearnTM` checks the learnset (it loads the mon's header: `wCurSpecies` is
  saved around it).
- The party menu list is built in `GetMonFieldMoves` (engine/menus/text_box.asm,
  bank 1, which got room when `DrawStartMenu` moved out): a second pass over the
  moves `GetHMFieldMovesWithoutTeaching` returns, skipping the moves the mon knows.
- Limit: a mon that already knows 3-4 field moves only shows the first HMs that fit
  (only Mew can reach that).

Test: `tools/gx/tests/overworld-movement/f6_field_moves_no_hm.py` (video): party
menus of Lapras, Pidgeot and Mew without / with the HMs against their learnsets, the
4-entry limit, the prompt helper for CUT / STRENGTH / FLASH, FLY from the party menu,
and the SURF prompt ("Utiliser SURF avec LAPRAS?") naming Lapras, then surfing.
