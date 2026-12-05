	db LOW(DEX_RAIKOU) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  90,  85,  75, 115, 115
	;   hp  atk  def  spd  spc

	db ELECTRIC, ELECTRIC ; type
	db 3 ; catch rate
	db 255 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/raikou.pic", 0, 1 ; sprite dimensions
	dw RaikouPicFront, RaikouPicBack

	db BITE, LEER, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_SLOW ; growth rate

	; tm/hm learnset
	tmhm CUT, STRENGTH, FLASH, TOXIC, BODY_SLAM, \
	     TAKE_DOWN, DOUBLE_EDGE, HYPER_BEAM, THUNDERBOLT, THUNDER, \
	     DIG, MIMIC, DOUBLE_TEAM, REFLECT, SWIFT, \
	     REST, THUNDER_WAVE, SUBSTITUTE
	; end

	db BANK(RaikouPicFront)
	assert BANK(RaikouPicFront) == BANK(RaikouPicBack)
