	db DEX_NATU ; pokedex id

	db  40,  50,  45,  70,  70
	;   hp  atk  def  spd  spc

	db PSYCHIC_TYPE, FLYING ; type
	db 190 ; catch rate
	db 64 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/natu.pic", 0, 1 ; sprite dimensions
	dw NatuPicFront, NatuPicBack

	db PECK, LEER, NO_MOVE, NO_MOVE ; level 1 learnset
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm FLASH, TOXIC, DOUBLE_EDGE, SOLARBEAM, PSYCHIC_M, \
	     TELEPORT, MIMIC, DOUBLE_TEAM, REFLECT, SWIFT, \
	     DREAM_EATER, SKY_ATTACK, REST, THUNDER_WAVE, SUBSTITUTE
	; end

	db BANK(NatuPicFront)
	assert BANK(NatuPicFront) == BANK(NatuPicBack)
