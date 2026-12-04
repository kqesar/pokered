; Gender (Batch 6, B6.2), as in Gen 2. See docs/breeding.md#gender.
;
; Nothing is stored: the gender comes from the species' threshold (BaseGender) and
; the Attack and Speed DVs. This file is included in the section "Breeding Data", the
; bank of BaseGender, so the table is read directly. From another bank, `callfar` the
; wrappers (PlaceEnemyGender...): registers go through `callfar` except hl, and only
; the flags come back.

; a = species (index), [wCurSpeciesHi] = its high byte (consumed) -> a = BaseGender threshold. Preserves bc, de, hl.
GetGenderRatio::
	push hl
	push de
	push bc
	ld e, a
	call TakeSpeciesHi
	call SpeciesToDex
	jr nc, .none ; not a species (SpeciesToDex would read past PokedexOrder)
	ld bc, 1
	ld hl, BaseGender
	call GetTableEntry16
	ld a, [hl]
	jr .done
.none
	ld a, GENDER_UNKNOWN
.done
	pop bc
	pop de
	pop hl
	ret

; a = species, hl = DVs (2 bytes) -> carry: genderless; else z: female, nz: male.
; Preserves bc, de, hl. A species that is always male (GENDER_F0) or always female
; (GENDER_F100) ignores the DVs; otherwise it is female if (Attack DV << 4 | Speed DV)
; <= the threshold.
GetGender::
	push bc
	push hl
	call GetGenderRatio
	ld c, a
	cp GENDER_UNKNOWN
	jr z, .genderless
	and a ; GENDER_F0
	jr z, .male
	cp GENDER_F100
	jr z, .female
	ld a, [hli]
	and $f0
	ld b, a
	ld a, [hl]
	swap a
	and $0f
	or b ; Attack DV << 4 | Speed DV
	cp c
	jr z, .female
	jr c, .female
.male
	ld a, 1
	and a ; nz, nc
	jr .done
.female
	xor a ; z, nc
	jr .done
.genderless
	scf
.done
	pop hl
	pop bc
	ret

; a = species, hl = DVs, de = tile map address: ♂ or ♀ (nothing if genderless).
; Preserves nothing but de.
PlaceGenderChar::
	call GetGender
	ret c
	ld a, '♂'
	jr nz, .place
	ld a, '♀'
.place
	ld [de], a
	ret

; Enemy HUD, next to the level: the wild or trainer mon's own gender, not the one a
; Ditto copies with Transform (its original DVs are kept in wTransformedEnemyMonOriginalDVs)
PlaceEnemyGender::
	ld hl, wEnemyMonDVs
	ld a, [wEnemyBattleStatus3]
	bit TRANSFORMED, a
	jr z, .gotDVs
	ld hl, wTransformedEnemyMonOriginalDVs
.gotDVs
	ld a, [wEnemyMonSpecies2Hi] ; GX 11.4 c: the species word (GetGender consumes the high byte)
	ld [wCurSpeciesHi], a
	ld a, [wEnemyMonSpecies2]
	coord de, 9, 1
	jr PlaceGenderChar

; Player HUD: read from the party struct, so Transform and a Mega Evolution (which
; change the battle mon) leave the gender alone.
PlacePlayerGender::
	ld a, [wPlayerMonNumber]
	ld hl, wPartyMons
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	call GetStructSpecies16 ; GX 11.4 c: the species word of the struct (keeps hl and bc)
	ld a, d
	ld [wCurSpeciesHi], a
	ld a, e
	ld bc, MON_DVS
	add hl, bc
	coord de, 17, 8
	jr PlaceGenderChar

