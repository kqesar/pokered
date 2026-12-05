	db LOW(DEX_SUNKERN) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  30,  30,  30,  30,  30
	;   hp  atk  def  spd  spc

	db GRASS, GRASS ; type
	db 235 ; catch rate
	db 36 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/sunkern.pic", 0, 1 ; sprite dimensions
	dw SunkernPicFront, SunkernPicBack

	db ABSORB, NO_MOVE, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_SLOW ; growth rate

	; tm/hm learnset
	tmhm CUT, FLASH, SWORDS_DANCE, TOXIC, TAKE_DOWN, \
	     DOUBLE_EDGE, MEGA_DRAIN, SOLARBEAM, MIMIC, DOUBLE_TEAM, \
	     BIDE, REST, SUBSTITUTE
	; end

	db BANK(SunkernPicFront)
	assert BANK(SunkernPicFront) == BANK(SunkernPicBack)
