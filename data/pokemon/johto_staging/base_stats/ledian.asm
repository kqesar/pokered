	db DEX_LEDIAN ; pokedex id

	db  55,  35,  50,  85,  55
	;   hp  atk  def  spd  spc

	db BUG, FLYING ; type
	db 90 ; catch rate
	db 137 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/ledian.pic", 0, 1 ; sprite dimensions
	dw LedianPicFront, LedianPicBack

	db TACKLE, SUPERSONIC, NO_MOVE, NO_MOVE ; level 1 learnset
	db GROWTH_FAST ; growth rate

	; tm/hm learnset
	tmhm STRENGTH, FLASH, MEGA_PUNCH, SWORDS_DANCE, TOXIC, \
	     DOUBLE_EDGE, HYPER_BEAM, SOLARBEAM, DIG, MIMIC, \
	     DOUBLE_TEAM, REFLECT, SWIFT, REST, SUBSTITUTE
	; end

	db BANK(LedianPicFront)
	assert BANK(LedianPicFront) == BANK(LedianPicBack)
