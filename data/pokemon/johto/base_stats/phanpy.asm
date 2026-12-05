	db LOW(DEX_PHANPY) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  90,  60,  60,  40,  40
	;   hp  atk  def  spd  spc

	db GROUND, GROUND ; type
	db 120 ; catch rate
	db 66 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/phanpy.pic", 0, 1 ; sprite dimensions
	dw PhanpyPicFront, PhanpyPicBack

	db TACKLE, GROWL, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm STRENGTH, TOXIC, BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, \
	     WATER_GUN, COUNTER, EARTHQUAKE, FISSURE, DIG, \
	     MIMIC, DOUBLE_TEAM, REST, ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(PhanpyPicFront)
	assert BANK(PhanpyPicFront) == BANK(PhanpyPicBack)
