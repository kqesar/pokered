	db LOW(DEX_NATU) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  40,  50,  45,  70,  70
	;   hp  atk  def  spd  spc

	db PSYCHIC_TYPE, FLYING ; type
	db 190 ; catch rate
	db 64 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/natu.pic", 0, 1 ; sprite dimensions
	dw NatuPicFront, NatuPicBack

	db PECK, LEER, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm FLASH, TOXIC, DOUBLE_EDGE, SOLARBEAM, PSYCHIC_M, \
	     TELEPORT, MIMIC, DOUBLE_TEAM, REFLECT, SWIFT, \
	     DREAM_EATER, SKY_ATTACK, REST, THUNDER_WAVE, SUBSTITUTE
	; end

	db BANK(NatuPicFront)
	assert BANK(NatuPicFront) == BANK(NatuPicBack)
