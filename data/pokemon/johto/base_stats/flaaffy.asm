	db LOW(DEX_FLAAFFY) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  70,  55,  55,  45,  80
	;   hp  atk  def  spd  spc

	db ELECTRIC, ELECTRIC ; type
	db 120 ; catch rate
	db 128 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/flaaffy.pic", 0, 1 ; sprite dimensions
	dw FlaaffyPicFront, FlaaffyPicBack

	db TACKLE, GROWL, THUNDERSHOCK, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_SLOW ; growth rate

	; tm/hm learnset
	tmhm STRENGTH, FLASH, MEGA_PUNCH, MEGA_KICK, TOXIC, \
	     BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, COUNTER, SEISMIC_TOSS, \
	     THUNDERBOLT, THUNDER, DIG, MIMIC, DOUBLE_TEAM, \
	     REFLECT, SWIFT, REST, THUNDER_WAVE, SUBSTITUTE
	; end

	db BANK(FlaaffyPicFront)
	assert BANK(FlaaffyPicFront) == BANK(FlaaffyPicBack)
