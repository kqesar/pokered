	db LOW(DEX_AZUMARILL) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db 100,  50,  80,  50,  60
	;   hp  atk  def  spd  spc

	db WATER, FAIRY ; type
	db 75 ; catch rate
	db 189 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/azumarill.pic", 0, 1 ; sprite dimensions
	dw AzumarillPicFront, AzumarillPicBack

	db TACKLE, DEFENSE_CURL, TAIL_WHIP, WATER_GUN ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_FAST ; growth rate

	; tm/hm learnset
	tmhm SURF, STRENGTH, MEGA_PUNCH, MEGA_KICK, TOXIC, \
	     BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, BUBBLEBEAM, WATER_GUN, \
	     ICE_BEAM, BLIZZARD, HYPER_BEAM, SEISMIC_TOSS, DIG, \
	     MIMIC, DOUBLE_TEAM, METRONOME, SWIFT, REST, \
	     SUBSTITUTE
	; end

	db BANK(AzumarillPicFront)
	assert BANK(AzumarillPicFront) == BANK(AzumarillPicBack)
