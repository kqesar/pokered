	db LOW(DEX_GLIGAR) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  65,  75, 105,  85,  35
	;   hp  atk  def  spd  spc

	db GROUND, FLYING ; type
	db 60 ; catch rate
	db 86 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/gligar.pic", 0, 1 ; sprite dimensions
	dw GligarPicFront, GligarPicBack

	db POISON_STING, NO_MOVE, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_SLOW ; growth rate

	; tm/hm learnset
	tmhm CUT, STRENGTH, RAZOR_WIND, SWORDS_DANCE, TOXIC, \
	     TAKE_DOWN, DOUBLE_EDGE, COUNTER, EARTHQUAKE, DIG, \
	     MIMIC, DOUBLE_TEAM, SWIFT, DREAM_EATER, REST, \
	     ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(GligarPicFront)
	assert BANK(GligarPicFront) == BANK(GligarPicBack)
