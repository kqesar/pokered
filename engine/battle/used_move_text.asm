; "<USER> lance <MOVE>!" (and the disobedience variant), run through PrintText.
; Moved out of Battle Core by B8.1: core.asm reaches it with callfar, and PrintText runs the
; text_asm routines below in this bank. The Japanese move grammar (5 sentence structures, all
; identical in French) is gone: GetMoveGrammar had no effect and its tables printed nothing.
; wPlayerUsedMove / wEnemyUsedMove are still written here (Mirror Move reads them).

DisplayUsedMoveText:
	gxhook HOOK_J_USED_MOVE ; Lot 13c: the mover has acted (DESTINY BOND, PROTECT, FURY CUTTER)
	ld hl, UsedMoveText
	jp PrintText

UsedMoveText:
	text_far _ActorNameText
	text_asm

	ldh a, [hWhoseTurn]
	and a
	ld a, [wPlayerMoveNumHi] ; GX 11.5: the used move is the low byte and the high bit (Mirror Move reads both)
	ld [wPlayerUsedMoveHi], a
	ld a, [wPlayerMoveNum]
	ld hl, wPlayerUsedMove
	jr z, .playerTurn

	ld a, [wEnemyMoveNumHi]
	ld [wEnemyUsedMoveHi], a
	ld a, [wEnemyMoveNum]
	ld hl, wEnemyUsedMove

.playerTurn
	ld [hl], a
	ld hl, UsedMoveLanceText
	ld a, [wMonIsDisobedient]
	and a
	ret nz ; "à la place:" and the name are on their own lines
; B8.2: "lance " + a 13-letter move name is 19 tiles: "lance" stays alone on its line.
; The name is long (13 letters) when none of its first 13 bytes is the terminator (bc must be kept: it is the
; text cursor, and de is free).
	ld de, wStringBuffer
.length
	ld a, [de]
	inc de
	cp '@'
	ret z
	ld a, e
	cp LOW(wStringBuffer + 13)
	jr nz, .length
	ld hl, UsedMoveLongText
	ret

UsedMoveLanceText:
	text_far _UsedMoveText
	text_asm

	ld a, [wMonIsDisobedient]
	and a
	ld hl, MoveNameText
	ret z
	ld hl, UsedInsteadText
	ret

UsedMoveLongText:
	text_far _UsedMoveLongText
	text_end

; the far texts below end with `done`: the stream stops there
MoveNameText:
	text_far _MoveNameText
	text_end

UsedInsteadText:
	text_far _UsedInsteadText
	text_end
