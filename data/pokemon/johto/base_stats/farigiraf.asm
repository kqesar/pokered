	db LOW(DEX_FARIGIRAF) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db 120,  90,  70,  60, 110
	;   hp  atk  def  spd  spc

	db NORMAL, PSYCHIC_TYPE ; type
	db 45 ; catch rate
	db 255 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/farigiraf.pic", 0, 1 ; sprite dimensions
	dw FarigirafPicFront, FarigirafPicBack

	db GROWL, TACKLE, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, HYPER_BEAM, THUNDERBOLT, \
	     THUNDER, EARTHQUAKE, PSYCHIC_M, REFLECT, SWIFT, \
	     REST, THUNDER_WAVE, SUBSTITUTE
	; end

	db BANK(FarigirafPicFront)
	assert BANK(FarigirafPicFront) == BANK(FarigirafPicBack)
