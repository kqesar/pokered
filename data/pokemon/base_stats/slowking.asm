	db DEX_SLOWKING ; pokedex id

	db  95,  75,  80,  30, 100
	;   hp  atk  def  spd  spc

	db WATER, PSYCHIC_TYPE ; type
	db 70 ; catch rate
	db 172 ; base exp

	INCBIN "gfx/pokemon/gsfront/slowking.pic", 0, 1 ; sprite dimensions
	dw SlowkingPicFront, SlowkingPicBack

	db GROWL, TACKLE, WATER_GUN, NO_MOVE ; level 1 learnset
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm SURF, STRENGTH, FLASH, MEGA_PUNCH, MEGA_KICK, \
	     TOXIC, BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, WATER_GUN, \
	     ICE_BEAM, BLIZZARD, HYPER_BEAM, PAY_DAY, COUNTER, \
	     SEISMIC_TOSS, EARTHQUAKE, DIG, PSYCHIC_M, MIMIC, \
	     DOUBLE_TEAM, REFLECT, METRONOME, FIRE_BLAST, SWIFT, \
	     DREAM_EATER, REST, THUNDER_WAVE, ROCK_SLIDE, TRI_ATTACK, \
	     SUBSTITUTE
	; end

	db BANK(SlowkingPicFront)
	assert BANK(SlowkingPicFront) == BANK(SlowkingPicBack)
