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
	call .pickSpecies ; the species word, in wCurPartySpecies / Hi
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

; a species of the pool that the party doesn't have yet (GX 11.4 f: the pool holds words, so the party's mons are
; compared by word). out: wCurPartySpecies / wCurPartySpeciesHi. Keeps b (the level) and c.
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
	add hl, de
	ld a, [hli]
	ld d, [hl]
	ld e, a
	call SetCurPartySpecies
	ld a, [wEnemyPartyCount]
.checkDuplicate
	and a
	ret z
	dec a
	push af
	push bc
	call GetEnemyMonSpecies16 ; de = the word of member a
	pop bc
	ld a, [wCurPartySpecies]
	cp e
	jr nz, .different
	ld a, [wCurPartySpeciesHi]
	cp d
	jr nz, .different
	pop af
	jr .pickSpecies
.different
	pop af
	jr .checkDuplicate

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
	ld hl, wPartySpecies ; species-lo ok (EGG test of the list)
	add hl, bc
	ld a, [hl]
	cp EGG ; GX: an egg is no opponent
	jp z, .mirrorNext
	ld a, [wWhichPokemon]
	call GetPartyMonSpecies16 ; GX 11.4: the species word of the mon mirrored
	call SetCurPartySpecies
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
	ld hl, wPartyMon1Moves ; move-lo ok (the high bits are copied below)
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	push hl
	ld a, [wEnemyPartyCount] ; (the last one added: eggs leave no gap)
	dec a
	ld hl, wEnemyMon1Moves ; move-lo ok (the same)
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
	push hl ; GX 11.5: and the high bits of the four moves (the high nibble of byte 25; the low nibble, the ball, stays)
	push de
	ld bc, MON_BALL - MON_MOVES
	add hl, bc
	ld a, [hl]
	and MOVE_HI_MASK
	ld [wMoveSpare], a
	ld h, d
	ld l, e
	add hl, bc
	ld a, [hl]
	and BALL_MASK
	ld b, a
	ld a, [wMoveSpare]
	or b
	ld [hl], a
	xor a
	ld [wMoveSpare], a
	pop de
	pop hl
	ld bc, MON_PP - MON_MOVES ; move-lo ok (the same)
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
; and the nature (AddPartyMon gave the copy a trainer's) and the held item (B9.5, docs/held-items.md "Mirror match")
	ld a, [wWhichPokemon]
	ld hl, wPartyMon1Nature
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld a, [hli]
	ld b, [hl]
	push bc
	push af
	ld a, [wEnemyPartyCount]
	dec a
	ld hl, wEnemyMon1Nature
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	pop af
	ld [hli], a
	pop bc
	ld [hl], b
	ASSERT MON_ITEM == MON_NATURE + 1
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
