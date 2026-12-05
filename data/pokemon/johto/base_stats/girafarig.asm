	db LOW(DEX_GIRAFARIG) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  70,  80,  65,  85,  90
	;   hp  atk  def  spd  spc

	db NORMAL, PSYCHIC_TYPE ; type
	db 60 ; catch rate
	db 159 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/girafarig.pic", 0, 1 ; sprite dimensions
	dw GirafarigPicFront, GirafarigPicBack

	db TACKLE, GROWL, CONFUSION, STOMP ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm STRENGTH, FLASH, RAZOR_WIND, TOXIC, BODY_SLAM, \
	     TAKE_DOWN, DOUBLE_EDGE, HYPER_BEAM, THUNDERBOLT, THUNDER, \
	     EARTHQUAKE, PSYCHIC_M, MIMIC, DOUBLE_TEAM, REFLECT, \
	     SWIFT, DREAM_EATER, REST, THUNDER_WAVE, SUBSTITUTE
	; end

	db BANK(GirafarigPicFront)
	assert BANK(GirafarigPicFront) == BANK(GirafarigPicBack)
