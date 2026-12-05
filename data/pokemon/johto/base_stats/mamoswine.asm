	db LOW(DEX_MAMOSWINE) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db 110, 130,  80,  80,  70
	;   hp  atk  def  spd  spc

	db ICE, GROUND ; type
	db 50 ; catch rate
	db 239 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/mamoswine.pic", 0, 1 ; sprite dimensions
	dw MamoswinePicFront, MamoswinePicBack

	db TACKLE, NO_MOVE, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_SLOW ; growth rate

	; tm/hm learnset
	tmhm STRENGTH, TOXIC, BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, \
	     ICE_BEAM, BLIZZARD, HYPER_BEAM, EARTHQUAKE, FISSURE, \
	     DIG, DOUBLE_TEAM, REFLECT, REST, ROCK_SLIDE, \
	     SUBSTITUTE
	; end

	db BANK(MamoswinePicFront)
	assert BANK(MamoswinePicFront) == BANK(MamoswinePicBack)
