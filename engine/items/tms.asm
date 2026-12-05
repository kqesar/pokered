; tests if mon [wCurPartySpecies] can learn move [wMoveNum] (+ [wMoveNumHi]); c = 1 if it can
; GX (Lot 15d): the Kanto machines (BASE_TMHM bits), the tutor moves (TutorCompatibility, which also answers for the machines whose move is
; one of them: ATTRACT, RETURN...), and the 35 Crystal machines whose move is neither (MachineCompat, one row per machine, the tutor's bits)
CanLearnTM:
	ld a, [wMoveNumHi]
	and a
	jr nz, .machine2
	ld a, [wMoveNum]
	cp FIRST_TUTOR_MOVE
	jp nc, CanLearnTutorMove
	call CurPartyToCurSpecies ; GX 11.4: the species word
	call GetMonHeader
	ld a, [wMoveNum] ; move-lo ok (a move below 256: wMoveNumHi was tested above)
	ld b, a
	ld c, $0
	ld hl, TechnicalMachines
.findTMloop
	ld a, [hli]
	cp b
	jr z, .TMfoundLoop
	inc c
	ld a, c
	cp NUM_TM_HM
	jr c, .findTMloop
	jr .machine2 ; not one of the 55: a machine of Crystal's (HEADBUTT, ROAR, the punches, WATERFALL: a move below 256 too)
.TMfoundLoop
	ld hl, wMonHLearnset
	ld b, FLAG_TEST
	predef_jump FlagActionPredef
.machine2
	ld hl, TechnicalMachines2
	ld c, 0
.find2
	ld a, [wMoveNum]
	cp [hl]
	inc hl
	jr nz, .next2
	ld a, [wMoveNumHi]
	cp [hl]
	jr z, .found2
.next2
	inc hl
	inc c
	ld a, c
	cp NUM_MACHINES - NUM_TM_HM
	jr c, .find2
	ld c, 0 ; no machine teaches it
	ret
.found2
	ld a, c
	ld hl, MachineCompat
	ld bc, TUTOR_FLAGS_LENGTH
	call AddNTimes
	jp CanLearnTutorRow

; converts the machine number in [wTempTMHM] into the move: its low byte in wTempTMHM, its high bit in wMoveNumHi (GX Lot 15d)
; HMs start at 51
TMToMove:
	ld a, [wTempTMHM]
	cp FIRST_NEW_MACHINE
	jr nc, .nine
	dec a
	ld hl, TechnicalMachines
	ld b, $0
	ld c, a
	add hl, bc
	ld a, [hl]
	ld [wTempTMHM], a
	xor a
	ld [wMoveNumHi], a
	ret
.nine
	sub FIRST_NEW_MACHINE
	ld hl, TechnicalMachines2
	ld b, $0
	ld c, a
	add hl, bc
	add hl, bc
	ld a, [hli]
	ld [wTempTMHM], a
	ld a, [hl]
	ld [wMoveNumHi], a
	ret

INCLUDE "data/moves/tmhm_moves.asm"
