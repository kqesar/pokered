	db DEX_MUNCHLAX ; pokedex id

	db 135,  85,  40,   5,  40
	;   hp  atk  def  spd  spc

	db NORMAL, NORMAL ; type
	db 50 ; catch rate
	db 78 ; base exp

	INCBIN "gfx/pokemon/gsfront/munchlax.pic", 0, 1 ; sprite dimensions
	dw MunchlaxPicFront, MunchlaxPicBack

	db LICK, TACKLE, NO_MOVE, NO_MOVE ; level 1 learnset
	db GROWTH_SLOW ; growth rate

	; tm/hm learnset
	tmhm SURF, STRENGTH, MEGA_PUNCH, WHIRLWIND, MEGA_KICK, \
	     TOXIC, BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, ICE_BEAM, \
	     BLIZZARD, PAY_DAY, COUNTER, SOLARBEAM, THUNDERBOLT, \
	     THUNDER, EARTHQUAKE, FISSURE, DIG, PSYCHIC_M, \
	     DOUBLE_TEAM, METRONOME, SELFDESTRUCT, FIRE_BLAST, REST, \
	     ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(MunchlaxPicFront)
	assert BANK(MunchlaxPicFront) == BANK(MunchlaxPicBack)
