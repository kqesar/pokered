	db LOW(DEX_QUILAVA) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  58,  64,  58,  80,  80
	;   hp  atk  def  spd  spc

	db FIRE, FIRE ; type
	db 45 ; catch rate
	db 142 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/quilava.pic", 0, 1 ; sprite dimensions
	dw QuilavaPicFront, QuilavaPicBack

	db TACKLE, LEER, SMOKESCREEN, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_SLOW ; growth rate

	; tm/hm learnset
	tmhm CUT, STRENGTH, TOXIC, BODY_SLAM, TAKE_DOWN, \
	     DOUBLE_EDGE, DIG, MIMIC, DOUBLE_TEAM, FIRE_BLAST, \
	     SWIFT, REST, SUBSTITUTE
	; end

	db BANK(QuilavaPicFront)
	assert BANK(QuilavaPicFront) == BANK(QuilavaPicBack)
