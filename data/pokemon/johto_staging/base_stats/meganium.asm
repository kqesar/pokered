	db DEX_MEGANIUM ; pokedex id

	db  80,  82, 100,  80,  83
	;   hp  atk  def  spd  spc

	db GRASS, GRASS ; type
	db 45 ; catch rate
	db 236 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/meganium.pic", 0, 1 ; sprite dimensions
	dw MeganiumPicFront, MeganiumPicBack

	db TACKLE, GROWL, RAZOR_LEAF, REFLECT ; level 1 learnset
	db GROWTH_MEDIUM_SLOW ; growth rate

	; tm/hm learnset
	tmhm CUT, STRENGTH, FLASH, SWORDS_DANCE, TOXIC, \
	     BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, HYPER_BEAM, COUNTER, \
	     SOLARBEAM, EARTHQUAKE, MIMIC, DOUBLE_TEAM, REFLECT, \
	     REST, SUBSTITUTE
	; end

	db BANK(MeganiumPicFront)
	assert BANK(MeganiumPicFront) == BANK(MeganiumPicBack)
