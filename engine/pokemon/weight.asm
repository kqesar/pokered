; Weight of a Pokémon (Batch 9, step B9.12, docs/batch9-abilities-complete.md "Weight and Low Kick"). Nothing uses it yet:
; B9.14 reads it for Low Kick (by weight, MODERN rules) and for HEAVY METAL / LIGHT METAL. It lives in the bank of the
; Pokédex entries, which hold the weight of every species in 0.1 kg (the unit of PokeAPI), so no table is needed for the
; 196 species and no bank switch is. A Mega Evolution has its own weight (MegaWeights, 20 words).

; b = species index ([wCurSpeciesHi] = its high byte, consumed), c = Mega Evolution form (MEGA_*, 0 = not Mega Evolved).
; Returns hl = the weight in 0.1 kg: 0 for an index that is no Pokédex entry (0, the egg, anything larger).
; The abilities and TRANSFORM are the caller's business: HEAVY METAL doubles, LIGHT METAL halves, a transformed
; Pokémon asks with its target's species. Clobbers a and de. Keeps bc.
GetSpeciesWeight::
	ld e, b
	call TakeSpeciesHi
	ld a, c
	and a
	jr z, .species
	dec a
	cp NUM_MEGA_FORMS
	jr nc, .species ; a form that does not exist: the species' own weight
	ld l, a
	ld h, 0
	add hl, hl
	ld de, MegaWeights
	add hl, de
	ld a, [hli]
	ld h, [hl]
	ld l, a
	ret
.species
	call SpeciesIsReal
	jr nc, .none
	push bc
	ld hl, PokedexEntryPointers
	ld bc, 2
	call GetSpeciesTableEntry
	pop bc
	ld a, [hli]
	ld h, [hl]
	ld l, a ; the entry: category "@", height (1 byte), weight (a word), the text
.skipCategory
	ld a, [hli]
	cp '@'
	jr nz, .skipCategory
	inc hl ; the height
	ld a, [hli]
	ld h, [hl]
	ld l, a
	ret
.none
	ld hl, 0
	ret

INCLUDE "data/pokemon/mega_weights.asm"
