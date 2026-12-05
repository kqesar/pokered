	db LOW(DEX_TOTODILE) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  50,  65,  64,  43,  44
	;   hp  atk  def  spd  spc

	db WATER, WATER ; type
	db 45 ; catch rate
	db 63 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/totodile.pic", 0, 1 ; sprite dimensions
	dw TotodilePicFront, TotodilePicBack

	db SCRATCH, LEER, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_SLOW ; growth rate

	; tm/hm learnset
	tmhm CUT, SURF, MEGA_PUNCH, RAZOR_WIND, SWORDS_DANCE, \
	     MEGA_KICK, TOXIC, BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, \
	     WATER_GUN, ICE_BEAM, BLIZZARD, COUNTER, SEISMIC_TOSS, \
	     RAGE, DIG, MIMIC, DOUBLE_TEAM, REST, \
	     ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(TotodilePicFront)
	assert BANK(TotodilePicFront) == BANK(TotodilePicBack)
