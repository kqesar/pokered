	db LOW(DEX_URSALUNA) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db 130, 140, 105,  50,  45
	;   hp  atk  def  spd  spc

	db GROUND, NORMAL ; type
	db 75 ; catch rate
	db 255 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/ursaluna.pic", 0, 1 ; sprite dimensions
	dw UrsalunaPicFront, UrsalunaPicBack

	db LEER, LICK, SCRATCH, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm SWORDS_DANCE, BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, HYPER_BEAM, \
	     EARTHQUAKE, DIG, METRONOME, SWIFT, REST, \
	     ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(UrsalunaPicFront)
	assert BANK(UrsalunaPicFront) == BANK(UrsalunaPicBack)
