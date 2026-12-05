	db LOW(DEX_YANMEGA) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  86,  76,  86,  95, 116
	;   hp  atk  def  spd  spc

	db BUG, FLYING ; type
	db 30 ; catch rate
	db 180 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/yanmega.pic", 0, 1 ; sprite dimensions
	dw YanmegaPicFront, YanmegaPicBack

	db DOUBLE_TEAM, NIGHT_SLASH, TACKLE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm FLASH, SWORDS_DANCE, WHIRLWIND, TOXIC, TAKE_DOWN, \
	     DOUBLE_EDGE, HYPER_BEAM, SOLARBEAM, PSYCHIC_M, DOUBLE_TEAM, \
	     SWIFT, DREAM_EATER, REST, SUBSTITUTE
	; end

	db BANK(YanmegaPicFront)
	assert BANK(YanmegaPicFront) == BANK(YanmegaPicBack)
