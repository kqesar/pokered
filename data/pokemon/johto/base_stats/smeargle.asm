	db LOW(DEX_SMEARGLE) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  55,  20,  35,  75,  20
	;   hp  atk  def  spd  spc

	db NORMAL, NORMAL ; type
	db 45 ; catch rate
	db 88 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/smeargle.pic", 0, 1 ; sprite dimensions
	dw SmearglePicFront, SmearglePicBack

	db NO_MOVE, NO_MOVE, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_FAST ; growth rate

	; tm/hm learnset
	tmhm
	; end

	db BANK(SmearglePicFront)
	assert BANK(SmearglePicFront) == BANK(SmearglePicBack)
