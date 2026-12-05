	db LOW(DEX_HOPPIP) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  35,  35,  40,  50,  35
	;   hp  atk  def  spd  spc

	db GRASS, FLYING ; type
	db 255 ; catch rate
	db 50 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/hoppip.pic", 0, 1 ; sprite dimensions
	dw HoppipPicFront, HoppipPicBack

	db SPLASH, NO_MOVE, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_SLOW ; growth rate

	; tm/hm learnset
	tmhm FLASH, SWORDS_DANCE, TOXIC, TAKE_DOWN, DOUBLE_EDGE, \
	     PAY_DAY, MEGA_DRAIN, SOLARBEAM, MIMIC, DOUBLE_TEAM, \
	     REFLECT, REST, SUBSTITUTE
	; end

	db BANK(HoppipPicFront)
	assert BANK(HoppipPicFront) == BANK(HoppipPicBack)
