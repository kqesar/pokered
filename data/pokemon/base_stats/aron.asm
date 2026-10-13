	db DEX_ARON ; pokedex id

	db  50,  70, 100,  30,  40
	;   hp  atk  def  spd  spc

	db STEEL, ROCK ; type
	db 180 ; catch rate
	db 66 ; base exp

	INCBIN "gfx/pokemon/gsfront/aron.pic", 0, 1 ; sprite dimensions
	dw AronPicFront, AronPicBack

	db HARDEN, TACKLE, NO_MOVE, NO_MOVE ; level 1 learnset
	db GROWTH_SLOW ; growth rate

	; tm/hm learnset
	tmhm CUT, STRENGTH, TOXIC, BODY_SLAM, TAKE_DOWN, \
	     DOUBLE_EDGE, EARTHQUAKE, DIG, MIMIC, DOUBLE_TEAM, \
	     REST, ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(AronPicFront)
	assert BANK(AronPicFront) == BANK(AronPicBack)
