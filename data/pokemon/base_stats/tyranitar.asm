	db DEX_TYRANITAR ; pokedex id

	db 100, 134, 110,  61,  95
	;   hp  atk  def  spd  spc

	db ROCK, DARK ; type
	db 45 ; catch rate
	db 255 ; base exp

	INCBIN "gfx/pokemon/gsfront/tyranitar.pic", 0, 1 ; sprite dimensions
	dw TyranitarPicFront, TyranitarPicBack

	db DARK_PULSE, LEER, ROCK_THROW, TACKLE ; level 1 learnset
	db GROWTH_SLOW ; growth rate

	; tm/hm learnset
	tmhm CUT, SURF, STRENGTH, MEGA_PUNCH, MEGA_KICK, \
	     TOXIC, BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, ICE_BEAM, \
	     BLIZZARD, HYPER_BEAM, COUNTER, SEISMIC_TOSS, THUNDERBOLT, \
	     THUNDER, EARTHQUAKE, DIG, MIMIC, DOUBLE_TEAM, \
	     FIRE_BLAST, REST, THUNDER_WAVE, ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(TyranitarPicFront)
	assert BANK(TyranitarPicFront) == BANK(TyranitarPicBack)
