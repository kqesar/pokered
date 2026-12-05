GetItemPrice::
; Stores item's price as BCD at hItemPrice (3 bytes)
; Input: [wCurItem] = item id
	ldh a, [hLoadedROMBank]
	push af
	ld a, [wListMenuID]
	cp MOVESLISTMENU
	ld a, BANK(ItemPrices)
	jr nz, .ok
	ld a, BANK(TutorMovePrices) ; Move Tutor list
.ok
	ldh [hLoadedROMBank], a
	ld [rROMB], a
	ld hl, wItemPrices
	ld a, [hli]
	ld h, [hl]
	ld l, a
	ld a, [wCurItem]
	jr z, .getPrice ; GX (B9.12): still the flags of the MOVESLISTMENU test above (loads keep them): in the tutor list an id of $C4 or more
	; (CHUTE NEIGE, ATTRACTION) is a move, not a TM
	cp ITEM_MACHINE ; GX (Lot 15d): a machine, its number is in wMachineNum
	jr z, .getTMPrice
.getPrice
	ld bc, $3
.loop
	add hl, bc
	dec a
	jr nz, .loop
	dec hl
	ld a, [hld]
	ldh [hItemPrice + 2], a
	ld a, [hld]
	ldh [hItemPrice + 1], a
	ld a, [hl]
	ldh [hItemPrice], a
	jr .done
.getTMPrice
	ld a, BANK(GetMachinePrice)
	ldh [hLoadedROMBank], a
	ld [rROMB], a
	call GetMachinePrice
.done
	ld de, hItemPrice
	pop af
	ldh [hLoadedROMBank], a
	ld [rROMB], a
	ret
