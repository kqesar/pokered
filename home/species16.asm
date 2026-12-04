; 16-bit species helpers (GX 11.4, model H; docs/species16.md has the convention and the reasons).
;
; A species or a Pokédex number is a word. In a register it travels as de (d = high byte, e = low byte); in
; memory the low byte is where the 8-bit species always was and the high byte is the *Hi byte named after
; it (ram/wram.asm), or struct byte MON_SPECIES_HI. A routine that read its argument from an 8-bit
; variable or register keeps its signature: the high byte comes from wCurSpeciesHi (a register argument and
; wCurSpecies), wNamedObjectIndexHi / wPokedexNumHi (the variables of the same name), and the routine
; CLEARS it, so a caller that does not know about 16 bits still passes a species below 256.

; de = a species -> de = its slot (1-based) in a table with one row per species slot (1..EGG, then the new
; species, which follow EGG: NUM_SPECIES_SLOTS rows). Keeps bc, hl.
SpeciesToSlot::
	ld a, d
	and a
	ret z
	ld a, e
	sub LOW(SPECIES_SLOT_SHIFT)
	ld e, a
	ld a, d
	sbc HIGH(SPECIES_SLOT_SHIFT)
	ld d, a
	ret

; hl = a table, bc = the size of a row, de = a species -> hl = its row. Keeps bc.
GetSpeciesTableEntry::
	call SpeciesToSlot
	; fall through

; hl = a table, bc = the size of a row, de = a 1-based slot -> hl = its row. Keeps bc, clobbers a and de.
; A Pokédex number is its own slot, so a table in Pokédex order is indexed with the number in de.
GetTableEntry16::
	dec de
	push bc
.loop
	ld a, d
	or e
	jr z, .done
	srl d
	rr e
	jr nc, .even
	add hl, bc
.even
	sla c
	rl b
	jr .loop
.done
	pop bc
	ret

; de = a species -> carry if it is a species with data: 1..NUM_POKEMON_INDEXES or one of the new ones (not 0, the
; egg, the gap between, or past the last). Keeps de, bc, hl. Clobbers a.
SpeciesIsReal::
	ASSERT NUM_NEW_SPECIES < 255 && NUM_POKEMON_INDEXES < 255, "SpeciesIsReal compares 8-bit counts"
	ld a, d
	and a
	jr nz, .high
	ld a, e
	and a
	ret z ; 0 (carry clear)
	cp NUM_POKEMON_INDEXES + 1 ; species-lo ok (the high byte is 0 here)
	ret
.high
	ld a, e
	sub LOW(FIRST_NEW_SPECIES)
	ld a, d
	sbc HIGH(FIRST_NEW_SPECIES)
	jr c, .no
	jr nz, .no
	ld a, e
	sub LOW(FIRST_NEW_SPECIES)
	cp NUM_NEW_SPECIES
	ret
.no
	and a
	ret

; de = a Pokédex number -> carry if it has data: 1..NUM_DEX_SLOTS. Keeps de, bc, hl. Clobbers a.
DexIsReal::
	ld a, d
	and a
	jr nz, .high
	ld a, e
	and a
	ret z
IF NUM_DEX_SLOTS >= 255
	scf ; (every number of 1-255 is real: `cp` takes an 8-bit operand)
	ret
ELSE
	cp NUM_DEX_SLOTS + 1
	ret
ENDC
.high
	ld a, e
	sub LOW(NUM_DEX_SLOTS + 1)
	ld a, d
	sbc HIGH(NUM_DEX_SLOTS + 1)
	ret

; a = [wCurSpeciesHi] -> d, and [wCurSpeciesHi] = 0 (the argument of a register routine is consumed). Keeps bc, e, hl.
TakeSpeciesHi::
	ld a, [wCurSpeciesHi]
	ld d, a
	xor a
	ld [wCurSpeciesHi], a
	ret

; hl = a box or party struct -> de = its species word. Keeps hl, bc.
GetStructSpecies16::
	ld e, [hl]
	push hl
	ld a, l
	add MON_SPECIES_HI
	ld l, a
	jr nc, .noCarry
	inc h
