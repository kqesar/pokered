	db DEX_PORYGON_Z ; pokedex id

	db  85,  80,  70,  90, 135
	;   hp  atk  def  spd  spc

	db NORMAL, NORMAL ; type
	db 30 ; catch rate
	db 241 ; base exp

	INCBIN "gfx/pokemon/gsfront/porygon_z.pic", 0, 1 ; sprite dimensions
	dw PorygonZPicFront, PorygonZPicBack

	db CONVERSION, DEFENSE_CURL, TACKLE, NO_MOVE ; level 1 learnset
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm FLASH, TOXIC, TAKE_DOWN, DOUBLE_EDGE, ICE_BEAM, \
	     BLIZZARD, HYPER_BEAM, SOLARBEAM, THUNDERBOLT, THUNDER, \
	     PSYCHIC_M, DOUBLE_TEAM, SWIFT, DREAM_EATER, REST, \
	     THUNDER_WAVE, TRI_ATTACK, SUBSTITUTE
	; end

	db BANK(PorygonZPicFront)
	assert BANK(PorygonZPicFront) == BANK(PorygonZPicBack)
