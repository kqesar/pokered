ReadTrainer:

; don't change any moves in a link battle
	ld a, [wLinkState]
	and a
	ret nz

; set [wEnemyPartyCount] to 0, [wEnemyPartySpecies] to FF
; XXX first is total enemy pokemon?
; XXX second is species of first pokemon?
	ld hl, wEnemyPartyCount
	xor a
	ld [hli], a
	dec a
	ld [hl], a

; no party record is staged for AddPartyMon (the generated parties have none)
	xor a
	ld [wTrainerMonNature], a
	ld [wTrainerMonItem], a

; GX: generated parties (post-game random trainers, mirror match)
	ld a, [wTrainerNo]
	cp FIRST_GENERATED_TRAINER_NO
	jp nc, ReadGeneratedTrainer

; hl = the list of parties of this class. 16-bit index: the classes go up to 254 (Lot 11.2)
	ld a, [wTrainerClass]
	dec a ; class 1 is entry 0
	ld l, a
	ld h, 0
	add hl, hl
	ld de, TrainerDataPointers
	add hl, de
	ld a, [hli]
	ld h, [hl]
	ld l, a
	ld a, [wTrainerNo]
	ld b, a
; At this point b contains the trainer number,
; and hl points to the first party of the class.
; Our next task is to iterate through the parties,
; decrementing b each time, until we get to the right one.
.CheckNextTrainer
	dec b
	jr z, .IterateTrainer
.SkipTrainer ; the flags, then the Pokémon records up to the 0 level
	ld a, [hli]
	call PartyRecordSize
	ld d, 0
	ld e, c
.SkipMon
	ld a, [hl]
	and a
	jr z, .partySkipped
	add hl, de
	jr .SkipMon
.partySkipped
	inc hl
	jr .CheckNextTrainer

; a party: the flags (d), then a record per Pokémon, then a 0 level (docs/trainers.md)
.IterateTrainer
	ld a, [hli]
	ld d, a
.LoopTrainerData
	xor a
	ld [wTrainerMonNature], a
	ld [wTrainerMonItem], a
	ld a, [hli]
	and a ; have we reached the end of the party?
	jr z, .partyDone
	ld [wCurEnemyLevel], a
	push hl
	push de
	callfar HardModeTrainerLevel
	pop de
	pop hl
	ld a, [hli]
	ld [wCurPartySpecies], a
	ld a, [hli] ; the high byte of the species (GX 11.4: the party record carries it; 0 for every species below 256)
	ld [wCurPartySpeciesHi], a
	bit BIT_PARTY_ITEM, d
	jr z, .noItem
	ld a, [hli]
	ld [wTrainerMonItem], a
.noItem
	bit BIT_PARTY_NATURE, d
	jr z, .noNature
	ld a, [hli]
	set BIT_NATURE_STAGED, a
	ld [wTrainerMonNature], a
.noNature
	ld a, ENEMY_PARTY_DATA
	ld [wMonDataLocation], a
	push hl
	push de
	call AddPartyMon
	pop de
	pop hl
	bit BIT_PARTY_MOVES, d
	jr z, .LoopTrainerData
	call GiveRecordMoves
	jr .LoopTrainerData
.partyDone
	bit BIT_PARTY_LONE, d
	jr z, .FinishUp
.AddLoneMove
; does the trainer have a single monster with a different move?
	ld a, [wLoneAttackNo] ; Brock is 01, Misty is 02, Erika is 04, etc
	and a
	jr z, .FinishUp
	dec a
	add a
	ld c, a
	ld b, 0
	ld hl, LoneMoves
	add hl, bc
	ld a, [hli]
	ld d, [hl]
	ld hl, wEnemyMon1Moves + 2
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld [hl], d
	ld bc, MON_BALL - (MON_MOVES + 2) ; GX 11.5: the lone move is below 256: slot 2's high bit is cleared
	add hl, bc
	res MOVE_HI_SHIFT + 2, [hl]
.FinishUp
	xor a
	ld [wTrainerMonNature], a
	ld [wTrainerMonItem], a
; clear wAmountMoneyWon addresses
	ld de, wAmountMoneyWon
	ld [de], a
	inc de
	ld [de], a
	inc de
	ld [de], a
	ld a, [wCurEnemyLevel]
	ld b, a
.LastLoop
; update wAmountMoneyWon addresses (money to win) based on enemy's level
	ld hl, wTrainerBaseMoney + 1
	ld c, 2 ; wAmountMoneyWon is a 3-byte number
	push bc
	predef AddBCDPredef
	pop bc
	inc de
	inc de
	dec b
	jr nz, .LastLoop ; repeat wCurEnemyLevel times
	ret

; a = the flags of a party. Returns c = the size of one Pokémon record: level, species word, the optional fields.
PartyRecordSize:
	ld c, 3
	bit BIT_PARTY_ITEM, a
	jr z, .noItem
	inc c
.noItem
	bit BIT_PARTY_NATURE, a
	jr z, .noNature
	inc c
.noNature
	bit BIT_PARTY_MOVES, a
	ret z
	ld d, a ; (the caller sets d after the call)
	ld a, c
	add NUM_MOVES
	ld c, a
	bit BIT_PARTY_MOVES_HI, d
	ret z
	inc c ; GX 14t: the byte of high bits
	ret

; hl = the 4 move bytes of a record (PARTY_MOVES), d = the party's flags: they replace the moves of the Pokémon that
; AddPartyMon has just added, slot by slot, except for a 0 (keep the move the level gave). Only the move ids change, never
; the PP: the moves of the Elite Four and of the Champion were set that way before the party format existed. With
; PARTY_MOVES_HI the record has one more byte, bit j = the high bit of move j (a move of 256 and above, GX 14t: the Johto
; parties), which goes to bits 4-7 of the struct's MON_BALL byte (11.5). Returns hl past the record's move bytes. Keeps de.
GiveRecordMoves:
	push de ; the flags
	push hl
	ld a, [wEnemyPartyCount]
	dec a ; the Pokémon that was just added
	ld hl, wEnemyMon1Moves ; move-lo ok (the high bits are cleared at the end)
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld d, h
	ld e, l
	pop hl
	push de ; GX 11.5: the struct's moves, for byte 25 at the end
	xor a
	ld [wMoveSpare], a ; the slots the record replaces (their high bits are cleared, then the record's own are set)
	ld c, NUM_MOVES
.slot
	ld a, [hli]
	and a
	jr z, .keep
	ld [de], a
	push hl
	ld a, NUM_MOVES
	sub c
	call MoveHiMask
	ld hl, wMoveSpare
	or [hl]
	ld [hl], a
	pop hl
.keep
	inc de
	dec c
	jr nz, .slot
	pop bc
	push hl
	ld hl, MON_BALL - MON_MOVES
	add hl, bc
	ld a, [wMoveSpare]
	cpl
	and [hl]
	ld [hl], a
	xor a
	ld [wMoveSpare], a
	pop hl
	pop de ; the flags
	bit BIT_PARTY_MOVES_HI, d
	ret z
	ld a, [hli] ; bit j = the high bit of move j
	swap a ; MOVE_HI_MASK is bits 4-7
	push hl
	ld hl, MON_BALL - MON_MOVES
	add hl, bc
	or [hl]
	ld [hl], a
	pop hl
	ret
