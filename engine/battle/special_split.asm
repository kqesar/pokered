; Special split: Special is shown and used as Sp. Atk, and a separate Sp. Def is
; derived from the BaseSpecialDefense table, the Special DV and its own EV (save
; version 4; the Special stat exp of Gen 2 before). Nothing is stored in the party/box
; structs, so Sp. Def is
; recalculated whenever a mon enters battle, levels up, or is displayed.
; See docs/special-split.md.

; Calculates the Sp. Def of a mon.
; d: species ([wCurSpeciesHi] its high byte, consumed), e: level
; b: consider EVs?
; hl: struct base for CalcStat (struct + MON_EVS - 1)
; Returns Sp. Def in bc.
CalcSpDef:
	push hl
	push bc
	push de
	ld e, d ; GX 11.4: the species is d and [wCurSpeciesHi] (consumed)
	call TakeSpeciesHi
	call SpeciesToDex
	ld bc, 1
	ld hl, BaseSpecialDefense
	call GetTableEntry16
	ld a, [hl] ; base Sp. Def
	pop de
	ld d, a
	pop bc
	pop hl
; CalcStat reads the level from wCurEnemyLevel and the base stat from the mon
; header, so swap in our values for the duration of the call.
	ld a, [wCurEnemyLevel]
	push af
	ld a, e
	ld [wCurEnemyLevel], a
	ld a, [wMonHBaseSpecial]
	push af
	ld a, d
	ld [wMonHBaseSpecial], a
	ld c, STAT_SP_DEF ; its own EV (save version 4)
	call CalcStat
	pop af
	ld [wMonHBaseSpecial], a
	pop af
	ld [wCurEnemyLevel], a
	ldh a, [hMultiplicand + 1]
	ld b, a
	ldh a, [hMultiplicand + 2]
	ld c, a
	ret

; Writes bc to [hl] (big endian).
StoreSpDef:
	ld a, b
	ld [hli], a
	ld [hl], c
	ret

; Player mon sent out (or levelled up): compute its Sp. Def from its party data.
; Stat modifiers are not applied (see ApplySpDefMod).
LoadBattleMonSpDef::
	ld a, [wPlayerMonNumber]
	ld hl, wPartyMon1
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld d, [hl] ; species
	push hl
	ld bc, MON_SPECIES_HI
	add hl, bc
	ld a, [hl]
	ld [wCurSpeciesHi], a ; GX 11.4 c: the species word (CalcSpDef consumes the high byte)
	ld bc, MON_LEVEL - MON_SPECIES_HI
	add hl, bc
	ld e, [hl]
	pop hl
	ld bc, MON_EVS - 1
	add hl, bc
	ld b, TRUE
	call CalcSpDef
	ld hl, wPlayerMonUnmodifiedSpDef
	call StoreSpDef
	ld hl, wBattleMonSpDef
	jp StoreSpDef

; Enemy mon sent out: wild mons have no EVs, trainer mons use their party data.
LoadEnemyMonSpDef::
	ld a, [wEnemyMonSpeciesHi] ; GX 11.4 c: the species word (CalcSpDef consumes the high byte)
	ld [wCurSpeciesHi], a
	ld a, [wEnemyMonSpecies]
	ld d, a
	ld a, [wEnemyMonLevel]
	ld e, a
	ld a, [wIsInBattle]
	cp TRAINER_BATTLE
	jr z, .trainer
	ld hl, wEnemyMonDVs - (MON_DVS - (MON_EVS - 1))
	ld b, FALSE
	jr .calc
.trainer
	push de
	ld a, [wWhichPokemon]
	ld hl, wEnemyMon1HPEV - 1
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	pop de
	ld b, TRUE
.calc
	call CalcSpDef
	ld hl, wEnemyMonUnmodifiedSpDef
	call StoreSpDef
	ld hl, wEnemyMonSpDef
	jp StoreSpDef

; Sp. Def = unmodified Sp. Def * stat modifier, for the side in wCalculateWhoseStats.
ApplySpDefMod::
	ld a, [wCalculateWhoseStats]
	and a
	ld hl, wBattleMonSpDef
	ld de, wPlayerMonUnmodifiedSpDef
	ld a, [wPlayerMonSpDefMod]
	jr z, .gotSide
	ld hl, wEnemyMonSpDef
	ld de, wEnemyMonUnmodifiedSpDef
	ld a, [wEnemyMonSpDefMod]
.gotSide
	push hl
	ld hl, SpDefModifierRatios - 2
	add a
	ld c, a
	ld b, 0
	add hl, bc
	xor a
	ldh [hMultiplicand], a
	ld a, [de]
	ldh [hMultiplicand + 1], a
	inc de
	ld a, [de]
	ldh [hMultiplicand + 2], a
	ld a, [hli]
	ldh [hMultiplier], a
	call Multiply
	ld a, [hl]
	ldh [hDivisor], a
	ld b, 4
	call Divide
	pop hl
	ldh a, [hQuotient + 2]
	ld b, a
	ldh a, [hQuotient + 3]
	ld c, a
; cap at MAX_STAT_VALUE, at least 1
	ld a, c
	sub LOW(MAX_STAT_VALUE)
	ld a, b
	sbc HIGH(MAX_STAT_VALUE)
	jr c, .notTooHigh
	ld bc, MAX_STAT_VALUE
.notTooHigh
	ld a, b
	or c
	jr nz, .store
	inc c
.store
	jp StoreSpDef

; Same values as StatModifierRatios (which lives in the Battle Core bank).
SpDefModifierRatios:
	db  25, 100 ; 0.25
	db  28, 100 ; 0.28
	db  33, 100 ; 0.33
	db  40, 100 ; 0.40
	db  50, 100 ; 0.50
	db  66, 100 ; 0.66
	db   1,   1 ; 1.00
	db  15,  10 ; 1.50
	db   2,   1 ; 2.00
	db  25,  10 ; 2.50
	db   3,   1 ; 3.00
	db  35,  10 ; 3.50
	db   4,   1 ; 4.00

; Volcano Badge boost (x1.125), applied with the other badge boosts.
ApplyBadgeBoostToSpDef::
	ld hl, wBattleMonSpDef
	ld a, [hli]
	ld b, a
	ld c, [hl]
	ld d, b
	ld e, c
	srl d
	rr e
	srl d
	rr e
	srl d
	rr e
	ld a, c
	add e
	ld c, a
	ld a, b
	adc d
	ld b, a
	ld a, c
	sub LOW(MAX_STAT_VALUE)
	ld a, b
	sbc HIGH(MAX_STAT_VALUE)
	jr c, .store
	ld bc, MAX_STAT_VALUE
.store
	dec hl
	jp StoreSpDef

; Status screen / level-up box: Sp. Def of wLoadedMon into wLoadedMonSpDef.
CalcLoadedMonSpDef::
	ld a, [wLoadedMon + MON_SPECIES_HI] ; GX 11.4: the species word (CalcSpDef consumes the high byte)
	ld [wCurSpeciesHi], a
	ld a, [wLoadedMonSpecies]
	ld d, a
	ld a, [wLoadedMonLevel]
	ld e, a
	ld hl, wLoadedMonHPEV - 1
	ld b, TRUE
	call CalcSpDef
	ld hl, wLoadedMonSpDef
	jp StoreSpDef

INCLUDE "data/pokemon/base_special_defense.asm"
