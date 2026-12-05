	db LOW(DEX_LUGIA) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db 106,  90, 130, 110,  90
	;   hp  atk  def  spd  spc

	db PSYCHIC_TYPE, FLYING ; type
	db 3 ; catch rate
	db 255 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/lugia.pic", 0, 1 ; sprite dimensions
	dw LugiaPicFront, LugiaPicBack

	db NO_MOVE, NO_MOVE, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_SLOW ; growth rate

	; tm/hm learnset
	tmhm FLY, SURF, STRENGTH, FLASH, WHIRLWIND, \
	     TOXIC, BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, ICE_BEAM, \
	     BLIZZARD, HYPER_BEAM, THUNDERBOLT, THUNDER, EARTHQUAKE, \
	     PSYCHIC_M, MIMIC, DOUBLE_TEAM, REFLECT, SWIFT, \
	     DREAM_EATER, SKY_ATTACK, REST, THUNDER_WAVE, SUBSTITUTE
	; end

	db BANK(LugiaPicFront)
	assert BANK(LugiaPicFront) == BANK(LugiaPicBack)
