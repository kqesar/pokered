	db LOW(DEX_FORRETRESS) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  75,  90, 140,  40,  60
	;   hp  atk  def  spd  spc

	db BUG, STEEL ; type
	db 75 ; catch rate
	db 163 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/forretress.pic", 0, 1 ; sprite dimensions
	dw ForretressPicFront, ForretressPicBack

	db TACKLE, SELFDESTRUCT, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm STRENGTH, TOXIC, BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, \
	     HYPER_BEAM, COUNTER, SOLARBEAM, EARTHQUAKE, DIG, \
	     MIMIC, DOUBLE_TEAM, REFLECT, BIDE, SELFDESTRUCT, \
	     SWIFT, REST, THUNDER_WAVE, EXPLOSION, ROCK_SLIDE, \
	     SUBSTITUTE
	; end

	db BANK(ForretressPicFront)
	assert BANK(ForretressPicFront) == BANK(ForretressPicBack)
