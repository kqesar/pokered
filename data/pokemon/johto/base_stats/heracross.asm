	db LOW(DEX_HERACROSS) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  80, 125,  75,  85,  40
	;   hp  atk  def  spd  spc

	db BUG, FIGHTING ; type
	db 45 ; catch rate
	db 175 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/heracross.pic", 0, 1 ; sprite dimensions
	dw HeracrossPicFront, HeracrossPicBack

	db TACKLE, LEER, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_SLOW ; growth rate

	; tm/hm learnset
	tmhm CUT, STRENGTH, SWORDS_DANCE, TOXIC, BODY_SLAM, \
	     TAKE_DOWN, DOUBLE_EDGE, HYPER_BEAM, COUNTER, SEISMIC_TOSS, \
	     EARTHQUAKE, DIG, MIMIC, DOUBLE_TEAM, BIDE, \
	     REST, ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(HeracrossPicFront)
	assert BANK(HeracrossPicFront) == BANK(HeracrossPicBack)
