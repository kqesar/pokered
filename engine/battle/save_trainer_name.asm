SaveTrainerName::
	ld a, [wTrainerClass]
	cp FIRST_JOHTO_CLASS ; GX 14t: a Johto class has no row in the table (no room in this bank): its name is the trainer's own
	ld hl, wTrainerName
	jr nc, .gotName
	ld hl, TrainerNamePointers
	dec a
	ld c, a
	ld b, 0
	add hl, bc
	add hl, bc
	ld a, [hli]
	ld h, [hl]
	ld l, a
.gotName
	ld de, wNameBuffer
.CopyCharacter
	ld a, [hli]
	ld [de], a
	inc de
	cp '@'
	jr nz, .CopyCharacter
	ret

INCLUDE "data/trainers/name_pointers.asm"
