	db DEX_IGGLYBUFF ; pokedex id

	db  90,  30,  15,  15,  40
	;   hp  atk  def  spd  spc

	db NORMAL, FAIRY ; type
	db 170 ; catch rate
	db 42 ; base exp

	INCBIN "gfx/pokemon/gsfront/igglybuff.pic", 0, 1 ; sprite dimensions
	dw IgglybuffPicFront, IgglybuffPicBack

	db POUND, SING, NO_MOVE, NO_MOVE ; level 1 learnset
	db GROWTH_FAST ; growth rate

	; tm/hm learnset
	tmhm FLASH, MEGA_PUNCH, MEGA_KICK, TOXIC, BODY_SLAM, \
	     TAKE_DOWN, DOUBLE_EDGE, COUNTER, SEISMIC_TOSS, SOLARBEAM, \
	     DIG, PSYCHIC_M, MIMIC, DOUBLE_TEAM, REFLECT, \
	     FIRE_BLAST, SWIFT, DREAM_EATER, REST, THUNDER_WAVE, \
	     SUBSTITUTE
	; end

	db BANK(IgglybuffPicFront)
	assert BANK(IgglybuffPicFront) == BANK(IgglybuffPicBack)
