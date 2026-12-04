; 9-bit move helpers (GX 11.5, docs/moves16.md).
;
; A move is a low byte (where the 8-bit id always was) and one high bit. The high bit of the four moves of a
; Pokémon is bit MOVE_HI_SHIFT + slot of struct byte MON_BALL, and every PACKED copy of those bits (wBattleMonMovesHi,
; wEnemyMonMovesHi, wMovesHi) has the same layout. The single-move variables have a "Hi" companion byte holding 0 or 1.
; In a register a move is `de` (d = 0 or 1, e = the low byte) when a routine returns or takes it as a value. The lookup routines
; that always took the move in `a` keep that, and take the high bit from wMoveArgHi, which they CONSUME (clear): a caller that does
; not know about 9 bits never sets it and passes a move below 256 (docs/species16.md has the same rule for species).
; The ids $101-$146 are the new moves ($100 is never a move: a low byte of 0 ends every move list).

; hl = a list of moves, c = slot (0-3), b = the packed high bits -> de = the move (d is 0 or 1). Keeps hl, bc.
GetMove9Bits::
	push bc
	push hl
	ld d, 0
	ld e, c
	add hl, de
	ld e, [hl]
	ld a, b
	swap a ; bit MOVE_HI_SHIFT + slot becomes bit slot
	inc c
.rotate
	rrca
	dec c
	jr nz, .rotate ; the carry is bit `slot`
	ld a, 0
	rla
	ld d, a
	pop hl
	pop bc
	ret

; hl = the moves of a struct (MON_MOVES, any struct that has byte MON_BALL), c = slot -> de = the move. Keeps hl, bc.
GetStructMove9::
	push bc
	push hl
	ld de, MON_BALL - MON_MOVES
	add hl, de
	ld b, [hl]
	pop hl
	call GetMove9Bits
	pop bc
	ret

; hl = a list of moves, c = slot, de = the move, b = the packed high bits (in and out): writes the low byte and sets the
; bit of the slot in b. Keeps hl, c, de.
SetMove9Bits::
	push hl
	ld a, c
	add l
	ld l, a
	jr nc, .noCarry
	inc h
.noCarry
	ld [hl], e
	pop hl
	push de
	ld e, MOVE_HI_MASK & $10 ; the bit of slot 0
	ld a, c
	and a
	jr z, .gotMask
.maskLoop
	sla e
	dec a
	jr nz, .maskLoop
.gotMask
	ld a, e
	cpl
	and b
	ld b, a
	ld a, d ; d is 0 or 1 (the high bit)
	and a
	ld a, b
	jr z, .done
	or e
.done
	ld b, a
	pop de
	ret

; hl = the moves of a struct, c = slot, de = the move: writes both halves (byte MON_BALL is read, changed and written back).
; Keeps hl, bc, de.
SetStructMove9::
	push bc
	push hl
	push de
	push hl
	ld de, MON_BALL - MON_MOVES
	add hl, de
	ld b, [hl]
	pop hl
	pop de
	push de
	call SetMove9Bits
	ld de, MON_BALL - MON_MOVES
	add hl, de
	ld [hl], b
	pop de
	pop hl
	pop bc
	ret

