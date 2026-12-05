_AddPartyMon::
; Adds a new mon to the player's or enemy's party.
; [wMonDataLocation] is used in an unusual way in this function.
; If the lower nybble is 0, the mon is added to the player's party, else the enemy's.
; If the entire value is 0, then the player is allowed to name the mon.
	ld de, wPartyCount
	ld a, [wMonDataLocation]
	and %1111
	jr z, .next
	ld de, wEnemyPartyCount
.next
	ld a, [de]
	inc a
	cp PARTY_LENGTH + 1
	ret nc ; return if the party is already full
	ld [de], a
	ld a, [de]
	ldh [hNewPartyLength], a
	add e
	ld e, a
	jr nc, .noCarry
	inc d
.noCarry
	ld a, [wCurPartySpecies] ; species-lo ok (the list's low byte; the high byte is struct byte 26, written by the caller or kept by InitMonGXBytes)
	ld [de], a ; write species of new mon in party list
	inc de
	ld a, $ff ; terminator
	ld [de], a
	ld hl, wPartyMonOT
	ld a, [wMonDataLocation]
	and %1111
	jr z, .next2
	ld hl, wEnemyMonOT
.next2
	ldh a, [hNewPartyLength]
	dec a
	call SkipFixedLengthTextEntries
	ld d, h
	ld e, l
	ld hl, wPlayerName
	ld bc, NAME_LENGTH
	call CopyData
	ld a, [wMonDataLocation]
	and a
	jr nz, .skipNaming
	ld hl, wPartyMonNicks
	ldh a, [hNewPartyLength]
	dec a
	call SkipFixedLengthTextEntries
	ld a, NAME_MON_SCREEN
	ld [wNamingScreenType], a
	predef AskName
.skipNaming
;;;;;;;;;; PureRGBnote: ADDED: this code makes the game skip "do you want to nickname X?" for the 6 pokemon you get in the intro of debug mode
IF DEF(_DEBUG)
	ld a, [wMonDataLocation]
	and %01000000
	jr z, .skipDebugNaming
	call CurPartyToNamedObject ; (GX 11.4: both bytes of the species)
	call GetMonName ; puts pokemon name in wNameBuffer
	ld hl, wPartyMonNicks
	ldh a, [hNewPartyLength]
	dec a
	call SkipFixedLengthTextEntries
	ld d, h
	ld e, l
	ld hl, wNameBuffer
	ld bc, NAME_LENGTH
	call CopyData
.skipDebugNaming
ENDC
;;;;;;;;;;
	ld hl, wPartyMons
	ld a, [wMonDataLocation]
	and %1111
	jr z, .next3
	ld hl, wEnemyMons
.next3
	ldh a, [hNewPartyLength]
	dec a
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld e, l
	ld d, h
	push hl
	call CurPartyToCurSpecies
	call GetMonHeader
	ld hl, wMonHeader
	ld a, [hli]
	ld [de], a ; species
	inc de
	pop hl
	push hl
	ld a, [wMonDataLocation]
	and %1111
	ld a, ATKDEFDV_TRAINER  ; set enemy trainer mon IVs to fixed average values
	ld b, SPDSPCDV_TRAINER
	jr nz, .next4

; If the mon is being added to the player's party, update the pokedex.
	call CurPartyToPokedexNum
	push de
	predef IndexToPokedex ; the number, a word
	pop de
	ld b, FLAG_TEST
	ld hl, wPokedexOwned
	call DexFlagActionNum
	ld a, c ; whether the mon was already flagged as owned (the byte it was stored in is wMachineNum now: not stored)
	ld b, FLAG_SET
	call DexFlagActionNum
	ld hl, wPokedexSeen
	call DexFlagActionNum
	xor a
	ld [wPokedexNumHi], a ; the number's high byte (11.4 e: IndexToPokedex returns a word)

	pop hl
	push hl

	ld a, [wIsInBattle]
	and a ; is this a wild mon caught in battle?
	jr nz, .copyEnemyMonData

; Not wild.
	call Random ; generate random IVs
	ld b, a
	call Random

.next4
	push bc
	ld bc, MON_DVS
	add hl, bc
	pop bc
	ld [hli], a
	ld [hl], b         ; write IVs
	ld bc, (MON_EVS - 1) - (MON_DVS + 1)
	add hl, bc
	ld a, 1
	ld c, a
	xor a
	ld b, a
	call CalcStat      ; calc HP stat (set cur Hp to max HP)
	ldh a, [hMultiplicand+1]
	ld [de], a
	inc de
	ldh a, [hMultiplicand+2]
	ld [de], a
	inc de
	xor a
	ld [de], a         ; box level
	inc de
	ld [de], a         ; status ailments
	inc de
	jr .copyMonTypesAndMoves
.copyEnemyMonData
	ld bc, MON_DVS
	add hl, bc
	ld a, [wEnemyMonDVs] ; copy IVs from cur enemy mon
	ld [hli], a
	ld a, [wEnemyMonDVs + 1]
	ld [hl], a
	ld a, [wEnemyMonHP]    ; copy HP from cur enemy mon
	ld [de], a
	inc de
	ld a, [wEnemyMonHP+1]
	ld [de], a
	inc de
	xor a
	ld [de], a                ; box level
	inc de
	ld a, [wEnemyMonStatus]   ; copy status ailments from cur enemy mon
	ld [de], a
	inc de
.copyMonTypesAndMoves
	ld hl, wMonHTypes
	ld a, [hli]       ; type 1
	ld [de], a
	inc de
	ld a, [hli]       ; type 2
	ld [de], a
	inc de
	ld a, BASE_HAPPINESS ; GX: the catch rate byte is the happiness (batch 5)
	ld [de], a
	ld hl, wMonHMoves ; move-lo ok (the base moves are below 256: wMovesHi is 0)
	ld a, [hli]
	inc de
	push de
	ld [de], a
	ld a, [hli]
	inc de
	ld [de], a
	ld a, [hli]
	inc de
	ld [de], a
	ld a, [hli]
	inc de
	ld [de], a
	push de
	dec de
	dec de
	dec de
	xor a
	ld [wLearningMovesFromDayCare], a
	ld [wMovesHi], a ; GX 11.5: the base moves are below 256; WriteMonMoves adds the high bits of the learnset's, InitMonGXBytes stores them
	predef WriteMonMoves
	pop de
	ld a, [wPlayerID]  ; set trainer ID to player ID
	inc de
	ld [de], a
	ld a, [wPlayerID + 1]
	inc de
	ld [de], a
	push de
	ld a, [wCurEnemyLevel]
	ld d, a
	callfar CalcExperience
	pop de
	inc de
	ldh a, [hExperience] ; write experience
	ld [de], a
	inc de
	ldh a, [hExperience + 1]
	ld [de], a
	inc de
	ldh a, [hExperience + 2]
	ld [de], a
	xor a
	ld b, NUM_EVS
.writeEVsLoop              ; set all EVs to 0
	inc de
	ld [de], a
	dec b
	jr nz, .writeEVsLoop
	inc de
	callfar WriteNewMonNature ; the nature byte (with the ability slot), item, ball and byte 26, the species' high byte (InitMonGXBytes, save v5; de is kept)
	inc de
	inc de
	inc de ; the last reserved byte
	inc de
	inc de
	pop hl
	call AddPartyMon_WriteMovePP
	inc de
	ld a, [wCurEnemyLevel]
	ld [de], a
	inc de
	ld a, [wIsInBattle]
	dec a
	jr nz, .calcFreshStats
	ld hl, wEnemyMonMaxHP
	ld bc, NUM_STATS * 2
	call CopyData          ; copy stats of cur enemy mon
	pop hl
	jr .done
.calcFreshStats
	pop hl
	ld bc, MON_EVS - 1
	add hl, bc
	ld b, TRUE             ; the EVs just zeroed (and, from B7.4, the nature just written)
	call CalcStats         ; calculate fresh set of stats
.done
	scf
	ret

LoadMovePPs:
	call GetPredefRegisters
	; fallthrough
AddPartyMon_WriteMovePP:
; hl = the four moves, de = the PP list - 1, wMovesHi = their high bits (GX 11.5: struct layout; the caller sets it)
	ld b, NUM_MOVES
.pploop
	ld a, [hli]     ; read move ID
	and a
	jr z, .empty
	push hl
	push de
	push bc
	ld c, a
	ld a, NUM_MOVES
	sub b
	call MoveHiMask
	ld b, a
	ld a, [wMovesHi]
	and b
	jr z, .noHighBit
	ld a, 1
.noHighBit
	ld [wMoveArgHi], a
	ld a, c
	call MoveRowPointer
	ld de, wMoveData
	ld a, BANK(Moves)
	call FarCopyData
	pop bc
	pop de
	pop hl
	ld a, [wMoveData + MOVE_PP] ; move-lo ok (the PP of the row MoveRowPointer found)
.empty
	inc de
	ld [de], a
	dec b
	jr nz, .pploop ; there are still moves to read
	ret

; adds enemy mon [wCurPartySpecies] (at position [wWhichPokemon] in enemy list) to own party
; used in the cable club trade center
_AddEnemyMonToPlayerParty::
	; GX: on another version the partner's byte 7 is a catch rate, not a happiness: the received
	; mon starts at 70, as Crystal's Time Capsule does (Link_ConvertPartyStruct1to2). A GX v4
	; partner (a valid side channel, wLinkGXPartner set by DecodeLinkParties) sends its real
	; happiness there, which the mon keeps (an egg: its hatch counter, B8.6).
	ld a, [wLinkGXPartner]
	and a
	jr nz, .keepHappiness
	ld a, BASE_HAPPINESS
	ld [wLoadedMonHappiness], a
.keepHappiness
	ld hl, wPartyCount
	ld a, [hl]
	cp PARTY_LENGTH
	scf
	ret z            ; party full, return failure
	inc a
	ld [hl], a       ; add 1 to party members
	ld c, a
	ld b, $0
	add hl, bc
	ld a, [wCurPartySpecies] ; species-lo ok (the list's low byte; the high byte is struct byte 26, written by the caller or kept by InitMonGXBytes)
	ld [hli], a      ; add mon as last list entry
	ld [hl], $ff     ; write new sentinel
	ld hl, wPartyMons
	ld a, [wPartyCount]
	dec a
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld e, l
	ld d, h
	ld hl, wLoadedMon
	call CopyData    ; write new mon's data (from wLoadedMon)
	ld hl, MON_NATURE - PARTYMON_STRUCT_LENGTH
	add hl, de       ; (CopyData leaves de after the struct)
	ld d, h
	ld e, l
	ld a, [de]
	ld c, NEW_MON_LINK
	gxhook HOOK_INIT_MON_GX_BYTES ; GX (save v5): the GX bytes of the received Pokémon (B9.9 fills the item and ball)
	ld hl, wPartyMons ; GX (B10.6c): the partner sent the types and stats of its own tables (Gen 1 types, older stats):
	ld a, [wPartyCount] ; the new member gets this build's, like a Pokémon of a loaded save (docs/types.md)
	dec a
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld d, h
	ld e, l
	callfar RefreshPartyMonDE ; (callfar replaces hl: the struct goes in de)
	ld hl, wPartyMonOT
	ld a, [wPartyCount]
	dec a
	call SkipFixedLengthTextEntries
	ld d, h
	ld e, l
	ld hl, wEnemyMonOT
	ld a, [wWhichPokemon]
	call SkipFixedLengthTextEntries
	ld bc, NAME_LENGTH
	call CopyData    ; write new mon's OT name (from an enemy mon)
	ld hl, wPartyMonNicks
	ld a, [wPartyCount]
	dec a
	call SkipFixedLengthTextEntries
	ld d, h
	ld e, l
	ld hl, wEnemyMonNicks
	ld a, [wWhichPokemon]
	call SkipFixedLengthTextEntries
	ld bc, NAME_LENGTH
	call CopyData    ; write new mon's nickname (from an enemy mon)
	call GetCurPartySpecies
	call SpeciesToDex ; GX: carry only for a species with a number: not a glitch species past PokedexOrder, not an egg (B8.6: dec a would flag bit 255)
	jr nc, .noPokedexEntry
	ld b, FLAG_SET ; de = the number (11.4 e: 16 bits)
	ld hl, wPokedexOwned
	call DexFlagAction ; add to owned pokemon
	ld hl, wPokedexSeen
	call DexFlagAction ; add to seen pokemon
.noPokedexEntry
	and a
	ret                  ; return success

_MoveMon::
	ld a, [wMoveMonType]
	and a   ; BOX_TO_PARTY
	jr z, .checkPartyMonSlots
	cp DAYCARE_TO_PARTY
	jr z, .checkPartyMonSlots
	cp PARTY_TO_DAYCARE
	ld hl, wDayCareMon
	jr z, .findMonDataSrc
	; else it's PARTY_TO_BOX
	ld hl, wBoxCount
	ld a, [hl]
	cp MONS_PER_BOX
	jr nz, .partyOrBoxNotFull
	jr .boxFull
.checkPartyMonSlots
	ld hl, wPartyCount
	ld a, [hl]
	cp PARTY_LENGTH
	jr nz, .partyOrBoxNotFull
.boxFull
	scf
	ret
.partyOrBoxNotFull
	inc a
	ld [hl], a           ; increment number of mons in party/box
	ld c, a
	ld b, 0
	add hl, bc
	ld a, [wMoveMonType]
	cp DAYCARE_TO_PARTY
	ld a, [wDayCareMon]
	jr z, .copySpecies
	ld a, [wCurPartySpecies] ; species-lo ok (the list's low byte)
.copySpecies
	ld [hli], a          ; write new mon ID
	ld [hl], $ff         ; write new sentinel
; find mon data dest
	ld a, [wMoveMonType]
	dec a
	ld hl, wPartyMons
	ld bc, PARTYMON_STRUCT_LENGTH
	ld a, [wPartyCount]
	jr nz, .addMonOffset
	; if it's PARTY_TO_BOX
	ld hl, wBoxMons
	ld bc, BOXMON_STRUCT_LENGTH
	ld a, [wBoxCount]
.addMonOffset
	dec a
	call AddNTimes
.findMonDataSrc
	push hl
	ld e, l
	ld d, h
	ld a, [wMoveMonType]
	and a
	ld hl, wBoxMons
	ld bc, BOXMON_STRUCT_LENGTH
	jr z, .addMonOffset2
	cp DAYCARE_TO_PARTY
	ld hl, wDayCareMon
	jr z, .copyMonData
	ld hl, wPartyMons
	ld bc, PARTYMON_STRUCT_LENGTH
.addMonOffset2
	ld a, [wWhichPokemon]
	call AddNTimes
.copyMonData
	push hl
	push de
	ld bc, BOXMON_STRUCT_LENGTH
	call CopyData
	pop de
	pop hl
	ld a, [wMoveMonType]
	and a ; BOX_TO_PARTY
	jr z, .findOTdest
	cp DAYCARE_TO_PARTY
	jr z, .findOTdest
	ld bc, BOXMON_STRUCT_LENGTH
	add hl, bc
	ld a, [hl] ; hl = Level
	inc de
	inc de
	inc de
	ld [de], a ; de = BoxLevel
.findOTdest
	ld a, [wMoveMonType]
	cp PARTY_TO_DAYCARE
	ld de, wDayCareMonOT
	jr z, .findOTsrc
	dec a
	ld hl, wPartyMonOT
	ld a, [wPartyCount]
	jr nz, .addOToffset
	ld hl, wBoxMonOT
	ld a, [wBoxCount]
.addOToffset
	dec a
	call SkipFixedLengthTextEntries
	ld d, h
	ld e, l
.findOTsrc
	ld hl, wBoxMonOT
	ld a, [wMoveMonType]
	and a
	jr z, .addOToffset2
	ld hl, wDayCareMonOT
	cp DAYCARE_TO_PARTY
	jr z, .copyOT
	ld hl, wPartyMonOT
.addOToffset2
	ld a, [wWhichPokemon]
	call SkipFixedLengthTextEntries
.copyOT
	ld bc, NAME_LENGTH
	call CopyData
	ld a, [wMoveMonType]
; find nick dest
	cp PARTY_TO_DAYCARE
	ld de, wDayCareMonName
	jr z, .findNickSrc
	dec a
	ld hl, wPartyMonNicks
	ld a, [wPartyCount]
	jr nz, .addNickOffset
	ld hl, wBoxMonNicks
	ld a, [wBoxCount]
.addNickOffset
	dec a
	call SkipFixedLengthTextEntries
	ld d, h
	ld e, l
.findNickSrc
	ld hl, wBoxMonNicks
	ld a, [wMoveMonType]
	and a
	jr z, .addNickOffset2
	ld hl, wDayCareMonName
	cp DAYCARE_TO_PARTY
	jr z, .copyNick
	ld hl, wPartyMonNicks
.addNickOffset2
	ld a, [wWhichPokemon]
	call SkipFixedLengthTextEntries
.copyNick
	ld bc, NAME_LENGTH
	call CopyData
	pop hl
	ld a, [wMoveMonType]
	cp PARTY_TO_BOX
	jr z, .done
	cp PARTY_TO_DAYCARE
	jr z, .done
	; returning mon to party, compute level and stats
	push hl
	srl a
	add $2
	ld [wMonDataLocation], a
	call LoadMonData
	farcall CalcLevelFromExperience
	ld a, d
	ld [wCurEnemyLevel], a
	pop hl
	push hl ; GX (B10.6c): the struct, for its types below
	ld bc, BOXMON_STRUCT_LENGTH
	add hl, bc ; hl = wPartyMon*Level
	ld [hli], a
	ld d, h
	ld e, l
	ld bc, (MON_EVS - 1) - MON_STATS
	add hl, bc ; hl = wPartyMon*HPEV - 1
	ld b, $1
	call CalcStats
	pop hl ; GX (B10.6c): the types of the species' header (loaded for CalcStats): a Pokémon stored by an older build
	call GetCurPartySpecies ; comes back with the modern ones, as with the stats just computed (docs/types.md); an egg
	call SpeciesIsReal ; (the list says EGG) and a glitch species keep the types they have: the header is not theirs
	jr nc, .done
	ld bc, MON_TYPE1
	add hl, bc
	ld a, [wMonHType1]
	ld [hli], a
	ld a, [wMonHType2]
	ld [hl], a
.done
	and a
	ret
