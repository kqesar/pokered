; TM case (GX, batch 4), see docs/tm-case.md. TMs and HMs no longer take bag slots:
; owning one is a bit of wTMCaseFlags / wTMCaseFlags2 (machine number - 1), and the key item
; TM CASE lists them. Since Lot 15d a machine is not an item at all: it travels as wCurItem = ITEM_MACHINE with its number in
; wMachineNum. AddItemToInventory_ sends it here when it is given, GetQuantityOfItemInBag answers from here, and
; MigrateMachinesToBits (once, for a file older than version 7) moves the machines of an old bag and PC box into the case.

; a = machine number (1-NUM_MACHINES) -> hl = the flag array, c = its bit in it
MachineFlagArray::
	dec a
	ld c, a
	ld hl, wTMCaseFlags
	cp TM_CASE_BYTES_1 * 8
	ret c
	sub TM_CASE_BYTES_1 * 8
	ld c, a
	ld hl, wTMCaseFlags2
	ret

; [wMachineNum] = a machine going to the bag: owned from now on. Always succeeds.
AddMachineToTMCase::
	ld a, [wMachineNum]
	call MachineFlagArray
	ld b, FLAG_SET
	predef FlagActionPredef
	; fallthrough

; the TM CASE goes in the bag the first time a machine is stored (if the bag is
; full, opening the bag later adds it); not when it was put in the player's PC
GiveTMCaseIfMissing:
	ld b, TM_CASE
	predef GetQuantityOfItemInBag
	ld a, b
	and a
	ret nz
	callfar SelectGXExtSRAM ; GX (11.1, W1): the PC list is in SRAM; this closes it again below, so a PC menu that
	; called us (a machine withdrawn into the bag) opens it again before its next use
	ld hl, sGXPCItems + 1
.pcLoop
	ld a, [hli]
	cp $ff
	jr z, .notInPC
	cp TM_CASE
	jr z, .inPC
	inc hl
	jr .pcLoop
.inPC
	callfar CloseGXExtSRAM
	ret
.notInPC
	callfar CloseGXExtSRAM
	ld a, [wCurItem]
	push af
	ld a, [wItemQuantity]
	push af
	ld a, TM_CASE
	ld [wCurItem], a
	ld a, 1
	ld [wItemQuantity], a
	ld hl, wNumBagItems
	call AddItemToInventory
	pop af
	ld [wItemQuantity], a
	pop af
	ld [wCurItem], a
	ret

; [wMachineNum] -> e = 1 if the case holds it, else 0
TMCaseHasMachine::
	ld a, [wMachineNum]
	call MachineFlagArray
	ld b, FLAG_TEST
	predef FlagActionPredef
	ld e, 0
	ld a, c
	and a
	ret z
	inc e
	ret

; The machine of an old item id (before Lot 15d: HM01-HM05 = $C4-$C8, TM01-TM50 = $C9-$FA) -> its number (HM01 51, TM01 1); a >= LEGACY_HM01
LegacyMachineNumber:
	cp LEGACY_TM01
	jr nc, .tm
	sub LEGACY_HM01 - NUM_TMS - 1 ; HM01 -> 51
	ret
.tm
	sub LEGACY_TM01 - 1 ; TM01 -> 1
	ret

; TryLoadSaveFile (Lot 15d, MigrateToV7): the machines of a file of version 6 or older, in its bag AND PC box, become bits of the case. Before
; Lot 15d a machine was the item id $C4-$FA, which the new items use now, so this runs ONLY for a file the version byte says is older
; than 7 (the stamp is what makes the ids reusable: docs/save-v6-plan.md "Items: I1, and the machine ids"). Idempotent (a cut leaves
; a v6 file and the step runs again), and collapsing to one bit loses the extra copies of a machine (there is no sell value to
; keep). The PC play copy (SRAM) is migrated in place; MigrateToV7 saves it and the main data. Keeps the three item variables of
; the caller. An id above $FA (never an item) is dropped with its quantity.
MigrateMachinesToBits::
	ld a, [wCurItem]
	push af
	ld a, [wItemQuantity]
	push af
	ld a, [wWhichPokemon]
	push af
.pc
	callfar SelectGXExtSRAM
	ld hl, sGXPCItems + 1
	ld c, 0
.pcScan
	ld a, [hli]
	cp $ff
	jr z, .pcDone
	cp LEGACY_HM01
	jr nc, .pcMachine
	inc hl
	inc c
	jr .pcScan
.pcMachine
	ld [wCurItem], a
	ld a, c
	ld [wWhichPokemon], a
	ld a, [hl] ; its quantity: all of them go
	ld [wItemQuantity], a
	ld hl, sGXPCItems
	call RemoveItemFromInventory
	ld a, [wCurItem]
	call SetLegacyMachineBit
	jr .pc ; the list moved: start again
.pcDone
	callfar CloseGXExtSRAM
	call MigrateBagMachines ; the bag, then the TM CASE if any bit is set
	pop af
	ld [wWhichPokemon], a
	pop af
	ld [wItemQuantity], a
	pop af
	ld [wCurItem], a
	ret

; a = an old machine id: its bit is set (an id above $FA sets nothing)
SetLegacyMachineBit:
	cp LEGACY_TM01 + NUM_TMS
	ret nc
	call LegacyMachineNumber
	call MachineFlagArray
	ld b, FLAG_SET
	predef_jump FlagActionPredef

