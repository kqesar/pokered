	db LOW(DEX_CHINCHOU) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  75,  38,  38,  67,  56
	;   hp  atk  def  spd  spc

	db WATER, ELECTRIC ; type
	db 190 ; catch rate
	db 66 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/chinchou.pic", 0, 1 ; sprite dimensions
	dw ChinchouPicFront, ChinchouPicBack

	db BUBBLE, THUNDER_WAVE, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_SLOW ; growth rate

	; tm/hm learnset
	tmhm SURF, FLASH, TOXIC, TAKE_DOWN, DOUBLE_EDGE, \
	     BUBBLEBEAM, WATER_GUN, ICE_BEAM, BLIZZARD, THUNDERBOLT, \
	     THUNDER, MIMIC, DOUBLE_TEAM, REST, THUNDER_WAVE, \
	     SUBSTITUTE
	; end

	db BANK(ChinchouPicFront)
	assert BANK(ChinchouPicFront) == BANK(ChinchouPicBack)
