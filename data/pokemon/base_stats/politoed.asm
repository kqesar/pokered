	db DEX_POLITOED ; pokedex id

	db  90,  75,  75,  70,  90
	;   hp  atk  def  spd  spc

	db WATER, WATER ; type
	db 45 ; catch rate
	db 225 ; base exp

	INCBIN "gfx/pokemon/gsfront/politoed.pic", 0, 1 ; sprite dimensions
	dw PolitoedPicFront, PolitoedPicBack

	db HYDRO_PUMP, POUND, NO_MOVE, NO_MOVE ; level 1 learnset
	db GROWTH_MEDIUM_SLOW ; growth rate

	; tm/hm learnset
	tmhm SURF, STRENGTH, MEGA_PUNCH, MEGA_KICK, TOXIC, \
	     BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, BUBBLEBEAM, WATER_GUN, \
	     ICE_BEAM, BLIZZARD, HYPER_BEAM, COUNTER, SEISMIC_TOSS, \
	     EARTHQUAKE, DIG, PSYCHIC_M, MIMIC, DOUBLE_TEAM, \
	     METRONOME, SWIFT, REST, SUBSTITUTE
	; end

	db BANK(PolitoedPicFront)
	assert BANK(PolitoedPicFront) == BANK(PolitoedPicBack)