; the machines left in the bag by a file of version 6 or older go to the case
MigrateBagMachines::
	ld hl, wBagItems
	ld c, 0 ; index
.loop
	ld a, [hli]
	cp $ff
	jr z, .done
	cp LEGACY_HM01
	jr nc, .machine
	inc hl
	inc c
	jr .loop
.machine
	ld [wCurItem], a
	ld a, c
	ld [wWhichPokemon], a
	ld a, [hl] ; quantity: all of them go
	ld [wItemQuantity], a
	ld hl, wNumBagItems
	call RemoveItemFromInventory
	ld a, [wCurItem]
	call SetLegacyMachineBit
	jr MigrateBagMachines ; the list moved: start again
.done
	; fallthrough

; StartMenu_Item (and the end of the migration): the TM CASE goes in the bag if a machine is owned and it was not given yet (the bag was full
; when the first machine came). Keeps nothing: it is called with the item variables free.
GiveTMCaseIfAnyMachine::
	ld hl, wTMCaseFlags
	ld b, TM_CASE_BYTES_1 ; (the two arrays are not adjacent: wTMCaseFlags2 is checked below)
	xor a
.anyMachine
	or [hl]
	inc hl
	dec b
	jr nz, .anyMachine
	ld hl, wTMCaseFlags2
	ld b, TM_CASE_BYTES_2
.anyMachine2
	or [hl]
	inc hl
	dec b
	jr nz, .anyMachine2
	and a
	ret z
	jp GiveTMCaseIfMissing

; TM CASE > USE (outside battles): the machines in a list (with the move info box);
; the chosen one is taught as from the bag, then the list comes back. B goes back
; to the bag.
TMCaseMenu::
	ld a, [wListScrollOffset] ; the bag's
	push af
	xor a
	ld b, a ; cursor, scroll of the case list
	ld c, a
.loop
	push bc
	call BuildTMCaseList
	pop bc
	ld a, [wTileMapBackup]
	and a
	jr z, .empty
	push bc
	call LoadScreenTilesFromBuffer2DisableBGTransfer ; the map and START menu: no
	; bag list, USE / TOSS box or "Teach ...?" text left around the case list
	pop bc
	ld a, LOW(wTileMapBackup)
	ld [wListPointer], a
	ld a, HIGH(wTileMapBackup)
	ld [wListPointer + 1], a
	xor a
	ld [wPrintItemPrices], a
	ld a, MACHINELISTMENU ; one byte per entry (a machine number), no quantity
	ld [wListMenuID], a
	ld a, b
	ld [wCurrentMenuItem], a
	ld a, c
	ld [wListScrollOffset], a
	call DisplayListMenuID
	jr c, .exit
	ld a, [wCurrentMenuItem]
	ld b, a
	ld a, [wListScrollOffset]
	ld c, a
	push bc
	call SaveScreenTilesToBuffer1 ; ItemUseTMHM restores it on cancel (the list
	; there is no longer needed: it is built again)
	ld a, [wUpdateSpritesEnabled]
	push af
	xor a
	ld [wPseudoItemID], a
	call UseItem ; ItemUseTMHM (the list left wCurItem = ITEM_MACHINE and wMachineNum = the machine)
	ld a, [wActionResultOrTookBattleTurn]
	cp 2 ; NO to "Teach ... ?": no party menu shown
	jr z, .noPartyMenu
	call GBPalWhiteOutWithDelay3
	call RestoreScreenTilesAndReloadTilePatterns
.noPartyMenu
	pop af
	ld [wUpdateSpritesEnabled], a
	pop bc
	jr .loop
.empty
	ld hl, .EmptyText
	call PrintText
.exit
	pop af
	ld [wListScrollOffset], a
	xor a
	ld [wActionResultOrTookBattleTurn], a ; the TM CASE itself is not used up
	ret

.EmptyText:
	text "La BOITE CT"
	line "est vide."
	prompt

; wTileMapBackup = count, the machine numbers owned (TM01-TM50, TM51-TM83, then HM01-HM05, HM06-HM07), $ff
BuildTMCaseList:
	ld de, wTileMapBackup + 1
	ld c, 1 ; the display index: 1-83 the TMs, 84-90 the HMs
.loop
	push bc
	push de
	ld a, c
	call DisplayIndexToMachine
	ld [wMachineNum], a
	call MachineFlagArray
	ld b, FLAG_TEST
	predef FlagActionPredef
	ld a, c
	pop de
	pop bc
	and a
	jr z, .next
	push de
	ld a, c
	call DisplayIndexToMachine
	pop de
	ld [de], a
	inc de
.next
	inc c
	ld a, c
	cp NUM_MACHINES + 1
	jr c, .loop
	ld a, $ff
	ld [de], a
	ld a, e
	sub LOW(wTileMapBackup + 1)
	ld [wTileMapBackup], a
	ret

; a = 1-90, the order the case lists in (the TMs by their number, then the HMs) -> the machine number
; 1-50 -> 1-50, 51-83 -> 56-88 (+5), 84-88 -> 51-55 (-33), 89-90 -> 89-90
DisplayIndexToMachine:
	cp NUM_TMS + 1
	ret c
	cp NUM_TMS + NUM_TMS_2 + 1
	jr nc, .hm
	add NUM_HMS
	ret
.hm
	cp NUM_TMS + NUM_TMS_2 + NUM_HMS + 1
	ret nc ; HM06-HM07
	sub NUM_TMS_2 ; 84 -> 51
	ret
