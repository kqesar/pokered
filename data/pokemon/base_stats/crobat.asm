	db DEX_CROBAT ; pokedex id

	db  85,  90,  80, 130,  70
	;   hp  atk  def  spd  spc

	db POISON, FLYING ; type
	db 90 ; catch rate
	db 241 ; base exp

	INCBIN "gfx/pokemon/gsfront/crobat.pic", 0, 1 ; sprite dimensions
	dw CrobatPicFront, CrobatPicBack

	db ABSORB, SCREECH, SUPERSONIC, TOXIC ; level 1 learnset
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm FLY, TOXIC, DOUBLE_EDGE, HYPER_BEAM, MIMIC, \
	     DOUBLE_TEAM, SWIFT, SKY_ATTACK, REST, SUBSTITUTE
	; end

	db BANK(CrobatPicFront)
	assert BANK(CrobatPicFront) == BANK(CrobatPicBack)
