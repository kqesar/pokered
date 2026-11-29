# Status screen: DV panel

Roadmap item G10 (from Shin Pokémon). On page 1 of the status screen, **SELECT** replaces
the two boxes below the picture (stats on the left; types, № ID and DO (the OT) on the right)
with one panel. **SELECT** again brings the boxes back. **A** or **B** go on to page 2
from either view, as before.

```
┌──────────────────┐
│        DV        │
│                  │
│     PV   11      │
│     FOR   9      │
│     DEF  14      │
│     VIT   5      │
│     SPE   7      │
└──────────────────┘
```

| Column | Meaning |
|---|---|
| DV | 0-15. Gen 1 stores four DVs (Attack, Defense, Speed, Special) in two bytes; the HP DV is not stored but made of their lowest bits, in that order (Attack odd = 8, Defense odd = 4, Speed odd = 2, Special odd = 1) |


**Stat exp removed (batch 3, user decision).** The first version also showed the stat
exp (0-65535), the Gen 1/2 ancestor of EVs: every defeated Pokémon adds its base
stats, vitamins add 2560 each up to 25600 (they never change the DVs, which are fixed
when the Pokémon is met), and its contribution at level 100 is
`ceil(sqrt(stat exp)) / 4` points (63 at most). The user did not need the raw numbers,
so the panel only shows the DVs, centered in the same box.

There is a single Special DV: with the MODERN battle
rules ([battle-rules.md](battle-rules.md), [special-split.md](special-split.md)) both
SPA and SPD are computed from it, hence one SPE row (the French name of the Gen 1 Special).

The panel works wherever page 1 opens: party menu, battle (POKéMON > STATS), PC boxes.
Shiny Pokémon are recognisable from their DVs ([shiny.md](shiny.md)): Defense, Speed
and Special at 10, Attack in {2, 3, 6, 7, 10, 11, 14, 15}.

## Implementation

```mermaid
flowchart LR
    S[StatusScreen<br/>page 1] -->|draws| B[StatusScreenBottomBoxes]
    S -->|farcall| W[StatusScreenWaitForButton]
    W -->|SELECT, boxes shown| P[StatusScreenDVPanel]
    W -->|SELECT, panel shown| R[clear right half +<br/>callfar StatusScreenBottomBoxes]
    W -->|A / B| S2[StatusScreen2<br/>page 2]
```

| Piece | Where |
|---|---|
| The bottom boxes (line box, types, OT, ID No., stats box) were drawn inline in `StatusScreen`; they are now one routine, called once when the page is drawn and again when the panel closes | `StatusScreenBottomBoxes` (`engine/pokemon/status_screen.asm`) |
| `WaitForTextScrollButtonPress` replaced by a loop that also watches SELECT (`hJoyPressed`, so holding it does not flicker) | `StatusScreenWaitForButton` (`engine/pokemon/status_screen_gx.asm`, section "Status Screen GX") |
| The panel: a full-width text box over rows 8-17, DVs computed into `wBuffer` and printed in a centered column | `StatusScreenDVPanel` (same file) |

**Why redraw instead of saving the tiles.** Both screen backup buffers can be in use
when the status screen opens: `wTileMapBackup` holds the battle screen
(`engine/battle/core.asm`), `wTileMapBackup2` the overworld behind the START menu
(`home/start_menu.asm`). The panel cannot borrow either.
Redrawing the boxes from `wLoadedMon` costs nothing and keeps them exact.

`PrintNumber` quirk met on the way: it returns `de` one byte *before* the number for
a 1-byte value (and on the number's first byte for a 2-byte one), so callers that
print a list must save `de` themselves.

## Limits

- No on-screen hint on the normal view (no free space in the Gen 1 rules stats box);
  the GX guide in Celadon Dept. Store 4F mentions it ([gx-guide.md](gx-guide.md)).
- Party stats are stored values: after editing stat exp with a cheat device, the
  stats box keeps the old FOR/DEF/VIT/A.SP while D.SP (computed on the fly for the
  Special split) changes. In normal play stats are recalculated at each level up, as
  in Gen 1.

## Tests

`tools/gx/tests/status-screen/g10_dv_viewer.py` (video `g10_dv_viewer.mp4`): Mewtwo with DVs
9/14/5/7 (HP 11) and stat exp that must not show; from START > POKéMON and from a wild
battle: panel header and values read back from the tile map (`GX.screen_text`),
boxes identical after a second SELECT, A from the panel opens page 2, battle menu
back after leaving the party menu.

## Gender (B6.2)

Page 1 shows the gender of the Pokémon (`♂` / `♀`, nothing if genderless) at (18,0), top right, next to the shiny
star at (19,0) ([shiny.md](shiny.md)). Row 0 is otherwise empty above the name (row 1), so the mark never
touches it. `StatusScreenMarks` (`engine/gfx/shiny.asm`, called after the name is printed) places both; the
gender comes from `wLoadedMon`, so it is also right for box and Day Care Pokémon. The rule and the routines are in
[breeding.md](breeding.md#gender-b62).

Test `tools/gx/tests/gender/b62_status_screen.py`: genderless (Mewtwo), female, male, shiny female and shiny
male, the tile at (18,0) and (19,0) and an empty row 0 around them; captures in `~/Images/pokemon-gx-tests/gender/`.
