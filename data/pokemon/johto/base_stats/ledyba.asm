	db LOW(DEX_LEDYBA) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  40,  20,  30,  55,  40
	;   hp  atk  def  spd  spc

	db BUG, FLYING ; type
	db 255 ; catch rate
	db 53 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/ledyba.pic", 0, 1 ; sprite dimensions
	dw LedybaPicFront, LedybaPicBack

	db TACKLE, NO_MOVE, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_FAST ; growth rate

	; tm/hm learnset
	tmhm FLASH, MEGA_PUNCH, SWORDS_DANCE, TOXIC, DOUBLE_EDGE, \
	     COUNTER, SOLARBEAM, DIG, MIMIC, DOUBLE_TEAM, \
	     REFLECT, BIDE, SWIFT, REST, SUBSTITUTE
	; end

	db BANK(LedybaPicFront)
	assert BANK(LedybaPicFront) == BANK(LedybaPicBack)
