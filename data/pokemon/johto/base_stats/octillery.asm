	db LOW(DEX_OCTILLERY) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  75, 105,  75,  45, 105
	;   hp  atk  def  spd  spc

	db WATER, WATER ; type
	db 75 ; catch rate
	db 168 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/octillery.pic", 0, 1 ; sprite dimensions
	dw OctilleryPicFront, OctilleryPicBack

	db WATER_GUN, NO_MOVE, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm SURF, TOXIC, DOUBLE_EDGE, BUBBLEBEAM, WATER_GUN, \
	     ICE_BEAM, BLIZZARD, HYPER_BEAM, SEISMIC_TOSS, PSYCHIC_M, \
	     MIMIC, DOUBLE_TEAM, FIRE_BLAST, SWIFT, REST, \
	     THUNDER_WAVE, SUBSTITUTE
	; end

	db BANK(OctilleryPicFront)
	assert BANK(OctilleryPicFront) == BANK(OctilleryPicBack)
