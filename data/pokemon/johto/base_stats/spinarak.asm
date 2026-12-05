	db LOW(DEX_SPINARAK) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  40,  60,  40,  30,  40
	;   hp  atk  def  spd  spc

	db BUG, POISON ; type
	db 255 ; catch rate
	db 50 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/spinarak.pic", 0, 1 ; sprite dimensions
	dw SpinarakPicFront, SpinarakPicBack

	db POISON_STING, STRING_SHOT, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_FAST ; growth rate

	; tm/hm learnset
	tmhm FLASH, TOXIC, BODY_SLAM, DOUBLE_EDGE, SOLARBEAM, \
	     DIG, PSYCHIC_M, MIMIC, DOUBLE_TEAM, REST, \
	     SUBSTITUTE
	; end

	db BANK(SpinarakPicFront)
	assert BANK(SpinarakPicFront) == BANK(SpinarakPicBack)
