	db DEX_SHELGON ; pokedex id

	db  65,  95, 100,  50,  60
	;   hp  atk  def  spd  spc

	db DRAGON, DRAGON ; type
	db 45 ; catch rate
	db 147 ; base exp

	INCBIN "gfx/pokemon/gsfront/shelgon.pic", 0, 1 ; sprite dimensions
	dw ShelgonPicFront, ShelgonPicBack

	db BITE, DRAGONBREATH, EMBER, LEER ; level 1 learnset
	db GROWTH_SLOW ; growth rate

	; tm/hm learnset
	tmhm CUT, STRENGTH, TOXIC, BODY_SLAM, TAKE_DOWN, \
	     DOUBLE_EDGE, RAGE, MIMIC, DOUBLE_TEAM, FIRE_BLAST, \
	     REST, ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(ShelgonPicFront)
	assert BANK(ShelgonPicFront) == BANK(ShelgonPicBack)