.noCarry
	ld d, [hl]
	pop hl
	ret

; de = a species -> de = its Pokédex number and carry if it is a species with data (SpeciesIsReal, and the number is
; not 0 and is at most NUM_DEX_SLOTS); otherwise nc. Keeps bc, hl and the wPokedexNum / wPokedexNumHi pair
; (IndexToPokedex's own bytes). Clobbers a.
SpeciesToDex::
	call SpeciesIsReal
	ret nc
	push hl
	push bc
	ld a, [wPokedexNum]
	ld b, a
	ld a, [wPokedexNumHi]
	ld c, a
	push bc
	ld a, e
	ld [wPokedexNum], a
	ld a, d
	ld [wPokedexNumHi], a
	predef IndexToPokedex
	ld a, [wPokedexNum]
	ld e, a
	ld a, [wPokedexNumHi]
	ld d, a
	pop bc
	ld a, b
	ld [wPokedexNum], a
	ld a, c
	ld [wPokedexNumHi], a
	pop bc
	pop hl
	jr DexIsReal

; ---------------------------------------------------------------- the species of a party / box mon (11.4 b)
; The species word of a member is the list's entry (wPartySpecies...: the low byte, EGG for an egg) and the high byte of its
; struct (byte MON_SPECIES_HI); an egg's word is EGG itself (high byte 0), its real species stays in its struct.

; a = index, hl = a species list, de = the struct array, bc = the size of a struct -> de = the species word of that entry (an entry
; that is EGG or the $FF terminator: high byte 0). Clobbers a, bc, hl.
GetListSpecies16:
	push af
	push hl
	ld h, d
	ld l, e
	call AddNTimes ; hl = the struct
	ld de, MON_SPECIES_HI
	add hl, de
	ld d, [hl]
	pop hl
	pop af
	ld c, a
	ld b, 0
	add hl, bc
	ld e, [hl]
	ld a, e
	cp EGG
	jr z, .noHigh
	inc a
	ret nz
.noHigh ; the egg's word is EGG, and the terminator's ($FF, an entry past the end of the list: its struct is not one) has no high byte
	ld d, 0
	ret

; a = the party index -> de = the species word (an egg: EGG). Clobbers a, bc, hl.
GetPartyMonSpecies16::
	ld hl, wPartySpecies ; species-lo ok (GetListSpecies16 reads struct byte 26)
	ld de, wPartyMons
	ld bc, PARTYMON_STRUCT_LENGTH
	jr GetListSpecies16

; a = the index in the enemy party -> de
GetEnemyMonSpecies16::
	ld hl, wEnemyPartySpecies ; species-lo ok (GetListSpecies16 reads struct byte 26)
	ld de, wEnemyMons
	ld bc, PARTYMON_STRUCT_LENGTH
	jr GetListSpecies16

; a = the index in the current box -> de
GetBoxMonSpecies16::
	ld hl, wBoxSpecies ; species-lo ok (GetListSpecies16 reads struct byte 26)
	ld de, wBoxMons
	ld bc, BOXMON_STRUCT_LENGTH
	jr GetListSpecies16

; de = a species -> wCurPartySpecies and wCurPartySpeciesHi. Keeps de, bc, hl. Clobbers a.
SetCurPartySpecies::
	ld a, e
	ld [wCurPartySpecies], a
	ld a, d
	ld [wCurPartySpeciesHi], a
	ret

; wCurPartySpecies, wCurPartySpeciesHi -> de. Keeps bc, hl. Clobbers a.
GetCurPartySpecies::
	ld a, [wCurPartySpeciesHi]
	ld d, a
	ld a, [wCurPartySpecies]
	ld e, a
	ret

; The three argument bytes of the lookup routines, set from the species of the party / box mon in wCurPartySpecies and
; wCurPartySpeciesHi (the persistent pair of a menu, a battle and the party code). Each keeps bc, de, hl and clobbers a;
; the routine that takes the argument consumes its byte (docs/species16.md).
CurPartyToCurSpecies::  ; GetMonHeader, PlayCry, GetGender...: wCurSpecies (a = the low byte, as wCurPartySpecies was loaded)
	ld a, [wCurPartySpeciesHi]
	ld [wCurSpeciesHi], a
	ld a, [wCurPartySpecies]
	ld [wCurSpecies], a
	ret

CurPartyToNamedObject:: ; GetMonName: wNamedObjectIndex
	ld a, [wCurPartySpeciesHi]
	ld [wNamedObjectIndexHi], a
	ld a, [wCurPartySpecies]
	ld [wNamedObjectIndex], a
	ret

CurPartyToPokedexNum:: ; IndexToPokedex: wPokedexNum, as the species
	ld a, [wCurPartySpeciesHi]
	ld [wPokedexNumHi], a
	ld a, [wCurPartySpecies]
	ld [wPokedexNum], a
	ret

; PlayCry of the species in wCurPartySpecies / wCurPartySpeciesHi
PlayCurPartyCry::
	ld a, [wCurPartySpeciesHi]
	ld [wCurSpeciesHi], a
	ld a, [wCurPartySpecies]
	jp PlayCry

; A party / PC list menu (home/list_menu.asm) has stored the list's entry in wCurPartySpecies: the chosen mon is [wWhichPokemon] of
; the list at wListPointer (the party's or the current box's) -> wCurPartySpeciesHi from its struct. Clobbers a, bc, de, hl.
SetListMenuMonSpecies::
	ld a, [wListPointer]
	cp LOW(wPartyCount)
	ld a, [wWhichPokemon]
	jr nz, .box
	call GetPartyMonSpecies16
	jr SetCurPartySpecies
.box
	call GetBoxMonSpecies16
	jr SetCurPartySpecies

; ---------------------------------------------------------------- the battle's species (11.4 c)
; The four species bytes of a battle each have a high byte in W1's range (wBattleMonSpeciesHi...): wBattleMonSpecies and wEnemyMonSpecies are
; the species of the mon on the field (a Transform changes them), wBattleMonSpecies2 and wEnemyMonSpecies2 its own species (a Transform does
; not). These routines hand a pair to a lookup that takes its argument in wCurSpecies / wCurSpeciesHi (GetMonHeader, PlayCry...). Each keeps
; bc, de and hl, clobbers a, and the routine that takes the argument consumes the high byte.
BattleMonToCurSpecies::
	ld a, [wBattleMonSpeciesHi]
	ld [wCurSpeciesHi], a
	ld a, [wBattleMonSpecies]
	ld [wCurSpecies], a
	ret

EnemyMonToCurSpecies::
	ld a, [wEnemyMonSpeciesHi]
	ld [wCurSpeciesHi], a
	ld a, [wEnemyMonSpecies]
	ld [wCurSpecies], a
	ret

BattleMon2ToCurSpecies::
	ld a, [wBattleMonSpecies2Hi]
	ld [wCurSpeciesHi], a
	ld a, [wBattleMonSpecies2]
	ld [wCurSpecies], a
	ret

EnemyMon2ToCurSpecies::
	ld a, [wEnemyMonSpecies2Hi]
	ld [wCurSpeciesHi], a
	ld a, [wEnemyMonSpecies2]
	ld [wCurSpecies], a
	ret

; PlayCry of the battle mon's / the enemy's species (the one on the field, then its own)
PlayBattleMonCry::
	ld a, [wBattleMonSpeciesHi]
	ld [wCurSpeciesHi], a
	ld a, [wBattleMonSpecies]
	jp PlayCry

PlayEnemyMonCry::
	ld a, [wEnemyMonSpeciesHi]
	ld [wCurSpeciesHi], a
	ld a, [wEnemyMonSpecies]
	jp PlayCry

PlayEnemyMon2Cry::
	ld a, [wEnemyMonSpecies2Hi]
	ld [wCurSpeciesHi], a
	ld a, [wEnemyMonSpecies2]
	jp PlayCry
