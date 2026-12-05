	db LOW(DEX_MISMAGIUS) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  60,  60,  60, 105, 105
	;   hp  atk  def  spd  spc

	db GHOST, GHOST ; type
	db 45 ; catch rate
	db 173 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/mismagius.pic", 0, 1 ; sprite dimensions
	dw MismagiusPicFront, MismagiusPicBack

	db GROWL, NO_MOVE, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_FAST ; growth rate

	; tm/hm learnset
	tmhm FLASH, TOXIC, HYPER_BEAM, THUNDERBOLT, THUNDER, \
	     PSYCHIC_M, DOUBLE_TEAM, SWIFT, DREAM_EATER, REST, \
	     THUNDER_WAVE, PSYWAVE, SUBSTITUTE
	; end

	db BANK(MismagiusPicFront)
	assert BANK(MismagiusPicFront) == BANK(MismagiusPicBack)
