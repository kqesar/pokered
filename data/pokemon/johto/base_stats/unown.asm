	db LOW(DEX_UNOWN) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  48,  72,  48,  48,  72
	;   hp  atk  def  spd  spc

	db PSYCHIC_TYPE, PSYCHIC_TYPE ; type
	db 225 ; catch rate
	db 118 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/unown.pic", 0, 1 ; sprite dimensions
	dw UnownPicFront, UnownPicBack

	db HIDDEN_POWER, NO_MOVE, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm
	; end

	db BANK(UnownPicFront)
	assert BANK(UnownPicFront) == BANK(UnownPicBack)
