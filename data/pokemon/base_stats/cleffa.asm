	db DEX_CLEFFA ; pokedex id

	db  50,  25,  28,  15,  45
	;   hp  atk  def  spd  spc

	db FAIRY, FAIRY ; type
	db 150 ; catch rate
	db 44 ; base exp

	INCBIN "gfx/pokemon/gsfront/cleffa.pic", 0, 1 ; sprite dimensions
	dw CleffaPicFront, CleffaPicBack

	db POUND, SPLASH, NO_MOVE, NO_MOVE ; level 1 learnset
	db GROWTH_FAST ; growth rate

	; tm/hm learnset
	tmhm FLASH, MEGA_PUNCH, MEGA_KICK, TOXIC, BODY_SLAM, \
	     DOUBLE_EDGE, COUNTER, SEISMIC_TOSS, SOLARBEAM, DIG, \
	     PSYCHIC_M, MIMIC, DOUBLE_TEAM, REFLECT, METRONOME, \
	     FIRE_BLAST, SWIFT, SOFTBOILED, DREAM_EATER, REST, \
	     THUNDER_WAVE, SUBSTITUTE
	; end

	db BANK(CleffaPicFront)
	assert BANK(CleffaPicFront) == BANK(CleffaPicBack)
