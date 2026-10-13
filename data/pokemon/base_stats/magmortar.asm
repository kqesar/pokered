	db DEX_MAGMORTAR ; pokedex id

	db  75,  95,  67,  83, 125
	;   hp  atk  def  spd  spc

	db FIRE, FIRE ; type
	db 30 ; catch rate
	db 243 ; base exp

	INCBIN "gfx/pokemon/gsfront/magmortar.pic", 0, 1 ; sprite dimensions
	dw MagmortarPicFront, MagmortarPicBack

	db EMBER, LEER, SMOG, SMOKESCREEN ; level 1 learnset
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm STRENGTH, MEGA_PUNCH, MEGA_KICK, TOXIC, BODY_SLAM, \
	     TAKE_DOWN, DOUBLE_EDGE, HYPER_BEAM, SOLARBEAM, THUNDERBOLT, \
	     EARTHQUAKE, PSYCHIC_M, DOUBLE_TEAM, METRONOME, FIRE_BLAST, \
	     REST, ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(MagmortarPicFront)
	assert BANK(MagmortarPicFront) == BANK(MagmortarPicBack)
