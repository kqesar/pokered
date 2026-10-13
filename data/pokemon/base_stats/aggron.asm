	db DEX_AGGRON ; pokedex id

	db  70, 110, 180,  50,  60
	;   hp  atk  def  spd  spc

	db STEEL, ROCK ; type
	db 45 ; catch rate
	db 239 ; base exp

	INCBIN "gfx/pokemon/gsfront/aggron.pic", 0, 1 ; sprite dimensions
	dw AggronPicFront, AggronPicBack

	db HARDEN, METAL_CLAW, TACKLE, NO_MOVE ; level 1 learnset
	db GROWTH_SLOW ; growth rate

	; tm/hm learnset
	tmhm CUT, SURF, STRENGTH, MEGA_PUNCH, MEGA_KICK, \
	     TOXIC, BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, ICE_BEAM, \
	     BLIZZARD, HYPER_BEAM, COUNTER, SEISMIC_TOSS, SOLARBEAM, \
	     THUNDERBOLT, THUNDER, EARTHQUAKE, DIG, MIMIC, \
	     DOUBLE_TEAM, FIRE_BLAST, REST, THUNDER_WAVE, ROCK_SLIDE, \
	     SUBSTITUTE
	; end

	db BANK(AggronPicFront)
	assert BANK(AggronPicFront) == BANK(AggronPicBack)
