LoadMonData_::
; Load monster [wWhichPokemon] from list [wMonDataLocation]:
;  0: partymon
;  1: enemymon
;  2: boxmon
;  3: daycaremon
; Return monster id at wCurPartySpecies / wCurPartySpeciesHi (an egg: EGG, 0) and its data at wLoadedMon.
; Also load base stats at wMonHeader for convenience.

	ld a, [wDayCareMonSpecies] ; species-lo ok (the Day Care species, its high byte is read from the copy below)
	ld [wCurPartySpecies], a ; species-lo ok (the high byte is set from the copy below)
	ld a, [wMonDataLocation]
	cp DAYCARE_DATA
	jr z, .getStruct

	ld a, [wWhichPokemon]
	ld e, a
	callfar GetMonSpecies

.getStruct
	ld hl, wPartyMons
	ld bc, PARTYMON_STRUCT_LENGTH
	ld a, [wMonDataLocation]
	cp ENEMY_PARTY_DATA
	jr c, .getMonEntry

	ld hl, wEnemyMons
	jr z, .getMonEntry

	cp BOX_DATA
	ld hl, wBoxMons
	ld bc, BOXMON_STRUCT_LENGTH
	jr z, .getMonEntry

	ld hl, wDayCareMon
	jr .copyMonData

.getMonEntry
	ld a, [wWhichPokemon]
	call AddNTimes

.copyMonData
	ld de, wLoadedMon
	ld bc, PARTYMON_STRUCT_LENGTH
	call CopyData
; GX 11.4: the species word is the list's entry (the low byte, wCurPartySpecies) and the struct's high byte (the copy's
; byte MON_SPECIES_HI); the header is read once the struct is there
	ld a, [wCurPartySpecies] ; species-lo ok (the list's low byte, EGG test)
	cp EGG
	jr z, .egg
	ld [wCurSpecies], a
	ld a, [wLoadedMon + MON_SPECIES_HI]
	ld [wCurPartySpeciesHi], a
	ld [wCurSpeciesHi], a
	jp GetMonHeader
.egg
; GX: the list says EGG, which has no base stats: the header is the struct's real species'
; (wCurPartySpecies stays EGG, for the callers, and its high byte 0: the word of EGG)
	xor a
	ld [wCurPartySpeciesHi], a
	ld a, [wLoadedMonSpecies] ; species-lo ok (the egg's real species, its high byte next)
	ld [wCurSpecies], a
	ld a, [wLoadedMon + MON_SPECIES_HI]
	ld [wCurSpeciesHi], a
	jp GetMonHeader
