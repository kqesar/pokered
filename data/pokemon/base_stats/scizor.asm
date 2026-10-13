	db DEX_SCIZOR ; pokedex id

	db  70, 130, 100,  65,  55
	;   hp  atk  def  spd  spc

	db BUG, STEEL ; type
	db 25 ; catch rate
	db 175 ; base exp

	INCBIN "gfx/pokemon/gsfront/scizor.pic", 0, 1 ; sprite dimensions
	dw ScizorPicFront, ScizorPicBack

	db AGILITY, LEER, QUICK_ATTACK, WING_ATTACK ; level 1 learnset
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm CUT, STRENGTH, RAZOR_WIND, SWORDS_DANCE, TOXIC, \
	     TAKE_DOWN, DOUBLE_EDGE, HYPER_BEAM, COUNTER, MIMIC, \
	     DOUBLE_TEAM, SWIFT, REST, SUBSTITUTE
	; end

	db BANK(ScizorPicFront)
	assert BANK(ScizorPicFront) == BANK(ScizorPicBack)
