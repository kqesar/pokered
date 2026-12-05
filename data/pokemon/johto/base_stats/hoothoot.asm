	db LOW(DEX_HOOTHOOT) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  60,  30,  30,  50,  36
	;   hp  atk  def  spd  spc

	db NORMAL, FLYING ; type
	db 255 ; catch rate
	db 52 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/hoothoot.pic", 0, 1 ; sprite dimensions
	dw HoothootPicFront, HoothootPicBack

	db TACKLE, GROWL, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm FLY, FLASH, WHIRLWIND, TOXIC, TAKE_DOWN, \
	     DOUBLE_EDGE, PSYCHIC_M, MIMIC, DOUBLE_TEAM, REFLECT, \
	     SWIFT, DREAM_EATER, SKY_ATTACK, REST, SUBSTITUTE
	; end

	db BANK(HoothootPicFront)
	assert BANK(HoothootPicFront) == BANK(HoothootPicBack)
