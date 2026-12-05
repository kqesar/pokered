	db LOW(DEX_SNEASEL) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  55,  95,  55, 115,  35
	;   hp  atk  def  spd  spc

	db DARK, ICE ; type
	db 60 ; catch rate
	db 86 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/sneasel.pic", 0, 1 ; sprite dimensions
	dw SneaselPicFront, SneaselPicBack

	db SCRATCH, LEER, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_SLOW ; growth rate

	; tm/hm learnset
	tmhm CUT, SURF, STRENGTH, MEGA_PUNCH, SWORDS_DANCE, \
	     MEGA_KICK, TOXIC, TAKE_DOWN, DOUBLE_EDGE, ICE_BEAM, \
	     BLIZZARD, COUNTER, DIG, MIMIC, DOUBLE_TEAM, \
	     REFLECT, SWIFT, DREAM_EATER, REST, SUBSTITUTE
	; end

	db BANK(SneaselPicFront)
	assert BANK(SneaselPicFront) == BANK(SneaselPicBack)
