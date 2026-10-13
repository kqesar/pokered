	db DEX_ESPEON ; pokedex id

	db  65,  65,  60, 110, 130
	;   hp  atk  def  spd  spc

	db PSYCHIC_TYPE, PSYCHIC_TYPE ; type
	db 45 ; catch rate
	db 184 ; base exp

	INCBIN "gfx/pokemon/gsfront/espeon.pic", 0, 1 ; sprite dimensions
	dw EspeonPicFront, EspeonPicBack

	db BITE, CHARM, CONFUSION, DOUBLE_EDGE ; level 1 learnset
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm CUT, FLASH, TOXIC, BODY_SLAM, TAKE_DOWN, \
	     DOUBLE_EDGE, HYPER_BEAM, PAY_DAY, DIG, PSYCHIC_M, \
	     MIMIC, DOUBLE_TEAM, REFLECT, SWIFT, DREAM_EATER, \
	     REST, THUNDER_WAVE, SUBSTITUTE
	; end

	db BANK(EspeonPicFront)
	assert BANK(EspeonPicFront) == BANK(EspeonPicBack)
