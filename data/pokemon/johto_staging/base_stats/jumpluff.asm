	db DEX_JUMPLUFF ; pokedex id

	db  75,  55,  70, 110,  55
	;   hp  atk  def  spd  spc

	db GRASS, FLYING ; type
	db 45 ; catch rate
	db 207 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/jumpluff.pic", 0, 1 ; sprite dimensions
	dw JumpluffPicFront, JumpluffPicBack

	db SPLASH, SYNTHESIS, TAIL_WHIP, TACKLE ; level 1 learnset ; SYNTHESIS is MISSING in GX
	db GROWTH_MEDIUM_SLOW ; growth rate

	; tm/hm learnset
	tmhm FLASH, SWORDS_DANCE, TOXIC, TAKE_DOWN, DOUBLE_EDGE, \
	     HYPER_BEAM, MEGA_DRAIN, SOLARBEAM, MIMIC, DOUBLE_TEAM, \
	     REFLECT, REST, SUBSTITUTE
	; end

	db BANK(JumpluffPicFront)
	assert BANK(JumpluffPicFront) == BANK(JumpluffPicBack)
