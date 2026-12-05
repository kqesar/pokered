	db DEX_AIPOM ; pokedex id

	db  55,  70,  55,  85,  40
	;   hp  atk  def  spd  spc

	db NORMAL, NORMAL ; type
	db 45 ; catch rate
	db 72 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/aipom.pic", 0, 1 ; sprite dimensions
	dw AipomPicFront, AipomPicBack

	db SCRATCH, TAIL_WHIP, NO_MOVE, NO_MOVE ; level 1 learnset
	db GROWTH_FAST ; growth rate

	; tm/hm learnset
	tmhm CUT, STRENGTH, MEGA_PUNCH, MEGA_KICK, TOXIC, \
	     BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, COUNTER, SEISMIC_TOSS, \
	     SOLARBEAM, THUNDERBOLT, THUNDER, DIG, MIMIC, \
	     DOUBLE_TEAM, METRONOME, SWIFT, DREAM_EATER, REST, \
	     THUNDER_WAVE, SUBSTITUTE
	; end

	db BANK(AipomPicFront)
	assert BANK(AipomPicFront) == BANK(AipomPicBack)
