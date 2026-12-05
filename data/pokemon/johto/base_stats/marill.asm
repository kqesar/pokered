	db LOW(DEX_MARILL) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  70,  20,  50,  40,  20
	;   hp  atk  def  spd  spc

	db WATER, FAIRY ; type
	db 190 ; catch rate
	db 88 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/marill.pic", 0, 1 ; sprite dimensions
	dw MarillPicFront, MarillPicBack

	db TACKLE, NO_MOVE, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_FAST ; growth rate

	; tm/hm learnset
	tmhm SURF, STRENGTH, MEGA_PUNCH, MEGA_KICK, TOXIC, \
	     BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, BUBBLEBEAM, WATER_GUN, \
	     ICE_BEAM, BLIZZARD, SEISMIC_TOSS, DIG, MIMIC, \
	     DOUBLE_TEAM, METRONOME, SWIFT, REST, SUBSTITUTE
	; end

	db BANK(MarillPicFront)
	assert BANK(MarillPicFront) == BANK(MarillPicBack)
