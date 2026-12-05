; The machine names (Lot 15d), moved from ROM0 to the "Moved from Home" ROMX section by P2 (docs/home-budget.md): GetMachineName in
; home.asm is a `gxhook` stub that keeps the name. Reads only WRAM and its own prefixes; called by GetName for an ITEM_MACHINE entry.

_GetMachineName::
; copies the name of the machine [wMachineNum] to wNameBuffer: "CT" + the display number (machine 1-50 CT01-50, 51-55 CS01-05,
; 56-88 CT51-83, 89-90 CS06-07)
	push hl
	push de
	push bc
	ld a, [wNamedObjectIndex] ; species-lo ok (a name index)
	push af
	ld a, [wMachineNum]
	cp NUM_TMS + 1
	jr c, .WriteTM
	cp NUM_TM_HM + 1
	jr c, .hm1
	cp NUM_TM_HM + NUM_TMS_2 + 1
	jr c, .tm2
	sub NUM_TM_HM + NUM_TMS_2 - NUM_HMS ; machine 89 -> CS06
	jr .WriteHM
.hm1
	sub NUM_TMS ; machine 51 -> CS01
.WriteHM
	ld hl, HiddenPrefix ; points to "CS"
	jr .WriteMachinePrefix
.tm2
	sub NUM_HMS ; machine 56 -> CT51
.WriteTM
	ld hl, TechnicalPrefix ; points to "CT"
.WriteMachinePrefix
	ld [wNamedObjectIndex], a ; species-lo ok ; the display number
	ld bc, 2
	ld de, wNameBuffer
	call CopyData

; now convert the display number to text
	ld a, [wNamedObjectIndex] ; species-lo ok (a name index)
	ld b, '0'
.FirstDigit
	sub 10
	jr c, .SecondDigit
	inc b
	jr .FirstDigit
.SecondDigit
	add 10
	push af
	ld a, b
	ld [de], a
	inc de
	pop af
	ld b, '0'
	add b
	ld [de], a
	inc de
	ld a, '@'
	ld [de], a
	pop af
	ld [wNamedObjectIndex], a ; species-lo ok (restored)
	pop bc
	pop de
	pop hl
	ret

TechnicalPrefix::
	db "CT"
HiddenPrefix::
	db "CS"
