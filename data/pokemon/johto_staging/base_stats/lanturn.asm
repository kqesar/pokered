	db DEX_LANTURN ; pokedex id

	db 125,  58,  58,  67,  76
	;   hp  atk  def  spd  spc

	db WATER, ELECTRIC ; type
	db 75 ; catch rate
	db 161 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/lanturn.pic", 0, 1 ; sprite dimensions
	dw LanturnPicFront, LanturnPicBack

	db BUBBLE, THUNDER_WAVE, SUPERSONIC, NO_MOVE ; level 1 learnset
	db GROWTH_SLOW ; growth rate

	; tm/hm learnset
	tmhm SURF, FLASH, TOXIC, TAKE_DOWN, DOUBLE_EDGE, \
	     BUBBLEBEAM, WATER_GUN, ICE_BEAM, BLIZZARD, HYPER_BEAM, \
	     THUNDERBOLT, THUNDER, MIMIC, DOUBLE_TEAM, REST, \
	     THUNDER_WAVE, SUBSTITUTE
	; end

	db BANK(LanturnPicFront)
	assert BANK(LanturnPicFront) == BANK(LanturnPicBack)
