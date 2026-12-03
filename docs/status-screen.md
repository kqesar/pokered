# Status screen: nature, DV / EV panel

Roadmap item G10 (from Shin Pokémon), extended in B7.5 with the nature and the EVs
([natures.md](natures.md#status-screen)): the last row of the stats box shows the nature (TIMIDE...),
the label of the stat it raises is red and the lowered one blue, and the panel below shows the DVs **and EVs**.
On page 1 of the status screen, **SELECT** replaces
the two boxes below the picture (stats on the left; types, № ID and DO (the OT) on the right)
with one panel. **SELECT** again brings the boxes back. **A** or **B** go on to page 2
from either view, as before.

```
┌──────────────────┐
│         DV  EV   │
│   PV    11 252   │
│   FOR    9   0   │
│   DEF   14 117   │
│   VIT    5  17   │
│   A.SP   7 111   │
│   D.SP   7   3   │
│   TOTAL    500   │
└──────────────────┘
```

| Column | Meaning |
|---|---|
| DV | 0-15. Gen 1 stores four DVs (Attack, Defense, Speed, Special) in two bytes; the HP DV is not stored but made of their lowest bits, in that order (Attack odd = 8, Defense odd = 4, Speed odd = 2, Special odd = 1) |
| EV | 0-252 per stat, from the Pokémon's struct (save version 4); TOTAL is their sum (510 at most for a Pokémon trained in this version, more for a migrated one) |

**Stat exp.** The first version showed the raw stat exp (0-65535); the user removed it in batch 3. B7.5 shows
the **EVs** instead (0-252, the numbers a player trains on purpose), by the user's decision.

There is a single Special DV: with the MODERN battle
rules ([battle-rules.md](battle-rules.md), [special-split.md](special-split.md)) both
SPA and SPD are computed from it, hence the same DV on the A.SP and D.SP rows.

The panel works wherever page 1 opens: party menu, battle (POKéMON > STATS), PC boxes.
Shiny Pokémon are recognisable from their DVs ([shiny.md](shiny.md)): Defense, Speed
and Special at 10, Attack in {2, 3, 6, 7, 10, 11, 14, 15}.

Page 3 "INFOS" (held item, ball, ability) follows page 2 on **A**: see [status-page3.md](status-page3.md).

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
| The panel: a full-width text box over rows 8-17, DVs and EVs computed into `wBuffer` and printed in two columns, plus the total | `StatusScreenDVPanel` (same file) |
| The nature row, the red / blue labels (palettes 5 / 6) and their reset under the panel | `StatusScreenPrintNature`, `StatusScreenNatureColorsOn / Off` (same file), `SetPal_StatusScreen` (`color/color.asm`) |

**Why redraw instead of saving the tiles.** Both screen backup buffers can be in use
when the status screen opens: `wTileMapBackup` holds the battle screen
(`engine/battle/core.asm`), `wTileMapBackup2` the overworld behind the START menu
(`home/start_menu.asm`). The panel cannot borrow either.
Redrawing the boxes from `wLoadedMon` costs nothing and keeps them exact.

`PrintNumber` quirk met on the way: it returns `de` one byte *before* the number for
a 1-byte value (and on the number's first byte for a 2-byte one), so callers that
print a list must save `de` themselves.

## Limits

- No on-screen hint on the normal view; the GX guide in Celadon Dept. Store 4F and Viridian mentions
  SELECT and the nature colours ([gx-guide.md](gx-guide.md)).
- Party stats are stored values: after editing EVs with a cheat device, the
  stats box keeps the old FOR/DEF/VIT/A.SP while D.SP (computed on the fly for the
  Special split) changes. In normal play stats are recalculated at each level up, as
  in Gen 1.
- Both rule sets use the one-row-per-stat layout on page 1 (the GEN 1 rules show SPE instead of A.SP / D.SP);
  only the level-up box of the GEN 1 rules keeps Gen 1's two-row stats.

## Tests

`tools/gx/tests/status-screen/g10_dv_viewer.py` (video `g10_dv_viewer.mp4`): Mewtwo with DVs
9/14/5/7 (HP 11) and EVs 252/0/117/17/111/3; from START > POKéMON and from a wild
battle: panel header, DVs, EVs and total read back from the tile map (`GX.screen_text`),
boxes identical after a second SELECT, A from the panel opens page 2, battle menu
back after leaving the party menu.
`status-screen/b75_nature_screen.py` covers the nature, the colours and both layouts ([natures.md](natures.md#status-screen)).

## Gender (B6.2)

Page 1 shows the gender of the Pokémon (`♂` / `♀`, nothing if genderless) at (18,0), top right, next to the shiny
star at (19,0) ([shiny.md](shiny.md)). Row 0 is otherwise empty above the name (row 1), so the mark never
touches it. `StatusScreenMarks` (`engine/gfx/shiny.asm`, called after the name is printed) places both; the
gender comes from `wLoadedMon`, so it is also right for box and Day Care Pokémon. The rule and the routines are in
[breeding.md](breeding.md#gender-b62).

Test `tools/gx/tests/gender/b62_status_screen.py`: genderless (Mewtwo), female, male, shiny female and shiny
male, the tile at (18,0) and (19,0) and an empty row 0 around them; captures in `~/Images/pokemon-gx-tests/gender/`.
