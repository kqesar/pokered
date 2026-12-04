; GX (Batch 6, B6.4): the egg test of the party menu code, in ROM0 so any bank can `call` it
; (a floating ROM0 section: the Home section is full, rgblink puts this one in a gap).

; z if party mon a (index) is an egg, i.e. its entry in the species list is EGG.
; Returns a = that entry. Preserves bc, de, hl.
IsPartyMonEgg::
	push hl
	ld hl, wPartySpecies ; species-lo ok (EGG test of the list)
	add l
	ld l, a
	ld a, [hl]
	cp EGG
	pop hl
	ret

	assert HIGH(wPartySpecies) == HIGH(wPartySpecies + PARTY_LENGTH) ; no carry in `add l` ; species-lo ok (EGG test of the list)
