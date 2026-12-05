	db LOW(DEX_CHIKORITA) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  45,  49,  65,  45,  49
	;   hp  atk  def  spd  spc

	db GRASS, GRASS ; type
	db 45 ; catch rate
	db 64 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/chikorita.pic", 0, 1 ; sprite dimensions
	dw ChikoritaPicFront, ChikoritaPicBack

	db TACKLE, GROWL, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_SLOW ; growth rate

	; tm/hm learnset
	tmhm CUT, FLASH, SWORDS_DANCE, TOXIC, BODY_SLAM, \
	     TAKE_DOWN, DOUBLE_EDGE, COUNTER, SOLARBEAM, MIMIC, \
	     DOUBLE_TEAM, REFLECT, REST, SUBSTITUTE
	; end

	db BANK(ChikoritaPicFront)
	assert BANK(ChikoritaPicFront) == BANK(ChikoritaPicBack)
