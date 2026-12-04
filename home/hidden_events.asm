UpdateCinnabarGymGateTileBlocks::
	farjp UpdateCinnabarGymGateTileBlocks_

CheckForHiddenEventOrBookshelfOrCardKeyDoor::
	ldh a, [hLoadedROMBank]
	push af
IF DEF(_DEBUG)
	ld a, [wCurRegion] ; GX 12.3: a Johto map has its bg events in the events block (HOOK_GX_BGEVENT), no hidden events or bookshelf tiles
	dec a
	jr z, .nothingFound
ENDC
	ldh a, [hJoyHeld]
	bit B_PAD_A, a
	jr z, .nothingFound
; A button is pressed
	ld a, BANK(CheckForHiddenEvent)
	ldh [hLoadedROMBank], a
	ld [rROMB], a
	call CheckForHiddenEvent
	ldh a, [hDidntFindAnyHiddenEvent]
	and a
	jr nz, .hiddenEventNotFound
	ld a, [wHiddenEventFunctionRomBank]
	ldh [hLoadedROMBank], a
	ld [rROMB], a
	ld de, .returnAddress
	push de
	jp hl
.returnAddress
	xor a
	jr .done
.hiddenEventNotFound
	farcall PrintBookshelfText
	ldh a, [hInteractedWithBookshelf]
	and a
	jr z, .done
.nothingFound
	ld a, $ff
.done
	ldh [hItemAlreadyFound], a
	pop af
	ldh [hLoadedROMBank], a
	ld [rROMB], a
	ret
