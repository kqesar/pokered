	db DEX_SLUGMA ; pokedex id

	db  40,  40,  40,  20,  70
	;   hp  atk  def  spd  spc

	db FIRE, FIRE ; type
	db 190 ; catch rate
	db 50 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/slugma.pic", 0, 1 ; sprite dimensions
	dw SlugmaPicFront, SlugmaPicBack

	db SMOG, NO_MOVE, NO_MOVE, NO_MOVE ; level 1 learnset
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm TOXIC, BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, EARTHQUAKE, \
	     MIMIC, DOUBLE_TEAM, REFLECT, SELFDESTRUCT, FIRE_BLAST, \
	     REST, ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(SlugmaPicFront)
	assert BANK(SlugmaPicFront) == BANK(SlugmaPicBack)