; B9.10, RIVALITE: e = a battle side (0 the player's active Pokemon, 1 the enemy's) -> the flags of GetGender (carry:
; genderless, z: female). As the HUD: the player's from its party struct, the enemy's from the DVs it was born with (a
; Ditto's Transform does not change it). Clobbers a, bc, hl.
GetBattleMonGender::
	ld a, e
	and a
	jr nz, .enemy
	ld a, [wPlayerMonNumber]
	ld hl, wPartyMons
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	call GetStructSpecies16 ; GX 11.4 c: the species word of the struct
	ld a, d
	ld [wCurSpeciesHi], a
	ld a, e
	ld bc, MON_DVS
	add hl, bc
	jp GetGender
.enemy
	ld hl, wEnemyMonDVs
	ld a, [wEnemyBattleStatus3]
	bit TRANSFORMED, a
	jr z, .gotDVs
	ld hl, wTransformedEnemyMonOriginalDVs
.gotDVs
	ld a, [wEnemyMonSpecies2Hi]
	ld [wCurSpeciesHi], a
	ld a, [wEnemyMonSpecies2]
	jp GetGender

; Status screen, page 1: next to the shiny star (wLoadedMon, wCurPartySpecies)
StatusScreenGender::
	call GetCurPartySpecies ; GX 11.4: the species word (an egg and a gap have no gender)
	call SpeciesIsReal
	ret nc
	ld a, [wCurPartySpeciesHi]
	ld [wCurSpeciesHi], a ; (GetGender consumes it)
	ld a, [wCurPartySpecies]
	ld hl, wLoadedMonDVs
	coord de, 18, 0
	jp PlaceGenderChar

; Party menu of the Day Care (DAYCARE_PARTY_MENU): the mon just loaded by LoadMonData
; (wLoadedMon, wCurPartySpecies); de = the row's first tile (the name's), the glyph goes
; on the line below.
PartyMenuGender::
	ld hl, SCREEN_WIDTH
	add hl, de
	ld d, h
	ld e, l
	ld hl, wLoadedMonDVs
	ld a, [wCurPartySpeciesHi]
	ld [wCurSpeciesHi], a ; (GetGender consumes it)
	ld a, [wCurPartySpecies]
	jp PlaceGenderChar

; Alpha DVs (RollAlphaEncounter): Defense, Speed and Special 15. The Attack DV is 15
; (male or genderless) or, for a female, the highest one that is still female with
; Speed 15. The gender is drawn like a plain mon's (female if a random byte is <= the
; threshold), written to wEnemyMonDVs for the species in wEnemyMonSpecies2.
RollAlphaDVs::
	ld a, $ff
	ld [wEnemyMonDVs], a
	ld [wEnemyMonDVs + 1], a
	ld a, [wEnemyMonSpecies2Hi] ; GX 11.4 c
	ld [wCurSpeciesHi], a
	ld a, [wEnemyMonSpecies2]
	call GetGenderRatio
	cp GENDER_UNKNOWN
	ret z
	and a ; GENDER_F0
	ret z
	ld b, a
	cp GENDER_F100
	jr z, .female
	call Random
	cp b
	jr z, .female
	ret nc ; male
.female
	call FemaleAlphaAttackDV
	swap a
	or $0f
	ld [wEnemyMonDVs], a
	ret

; b = threshold -> a = the highest Attack DV that is female with Speed DV 15:
; ((threshold - 15) >> 4)
FemaleAlphaAttackDV:
	ld a, b
	sub $0f
	swap a
	and $0f
	ret

; carry if wEnemyMonDVs is the DVs of a female alpha of wEnemyMonSpecies2: Attack DV
; at its female maximum (called by IsAlphaWildMon once the other DVs are 15).
IsFemaleAlphaDVs::
	ld a, [wEnemyMonSpecies2Hi] ; GX 11.4 c
	ld [wCurSpeciesHi], a
	ld a, [wEnemyMonSpecies2]
	call GetGenderRatio
	cp GENDER_UNKNOWN
	jr z, .no
	and a ; GENDER_F0
	jr z, .no
	ld b, a
	call FemaleAlphaAttackDV
	ld c, a
	ld a, [wEnemyMonDVs]
	swap a
	and $0f
	cp c
	jr nz, .no
	scf
	ret
.no
	and a
	ret
