	db LOW(DEX_MANTYKE) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  45,  20,  50,  50,  60
	;   hp  atk  def  spd  spc

	db WATER, FLYING ; type
	db 25 ; catch rate
	db 69 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/mantyke.pic", 0, 1 ; sprite dimensions
	dw MantykePicFront, MantykePicBack

	db TACKLE, WATER_GUN, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_SLOW ; growth rate

	; tm/hm learnset
	tmhm SURF, TOXIC, TAKE_DOWN, DOUBLE_EDGE, BUBBLEBEAM, \
	     WATER_GUN, ICE_BEAM, BLIZZARD, EARTHQUAKE, DOUBLE_TEAM, \
	     SWIFT, REST, ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(MantykePicFront)
	assert BANK(MantykePicFront) == BANK(MantykePicBack)
