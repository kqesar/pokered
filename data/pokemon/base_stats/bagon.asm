	db DEX_BAGON ; pokedex id

	db  45,  75,  60,  50,  40
	;   hp  atk  def  spd  spc

	db DRAGON, DRAGON ; type
	db 45 ; catch rate
	db 60 ; base exp

	INCBIN "gfx/pokemon/gsfront/bagon.pic", 0, 1 ; sprite dimensions
	dw BagonPicFront, BagonPicBack

	db EMBER, LEER, NO_MOVE, NO_MOVE ; level 1 learnset
	db GROWTH_SLOW ; growth rate

	; tm/hm learnset
	tmhm CUT, STRENGTH, TOXIC, BODY_SLAM, TAKE_DOWN, \
	     DOUBLE_EDGE, RAGE, DRAGON_RAGE, MIMIC, DOUBLE_TEAM, \
	     FIRE_BLAST, REST, ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(BagonPicFront)
	assert BANK(BagonPicFront) == BANK(BagonPicBack)
