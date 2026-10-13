	db DEX_SALAMENCE ; pokedex id

	db  95, 135,  80, 100, 110
	;   hp  atk  def  spd  spc

	db DRAGON, FLYING ; type
	db 45 ; catch rate
	db 255 ; base exp

	INCBIN "gfx/pokemon/gsfront/salamence.pic", 0, 1 ; sprite dimensions
	dw SalamencePicFront, SalamencePicBack

	db BITE, DRAGONBREATH, EMBER, FLY ; level 1 learnset
	db GROWTH_SLOW ; growth rate

	; tm/hm learnset
	tmhm CUT, FLY, STRENGTH, TOXIC, BODY_SLAM, \
	     TAKE_DOWN, DOUBLE_EDGE, HYPER_BEAM, RAGE, EARTHQUAKE, \
	     MIMIC, DOUBLE_TEAM, FIRE_BLAST, SWIFT, REST, \
	     ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(SalamencePicFront)
	assert BANK(SalamencePicFront) == BANK(SalamencePicBack)
