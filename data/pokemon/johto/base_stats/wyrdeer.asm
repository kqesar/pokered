	db LOW(DEX_WYRDEER) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db 103, 105,  72,  65, 105
	;   hp  atk  def  spd  spc

	db NORMAL, PSYCHIC_TYPE ; type
	db 135 ; catch rate
	db 255 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/wyrdeer.pic", 0, 1 ; sprite dimensions
	dw WyrdeerPicFront, WyrdeerPicBack

	db TACKLE, NO_MOVE, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_SLOW ; growth rate

	; tm/hm learnset
	tmhm BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, HYPER_BEAM, SOLARBEAM, \
	     THUNDERBOLT, THUNDER, EARTHQUAKE, DIG, PSYCHIC_M, \
	     REFLECT, SWIFT, REST, THUNDER_WAVE, SUBSTITUTE
	; end

	db BANK(WyrdeerPicFront)
	assert BANK(WyrdeerPicFront) == BANK(WyrdeerPicBack)
