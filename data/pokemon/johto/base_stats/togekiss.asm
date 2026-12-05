	db LOW(DEX_TOGEKISS) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  85,  50,  95,  80, 120
	;   hp  atk  def  spd  spc

	db FAIRY, FLYING ; type
	db 30 ; catch rate
	db 245 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/togekiss.pic", 0, 1 ; sprite dimensions
	dw TogekissPicFront, TogekissPicBack

	db DOUBLE_EDGE, GROWL, METRONOME, POUND ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_FAST ; growth rate

	; tm/hm learnset
	tmhm FLY, FLASH, MEGA_PUNCH, MEGA_KICK, TOXIC, \
	     BODY_SLAM, DOUBLE_EDGE, HYPER_BEAM, SOLARBEAM, PSYCHIC_M, \
	     DOUBLE_TEAM, REFLECT, METRONOME, FIRE_BLAST, SWIFT, \
	     DREAM_EATER, SKY_ATTACK, REST, THUNDER_WAVE, TRI_ATTACK, \
	     SUBSTITUTE
	; end

	db BANK(TogekissPicFront)
	assert BANK(TogekissPicFront) == BANK(TogekissPicBack)
