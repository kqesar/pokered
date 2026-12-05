	db LOW(DEX_QUAGSIRE) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  95,  85,  85,  35,  65
	;   hp  atk  def  spd  spc

	db WATER, GROUND ; type
	db 90 ; catch rate
	db 151 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/quagsire.pic", 0, 1 ; sprite dimensions
	dw QuagsirePicFront, QuagsirePicBack

	db WATER_GUN, TAIL_WHIP, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm SURF, STRENGTH, FLASH, MEGA_PUNCH, MEGA_KICK, \
	     TOXIC, BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, WATER_GUN, \
	     ICE_BEAM, BLIZZARD, HYPER_BEAM, COUNTER, SEISMIC_TOSS, \
	     EARTHQUAKE, DIG, MIMIC, DOUBLE_TEAM, REST, \
	     ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(QuagsirePicFront)
	assert BANK(QuagsirePicFront) == BANK(QuagsirePicBack)
