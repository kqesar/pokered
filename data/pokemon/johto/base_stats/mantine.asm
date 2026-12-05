	db LOW(DEX_MANTINE) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  85,  40,  70,  70,  80
	;   hp  atk  def  spd  spc

	db WATER, FLYING ; type
	db 25 ; catch rate
	db 170 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/mantine.pic", 0, 1 ; sprite dimensions
	dw MantinePicFront, MantinePicBack

	db TACKLE, BUBBLE, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_SLOW ; growth rate

	; tm/hm learnset
	tmhm SURF, TOXIC, BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, \
	     BUBBLEBEAM, WATER_GUN, ICE_BEAM, BLIZZARD, HYPER_BEAM, \
	     EARTHQUAKE, MIMIC, DOUBLE_TEAM, SWIFT, REST, \
	     ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(MantinePicFront)
	assert BANK(MantinePicFront) == BANK(MantinePicBack)
