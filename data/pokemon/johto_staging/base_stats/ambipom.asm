	db DEX_AMBIPOM ; pokedex id

	db  75, 100,  66, 115,  60
	;   hp  atk  def  spd  spc

	db NORMAL, NORMAL ; type
	db 45 ; catch rate
	db 169 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/ambipom.pic", 0, 1 ; sprite dimensions
	dw AmbipomPicFront, AmbipomPicBack

	db SAND_ATTACK, SCRATCH, TAIL_WHIP, NO_MOVE ; level 1 learnset
	db GROWTH_FAST ; growth rate

	; tm/hm learnset
	tmhm CUT, STRENGTH, TOXIC, TAKE_DOWN, DOUBLE_EDGE, \
	     HYPER_BEAM, COUNTER, SOLARBEAM, THUNDERBOLT, THUNDER, \
	     DIG, DOUBLE_TEAM, METRONOME, SWIFT, DREAM_EATER, \
	     REST, THUNDER_WAVE, SUBSTITUTE
	; end

	db BANK(AmbipomPicFront)
	assert BANK(AmbipomPicFront) == BANK(AmbipomPicBack)
