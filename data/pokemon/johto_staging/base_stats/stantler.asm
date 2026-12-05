	db DEX_STANTLER ; pokedex id

	db  73,  95,  62,  85,  85
	;   hp  atk  def  spd  spc

	db NORMAL, NORMAL ; type
	db 45 ; catch rate
	db 163 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/stantler.pic", 0, 1 ; sprite dimensions
	dw StantlerPicFront, StantlerPicBack

	db TACKLE, NO_MOVE, NO_MOVE, NO_MOVE ; level 1 learnset
	db GROWTH_SLOW ; growth rate

	; tm/hm learnset
	tmhm FLASH, TOXIC, BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, \
	     HYPER_BEAM, RAGE, SOLARBEAM, THUNDERBOLT, THUNDER, \
	     EARTHQUAKE, DIG, PSYCHIC_M, MIMIC, DOUBLE_TEAM, \
	     REFLECT, SWIFT, DREAM_EATER, REST, THUNDER_WAVE, \
	     SUBSTITUTE
	; end

	db BANK(StantlerPicFront)
	assert BANK(StantlerPicFront) == BANK(StantlerPicBack)
