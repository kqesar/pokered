	db LOW(DEX_SUICUNE) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db 100,  75, 115,  85,  90
	;   hp  atk  def  spd  spc

	db WATER, WATER ; type
	db 3 ; catch rate
	db 255 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/suicune.pic", 0, 1 ; sprite dimensions
	dw SuicunePicFront, SuicunePicBack

	db BITE, LEER, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_SLOW ; growth rate

	; tm/hm learnset
	tmhm CUT, SURF, TOXIC, BODY_SLAM, TAKE_DOWN, \
	     DOUBLE_EDGE, BUBBLEBEAM, WATER_GUN, ICE_BEAM, BLIZZARD, \
	     HYPER_BEAM, DIG, MIMIC, DOUBLE_TEAM, REFLECT, \
	     SWIFT, REST, SUBSTITUTE
	; end

	db BANK(SuicunePicFront)
	assert BANK(SuicunePicFront) == BANK(SuicunePicBack)
