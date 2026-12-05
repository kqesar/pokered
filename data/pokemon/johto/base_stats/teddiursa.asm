	db LOW(DEX_TEDDIURSA) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  60,  80,  50,  40,  50
	;   hp  atk  def  spd  spc

	db NORMAL, NORMAL ; type
	db 120 ; catch rate
	db 66 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/teddiursa.pic", 0, 1 ; sprite dimensions
	dw TeddiursaPicFront, TeddiursaPicBack

	db SCRATCH, LEER, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm CUT, STRENGTH, MEGA_PUNCH, SWORDS_DANCE, MEGA_KICK, \
	     TOXIC, BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, COUNTER, \
	     SEISMIC_TOSS, EARTHQUAKE, DIG, MIMIC, DOUBLE_TEAM, \
	     METRONOME, SWIFT, REST, ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(TeddiursaPicFront)
	assert BANK(TeddiursaPicFront) == BANK(TeddiursaPicBack)
