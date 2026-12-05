	db LOW(DEX_WOOPER) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  55,  45,  45,  15,  25
	;   hp  atk  def  spd  spc

	db WATER, GROUND ; type
	db 255 ; catch rate
	db 42 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/wooper.pic", 0, 1 ; sprite dimensions
	dw WooperPicFront, WooperPicBack

	db WATER_GUN, TAIL_WHIP, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm SURF, FLASH, TOXIC, BODY_SLAM, TAKE_DOWN, \
	     DOUBLE_EDGE, WATER_GUN, ICE_BEAM, BLIZZARD, COUNTER, \
	     EARTHQUAKE, DIG, MIMIC, DOUBLE_TEAM, REST, \
	     ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(WooperPicFront)
	assert BANK(WooperPicFront) == BANK(WooperPicBack)
