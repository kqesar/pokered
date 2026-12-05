	db DEX_AZURILL ; pokedex id

	db  50,  20,  40,  20,  20
	;   hp  atk  def  spd  spc

	db NORMAL, FAIRY ; type
	db 150 ; catch rate
	db 38 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/azurill.pic", 0, 1 ; sprite dimensions
	dw AzurillPicFront, AzurillPicBack

	db SPLASH, TAIL_WHIP, WATER_GUN, NO_MOVE ; level 1 learnset
	db GROWTH_FAST ; growth rate

	; tm/hm learnset
	tmhm SURF, TOXIC, BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, \
	     BUBBLEBEAM, WATER_GUN, ICE_BEAM, BLIZZARD, MIMIC, \
	     DOUBLE_TEAM, SWIFT, REST, SUBSTITUTE
	; end

	db BANK(AzurillPicFront)
	assert BANK(AzurillPicFront) == BANK(AzurillPicBack)
