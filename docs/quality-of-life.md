# Quality of life (roadmap phase 3)

Small modern conveniences. Unlike the battle rules, they are always on.

| # | Feature | Behaviour | Code |
|---|---------|-----------|------|
| 2 | **Reusable TMs** | A TM is not used up (like HMs). Shops sell one copy, and refuse a TM the player already has ("You already have that machine!"). TM prices are doubled (2000-10000 ¥). | `ItemUseTMHM` (no `RemoveUsedItem`), `DisplayPokemartDialogue_` (quantity 1), `GetMachinePrice` (×2 with a BCD carry into the ten thousands) |
| G12 | **TM moves in the bag** | The second row of a TM / HM entry shows its move instead of a quantity (useless now): "TM32" / "DOUBLE TEAM". The full name fits (12 characters max); the classic "TM24 TBOLT" style would truncate 32 of the 55 names. | `PrintListMenuEntries` → `PrintMachineMoveName` |
| 8 | **"Use another Repel?"** | When a Repel wears off and the bag still has the same kind, a YES / NO uses one (same steps: 100 / 200 / 250). | `ItemUseRepelCommon` stores `wLastRepelUsed` (saved, from the 8 padding bytes after `wUnusedCardKeyGateID`); `DisplayRepelWoreOffText` → `RepelWoreOffPrompt` |
| 9 | **Catch experience** | A capture gives the experience of a KO (Gen 6+), to the mons that fought and with the Exp. All. | `GiveCatchExperience` (core.asm) runs the KO's experience code (`GiveExpForEnemyMon`) after "All right! X was caught!", saving the species, level and bag index the capture code still needs |
| G5 | **PC storage** | Changing boxes no longer asks "data will be saved, is that OK?"; DEPOSIT and WITHDRAW reopen the list after each mon while possible. | `ChangeBox`, `BillsPCDeposit` / `BillsPCWithdraw` |
| G13 | **Low HP alarm** | Three beeps, then silence until the HP bar leaves the red zone. | `PlayDanger` (crysaudio): bits 5-6 of `wLowHealthAlarm` count the beeps; the battle code clears the byte when the bar is no longer red |
| G11 | **Owned indicator** | A Poké Ball next to a wild Pokémon's name when it is already owned. | already in the pokered-gbc base (`EnemyHUDHAX`, color/draw_hud_pokeball_gfx.asm) |
| G15 | **Run on Surf** | Holding B while surfing doubles the speed, like running (16 → 8 frames per tile). | `DoBikeSpeedup` |
| 7 | **BOX LINK** | Key item that opens Bill's PC (Pokémon storage) from the bag, outside battles. Bill gives it right after the S.S. Ticket (or later if the bag was full). | item `BOX_LINK` ($60), `ItemUseBoxLink` → `BoxLinkPC`, `BillsHouseBillSSTicketText`, flag `EVENT_GOT_BOX_LINK` (an unused Route 25 flag) |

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
| `tools/gx/tests/q3_quality_of_life.py` | video: TM taught and kept, prices ×2, Repel prompt, catch experience (Pidgey 135 → 370 EXP), two deposits in a row, box change without the question, alarm silent after 3 beeps, surfing speed |
| `tools/gx/tests/q3_bill_and_mart.py` | video: Bill gives the BOX LINK once; Celadon 2F refuses an owned TM, sells one TM REFLECT for 2000 ¥ |
