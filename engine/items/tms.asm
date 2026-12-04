; tests if mon [wCurPartySpecies] can learn move [wMoveNum]
CanLearnTM:
	ld a, [wMoveNumHi]
	and a
	jr z, .kantoMove
	ld c, 0 ; GX 11.5: no machine or tutor teaches a move of 256 and above (c = 0: it cannot be learnt this way)
	ret
.kantoMove
	ld a, [wMoveNum]
	cp FIRST_TUTOR_MOVE
	jp nc, CanLearnTutorMove
	call CurPartyToCurSpecies ; GX 11.4: the species word
	call GetMonHeader
	ld hl, wMonHLearnset
	push hl
	ld a, [wMoveNum] ; move-lo ok (a Kanto move: wMoveNumHi was tested above)
	ld b, a
	ld c, $0
	ld hl, TechnicalMachines
.findTMloop
	ld a, [hli]
	cp b
	jr z, .TMfoundLoop
	inc c
	jr .findTMloop
.TMfoundLoop
	pop hl
	ld b, FLAG_TEST
	predef_jump FlagActionPredef

; converts TM/HM number in [wTempTMHM] into move number
; HMs start at 51
TMToMove:
	ld a, [wTempTMHM]
	dec a
	ld hl, TechnicalMachines
	ld b, $0
	ld c, a
	add hl, bc
	ld a, [hl]
	ld [wTempTMHM], a
	ret

INCLUDE "data/moves/tmhm_moves.asm"
