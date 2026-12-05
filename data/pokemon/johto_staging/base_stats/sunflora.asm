	db DEX_SUNFLORA ; pokedex id

	db  75,  75,  55,  30, 105
	;   hp  atk  def  spd  spc

	db GRASS, GRASS ; type
	db 120 ; catch rate
	db 149 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/sunflora.pic", 0, 1 ; sprite dimensions
	dw SunfloraPicFront, SunfloraPicBack

	db ABSORB, POUND, NO_MOVE, NO_MOVE ; level 1 learnset
	db GROWTH_MEDIUM_SLOW ; growth rate

	; tm/hm learnset
	tmhm CUT, FLASH, SWORDS_DANCE, TOXIC, TAKE_DOWN, \
	     DOUBLE_EDGE, HYPER_BEAM, MEGA_DRAIN, SOLARBEAM, MIMIC, \
	     DOUBLE_TEAM, REST, SUBSTITUTE
	; end

	db BANK(SunfloraPicFront)
	assert BANK(SunfloraPicFront) == BANK(SunfloraPicBack)
