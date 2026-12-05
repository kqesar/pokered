	db LOW(DEX_HOUNDOOM) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  75,  90,  50,  95, 110
	;   hp  atk  def  spd  spc

	db DARK, FIRE ; type
	db 45 ; catch rate
	db 175 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/houndoom.pic", 0, 1 ; sprite dimensions
	dw HoundoomPicFront, HoundoomPicBack

	db LEER, EMBER, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_SLOW ; growth rate

	; tm/hm learnset
	tmhm STRENGTH, TOXIC, BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, \
	     HYPER_BEAM, COUNTER, SOLARBEAM, MIMIC, DOUBLE_TEAM, \
	     FIRE_BLAST, SWIFT, DREAM_EATER, REST, SUBSTITUTE
	; end

	db BANK(HoundoomPicFront)
	assert BANK(HoundoomPicFront) == BANK(HoundoomPicBack)
