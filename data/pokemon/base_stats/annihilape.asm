	db DEX_ANNIHILAPE ; pokedex id

	db 110, 115,  80,  90,  50
	;   hp  atk  def  spd  spc

	db FIGHTING, GHOST ; type
	db 45 ; catch rate
	db 255 ; base exp

	INCBIN "gfx/pokemon/gsfront/annihilape.pic", 0, 1 ; sprite dimensions
	dw AnnihilapePicFront, AnnihilapePicBack

	db COUNTER, FOCUS_ENERGY, LEER, SCRATCH ; level 1 learnset
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, HYPER_BEAM, COUNTER, \
	     SEISMIC_TOSS, THUNDERBOLT, THUNDER, EARTHQUAKE, DIG, \
	     METRONOME, SWIFT, REST, ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(AnnihilapePicFront)
	assert BANK(AnnihilapePicFront) == BANK(AnnihilapePicBack)
