	db LOW(DEX_WEAVILE) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  70, 120,  65, 125,  45
	;   hp  atk  def  spd  spc

	db DARK, ICE ; type
	db 45 ; catch rate
	db 179 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/weavile.pic", 0, 1 ; sprite dimensions
	dw WeavilePicFront, WeavilePicBack

	db AGILITY, LEER, QUICK_ATTACK, SCRATCH ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_SLOW ; growth rate

	; tm/hm learnset
	tmhm CUT, SURF, STRENGTH, MEGA_PUNCH, SWORDS_DANCE, \
	     MEGA_KICK, TOXIC, TAKE_DOWN, ICE_BEAM, BLIZZARD, \
	     HYPER_BEAM, COUNTER, DIG, DOUBLE_TEAM, REFLECT, \
	     METRONOME, SWIFT, DREAM_EATER, REST, SUBSTITUTE
	; end

	db BANK(WeavilePicFront)
	assert BANK(WeavilePicFront) == BANK(WeavilePicBack)
