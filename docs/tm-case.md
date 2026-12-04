# TM case

TMs and HMs no longer take bag slots. Owning a machine is one bit in the saved
data, and the key item **BOITE CT** (TM CASE) lists them. Same idea as FireRed / LeafGreen's
TM Case, rebuilt on Gen 1's list menu.

## Why

The bag holds 20 entries. GX has 50 reusable TMs ([quality-of-life.md](quality-of-life.md)),
5 HMs, 11 evolution items and more key items than the original game: a player who
collects the machines runs out of bag space halfway through the game. Since TMs are
reusable, a TM is either owned or not: one bit carries all the information a
`(item, quantity)` bag entry stored.

## Behaviour

| Situation | What happens |
|-----------|--------------|
| A TM / HM is received (gift, mart, ball on the ground, PC withdraw) | It goes to the case. The call always succeeds, even with a full bag. The first time, the **BOITE CT** key item goes to the bag. |
| START > OBJET > BOITE CT > UTIL. | List of the owned machines, TMs by number then HMs, with the [move info box](move-info-box.md) under it. A teaches the machine (same texts and party menu as from the bag), then the list comes back with the cursor where it was. B goes back to the bag. |
| The case is empty | "La BOITE CT est vide." |
| In battle | the Oak message "CHEN: Allô? <PLAYER>? C'est pas l'moment de faire ça!" (as the bag's TMs in Gen 1) |
| Toss / sell | The BOITE CT is a key item; machines are not in the bag, so they cannot be tossed or sold (one reusable copy each). |
| A mart sells a TM already owned | "Tu as déjà cette machine!" (unchanged: the check asks the case) |
| Field moves without teaching HMs | Unchanged: the HM check asks the case ([overworld-movement.md](overworld-movement.md)) |
| Older save with machines in the bag | Opening the bag (START > OBJET) moves them to the case, then adds the BOITE CT. |
| The BOITE CT was put in the player's PC | It is not given again; withdraw it to see the machines. |

## Data

`wTMCaseFlags` (ram/wram.asm) is a `flag_array NUM_TM_HM`: 55 bits in 7 bytes, bit
*n* for machine *n* (TM01-TM50 = bits 0-49, HM01-HM05 = bits 50-54, the order of
`TMToMove`). It replaces the 7 unused bytes right after `wToggleableObjectFlags`,
inside `wMainData`, so it is saved with the game and is zero in saves made before
this feature: nothing to convert besides the bag migration.

Item IDs are unchanged: the HMs (`$C4`-`$C8`) and TMs (`$C9`-`$FA`) keep their item
constants, so scripts, marts and `GiveItem` keep naming them as items. Only the
bag storage changed. The new key item `TM_CASE` is `$61`.

## Mechanism

```mermaid
flowchart TD
    G["GiveItem / mart / PC withdraw<br>AddItemToInventory(bag)"] --> R{"item ≥ HM01<br>and list = bag?"}
    R -->|no| B[normal bag code]
    R -->|yes| A["AddMachineToTMCase<br>set bit in wTMCaseFlags"]
    A --> T{"BOITE CT in bag<br>or in the PC?"}
    T -->|no| GT[add BOITE CT to the bag]
    T -->|yes| OK[carry: success]
    GT --> OK

    Q["GetQuantityOfItemInBag(b)"] --> QM{"b ≥ HM01?"}
    QM -->|yes| QC["TMCaseHasMachine<br>bit set → b = 1"]
    QC -->|bit clear| QB[scan the bag<br>older saves]
    QM -->|no| QB

    S["START > OBJET<br>StartMenu_Item"] --> M["MigrateBagMachines<br>bag machines → bits"]
    M --> L[bag list]
    L -->|BOITE CT > UTIL.| U["ItemUseTMCase → TMCaseMenu"]
    U --> LL["BuildTMCaseList (wTileMapBackup)<br>DisplayListMenuID"]
    LL -->|A| TT["UseItem → ItemUseTMHM"] --> LL
    LL -->|B| L
```

The two redirections sit where every caller already goes through:

- **`AddItemToInventory_`** (engine/items/inventory.asm): a machine sent to the bag
  (`hl == wNumBagItems`) calls `AddMachineToTMCase` and returns with carry set. The
  PC item list (`sGXPCItems` in SRAM since save v6, [save-v6-plan.md](save-v6-plan.md)) is not redirected: an older save keeps
  its TMs there, and withdrawing them sends them to the case (`GiveTMCaseIfMissing` reads the PC list in SRAM and closes
  it again, so the PC menu opens it again before it removes the withdrawn entry).
- **`GetQuantityOfItemInBag`** (engine/items/get_bag_item_quantity.asm): for a
  machine, `TMCaseHasMachine` answers first; if the bit is clear the bag is still
  scanned, so a machine an older save left in the bag (not migrated yet) counts.

`TMCaseMenu` (engine/items/tm_case.asm) builds the list in `wTileMapBackup` (the
screen buffer 1: free while the list is shown, and rebuilt on every loop because
teaching a move saves the screen there). The list is a `PRICEDITEMLISTMENU` (one
byte per entry) without prices, which also gets the move info box. Before each
display it reloads screen buffer 2 (the map and the START menu), so the bag list,
the UTIL. / JETER box and the "Enseigner à quel POKéMON?" text never show around the case list.

## Limits

- If the bag is full when the first machine arrives, the BOITE CT is added the next
  time the bag opens with a free slot; the machines are owned in the meantime
  (marts and field moves see them).
- The battle bag does not migrate: a machine an older save left in the bag shows
  there until the START menu bag is opened once.
- Machines cannot be given away or stored in the PC from the case.

## Tests

`tools/gx/tests/quality-of-life/b42_tm_case.py` (video): `GiveItem` of TMs and HMs
(case, not bag, one BOITE CT), older-save migration, list order and names, info box,
scroll, RETOUR, NON to teaching (no text left), teaching from the case (list back,
cursor kept, TM kept), B back to the bag at the same place, no list in battle, no
second BOITE CT while one is in the PC, empty case. The mart and field move tests
(`q3_bill_and_mart.py`, `f6_field_moves_no_hm.py`) and the move info box test
(`g12b_move_info_box.py`) use machines in the case.
