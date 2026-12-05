	db DEX_AMPHAROS ; pokedex id

	db  90,  75,  85,  55, 115
	;   hp  atk  def  spd  spc

	db ELECTRIC, ELECTRIC ; type
	db 45 ; catch rate
	db 230 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/ampharos.pic", 0, 1 ; sprite dimensions
	dw AmpharosPicFront, AmpharosPicBack

	db TACKLE, GROWL, THUNDERSHOCK, THUNDER_WAVE ; level 1 learnset
	db GROWTH_MEDIUM_SLOW ; growth rate

	; tm/hm learnset
	tmhm STRENGTH, FLASH, MEGA_PUNCH, MEGA_KICK, TOXIC, \
	     BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, HYPER_BEAM, COUNTER, \
	     SEISMIC_TOSS, THUNDERBOLT, THUNDER, DIG, MIMIC, \
	     DOUBLE_TEAM, REFLECT, SWIFT, REST, THUNDER_WAVE, \
	     SUBSTITUTE
	; end

	db BANK(AmpharosPicFront)
	assert BANK(AmpharosPicFront) == BANK(AmpharosPicBack)
