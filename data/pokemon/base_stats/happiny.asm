	db DEX_HAPPINY ; pokedex id

	db 100,   5,   5,  30,  15
	;   hp  atk  def  spd  spc

	db NORMAL, NORMAL ; type
	db 130 ; catch rate
	db 110 ; base exp

	INCBIN "gfx/pokemon/gsfront/happiny.pic", 0, 1 ; sprite dimensions
	dw HappinyPicFront, HappinyPicBack

	db POUND, NO_MOVE, NO_MOVE, NO_MOVE ; level 1 learnset
	db GROWTH_FAST ; growth rate

	; tm/hm learnset
	tmhm FLASH, TOXIC, TAKE_DOWN, DOUBLE_EDGE, COUNTER, \
	     SEISMIC_TOSS, SOLARBEAM, PSYCHIC_M, DOUBLE_TEAM, METRONOME, \
	     FIRE_BLAST, SOFTBOILED, DREAM_EATER, REST, THUNDER_WAVE, \
	     SUBSTITUTE
	; end

	db BANK(HappinyPicFront)
	assert BANK(HappinyPicFront) == BANK(HappinyPicBack)
