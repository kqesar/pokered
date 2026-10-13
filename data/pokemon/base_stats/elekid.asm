	db DEX_ELEKID ; pokedex id

	db  45,  63,  37,  95,  65
	;   hp  atk  def  spd  spc

	db ELECTRIC, ELECTRIC ; type
	db 45 ; catch rate
	db 72 ; base exp

	INCBIN "gfx/pokemon/gsfront/elekid.pic", 0, 1 ; sprite dimensions
	dw ElekidPicFront, ElekidPicBack

	db LEER, QUICK_ATTACK, NO_MOVE, NO_MOVE ; level 1 learnset
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm FLASH, MEGA_PUNCH, MEGA_KICK, TOXIC, BODY_SLAM, \
	     TAKE_DOWN, DOUBLE_EDGE, COUNTER, SEISMIC_TOSS, THUNDERBOLT, \
	     THUNDER, PSYCHIC_M, MIMIC, DOUBLE_TEAM, SWIFT, \
	     REST, THUNDER_WAVE, SUBSTITUTE
	; end

	db BANK(ElekidPicFront)
	assert BANK(ElekidPicFront) == BANK(ElekidPicBack)
