	db LOW(DEX_FERALIGATR) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  85, 105, 100,  78,  79
	;   hp  atk  def  spd  spc

	db WATER, WATER ; type
	db 45 ; catch rate
	db 239 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/feraligatr.pic", 0, 1 ; sprite dimensions
	dw FeraligatrPicFront, FeraligatrPicBack

	db SCRATCH, LEER, RAGE, WATER_GUN ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_SLOW ; growth rate

	; tm/hm learnset
	tmhm CUT, SURF, STRENGTH, MEGA_PUNCH, SWORDS_DANCE, \
	     MEGA_KICK, TOXIC, BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, \
	     WATER_GUN, ICE_BEAM, BLIZZARD, HYPER_BEAM, COUNTER, \
	     SEISMIC_TOSS, RAGE, EARTHQUAKE, DIG, MIMIC, \
	     DOUBLE_TEAM, REST, ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(FeraligatrPicFront)
	assert BANK(FeraligatrPicFront) == BANK(FeraligatrPicBack)
