	db LOW(DEX_TOGETIC) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  55,  40,  85,  40,  80
	;   hp  atk  def  spd  spc

	db FAIRY, FLYING ; type
	db 75 ; catch rate
	db 142 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/togetic.pic", 0, 1 ; sprite dimensions
	dw TogeticPicFront, TogeticPicBack

	db GROWL, CHARM, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_FAST ; growth rate

	; tm/hm learnset
	tmhm FLY, FLASH, MEGA_PUNCH, MEGA_KICK, TOXIC, \
	     BODY_SLAM, DOUBLE_EDGE, HYPER_BEAM, COUNTER, SEISMIC_TOSS, \
	     SOLARBEAM, PSYCHIC_M, MIMIC, DOUBLE_TEAM, REFLECT, \
	     METRONOME, FIRE_BLAST, SWIFT, SOFTBOILED, DREAM_EATER, \
	     SKY_ATTACK, REST, THUNDER_WAVE, TRI_ATTACK, SUBSTITUTE
	; end

	db BANK(TogeticPicFront)
	assert BANK(TogeticPicFront) == BANK(TogeticPicBack)
