	db DEX_SKIPLOOM ; pokedex id

	db  55,  45,  50,  80,  45
	;   hp  atk  def  spd  spc

	db GRASS, FLYING ; type
	db 120 ; catch rate
	db 119 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/skiploom.pic", 0, 1 ; sprite dimensions
	dw SkiploomPicFront, SkiploomPicBack

	db SPLASH, SYNTHESIS, TAIL_WHIP, TACKLE ; level 1 learnset ; SYNTHESIS is MISSING in GX
	db GROWTH_MEDIUM_SLOW ; growth rate

	; tm/hm learnset
	tmhm FLASH, SWORDS_DANCE, TOXIC, TAKE_DOWN, DOUBLE_EDGE, \
	     MEGA_DRAIN, SOLARBEAM, MIMIC, DOUBLE_TEAM, REFLECT, \
	     REST, SUBSTITUTE
	; end

	db BANK(SkiploomPicFront)
	assert BANK(SkiploomPicFront) == BANK(SkiploomPicBack)
