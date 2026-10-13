	db DEX_SMOOCHUM ; pokedex id

	db  45,  30,  15,  65,  85
	;   hp  atk  def  spd  spc

	db ICE, PSYCHIC_TYPE ; type
	db 45 ; catch rate
	db 61 ; base exp

	INCBIN "gfx/pokemon/gsfront/smoochum.pic", 0, 1 ; sprite dimensions
	dw SmoochumPicFront, SmoochumPicBack

	db LICK, POUND, NO_MOVE, NO_MOVE ; level 1 learnset
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm FLASH, MEGA_PUNCH, MEGA_KICK, TOXIC, BODY_SLAM, \
	     DOUBLE_EDGE, ICE_BEAM, BLIZZARD, COUNTER, SEISMIC_TOSS, \
	     PSYCHIC_M, MIMIC, DOUBLE_TEAM, REFLECT, METRONOME, \
	     DREAM_EATER, REST, SUBSTITUTE
	; end

	db BANK(SmoochumPicFront)
	assert BANK(SmoochumPicFront) == BANK(SmoochumPicBack)
