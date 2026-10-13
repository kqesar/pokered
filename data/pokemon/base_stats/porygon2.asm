	db DEX_PORYGON2 ; pokedex id

	db  85,  80,  90,  60, 105
	;   hp  atk  def  spd  spc

	db NORMAL, NORMAL ; type
	db 45 ; catch rate
	db 180 ; base exp

	INCBIN "gfx/pokemon/gsfront/porygon2.pic", 0, 1 ; sprite dimensions
	dw Porygon2PicFront, Porygon2PicBack

	db CONVERSION, DEFENSE_CURL, TACKLE, NO_MOVE ; level 1 learnset
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm FLASH, TOXIC, TAKE_DOWN, DOUBLE_EDGE, ICE_BEAM, \
	     BLIZZARD, HYPER_BEAM, SOLARBEAM, THUNDERBOLT, THUNDER, \
	     PSYCHIC_M, MIMIC, DOUBLE_TEAM, SWIFT, DREAM_EATER, \
	     REST, THUNDER_WAVE, TRI_ATTACK, SUBSTITUTE
	; end

	db BANK(Porygon2PicFront)
	assert BANK(Porygon2PicFront) == BANK(Porygon2PicBack)
