	db DEX_PILOSWINE ; pokedex id

	db 100, 100,  80,  50,  60
	;   hp  atk  def  spd  spc

	db ICE, GROUND ; type
	db 75 ; catch rate
	db 158 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/piloswine.pic", 0, 1 ; sprite dimensions
	dw PiloswinePicFront, PiloswinePicBack

	db HORN_ATTACK, POWDER_SNOW, ENDURE, NO_MOVE ; level 1 learnset ; POWDER_SNOW is MISSING in GX ; ENDURE is MISSING in GX
	db GROWTH_SLOW ; growth rate

	; tm/hm learnset
	tmhm STRENGTH, TOXIC, BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, \
	     ICE_BEAM, BLIZZARD, HYPER_BEAM, EARTHQUAKE, FISSURE, \
	     DIG, MIMIC, DOUBLE_TEAM, REFLECT, REST, \
	     ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(PiloswinePicFront)
	assert BANK(PiloswinePicFront) == BANK(PiloswinePicBack)
