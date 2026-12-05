	db LOW(DEX_DUNSPARCE) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db 100,  70,  70,  45,  65
	;   hp  atk  def  spd  spc

	db NORMAL, NORMAL ; type
	db 190 ; catch rate
	db 145 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/dunsparce.pic", 0, 1 ; sprite dimensions
	dw DunsparcePicFront, DunsparcePicBack

	db RAGE, NO_MOVE, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm STRENGTH, TOXIC, BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, \
	     ICE_BEAM, BLIZZARD, HYPER_BEAM, COUNTER, RAGE, \
	     SOLARBEAM, THUNDERBOLT, THUNDER, EARTHQUAKE, DIG, \
	     MIMIC, DOUBLE_TEAM, BIDE, FIRE_BLAST, DREAM_EATER, \
	     REST, THUNDER_WAVE, ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(DunsparcePicFront)
	assert BANK(DunsparcePicFront) == BANK(DunsparcePicBack)
