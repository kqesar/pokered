	db LOW(DEX_REMORAID) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  35,  65,  35,  65,  65
	;   hp  atk  def  spd  spc

	db WATER, WATER ; type
	db 190 ; catch rate
	db 60 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/remoraid.pic", 0, 1 ; sprite dimensions
	dw RemoraidPicFront, RemoraidPicBack

	db WATER_GUN, NO_MOVE, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm SURF, TOXIC, DOUBLE_EDGE, BUBBLEBEAM, WATER_GUN, \
	     ICE_BEAM, BLIZZARD, HYPER_BEAM, PSYCHIC_M, MIMIC, \
	     DOUBLE_TEAM, FIRE_BLAST, SWIFT, REST, THUNDER_WAVE, \
	     SUBSTITUTE
	; end

	db BANK(RemoraidPicFront)
	assert BANK(RemoraidPicFront) == BANK(RemoraidPicBack)
