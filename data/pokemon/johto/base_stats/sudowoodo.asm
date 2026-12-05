	db LOW(DEX_SUDOWOODO) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  70, 100, 115,  30,  30
	;   hp  atk  def  spd  spc

	db ROCK, ROCK ; type
	db 65 ; catch rate
	db 144 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/sudowoodo.pic", 0, 1 ; sprite dimensions
	dw SudowoodoPicFront, SudowoodoPicBack

	db ROCK_THROW, MIMIC, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm STRENGTH, MEGA_PUNCH, MEGA_KICK, TOXIC, BODY_SLAM, \
	     TAKE_DOWN, DOUBLE_EDGE, HYPER_BEAM, COUNTER, SEISMIC_TOSS, \
	     EARTHQUAKE, DIG, MIMIC, DOUBLE_TEAM, SELFDESTRUCT, \
	     REST, EXPLOSION, ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(SudowoodoPicFront)
	assert BANK(SudowoodoPicFront) == BANK(SudowoodoPicBack)
