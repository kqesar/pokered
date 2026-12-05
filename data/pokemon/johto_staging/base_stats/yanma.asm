	db DEX_YANMA ; pokedex id

	db  65,  65,  45,  95,  75
	;   hp  atk  def  spd  spc

	db BUG, FLYING ; type
	db 75 ; catch rate
	db 78 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/yanma.pic", 0, 1 ; sprite dimensions
	dw YanmaPicFront, YanmaPicBack

	db TACKLE, FORESIGHT, NO_MOVE, NO_MOVE ; level 1 learnset ; FORESIGHT is MISSING in GX
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm FLASH, SWORDS_DANCE, WHIRLWIND, TOXIC, TAKE_DOWN, \
	     DOUBLE_EDGE, SOLARBEAM, PSYCHIC_M, MIMIC, DOUBLE_TEAM, \
	     SWIFT, DREAM_EATER, REST, SUBSTITUTE
	; end

	db BANK(YanmaPicFront)
	assert BANK(YanmaPicFront) == BANK(YanmaPicBack)
