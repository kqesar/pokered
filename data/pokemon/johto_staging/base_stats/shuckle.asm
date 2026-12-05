	db DEX_SHUCKLE ; pokedex id

	db  20,  10, 230,   5,  10
	;   hp  atk  def  spd  spc

	db BUG, ROCK ; type
	db 190 ; catch rate
	db 177 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/shuckle.pic", 0, 1 ; sprite dimensions
	dw ShucklePicFront, ShucklePicBack

	db CONSTRICT, WITHDRAW, NO_MOVE, NO_MOVE ; level 1 learnset
	db GROWTH_MEDIUM_SLOW ; growth rate

	; tm/hm learnset
	tmhm STRENGTH, FLASH, TOXIC, BODY_SLAM, DOUBLE_EDGE, \
	     EARTHQUAKE, DIG, MIMIC, DOUBLE_TEAM, BIDE, \
	     REST, ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(ShucklePicFront)
	assert BANK(ShucklePicFront) == BANK(ShucklePicBack)
