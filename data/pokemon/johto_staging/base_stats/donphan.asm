	db DEX_DONPHAN ; pokedex id

	db  90, 120, 120,  50,  60
	;   hp  atk  def  spd  spc

	db GROUND, GROUND ; type
	db 60 ; catch rate
	db 175 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/donphan.pic", 0, 1 ; sprite dimensions
	dw DonphanPicFront, DonphanPicBack

	db HORN_ATTACK, GROWL, NO_MOVE, NO_MOVE ; level 1 learnset
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm STRENGTH, TOXIC, BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, \
	     HYPER_BEAM, COUNTER, EARTHQUAKE, DIG, MIMIC, \
	     DOUBLE_TEAM, REST, ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(DonphanPicFront)
	assert BANK(DonphanPicFront) == BANK(DonphanPicBack)
