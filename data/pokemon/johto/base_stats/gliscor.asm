	db LOW(DEX_GLISCOR) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  75,  95, 125,  95,  45
	;   hp  atk  def  spd  spc

	db GROUND, FLYING ; type
	db 30 ; catch rate
	db 179 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/gliscor.pic", 0, 1 ; sprite dimensions
	dw GliscorPicFront, GliscorPicBack

	db HARDEN, SAND_ATTACK, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_SLOW ; growth rate

	; tm/hm learnset
	tmhm CUT, STRENGTH, SWORDS_DANCE, TOXIC, TAKE_DOWN, \
	     DOUBLE_EDGE, HYPER_BEAM, COUNTER, EARTHQUAKE, DIG, \
	     DOUBLE_TEAM, SWIFT, SKY_ATTACK, REST, ROCK_SLIDE, \
	     SUBSTITUTE
	; end

	db BANK(GliscorPicFront)
	assert BANK(GliscorPicFront) == BANK(GliscorPicBack)
