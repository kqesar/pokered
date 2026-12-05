	db LOW(DEX_HONCHKROW) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db 100, 125,  52,  71, 105
	;   hp  atk  def  spd  spc

	db DARK, FLYING ; type
	db 30 ; catch rate
	db 177 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/honchkrow.pic", 0, 1 ; sprite dimensions
	dw HonchkrowPicFront, HonchkrowPicBack

	db HAZE, NIGHT_SLASH, WING_ATTACK, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_SLOW ; growth rate

	; tm/hm learnset
	tmhm FLY, TOXIC, TAKE_DOWN, DOUBLE_EDGE, HYPER_BEAM, \
	     PSYCHIC_M, DOUBLE_TEAM, SWIFT, DREAM_EATER, SKY_ATTACK, \
	     REST, THUNDER_WAVE, SUBSTITUTE
	; end

	db BANK(HonchkrowPicFront)
	assert BANK(HonchkrowPicFront) == BANK(HonchkrowPicBack)
