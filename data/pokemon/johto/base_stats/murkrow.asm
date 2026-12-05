	db LOW(DEX_MURKROW) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  60,  85,  42,  91,  85
	;   hp  atk  def  spd  spc

	db DARK, FLYING ; type
	db 30 ; catch rate
	db 81 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/murkrow.pic", 0, 1 ; sprite dimensions
	dw MurkrowPicFront, MurkrowPicBack

	db PECK, NO_MOVE, NO_MOVE, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_SLOW ; growth rate

	; tm/hm learnset
	tmhm FLY, WHIRLWIND, TOXIC, TAKE_DOWN, DOUBLE_EDGE, \
	     HYPER_BEAM, PSYCHIC_M, MIMIC, DOUBLE_TEAM, SWIFT, \
	     DREAM_EATER, SKY_ATTACK, REST, THUNDER_WAVE, SUBSTITUTE
	; end

	db BANK(MurkrowPicFront)
	assert BANK(MurkrowPicFront) == BANK(MurkrowPicBack)
