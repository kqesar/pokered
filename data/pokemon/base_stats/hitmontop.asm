	db DEX_HITMONTOP ; pokedex id

	db  50,  95,  95,  70,  35
	;   hp  atk  def  spd  spc

	db FIGHTING, FIGHTING ; type
	db 45 ; catch rate
	db 159 ; base exp

	INCBIN "gfx/pokemon/gsfront/hitmontop.pic", 0, 1 ; sprite dimensions
	dw HitmontopPicFront, HitmontopPicBack

	db FOCUS_ENERGY, TACKLE, NO_MOVE, NO_MOVE ; level 1 learnset
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm STRENGTH, MEGA_PUNCH, MEGA_KICK, TOXIC, BODY_SLAM, \
	     TAKE_DOWN, DOUBLE_EDGE, COUNTER, SEISMIC_TOSS, EARTHQUAKE, \
	     DIG, MIMIC, DOUBLE_TEAM, SWIFT, REST, \
	     ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(HitmontopPicFront)
	assert BANK(HitmontopPicFront) == BANK(HitmontopPicBack)
