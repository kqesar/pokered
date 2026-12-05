	db LOW(DEX_HOUNDOUR) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  45,  60,  30,  65,  80
	;   hp  atk  def  spd  spc

	db DARK, FIRE ; type
	db 120 ; catch rate
	db 66 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/houndour.pic", 0, 1 ; sprite dimensions
	dw HoundourPicFront, HoundourPicBack

	db LEER, EMBER, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_SLOW ; growth rate

	; tm/hm learnset
	tmhm TOXIC, BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, COUNTER, \
	     RAGE, SOLARBEAM, MIMIC, DOUBLE_TEAM, FIRE_BLAST, \
	     SWIFT, DREAM_EATER, REST, SUBSTITUTE
	; end

	db BANK(HoundourPicFront)
	assert BANK(HoundourPicFront) == BANK(HoundourPicBack)
