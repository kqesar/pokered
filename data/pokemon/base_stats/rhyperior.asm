	db DEX_RHYPERIOR ; pokedex id

	db 115, 140, 130,  40,  55
	;   hp  atk  def  spd  spc

	db GROUND, ROCK ; type
	db 30 ; catch rate
	db 241 ; base exp

	INCBIN "gfx/pokemon/gsfront/rhyperior.pic", 0, 1 ; sprite dimensions
	dw RhyperiorPicFront, RhyperiorPicBack

	db TACKLE, TAIL_WHIP, NO_MOVE, NO_MOVE ; level 1 learnset
	db GROWTH_SLOW ; growth rate

	; tm/hm learnset
	tmhm CUT, SURF, STRENGTH, MEGA_PUNCH, SWORDS_DANCE, \
	     MEGA_KICK, TOXIC, HORN_DRILL, BODY_SLAM, TAKE_DOWN, \
	     DOUBLE_EDGE, ICE_BEAM, BLIZZARD, HYPER_BEAM, PAY_DAY, \
	     COUNTER, THUNDERBOLT, THUNDER, EARTHQUAKE, DIG, \
	     DOUBLE_TEAM, FIRE_BLAST, REST, ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(RhyperiorPicFront)
	assert BANK(RhyperiorPicFront) == BANK(RhyperiorPicBack)
