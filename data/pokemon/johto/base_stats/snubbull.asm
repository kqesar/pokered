	db LOW(DEX_SNUBBULL) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  60,  80,  50,  30,  40
	;   hp  atk  def  spd  spc

	db FAIRY, FAIRY ; type
	db 190 ; catch rate
	db 60 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/snubbull.pic", 0, 1 ; sprite dimensions
	dw SnubbullPicFront, SnubbullPicBack

	db TACKLE, NO_MOVE, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_FAST ; growth rate

	; tm/hm learnset
	tmhm STRENGTH, MEGA_PUNCH, MEGA_KICK, TOXIC, BODY_SLAM, \
	     TAKE_DOWN, DOUBLE_EDGE, COUNTER, SEISMIC_TOSS, RAGE, \
	     SOLARBEAM, THUNDERBOLT, THUNDER, EARTHQUAKE, DIG, \
	     MIMIC, DOUBLE_TEAM, REFLECT, METRONOME, FIRE_BLAST, \
	     REST, THUNDER_WAVE, SUBSTITUTE
	; end

	db BANK(SnubbullPicFront)
	assert BANK(SnubbullPicFront) == BANK(SnubbullPicBack)
