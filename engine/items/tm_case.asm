; TM case (GX, batch 4), see docs/tm-case.md. TMs and HMs no longer take bag slots:
; owning one is a bit of wTMCaseFlags (TM01-TM50 then HM01-HM05), and the key item
; TM CASE lists them. AddItemToInventory_ sends machines here when they go to the
; bag, GetQuantityOfItemInBag answers from here, and opening the bag moves the
; machines of older saves into the case.

; a = TM / HM item -> c = its bit in wTMCaseFlags
MachineFlagIndex:
	sub TM01 ; underflows for the HMs, which come before the TMs
	jr nc, .gotIndex
	add NUM_TMS + NUM_HMS ; HM01 -> 50
.gotIndex
	ld c, a
	ret

; [wCurItem] = TM / HM item going to the bag: owned from now on. Always succeeds.
AddMachineToTMCase::
	ld a, [wCurItem]
	call MachineFlagIndex
	ld hl, wTMCaseFlags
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

; d = TM / HM item -> e = 1 if the case holds it, else 0
TMCaseHasMachine::
	ld a, d
	call MachineFlagIndex
	ld hl, wTMCaseFlags
	ld b, FLAG_TEST
	predef FlagActionPredef
	ld e, 0
	ld a, c
	and a
	ret z
	inc e
	ret

; TryLoadSaveFile (GX 11.5): the machines of an older save's bag AND PC box become bits of the case. The machine ids retire (docs/save-v6-plan.md,
; "Items: I1, and the machine ids"), so no list may hold one by the time the id is reused. Idempotent and not gated by a version: it runs
; at every load, finds nothing in a file that has none (every v6 file written since, the bag and the PC never take a machine again),
; and a file loaded and not saved is migrated again at its next load. Collapsing to one bit loses the extra copies of a machine
; (there is no sell value to keep). Keeps the three item variables of the caller.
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
	cp HM01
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
	call MachineFlagIndex
	ld hl, wTMCaseFlags
	ld b, FLAG_SET
	predef FlagActionPredef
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

; StartMenu_Item: machines left in the bag by an older save go to the case.
MigrateBagMachines::
	ld hl, wBagItems
	ld c, 0 ; index
.loop
	ld a, [hli]
	cp $ff
	jr z, .done
	cp HM01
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
	call MachineFlagIndex
	ld hl, wTMCaseFlags
	ld b, FLAG_SET
	predef FlagActionPredef
	jr MigrateBagMachines ; the list moved: start again
.done
	ld hl, wTMCaseFlags
	ld b, (NUM_TM_HM + 7) / 8
	xor a
.anyMachine
	or [hl]
	inc hl
	dec b
	jr nz, .anyMachine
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
	ld a, PRICEDITEMLISTMENU ; one byte per entry, no quantity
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
	call UseItem ; ItemUseTMHM with [wCurItem]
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

; wTileMapBackup = count, machine items (TM01-TM50, then HM01-HM05), $ff
BuildTMCaseList:
	ld de, wTileMapBackup + 1
	ld c, 0 ; machine index
.loop
	push bc
	push de
	ld hl, wTMCaseFlags
	ld b, FLAG_TEST
	predef FlagActionPredef
	ld a, c
	pop de
	pop bc
	and a
	jr z, .next
	ld a, c
	cp NUM_TMS
	jr nc, .hm
	add TM01
	jr .store
.hm
	add HM01 - NUM_TMS
.store
	ld [de], a
	inc de
.next
	inc c
	ld a, c
	cp NUM_TM_HM
	jr c, .loop
	ld a, $ff
	ld [de], a
	ld a, e
	sub LOW(wTileMapBackup + 1)
	ld [wTileMapBackup], a
	ret
