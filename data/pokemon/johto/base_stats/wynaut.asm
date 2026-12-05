	db LOW(DEX_WYNAUT) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  95,  23,  48,  23,  23
	;   hp  atk  def  spd  spc

	db PSYCHIC_TYPE, PSYCHIC_TYPE ; type
	db 125 ; catch rate
	db 52 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/wynaut.pic", 0, 1 ; sprite dimensions
	dw WynautPicFront, WynautPicBack

	db AMNESIA, COUNTER, SPLASH, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm COUNTER
	; end

	db BANK(WynautPicFront)
	assert BANK(WynautPicFront) == BANK(WynautPicBack)
