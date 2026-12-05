	db DEX_NOCTOWL ; pokedex id

	db 100,  50,  50,  70,  86
	;   hp  atk  def  spd  spc

	db NORMAL, FLYING ; type
	db 90 ; catch rate
	db 158 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/noctowl.pic", 0, 1 ; sprite dimensions
	dw NoctowlPicFront, NoctowlPicBack

	db TACKLE, GROWL, FORESIGHT, PECK ; level 1 learnset ; FORESIGHT is MISSING in GX
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm FLY, FLASH, WHIRLWIND, TOXIC, BODY_SLAM, \
	     TAKE_DOWN, DOUBLE_EDGE, HYPER_BEAM, PSYCHIC_M, MIMIC, \
	     DOUBLE_TEAM, REFLECT, SWIFT, DREAM_EATER, SKY_ATTACK, \
	     REST, SUBSTITUTE
	; end

	db BANK(NoctowlPicFront)
	assert BANK(NoctowlPicFront) == BANK(NoctowlPicBack)
