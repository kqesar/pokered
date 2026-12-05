	db DEX_DELIBIRD ; pokedex id

	db  45,  55,  45,  75,  65
	;   hp  atk  def  spd  spc

	db ICE, FLYING ; type
	db 45 ; catch rate
	db 116 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/delibird.pic", 0, 1 ; sprite dimensions
	dw DelibirdPicFront, DelibirdPicBack

	db PRESENT, NO_MOVE, NO_MOVE, NO_MOVE ; level 1 learnset ; PRESENT is MISSING in GX
	db GROWTH_FAST ; growth rate

	; tm/hm learnset
	tmhm FLY, MEGA_PUNCH, MEGA_KICK, TOXIC, BODY_SLAM, \
	     TAKE_DOWN, DOUBLE_EDGE, ICE_BEAM, BLIZZARD, HYPER_BEAM, \
	     COUNTER, SEISMIC_TOSS, MIMIC, DOUBLE_TEAM, SWIFT, \
	     SKY_ATTACK, REST, SUBSTITUTE
	; end

	db BANK(DelibirdPicFront)
	assert BANK(DelibirdPicFront) == BANK(DelibirdPicBack)
