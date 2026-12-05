	db LOW(DEX_CELEBI) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db 100, 100, 100, 100, 100
	;   hp  atk  def  spd  spc

	db PSYCHIC_TYPE, GRASS ; type
	db 45 ; catch rate
	db 255 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/celebi.pic", 0, 1 ; sprite dimensions
	dw CelebiPicFront, CelebiPicBack

	db LEECH_SEED, CONFUSION, RECOVER, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_SLOW ; growth rate

	; tm/hm learnset
	tmhm CUT, FLASH, SWORDS_DANCE, TOXIC, DOUBLE_EDGE, \
	     HYPER_BEAM, SOLARBEAM, PSYCHIC_M, MIMIC, DOUBLE_TEAM, \
	     REFLECT, METRONOME, SWIFT, DREAM_EATER, REST, \
	     THUNDER_WAVE, SUBSTITUTE
	; end

	db BANK(CelebiPicFront)
	assert BANK(CelebiPicFront) == BANK(CelebiPicBack)
