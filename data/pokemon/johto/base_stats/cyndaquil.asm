	db LOW(DEX_CYNDAQUIL) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  39,  52,  43,  65,  60
	;   hp  atk  def  spd  spc

	db FIRE, FIRE ; type
	db 45 ; catch rate
	db 62 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/cyndaquil.pic", 0, 1 ; sprite dimensions
	dw CyndaquilPicFront, CyndaquilPicBack

	db TACKLE, LEER, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_SLOW ; growth rate

	; tm/hm learnset
	tmhm CUT, TOXIC, BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, \
	     SUBMISSION, DIG, MIMIC, DOUBLE_TEAM, FIRE_BLAST, \
	     SWIFT, REST, SUBSTITUTE
	; end

	db BANK(CyndaquilPicFront)
	assert BANK(CyndaquilPicFront) == BANK(CyndaquilPicBack)
