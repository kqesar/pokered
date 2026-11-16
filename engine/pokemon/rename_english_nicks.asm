; Save version 2 (GX): the game became French. A mon caught in an older save carries the
; English species name as its nickname (the default nickname is the name copied at
; capture): every nickname that is EXACTLY its own species' English name becomes the
; French name; any other nickname stays. See docs/happiness.md, "Save versions".

; Party, current box, day care mon and the SRAM boxes (when they were ever written).
; Called with callfar from UpgradeGXSave; clobbers everything.
RenameEnglishNicknames::
	ld a, [wPartyCount]
	ld c, PARTY_LENGTH + 1
	ld hl, wPartySpecies
	ld de, wPartyMonNicks
	call .renameList
	ld a, [wBoxCount]
	ld c, MONS_PER_BOX + 1
	ld hl, wBoxSpecies
	ld de, wBoxMonNicks
	call .renameList
	ld a, [wDayCareMonSpecies]
	ld hl, wDayCareMonName
	call .renameOne
	ld a, [wCurrentBoxNum]
	bit BIT_HAS_CHANGED_BOXES, a
	ret z ; the SRAM boxes were never written
	ld a, RAMG_SRAM_ENABLE
	ld [rRAMG], a
	ld a, BANK("Saved Boxes 1")
	call .renameSRAMBoxes
	ld a, BANK("Saved Boxes 2")
	call .renameSRAMBoxes
	xor a ; RAMG_SRAM_DISABLE
	ld [rRAMG], a
	ret

; a = SRAM bank of 6 boxes, then the box checksums are written again
.renameSRAMBoxes
	ld [rRAMB], a
	ld hl, sBox1 ; sBox7 in bank 3
	ld b, NUM_BOXES / 2
.boxLoop
	push bc
	push hl
	ld a, [hl] ; mons in the box
	ld c, MONS_PER_BOX + 1
	ld de, wBoxMonNicks - wBoxDataStart
	add hl, de
	ld d, h
	ld e, l
	pop hl
	push hl
	inc hl ; the species list
	call .renameList
	pop hl
	ld de, wBoxDataEnd - wBoxDataStart
	add hl, de
	pop bc
	dec b
	jr nz, .boxLoop
	jpfar RecalcBoxChecksums

; a = number of mons (ignored if not below c), hl = species list, de = first nickname
.renameList
	and a
	ret z
	cp c
	ret nc
	ld b, a
.listLoop
	push bc
	push de
	ld a, [hli]
	push hl
	ld h, d
	ld l, e
	call .renameOne
	pop hl
	pop de
	ld a, NAME_LENGTH
	add e
	ld e, a
	jr nc, .noCarry
	inc d
.noCarry
	pop bc
	dec b
	jr nz, .listLoop
	ret

; a = internal species id, hl = its nickname: if it is the species' English name
; (10 letters padded with "@", then the terminator), writes the French name instead
.renameOne
	dec a
	cp NUM_POKEMON_INDEXES
	ret nc ; no species, or not a valid one
	ld c, a
	ld b, 0
	ld d, h
	ld e, l ; de = nickname
	ld h, b
	ld l, c
	add hl, hl
	add hl, hl
	add hl, bc
	add hl, hl ; hl = 10 * index
	push hl
	ld bc, EnglishMonsterNames
	add hl, bc
	ld b, NAME_LENGTH - 1
.compare
	ld a, [de]
	cp [hl]
	jr nz, .keep
	inc de
	inc hl
	dec b
	jr nz, .compare
	ld a, [de]
	cp "@"
	jr nz, .keep
	pop hl
	ld bc, MonsterNames
	add hl, bc
	; de = the terminator of the nickname: copy 10 bytes back
	ld a, e
	sub NAME_LENGTH - 1
	ld e, a
	jr nc, .noBorrow
	dec d
.noBorrow
	ld bc, NAME_LENGTH - 1
	ld a, BANK(MonsterNames)
	jp FarCopyData
.keep
	pop hl
	ret

INCLUDE "data/pokemon/names_english.asm"
