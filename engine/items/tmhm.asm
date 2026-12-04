; checks if the mon in [wWhichPokemon] already knows the move in [wMoveNum]
CheckIfMoveIsKnown:
	ld a, [wWhichPokemon]
	ld hl, wPartyMon1Moves
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld c, 0 ; the slot (GX 11.5: a move is its low byte and the high bit of struct byte 25)
.loop
	call GetStructMove9 ; de = the move of that slot
	ld a, [wMoveNum]
	cp e
	jr nz, .next
	ld a, [wMoveNumHi]
	cp d
	jr z, .alreadyKnown ; found a match
.next
	inc c
	ld a, c
	cp NUM_MOVES
	jr nz, .loop
	and a
	ret
.alreadyKnown
	ld hl, AlreadyKnowsText
	call PrintText
	scf
	ret

AlreadyKnowsText:
	text_far _AlreadyKnowsText
	text_end
