; Post-game generated trainer parties (GX): random trainers and the mirror match,
; see docs/post-game-battles.md. ReadTrainer jumps here for the trainer numbers
; RANDOM_TRAINER_NO and MIRROR_TRAINER_NO; both end like a normal party
; (ReadTrainer.FinishUp computes the prize money from the last mon's level).

INCLUDE "data/trainers/random_pool.asm"

; a = [wTrainerNo]
ReadGeneratedTrainer:
	cp MIRROR_TRAINER_NO
	jr z, .mirror
; random trainer: 6 different species from RandomTrainerPool, at the player's best
; level minus 0-3
	call HighestPartyLevel
	ld c, PARTY_LENGTH
.randomLoop
	push bc
	call .pickSpecies
	ld [wCurPartySpecies], a
	call Random
	and %11
	ld c, a
	ld a, b
	sub c
	cp 5
	jr nc, .gotLevel
	ld a, 5
.gotLevel
	ld [wCurEnemyLevel], a
	ld a, ENEMY_PARTY_DATA
	ld [wMonDataLocation], a
	call AddPartyMon
	pop bc
	dec c
	jr nz, .randomLoop
	jp ReadTrainer.FinishUp

; a species of the pool that the party doesn't have yet
.pickSpecies
	call Random
.mod
	sub RANDOM_TRAINER_POOL_SIZE
	jr nc, .mod
	add RANDOM_TRAINER_POOL_SIZE
	ld e, a
	ld d, 0
	ld hl, RandomTrainerPool
	add hl, de
	ld e, [hl]
	ld hl, wEnemyPartySpecies
.checkDuplicate
	ld a, [hli]
	cp $ff
	jr z, .gotSpecies
	cp e
	jr z, .pickSpecies
	jr .checkDuplicate
.gotSpecies
	ld a, e
	ret

; mirror match: the player's party, same species, levels, moves and natures
.mirror
	xor a
.mirrorLoop
	ld [wWhichPokemon], a
	ld hl, wPartyCount
	cp [hl]
	jp nc, ReadTrainer.FinishUp
	ld c, a
	ld b, 0
	ld hl, wPartySpecies
	add hl, bc
	ld a, [hl]
	cp EGG ; GX: an egg is no opponent
	jr z, .mirrorNext
	ld [wCurPartySpecies], a
	ld a, [wWhichPokemon]
	ld hl, wPartyMon1Level
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld a, [hl]
	ld [wCurEnemyLevel], a
	ld a, ENEMY_PARTY_DATA
	ld [wMonDataLocation], a
	ld a, [wWhichPokemon]
	push af
	call AddPartyMon
	pop af
	ld [wWhichPokemon], a
; copy the moves and their PP
	ld hl, wPartyMon1Moves
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	push hl
	ld a, [wEnemyPartyCount] ; (the last one added: eggs leave no gap)
	dec a
	ld hl, wEnemyMon1Moves
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld d, h
	ld e, l
	pop hl
	push hl
	push de
	ld bc, NUM_MOVES
	call CopyData
	pop de
	pop hl
	ld bc, MON_PP - MON_MOVES
	add hl, bc
	push hl
	ld h, d
	ld l, e
	add hl, bc
	ld d, h
	ld e, l
	pop hl
	ld bc, NUM_MOVES
	call CopyData
; and the nature (AddPartyMon gave the copy a trainer's)
	ld a, [wWhichPokemon]
	ld hl, wPartyMon1Nature
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld a, [hl]
	push af
	ld a, [wEnemyPartyCount]
	dec a
	ld hl, wEnemyMon1Nature
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	pop af
	ld [hl], a
.mirrorNext
	ld a, [wWhichPokemon]
	inc a
	jp .mirrorLoop

; Returns in b the highest level in the player's party.
HighestPartyLevel:
	ld hl, wPartyMon1Level
	ld a, [wPartyCount]
	ld c, a
	ld b, 0
	ld de, PARTYMON_STRUCT_LENGTH
.loop
	ld a, [hl]
	cp b
	jr c, .next
	ld b, a
.next
	add hl, de
	dec c
	jr nz, .loop
	ret
