	db LOW(DEX_CORSOLA) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  65,  55,  95,  35,  65
	;   hp  atk  def  spd  spc

	db WATER, ROCK ; type
	db 60 ; catch rate
	db 144 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/corsola.pic", 0, 1 ; sprite dimensions
	dw CorsolaPicFront, CorsolaPicBack

	db TACKLE, NO_MOVE, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_FAST ; growth rate

	; tm/hm learnset
	tmhm SURF, STRENGTH, TOXIC, BODY_SLAM, DOUBLE_EDGE, \
	     BUBBLEBEAM, WATER_GUN, ICE_BEAM, BLIZZARD, EARTHQUAKE, \
	     DIG, PSYCHIC_M, MIMIC, DOUBLE_TEAM, REFLECT, \
	     BIDE, SELFDESTRUCT, REST, EXPLOSION, ROCK_SLIDE, \
	     SUBSTITUTE
	; end

	db BANK(CorsolaPicFront)
	assert BANK(CorsolaPicFront) == BANK(CorsolaPicBack)
