# Move info box under lists

Roadmap step G12b (batch 3). Choosing a TM or a move to learn needs the move's
numbers; Gen 1 only shows "CT24" (the French name of "TM24"). Under an item list (TM case, bag, PC, marts) whose cursor is
on a TM / HM, and under a move list (Move Tutor, Move Reminder), a text box now shows
the move, in the style of the FireRed / LeafGreen TM case:

```
┌───└──────────────┘    row 12: the list box keeps its bottom border,
│TONNERRE          │            as over the mart's text box
│TYPE/ELECTRIK     │
│PUI/ 90  PRE/100% │
│PP/  15  SPECIAL  │
└──────────────────┘    row 17
```

| Field | Source | Notes |
|-------|--------|-------|
| name | `GetMoveName` | |
| TYPE | `MOVE_TYPE`, `TypeNames` | |
| PUI (power) | `MOVE_POWER` | `---` for status moves and for fixed damage / OHKO moves (power 0 or 1 in the data) and for Return / Frustration (power 1 in the data, computed from the happiness in battle) |
| PRE (accuracy) | `MOVE_ACC` → `AccuracyToPercent` | rounded: the data stores `percent * 255 / 100` truncated |
| PP | `MOVE_PP` | base PP |
| category | effect, power, type, `SpecialMoveFlags` | `STATUT` for power 0 (except Night Shade and Bide), then `PHYSIQUE` / `SPECIAL` with the current REGLES COMBAT: by type (GEN 1) or by move (MODERNE), the same split as `IsSpecialAttack` |

The TM / HM entry no longer shows its move on the second row (it used to, since a
quantity is useless for reusable machines): the box replaces it.

## How it works

```mermaid
sequenceDiagram
    participant L as DisplayListMenuID (home)
    participant I as list_menu_info.asm (ROMX)
    participant W as WRAM bank 3
    L->>L: draw the list box (rows 2-12)
    L->>I: ListMenuSaveBottom
    I->>W: copy rows 12-17 of wTileMap
    loop every cursor move, scroll or swap
        L->>I: ListMenuHandleInput (instead of HandleMenuInput)
        I->>I: entry under the cursor: TM / HM item or move?
        alt a move
            I->>I: DrawListMenuInfoBox (text box rows 12-17)
        else plain item, RETOUR
            W->>I: ListMenuRestoreBottom
        end
    end
    I->>W: A or B: restore rows 12-17 before the list returns
```

- **Saving the tiles under the list.** What is under the list depends on the caller:
  the map and the START menu (bag), the battle menu, the mart's "Prends ton temps."
  box, the tutor's question. Rather than teaching every caller to redraw it, the six
  rows are saved once the list box is drawn and put back whenever the box goes away,
  including when the list closes: callers find the screen exactly as before. WRAM0 is
  full, so the 120 bytes live in **WRAM bank 3** (`W3_ListMenuBottomTiles`, unused
  until now). The copy maps bank 3 without pushing anything (the stack sits at the
  top of switchable WRAM); the interrupt wrapper already saves and restores `rWBK`.
- **Following the cursor.** `HandleMenuInput` moves the cursor inside the shown
  entries without returning. The list now also watches up / down, and
  `ListMenuHandleInput` loops: when the cursor moved, it updates the box and waits
  again; otherwise (A, B, SELECT, or up / down past the shown entries, which the
  list scrolls) it returns the keys in `e` to the home loop, which is unchanged.
- **Scratch memory.** The numbers are printed from `wNameBuffer` (free once the move
  name is placed: the list names the chosen entry again on exit). Not `wBuffer`: the
  tutor's move lists live there. Not `wTempByteValue`: it is the same byte as
  `wNamedObjectIndex`, the move being shown (this cost a wrong category during the
  development).
- **Sprites.** Overworld sprites under the box are hidden by `UpdateSprites`, as for
  any text box.

Home bank cost: the save call and the input call replace the TM move name print
(`PrintMachineMoveName` removed), so ROM0 has 6 bytes more free space than before.

## Related fixes

- The battle move box (`PrintMoveAccuracy`, from pokered-gbc) truncated the
  percentage: 70 % moves (Thunder) read 69 %, 90 % read 89 %. It now uses
  `StorePlayerMoveAccuracyPercent` (same rounding), and prints the number from
  `wNameBuffer`: it used to write it through the `de` left by `PrintNumber`, i.e.
  over `wPlayerMoveEffect` (harmless only because the move is reloaded before use).
- The battle box now follows the list box: `---` as power for fixed-damage moves
  (Seismic Toss, Night Shade, Bide), nothing after the `-` of a status move
  (`----` read badly), and Night Shade / Bide count as damaging (S / P, not `-`).

  | Move | FIGHT box, row 2 |
  |------|------------------|
  | Thunder | `S110  70%` |
  | Growl | `-    100%` |
  | Seismic Toss | `P--- 100%` |
  | Night Shade | `S--- 100%` (MODERN rules) |
- The list menu named the chosen item with `GetName` without setting the list type
  (see [quality-of-life.md](quality-of-life.md#start-menu-layout)).

## Test

`tools/gx/tests/move-info-box/g12b_move_info_box.py` (video): each box is compared
character by character with values computed from `data/moves/moves.asm` (5 machines
in the bag, GEN 1 and MODERN categories, the bag in battle, 3 TMs at the Celadon
shop, 3 tutor moves), the frame tiles are checked, and the rows under the list must
be byte-identical after a plain item, RETOUR and closing the list (battle menu, "Prends ton
temps.", the tutor's question). Also checks the FIGHT box of the four moves above.
