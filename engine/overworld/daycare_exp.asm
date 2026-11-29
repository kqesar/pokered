; Day Care experience and the second slot (docs/daycare.md, docs/breeding.md "Day Care").
;
; Slot 1 (the gentleman) is wDayCareInUse .. wDayCareMon in WRAM, saved with the main data.
; Slot 2 (the old woman) is the same 56 bytes in the GX SRAM block (sGXDayCare2*, play
; copy). Her script swaps the two (SwapDayCareSlots), runs the gentleman's code with her
; own texts, and swaps them back: slot 2 has everything slot 1 has.

; Called once per step by ApplyOutOfBattlePoisonDamage: both slots grow, and the steps to the next
; draw for an egg are counted (BIT_BREED_COMPATIBLE, engine/pokemon/breeding.asm).
DayCareStep::
; GX: 1 exp per step, +1 per badge (docs/daycare.md)
	ld a, [wObtainedBadges]
	ld b, 1
.countBadges
	srl a
	jr nc, .noBadge
	inc b
.noBadge
	and a
	jr nz, .countBadges
	ld a, [wDayCareInUse]
	and a
	jr z, .slot2
	ld hl, wDayCareMonExp
	call AddDayCareExp
.slot2
	; the play copy is in SRAM: every access selects its bank itself (RTC latch, rtc.asm)
	ld a, RAMG_SRAM_ENABLE
	ld [rRAMG], a
	ld a, BANK(sGXDayCare2InUse)
	ld [rRAMB], a
	ld a, [sGXDayCare2InUse]
	and a
	jr z, .done
	ld hl, sGXDayCare2Mon + MON_EXP
	call AddDayCareExp
	; the two mons can breed: count the steps to the next draw for an egg (B6.6)
	ld a, [sGXBreedFlags]
	bit BIT_BREED_COMPATIBLE, a
	jr z, .done
	ld hl, sGXStepsToEgg
	dec [hl]
	jr nz, .done
	xor a ; RAMG_SRAM_DISABLE
	ld [rRAMG], a
	farcall BreedEggDraw ; clobbers a, b, c, hl: nothing here needs them
	ret
.done
	xor a ; RAMG_SRAM_DISABLE
	ld [rRAMG], a
	ret

; hl = the 3-byte big-endian experience of a Day Care mon, b = experience to add.
; The high byte saturates at $50 as in Gen 1 (above the max exp of every growth rate).
AddDayCareExp:
	inc hl
	inc hl
	ld a, [hl]
	add b
	ld [hld], a
	ret nc
	inc [hl]
	ret nz
	dec hl
	inc [hl]
	ld a, [hl]
	cp $50
	ret c
	ld a, $50
	ld [hl], a
	ret

; The old woman's script starts here: slot 2 becomes slot 1, after a check. The block's 8-bit checksum
; lets a damaged one through 1 time in 256 (docs/breeding.md "Corruption"), so a slot that cannot be a
; real one (not 0 / 1, no species, a level outside 1-100, no valid move) is emptied instead of
; being read. Both names are forced to end with a terminator and a move above NUM_ATTACKS is dropped
; (the moves after it move up, with their PP). Called with farcall (clobbers a, b, c, d, e, hl).
EnterGrannySlot::
	call SwapDayCareSlots
	ld a, [wDayCareInUse]
	and a
	ret z
	dec a
	jr nz, .invalid
	ld a, [wDayCareMonSpecies]
	and a
	jr z, .invalid
	cp NUM_POKEMON_INDEXES + 1
	jr nc, .invalid
	ld a, [wDayCareMonBoxLevel]
	and a
	jr z, .invalid
	cp MAX_LEVEL + 1
	jr nc, .invalid
	ld a, "@" ; both names are printed up to their terminator
	ld [wDayCareMonName + NAME_LENGTH - 1], a
	ld [wDayCareMonOT + NAME_LENGTH - 1], a
	; c = mask of the valid moves (bit i = move i), built with the first move in bit 4 then swapped
	ld hl, wDayCareMon + MON_MOVES
	ld b, NUM_MOVES
	ld c, 0
.scanMoves
	ld a, [hli]
	and a ; clears the carry: no move
	jr z, .rotate
	cp NUM_ATTACKS + 1 ; carry set = a valid move
.rotate
	rr c
	dec b
	jr nz, .scanMoves
	swap c
	ld a, c ; a real mon knows at least one move
	and a
	jr z, .invalid
	push bc
	ld hl, wDayCareMon + MON_MOVES
	call CompactByMask
	pop bc
	ld hl, wDayCareMon + MON_PP ; the PP of the dropped moves go the same way
	jr CompactByMask
.invalid
	xor a
	ld [wDayCareInUse], a
	ret

; hl = a list of NUM_MOVES bytes, c = which ones to keep (bit i = entry i): the kept ones move up
; in order and the rest of the list is zeroed.
CompactByMask:
	ld d, h
	ld e, l
	ld b, NUM_MOVES
.keep
	ld a, [hli]
	srl c
	jr nc, .drop
	ld [de], a
	inc de
.drop
	dec b
	jr nz, .keep
.fill
	ld a, e
	cp l
	ret z
	xor a
	ld [de], a
	inc de
	jr .fill

; Swaps slot 1 (WRAM) and slot 2 (SRAM play copy). Called with farcall (clobbers a, b, c, hl).
SwapDayCareSlots::
	ld a, RAMG_SRAM_ENABLE
	ld [rRAMG], a
	ld a, BANK(sGXDayCare2InUse)
	ld [rRAMB], a
	ld hl, wDayCareInUse
	ld de, sGXDayCare2InUse
	ld b, DAYCARE_SLOT_SIZE
.loop
	ld a, [de]
	ld c, a
	ld a, [hl]
	ld [de], a
	ld [hl], c
	inc hl
	inc de
	dec b
	jr nz, .loop
	xor a ; RAMG_SRAM_DISABLE
	ld [rRAMG], a
	ret

	ASSERT DAYCARE_SLOT_SIZE == 1 + NAME_LENGTH + NAME_LENGTH + BOXMON_STRUCT_LENGTH, "DAYCARE_SLOT_SIZE is wrong"
	ASSERT wDayCareMonOT == wDayCareMonName + NAME_LENGTH, "Day Care slot 1: fields not contiguous"
	ASSERT wDayCareMon == wDayCareMonOT + NAME_LENGTH, "Day Care slot 1: fields not contiguous"
	ASSERT wDayCareMon + BOXMON_STRUCT_LENGTH == wMainDataEnd, "Day Care slot 1: size"
	ASSERT wDayCareMonName == wDayCareInUse + 1, "Day Care slot 1: fields not contiguous"
	ASSERT sGXDayCare2MonName == sGXDayCare2InUse + 1, "Day Care slot 2: layout differs from slot 1"
	ASSERT sGXDayCare2MonOT == sGXDayCare2MonName + NAME_LENGTH, "Day Care slot 2: layout differs from slot 1"
	ASSERT sGXDayCare2Mon == sGXDayCare2MonOT + NAME_LENGTH, "Day Care slot 2: layout differs from slot 1"
	ASSERT sGXDayCare2Mon + BOXMON_STRUCT_LENGTH == sGXBreedFlags, "Day Care slot 2: size"
