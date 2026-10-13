	db DEX_SYLVEON ; pokedex id

	db  95,  65,  65,  60, 110
	;   hp  atk  def  spd  spc

	db FAIRY, FAIRY ; type
	db 45 ; catch rate
	db 184 ; base exp

	INCBIN "gfx/pokemon/gsfront/sylveon.pic", 0, 1 ; sprite dimensions
	dw SylveonPicFront, SylveonPicBack

	db BITE, CHARM, DOUBLE_EDGE, GROWL ; level 1 learnset
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm CUT, FLASH, TOXIC, BODY_SLAM, TAKE_DOWN, \
	     DOUBLE_EDGE, HYPER_BEAM, PAY_DAY, DIG, PSYCHIC_M, \
	     MIMIC, DOUBLE_TEAM, REFLECT, SWIFT, REST, \
	     SUBSTITUTE
	; end

	db BANK(SylveonPicFront)
	assert BANK(SylveonPicFront) == BANK(SylveonPicBack)
