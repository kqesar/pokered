	db DEX_UMBREON ; pokedex id

	db  95,  65, 110,  65,  60
	;   hp  atk  def  spd  spc

	db DARK, DARK ; type
	db 45 ; catch rate
	db 184 ; base exp

	INCBIN "gfx/pokemon/gsfront/umbreon.pic", 0, 1 ; sprite dimensions
	dw UmbreonPicFront, UmbreonPicBack

	db BITE, CHARM, DOUBLE_EDGE, GROWL ; level 1 learnset
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm CUT, FLASH, TOXIC, BODY_SLAM, TAKE_DOWN, \
	     DOUBLE_EDGE, HYPER_BEAM, PAY_DAY, DIG, PSYCHIC_M, \
	     MIMIC, DOUBLE_TEAM, REFLECT, SWIFT, DREAM_EATER, \
	     REST, THUNDER_WAVE, SUBSTITUTE
	; end

	db BANK(UmbreonPicFront)
	assert BANK(UmbreonPicFront) == BANK(UmbreonPicBack)
