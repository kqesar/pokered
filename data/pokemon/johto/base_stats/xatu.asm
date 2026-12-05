	db LOW(DEX_XATU) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  65,  75,  70,  95,  95
	;   hp  atk  def  spd  spc

	db PSYCHIC_TYPE, FLYING ; type
	db 75 ; catch rate
	db 165 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/xatu.pic", 0, 1 ; sprite dimensions
	dw XatuPicFront, XatuPicBack

	db PECK, LEER, NIGHT_SHADE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm FLY, FLASH, TOXIC, DOUBLE_EDGE, HYPER_BEAM, \
	     SOLARBEAM, PSYCHIC_M, TELEPORT, MIMIC, DOUBLE_TEAM, \
	     REFLECT, SWIFT, DREAM_EATER, SKY_ATTACK, REST, \
	     THUNDER_WAVE, SUBSTITUTE
	; end

	db BANK(XatuPicFront)
	assert BANK(XatuPicFront) == BANK(XatuPicBack)
