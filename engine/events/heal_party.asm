HealParty:
; Restore HP and PP.

	ld hl, wPartySpecies ; species-lo ok (the list: eggs and the terminator only)
	ld de, wPartyMon1HP
.healmon
	ld a, [hli]
	cp $ff
	jr z, .done
	cp EGG
	jr nz, .notEgg
; GX: an egg stays at 0 HP, or it could fight (and hatch counters are not PP)
	push hl
	ld hl, PARTYMON_STRUCT_LENGTH
	add hl, de
	ld d, h
	ld e, l
	pop hl
	jr .healmon
.notEgg

	push hl
	push de

	ld hl, MON_STATUS - MON_HP
	add hl, de
	xor a
	ld [hl], a

	push de
	ld hl, MON_BALL - MON_HP ; GX 11.5: the high bits of the four moves (byte 25) wait in wMovesHi
	add hl, de
	ld a, [hl]
	ld [wMovesHi], a
	ld b, NUM_MOVES ; A Pokémon has 4 moves
.pp
	ld hl, MON_MOVES - MON_HP
	add hl, de

	ld a, [hl]
	and a
	jr z, .nextmove

	ld hl, MON_PP - MON_HP
	add hl, de

	push hl
	push de
	push bc

	ld c, a
	ld a, NUM_MOVES
	sub b
	call MoveHiMask
	ld b, a
	ld a, [wMovesHi]
	and b
	jr z, .noHighBit
	ld a, 1
.noHighBit
	ld [wMoveArgHi], a
	ld a, c
	call MoveRowPointer
	ld de, wMoveData
	ld a, BANK(Moves)
	call FarCopyData
	ld a, [wMoveData + MOVE_PP]

	pop bc
	pop de
	pop hl

	inc de
	push bc
	ld b, a
	ld a, [hl]
	and PP_UP_MASK
	add b
	ld [hl], a
	pop bc

.nextmove
	dec b
	jr nz, .pp
	pop de

	ld hl, MON_MAXHP - MON_HP
	add hl, de
	ld a, [hli]
	ld [de], a
	inc de
	ld a, [hl]
	ld [de], a

	pop de
	pop hl

	push hl
	ld bc, PARTYMON_STRUCT_LENGTH
	ld h, d
	ld l, e
	add hl, bc
	ld d, h
	ld e, l
	pop hl
	jr .healmon

.done
	xor a
	ld [wWhichPokemon], a
	ld [wUsingPPUp], a

	ld a, [wPartyCount]
	ld b, a
.ppup
	push bc
	ld a, [wWhichPokemon]
	call IsPartyMonEgg ; GX: an egg keeps its PP as they are (no PP Up bonus on top)
	jr z, .nextPPUp
	call RestoreBonusPP
.nextPPUp
	pop bc
	ld hl, wWhichPokemon
	inc [hl]
	dec b
	jr nz, .ppup
	ret
