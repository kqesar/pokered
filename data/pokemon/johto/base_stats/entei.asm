	db LOW(DEX_ENTEI) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db 115, 115,  85, 100,  90
	;   hp  atk  def  spd  spc

	db FIRE, FIRE ; type
	db 3 ; catch rate
	db 255 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/entei.pic", 0, 1 ; sprite dimensions
	dw EnteiPicFront, EnteiPicBack

	db BITE, LEER, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_SLOW ; growth rate

	; tm/hm learnset
	tmhm CUT, STRENGTH, FLASH, TOXIC, BODY_SLAM, \
	     TAKE_DOWN, DOUBLE_EDGE, HYPER_BEAM, SOLARBEAM, DIG, \
	     MIMIC, DOUBLE_TEAM, REFLECT, FIRE_BLAST, SWIFT, \
	     REST, SUBSTITUTE
	; end

	db BANK(EnteiPicFront)
	assert BANK(EnteiPicFront) == BANK(EnteiPicBack)