; a = the low byte of a move: a high bit that names no move (a low byte of 0, or above NUM_NEW_MOVES: a stray bit of a file or a
; partner that is not this game's, which every v5 file has clear) is cleared, so that it is read as the Kanto move of that low byte,
; as a build before 11.5 reads it. The release has no new move yet: every high bit is cleared there. Keeps a, bc, de, hl.
NormalizeMoveArg::
	push bc
	ld b, a
	ld a, [wMoveArgHi]
	and a
	jr z, .out
	ld a, b
	and a
	jr z, .clear
	cp NUM_NEW_MOVES + 1
	jr c, .out
.clear
	xor a
	ld [wMoveArgHi], a
.out
	ld a, b
	pop bc
	ret

; a = the low byte of a move (1-based), [wMoveArgHi] (consumed) -> hl = its row of Moves or NewMoves (both in BANK(Moves)),
; bc = MOVE_LENGTH. Keeps de.
MoveRowPointer::
	call NormalizeMoveArg
	dec a
	ld c, a
	ld a, [wMoveArgHi]
	ld b, a
	xor a
	ld [wMoveArgHi], a
	ld hl, Moves
	ld a, b
	and a
	jr z, .gotTable
	ld hl, NewMoves
.gotTable
	ld a, c
	ld bc, MOVE_LENGTH
	jp AddNTimes

; a = the low byte of a move, [wMoveArgHi] (consumed) -> a = the animation of that move: the move's own id below $100, the
; first byte of its row of NewMoves above (an existing animation: the new moves reuse them, wAnimationID stays 8 bits).
; Keeps bc, hl.
GetMoveAnimation::
	call NormalizeMoveArg
	ld b, a
	ld a, [wMoveArgHi]
	and a
	jr nz, .newMove
	ld a, b
	ret
.newMove
	ld a, b
	push hl
	push bc
	call MoveRowPointer
	ld a, BANK(Moves)
	call GetFarByte
	pop bc
	pop hl
	ret

; [wNamedObjectIndex] = the low byte of a move, [wMoveArgHi] (consumed) = its high bit -> de = wNameBuffer, the name. Keeps hl.
; The names of the moves $101 and above are their own list (NEW_MOVE_NAME, in a bank of its own).
GetMoveName::
	push hl
	ld a, MOVE_NAME
	ld [wNameListType], a
	ld a, BANK(MoveNames)
	ld [wPredefBank], a
	ld a, [wNamedObjectIndex] ; species-lo ok (a move id)
	cp REMIND_NEW_FIRST
	call nc, RemindEntryToMove ; a Reminder list entry for a move of 256 and above
	ld [wNamedObjectIndex], a ; species-lo ok (a move id)
	call NormalizeMoveArg
	ld a, [wMoveArgHi]
	and a
	jr z, .gotList
	xor a
	ld [wMoveArgHi], a
	ld a, NEW_MOVE_NAME
	ld [wNameListType], a
	ld a, BANK(NewMoveNames)
	ld [wPredefBank], a
.gotList
	ld a, [wNamedObjectIndex] ; species-lo ok (a move id)
	ld [wNameListIndex], a
	call GetName
	ld de, wNameBuffer
	pop hl
	ret

; c = slot (0-3) -> de = the move of that slot of the player's / the enemy's battle Pokémon. Keep bc, hl.
GetBattleMonMove9::
	ld a, [wBattleMonMovesHi]
	push hl
	ld hl, wBattleMonMoves
	jr GetBattleMove9Common

GetEnemyMonMove9::
	ld a, [wEnemyMonMovesHi]
	push hl
	ld hl, wEnemyMonMoves
GetBattleMove9Common:
	push bc
	ld b, a
	call GetMove9Bits
	pop bc
	pop hl
	ret

; c = slot -> wPlayerSelectedMove / wPlayerSelectedMoveHi from the player's battle Pokémon (what the FIGHT menu does).
; Returns a = the low byte. Keeps bc, de, hl.
SetPlayerSelectedMove9::
	push de
	call GetBattleMonMove9
	ld a, e
	ld [wPlayerSelectedMove], a
	ld a, d
	ld [wPlayerSelectedMoveHi], a
	ld a, e
	pop de
	ret

; a = a slot (0-3) -> a = the mask of its high bit in a packed byte (MOVE_HI_SHIFT + slot). Keeps bc, de, hl.
MoveHiMask::
	push bc
	ld b, a
	inc b
	ld a, 1 << MOVE_HI_SHIFT
.loop
	dec b
	jr z, .done
	add a
	jr .loop
.done
	pop bc
	ret

; hl -> a packed byte of high bits, b and c = two slots: swaps their bits. Keeps hl. Clobbers a, bc, de.
SwapMoveHiBits::
	ld a, b
	call MoveHiMask
	ld d, a
	ld a, c
	call MoveHiMask
	ld e, a
	ld a, [hl]
	ld b, a ; the byte as it was
	ld c, 0
	and d
	jr z, .slotAClear
	ld c, e ; the bit of A moves to B
.slotAClear
	ld a, b
	and e
	jr z, .slotBClear
	ld a, c
	or d ; the bit of B moves to A
	ld c, a
.slotBClear
	ld a, d
	or e
	cpl
	and b
	or c
	ld [hl], a
	ret

; a = the low byte of a move, [wMoveArgHi] (consumed) = its high bit, de = where to copy its row (MOVE_LENGTH bytes: the
; Gen 1 layout wPlayerMoveNum, Effect, Power, Type, Accuracy, MaxPP) -> de = past the entry. The first byte of a Kanto row is
; the animation, which is the move id; a new move's row holds an existing animation, so the id replaces it: wPlayerMoveNum /
; wEnemyMoveNum is always the move id, and GetMoveAnimation finds the animation. Clobbers a, bc, hl.
LoadMoveRow9::
	ld b, a
	ld a, [wMoveArgHi]
	ld c, a
	ld a, b
	push bc
	call MoveRowPointer
	ld a, BANK(Moves)
	call FarCopyData2 ; (not FarCopyData: it keeps the bank in wBuffer, where the trainer AI keeps its scores while ReadMove runs)
	pop bc
	ld a, c
	and a
	ret z
	ld a, e
	sub MOVE_LENGTH
	ld l, a
	ld a, d
	sbc 0
	ld h, a
	ld [hl], b
	ret

; [wMoveArgHi] (consumed) -> hl = SpecialMoveFlags (a move below $100) or NewSpecialMoveFlags (both in BANK(SpecialMoveFlags)); the bit
; is (low byte - 1) in either. Keeps bc, de. Clobbers a.
SpecialMoveFlagsPointer::
	ld hl, SpecialMoveFlags
	ld a, [wMoveArgHi]
	and a
	ret z
	xor a
	ld [wMoveArgHi], a
	ld hl, NewSpecialMoveFlags
	ret

; a = the high bit of the move that hWhoseTurn's Pokémon is using (wPlayerMoveNumHi / wEnemyMoveNumHi). Keeps bc, de, hl.
GetTurnMoveNumHi::
	ldh a, [hWhoseTurn]
	and a
	ld a, [wPlayerMoveNumHi]
	ret z
	ld a, [wEnemyMoveNumHi]
	ret

; c = slot -> de = the move of that slot of the FOE of hWhoseTurn's Pokémon (the abilities that read the opponent's moves). Keeps bc, hl.
GetForeMove9::
	ldh a, [hWhoseTurn]
	and a
	jp z, GetEnemyMonMove9
	jp GetBattleMonMove9

