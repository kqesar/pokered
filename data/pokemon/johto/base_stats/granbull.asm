	db LOW(DEX_GRANBULL) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  90, 120,  75,  45,  60
	;   hp  atk  def  spd  spc

	db FAIRY, FAIRY ; type
	db 75 ; catch rate
	db 158 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/granbull.pic", 0, 1 ; sprite dimensions
	dw GranbullPicFront, GranbullPicBack

	db TACKLE, NO_MOVE, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_FAST ; growth rate

	; tm/hm learnset
	tmhm STRENGTH, MEGA_PUNCH, MEGA_KICK, TOXIC, BODY_SLAM, \
	     TAKE_DOWN, DOUBLE_EDGE, HYPER_BEAM, COUNTER, SEISMIC_TOSS, \
	     RAGE, SOLARBEAM, THUNDERBOLT, THUNDER, EARTHQUAKE, \
	     DIG, MIMIC, DOUBLE_TEAM, REFLECT, METRONOME, \
	     FIRE_BLAST, REST, THUNDER_WAVE, ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(GranbullPicFront)
	assert BANK(GranbullPicFront) == BANK(GranbullPicBack)
