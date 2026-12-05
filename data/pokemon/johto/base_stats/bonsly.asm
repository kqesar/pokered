	db LOW(DEX_BONSLY) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  50,  80,  95,  10,  10
	;   hp  atk  def  spd  spc

	db ROCK, ROCK ; type
	db 255 ; catch rate
	db 58 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/bonsly.pic", 0, 1 ; sprite dimensions
	dw BonslyPicFront, BonslyPicBack

	db NO_MOVE, NO_MOVE, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm TOXIC, BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, COUNTER, \
	     EARTHQUAKE, DIG, MIMIC, DOUBLE_TEAM, SELFDESTRUCT, \
	     REST, EXPLOSION, ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(BonslyPicFront)
	assert BANK(BonslyPicFront) == BANK(BonslyPicBack)
