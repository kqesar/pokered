	db LOW(DEX_URSARING) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  90, 130,  75,  55,  75
	;   hp  atk  def  spd  spc

	db NORMAL, NORMAL ; type
	db 60 ; catch rate
	db 175 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/ursaring.pic", 0, 1 ; sprite dimensions
	dw UrsaringPicFront, UrsaringPicBack

	db SCRATCH, LEER, LICK, FURY_SWIPES ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm CUT, STRENGTH, MEGA_PUNCH, SWORDS_DANCE, MEGA_KICK, \
	     TOXIC, BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, HYPER_BEAM, \
	     COUNTER, SEISMIC_TOSS, EARTHQUAKE, DIG, MIMIC, \
	     DOUBLE_TEAM, METRONOME, SWIFT, REST, ROCK_SLIDE, \
	     SUBSTITUTE
	; end

	db BANK(UrsaringPicFront)
	assert BANK(UrsaringPicFront) == BANK(UrsaringPicBack)
