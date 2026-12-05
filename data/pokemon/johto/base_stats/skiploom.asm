	db LOW(DEX_SKIPLOOM) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  55,  45,  50,  80,  45
	;   hp  atk  def  spd  spc

	db GRASS, FLYING ; type
	db 120 ; catch rate
	db 119 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/skiploom.pic", 0, 1 ; sprite dimensions
	dw SkiploomPicFront, SkiploomPicBack

	db SPLASH, TAIL_WHIP, TACKLE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_SLOW ; growth rate

	; tm/hm learnset
	tmhm FLASH, SWORDS_DANCE, TOXIC, TAKE_DOWN, DOUBLE_EDGE, \
	     MEGA_DRAIN, SOLARBEAM, MIMIC, DOUBLE_TEAM, REFLECT, \
	     REST, SUBSTITUTE
	; end

	db BANK(SkiploomPicFront)
	assert BANK(SkiploomPicFront) == BANK(SkiploomPicBack)
