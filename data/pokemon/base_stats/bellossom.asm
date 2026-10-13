	db DEX_BELLOSSOM ; pokedex id

	db  75,  80,  95,  50,  90
	;   hp  atk  def  spd  spc

	db GRASS, GRASS ; type
	db 45 ; catch rate
	db 221 ; base exp

	INCBIN "gfx/pokemon/gsfront/bellossom.pic", 0, 1 ; sprite dimensions
	dw BellossomPicFront, BellossomPicBack

	db ABSORB, ACID, GROWTH, MEGA_DRAIN ; level 1 learnset
	db GROWTH_MEDIUM_SLOW ; growth rate

	; tm/hm learnset
	tmhm CUT, FLASH, SWORDS_DANCE, TOXIC, DOUBLE_EDGE, \
	     HYPER_BEAM, MEGA_DRAIN, SOLARBEAM, MIMIC, DOUBLE_TEAM, \
	     REST, SUBSTITUTE
	; end

	db BANK(BellossomPicFront)
	assert BANK(BellossomPicFront) == BANK(BellossomPicBack)
