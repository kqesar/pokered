# Quality of life (roadmap phase 3)

Small modern conveniences. Unlike the battle rules, they are always on. In-game labels and texts are quoted as the French game prints them ([french.md](french.md)).

| # | Feature | Behaviour | Code |
|---|---------|-----------|------|
| 2 | **Reusable TMs** | A TM is not used up (like HMs). Shops sell one copy, and refuse a TM the player already has ("Tu as déjà cette machine!"). TM prices are doubled (2000-10000 ¥). | `ItemUseTMHM` (no `RemoveUsedItem`), `DisplayPokemartDialogue_` (quantity 1), `GetMachinePrice` (×2 with a BCD carry into the ten thousands) |
| G12 | **TM moves in the bag** | Replaced in batch 3 by the [move info box](move-info-box.md): the move of a TM / HM is shown under the list with its type, power, accuracy, PP and category; the second row of the entry stays empty (no quantity: TMs are reusable). | `ListMenuHandleInput` / `DrawListMenuInfoBox` (engine/menus/list_menu_info.asm) |
| 8 | **"Réutiliser <item>?"** | When a Repel wears off and the bag still has the same kind, an OUI / NON uses one (same steps: 100 / 200 / 250). | `ItemUseRepelCommon` stores `wLastRepelUsed` (saved, from the 8 padding bytes after `wUnusedCardKeyGateID`); `DisplayRepelWoreOffText` → `RepelWoreOffPrompt` |
| 9 | **Catch experience** | A capture gives the experience of a KO (Gen 6+), to the mons that fought and with the Exp. All. Since Batch 7 it gives the EVs of the species as well (same code path). | `GiveCatchExperience` (core.asm) runs the KO's experience code (`GiveExpForEnemyMon`) after "Top cool! X est capturé!", saving the species, level and bag index the capture code still needs |
| G5 | **PC storage** | Changing boxes no longer asks the original "the game will be saved, OK?" question; STOCKER and RETIRER reopen the list after each mon while possible. | `ChangeBox`, `BillsPCDeposit` / `BillsPCWithdraw` |
| G13 | **Low HP alarm** | Three beeps, then silence until the HP bar leaves the red zone. | `PlayDanger` (crysaudio): bits 5-6 of `wLowHealthAlarm` count the beeps; the battle code clears the byte when the bar is no longer red |
| G11 | **Owned indicator** | A Poké Ball next to a wild Pokémon's name when it is already owned. | already in the pokered-gbc base (`EnemyHUDHAX`, color/draw_hud_pokeball_gfx.asm) |
| G15 | **Run on Surf** | Holding B while surfing doubles the speed, like running (16 → 8 frames per tile). | `DoBikeSpeedup` |
| B4.2 | **TM case** | TMs and HMs are kept in the BOITE CT key item (one bag slot) instead of 55 bag entries; see [tm-case.md](tm-case.md). | `engine/items/tm_case.asm`, `wTMCaseFlags` |
| 7 | **PC** (START menu) | START menu entry under POKéMON (the entries read POKéDEX, POKéMON, PC, OBJET, the player's name, SAUVER, OPTION, QUITTER) that opens the Pokémon Center PC menu anywhere outside battles: PC DE LEO (Bill's PC, Pokémon), the player's PC (items), PC DE CHEN (Prof. Oak's PC), LIGUE POKéMON. Bill (LEO) links it right after the S.S. Ticket ("PC a été ajouté au menu!"); hidden in Cable Club rooms (the party is being exchanged). The PC is drawn over the map, not over the START menu, and DECONNEXION comes back to the START menu. (Batch 3 opened only BILL's PC; batch 4 opens the whole PC.) | `DrawStartMenu` / `StartMenuSelectedItem` / `StartMenuPCBox` (engine/menus/draw_start_menu.asm, own ROMX section: bank 1 is full), `ActivatePCFromStartMenu` (engine/menus/pc.asm: `ActivatePC` without its text), `BillsHouseBillSSTicketText`, flag `EVENT_GOT_BOX_LINK` |

## MULTI EXP option (roadmap item 3)

**Options → page 3 → MULTI EXP: OUI / NON** (`wOptions2` bit 5, NON by default; the label is the item name, MULTI EXP; the code keeps the "EXP. SHARE" name).
When OUI, after a KO or a capture:

1. the mons that fought get their usual experience (split between them, as in
   Gen 1);
2. every other healthy party mon gets **half of the full experience**, not split
   (Gen 6+ behaviour). Example: a wild level-20 Rattata gives 162 EXP; Pidgey gets
   162 if it fought, 80 if it stayed in the party.

The MULTI EXP item is ignored while the option is OUI (otherwise the bonus would be
counted twice).

**EVs follow the experience, not its amount** (Batch 7, [natures.md](natures.md#ev-gain-and-vitamins)): every
Pokémon that gains experience from a KO gets the species' full EV yield, a recipient of the option or of the
EXP. ALL item included, whatever the halved experience it receives (Gen 6+ rule). The EXP. ALL item's second pass
skips the fighters, so that a fighter gets the yield once. Code: `GiveExpForEnemyMon` (core.asm) jumps to `ExpShareGiveExp`
(experience.asm), which saves the experience data on the stack (the fighters' mask and the slot counter
are in battle-scope WRAM, `wExpAllFighters` / `wExpShareSlot`: `wBuffer` is overwritten by the yes / no menu of a
move prompt, B7.4 review I2), gives the fighters their share, then calls `GainExperience` once per other mon with only its flag set, so
`DivideExpDataByNumMonsGainingExp` does not split the half. Test:
`tools/gx/tests/quality-of-life/p4_exp_share.py`.

## Move info in battle (roadmap item 4)

The pokered-gbc base already shows the type, power, accuracy and PP of the move
under the cursor. GX adds:

| Where | What |
|-------|------|
| info box, 2nd row, first column | category with the current battle rules: **P** physique, **S** spécial (by type with GEN 1, by move with MODERN, see [battle-rules.md](battle-rules.md)), **-** statut (`PrintMoveCategory`) |
| move list, after each name | effectiveness against the enemy's types: **!** very effective ("très efficace"), **▼** not very effective, **×** no effect; nothing for neutral, status and fixed-damage moves (`PrintMoveEffectivenessMarks`, using `CalcTypeEffectiveness`) |

Since B8.2 the FIGHT box starts one column to the left (box at column 3, cursor at column 4, names at
columns 5-17) so that a 13-letter move name clears the mark of column 18.

"▲" would read better than "!", but that tile only exists in the town map font: in
battle the same tile id is the "▶" cursor. Test screenshots: `p4_move_info_*.png`
(Geodude: Earthquake !, Thunderbolt ×, Flamethrower ▼; French move names SEISME, TONNERRE, LANCE-FLAMME).

## Why changing boxes still saves

The roadmap asked to change boxes *without saving*. Gen 1 keeps the current box in
WRAM and the other eleven in SRAM; changing boxes writes the current box to SRAM.
If that write happened without saving the rest of the game, a reset would mix the
two states:

- withdraw a mon, change boxes, reset: the box in SRAM no longer has the mon, the
  saved party never had it, **the mon is lost**;
- deposit a mon, change boxes, reset: the saved party still has it and the box too,
  **the mon is duplicated**.

So the box change keeps its save (it is fast: `SaveGameData`, without the menu's
delays); only the question is gone. A real "no save" system needs a working copy of
every box in SRAM, committed when the player saves (Polished Crystal's design):
12 boxes × 1122 bytes do not fit in the 7.6 KB of free SRAM.

## ROM0 space

The home bank had 92 free bytes, split by fixed sections: the bag change (16 bytes)
overflowed the `JpPoint` region. Three routines marked unreferenced in pret's code
were removed (`TwoOptionMenu`, `WideYesNoChoice`, `CheckIfAlreadyEngaged`), leaving
58 bytes at the end of ROM0. New code should go to a ROMX section whenever a far
call is possible.

## Tests

| Script | Checks |
|--------|--------|
| `tools/gx/tests/quality-of-life/q3_quality_of_life.py` | video: TM taught from the TM case and kept, prices ×2, Repel prompt, catch experience (Pidgey 135 → 370 EXP), two deposits in a row from the PC BOX, box change without the question, alarm silent after 3 beeps, surfing speed |
| `tools/gx/tests/quality-of-life/q3_bill_and_mart.py` | video: Bill links the PC once, without an item; Celadon 2F refuses an owned TM, sells one CT PROTECTION (TM REFLECT) for 2000 ¥ (into the TM case) |
| `tools/gx/tests/quality-of-life/b42_tm_case.py` | video: see [tm-case.md](tm-case.md#tests) |
| `tools/gx/tests/quality-of-life/q7_pc_box.py` | video: START menu entries before / after Bill, full-height box, cursor wrap over 8 entries, the PC menu drawn over the map, a Pokémon deposited in PC DE LEO and an item in the player's PC, DECONNEXION back to the START menu, OBJET after PC with and without POKéDEX, hidden in Cable Club rooms |

### START menu layout

```mermaid
flowchart LR
    D[DrawStartMenu] -->|count = 6 + POKéDEX + PC| B["box 2 rows per entry<br>(8 entries: rows 0-17)"]
    H[RedisplayStartMenu<br>home] -->|A| S[StartMenuSelectedItem]
    S -->|PC| P[StartMenuPCBox → ActivatePCFromStartMenu] -->|e = $ff| H
    S -->|e = original index 0-6| J[StartMenu_* jump chain<br>unchanged]
```

`wMaxMenuItem` holds the number of entries (one past the last index, as in the
original), so the wrap code no longer recomputes it from the POKéDEX flag. The
cursor index stays positional (`wBattleAndStartSavedMenuItem`), so it may point at
another entry right after the PC appears, like when the POKéDEX does.

Found on the way: the list menu named the chosen item with `GetName` without setting
`wNameListType`. Since `GetName` only names TMs / HMs for `ITEM_NAME` (GX fix of the
original bug), a TM chosen right after a move name was printed read a random name
list (here: a crash on A over a TM). The list now calls `GetItemName`.
