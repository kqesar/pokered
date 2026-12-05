; The 9-bit move lookups that are not on a hot path (GetMoveName, MoveRowPointer, GetMoveAnimation, LoadMoveRow9, RemindEntryToMove and
; NormalizeMoveArg, which only they call), moved from ROM0 to the "Moved from Home" ROMX section by P2 (docs/home-budget.md). home/moves16.asm
; keeps each entry point under its old name as a `gxhook` stub (keeps a, f, bc, de, hl: a caller sees the same registers); their inputs
; are registers and WRAM (wMoveArgHi, wNamedObjectIndex), the Moves tables are read with a far bank of their own.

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
_MoveRowPointer::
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
_GetMoveAnimation::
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
	call _MoveRowPointer
	ld a, BANK(Moves)
	call GetFarByte
	pop bc
	pop hl
	ret

; [wNamedObjectIndex] = the low byte of a move, [wMoveArgHi] (consumed) = its high bit -> de = wNameBuffer, the name. Keeps hl.
; The names of the moves $101 and above are their own list (NEW_MOVE_NAME, in a bank of its own).
_GetMoveName::
	push hl
	ld a, MOVE_NAME
	ld [wNameListType], a
	ld a, BANK(MoveNames)
	ld [wPredefBank], a
	ld a, [wNamedObjectIndex] ; species-lo ok (a move id)
	cp REMIND_NEW_FIRST
	call nc, _RemindEntryToMove ; a Reminder list entry for a move of 256 and above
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

; a = the low byte of a move, [wMoveArgHi] (consumed) = its high bit, de = where to copy its row (MOVE_LENGTH bytes: the
; Gen 1 layout wPlayerMoveNum, Effect, Power, Type, Accuracy, MaxPP) -> de = past the entry. The first byte of a Kanto row is
; the animation, which is the move id; a new move's row holds an existing animation, so the id replaces it: wPlayerMoveNum /
; wEnemyMoveNum is always the move id, and GetMoveAnimation finds the animation. Clobbers a, bc, hl.
_LoadMoveRow9::
	ld b, a
	ld a, [wMoveArgHi]
	ld c, a
	ld a, b
	push bc
	call _MoveRowPointer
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

; a = an entry of the Move Reminder's list -> a = the low byte of the move, [wMoveArgHi] = 1 for a move of 256 and above
; (entries REMIND_NEW_FIRST and up are indexes of wMoveRemap); any other entry is a move below 256 and is returned as it is
; (wMoveArgHi untouched). Keeps bc, de, hl.
_RemindEntryToMove::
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
