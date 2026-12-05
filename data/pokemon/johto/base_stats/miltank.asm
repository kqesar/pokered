	db LOW(DEX_MILTANK) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  95,  80, 105, 100,  40
	;   hp  atk  def  spd  spc

	db NORMAL, NORMAL ; type
	db 45 ; catch rate
	db 172 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/miltank.pic", 0, 1 ; sprite dimensions
	dw MiltankPicFront, MiltankPicBack

	db TACKLE, NO_MOVE, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_SLOW ; growth rate

	; tm/hm learnset
	tmhm SURF, STRENGTH, MEGA_PUNCH, MEGA_KICK, TOXIC, \
	     BODY_SLAM, DOUBLE_EDGE, ICE_BEAM, BLIZZARD, HYPER_BEAM, \
	     COUNTER, SEISMIC_TOSS, SOLARBEAM, THUNDERBOLT, THUNDER, \
	     EARTHQUAKE, MIMIC, DOUBLE_TEAM, BIDE, METRONOME, \
	     REST, THUNDER_WAVE, ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(MiltankPicFront)
	assert BANK(MiltankPicFront) == BANK(MiltankPicBack)