; a = the low byte of the move that hWhoseTurn's Pokémon is using -> a = its animation id. Keeps bc, de, hl.
TurnMoveAnimation::
	push af
	call GetTurnMoveNumHi
	ld [wMoveArgHi], a
	pop af
	jp GetMoveAnimation

; hl = the address of move `slot` of a struct (a byte of MON_MOVES), c = slot -> de = the move. Keeps hl, bc.
GetStructSlotMove9::
	push hl
	ld a, l
	sub c
	ld l, a
	ld a, h
	sbc 0
	ld h, a
	call GetStructMove9
	pop hl
	ret

; hl = the address of move `slot` of a struct, c = slot: names that move (wNamedObjectIndex, wMoveArgHi, GetMoveName) -> de = wNameBuffer.
; Keeps hl.
GetStructSlotMoveName::
	call GetStructSlotMove9
	ld a, e
	ld [wNamedObjectIndex], a ; species-lo ok (a move id)
	ld a, d
	ld [wMoveArgHi], a
	jp GetMoveName

; a = an entry of the Move Reminder's list -> a = the low byte of the move, [wMoveArgHi] = 1 for a move of 256 and above
; (entries REMIND_NEW_FIRST and up are indexes of wMoveRemap); any other entry is a move below 256 and is returned as it is
; (wMoveArgHi untouched). Keeps bc, de, hl.
RemindEntryToMove::
	cp REMIND_NEW_FIRST
	ret c
	push hl
	push bc
	sub REMIND_NEW_FIRST
	ld c, a
	ld b, 0
	ld hl, wMoveRemap
	add hl, bc
	ld a, 1
	ld [wMoveArgHi], a
	ld a, [hl]
	pop bc
	pop hl
	ret

; hl = the moves of a struct (byte MON_BALL follows them), de = a move -> carry if the struct knows it (the low byte and the high
; bit). Keeps bc, de, hl.
StructKnowsMove9::
	push bc
	push hl
	ld bc, MON_BALL - MON_MOVES
	add hl, bc
	ld a, [hl]
	swap a ; the four high bits in bits 0-3
	ld b, a
	pop hl
	push hl
	ld c, NUM_MOVES
.loop
	ld a, [hli]
	cp e
	jr nz, .next
	ld a, b
	and 1
	cp d
	jr z, .known
.next
	srl b
	dec c
	jr nz, .loop
	and a
	jr .done
.known
	scf
.done
	pop hl
	pop bc
	ret

; hl = the first byte of a party or box struct -> a = its high bits of the four moves (byte MON_BALL & MOVE_HI_MASK). Keeps bc, hl.
StructMoveHiBits::
	push hl
	push bc
	ld bc, MON_BALL
	add hl, bc
	ld a, [hl]
	and MOVE_HI_MASK
	pop bc
	pop hl
	ret

; [wNamedObjectIndex] = a floor of an elevator (FLOOR_*, 1-NUM_FLOORS) -> de = wNameBuffer, its name (I1, 11.5). Keeps hl.
GetFloorName::
	push hl
	ld a, [wNamedObjectIndex] ; species-lo ok (a floor)
	ld [wNameListIndex], a
	ld a, FLOOR_NAME
	ld [wNameListType], a
	ld a, BANK(FloorNames)
	ld [wPredefBank], a
	call GetName
	ld de, wNameBuffer
	pop hl
	ret

; c = slot -> a = the high bit of that move of the foe of hWhoseTurn's Pokémon. Keeps bc, de, hl.
GetForeMoveHi::
	push de
	call GetForeMove9
	ld a, d
	pop de
	ret
