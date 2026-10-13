	db DEX_LAIRON ; pokedex id

	db  60,  90, 140,  40,  50
	;   hp  atk  def  spd  spc

	db STEEL, ROCK ; type
	db 90 ; catch rate
	db 151 ; base exp

	INCBIN "gfx/pokemon/gsfront/lairon.pic", 0, 1 ; sprite dimensions
	dw LaironPicFront, LaironPicBack

	db HARDEN, METAL_CLAW, TACKLE, NO_MOVE ; level 1 learnset
	db GROWTH_SLOW ; growth rate

	; tm/hm learnset
	tmhm CUT, STRENGTH, TOXIC, BODY_SLAM, TAKE_DOWN, \
	     DOUBLE_EDGE, EARTHQUAKE, DIG, MIMIC, DOUBLE_TEAM, \
	     REST, ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(LaironPicFront)
	assert BANK(LaironPicFront) == BANK(LaironPicBack)
