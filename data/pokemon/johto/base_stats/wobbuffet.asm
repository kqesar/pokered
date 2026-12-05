	db LOW(DEX_WOBBUFFET) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db 190,  33,  58,  33,  33
	;   hp  atk  def  spd  spc

	db PSYCHIC_TYPE, PSYCHIC_TYPE ; type
	db 45 ; catch rate
	db 142 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/wobbuffet.pic", 0, 1 ; sprite dimensions
	dw WobbuffetPicFront, WobbuffetPicBack

	db COUNTER, NO_MOVE, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm COUNTER
	; end

	db BANK(WobbuffetPicFront)
	assert BANK(WobbuffetPicFront) == BANK(WobbuffetPicBack)
