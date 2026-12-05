	db LOW(DEX_MAGCARGO) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  60,  50, 120,  30,  90
	;   hp  atk  def  spd  spc

	db FIRE, ROCK ; type
	db 75 ; catch rate
	db 151 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/magcargo.pic", 0, 1 ; sprite dimensions
	dw MagcargoPicFront, MagcargoPicBack

	db SMOG, EMBER, ROCK_THROW, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm STRENGTH, TOXIC, BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, \
	     HYPER_BEAM, SOLARBEAM, EARTHQUAKE, MIMIC, DOUBLE_TEAM, \
	     REFLECT, SELFDESTRUCT, FIRE_BLAST, REST, EXPLOSION, \
	     ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(MagcargoPicFront)
	assert BANK(MagcargoPicFront) == BANK(MagcargoPicBack)
