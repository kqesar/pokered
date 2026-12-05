	db LOW(DEX_TOGEPI) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  35,  20,  65,  20,  40
	;   hp  atk  def  spd  spc

	db FAIRY, FAIRY ; type
	db 190 ; catch rate
	db 49 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/togepi.pic", 0, 1 ; sprite dimensions
	dw TogepiPicFront, TogepiPicBack

	db GROWL, CHARM, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_FAST ; growth rate

	; tm/hm learnset
	tmhm FLASH, MEGA_PUNCH, MEGA_KICK, TOXIC, BODY_SLAM, \
	     DOUBLE_EDGE, COUNTER, SEISMIC_TOSS, SOLARBEAM, PSYCHIC_M, \
	     MIMIC, DOUBLE_TEAM, REFLECT, METRONOME, FIRE_BLAST, \
	     SWIFT, SOFTBOILED, DREAM_EATER, REST, THUNDER_WAVE, \
	     TRI_ATTACK, SUBSTITUTE
	; end

	db BANK(TogepiPicFront)
	assert BANK(TogepiPicFront) == BANK(TogepiPicBack)
