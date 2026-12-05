	db LOW(DEX_SKARMORY) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  65,  80, 140,  70,  40
	;   hp  atk  def  spd  spc

	db STEEL, FLYING ; type
	db 25 ; catch rate
	db 163 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/skarmory.pic", 0, 1 ; sprite dimensions
	dw SkarmoryPicFront, SkarmoryPicBack

	db LEER, PECK, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_SLOW ; growth rate

	; tm/hm learnset
	tmhm CUT, FLY, FLASH, SWORDS_DANCE, WHIRLWIND, \
	     TOXIC, TAKE_DOWN, DOUBLE_EDGE, HYPER_BEAM, COUNTER, \
	     MIMIC, DOUBLE_TEAM, SWIFT, SKY_ATTACK, REST, \
	     ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(SkarmoryPicFront)
	assert BANK(SkarmoryPicFront) == BANK(SkarmoryPicBack)
