	db LOW(DEX_MISDREAVUS) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  60,  60,  60,  85,  85
	;   hp  atk  def  spd  spc

	db GHOST, GHOST ; type
	db 45 ; catch rate
	db 87 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/misdreavus.pic", 0, 1 ; sprite dimensions
	dw MisdreavusPicFront, MisdreavusPicBack

	db GROWL, PSYWAVE, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_FAST ; growth rate

	; tm/hm learnset
	tmhm FLASH, TOXIC, DOUBLE_EDGE, HYPER_BEAM, THUNDERBOLT, \
	     THUNDER, PSYCHIC_M, MIMIC, DOUBLE_TEAM, SWIFT, \
	     DREAM_EATER, REST, THUNDER_WAVE, PSYWAVE, SUBSTITUTE
	; end

	db BANK(MisdreavusPicFront)
	assert BANK(MisdreavusPicFront) == BANK(MisdreavusPicBack)
