	db LOW(DEX_TYPHLOSION) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  78,  84,  78, 100, 109
	;   hp  atk  def  spd  spc

	db FIRE, FIRE ; type
	db 45 ; catch rate
	db 240 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/typhlosion.pic", 0, 1 ; sprite dimensions
	dw TyphlosionPicFront, TyphlosionPicBack

	db TACKLE, LEER, SMOKESCREEN, EMBER ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_SLOW ; growth rate

	; tm/hm learnset
	tmhm CUT, STRENGTH, MEGA_PUNCH, MEGA_KICK, TOXIC, \
	     BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, HYPER_BEAM, COUNTER, \
	     SEISMIC_TOSS, SOLARBEAM, EARTHQUAKE, DIG, MIMIC, \
	     DOUBLE_TEAM, FIRE_BLAST, SWIFT, REST, ROCK_SLIDE, \
	     SUBSTITUTE
	; end

	db BANK(TyphlosionPicFront)
	assert BANK(TyphlosionPicFront) == BANK(TyphlosionPicBack)
