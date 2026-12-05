	db DEX_MAMOSWINE ; pokedex id

	db 110, 130,  80,  80,  70
	;   hp  atk  def  spd  spc

	db ICE, GROUND ; type
	db 50 ; catch rate
	db 239 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/mamoswine.pic", 0, 1 ; sprite dimensions
	dw MamoswinePicFront, MamoswinePicBack

	db FLAIL, MUD_SLAP, POWDER_SNOW, TACKLE ; level 1 learnset ; FLAIL is MISSING in GX ; MUD_SLAP is MISSING in GX ; POWDER_SNOW is MISSING in GX
	db GROWTH_SLOW ; growth rate

	; tm/hm learnset
	tmhm STRENGTH, TOXIC, BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, \
	     ICE_BEAM, BLIZZARD, HYPER_BEAM, EARTHQUAKE, FISSURE, \
	     DIG, DOUBLE_TEAM, REFLECT, REST, ROCK_SLIDE, \
	     SUBSTITUTE
	; end

	db BANK(MamoswinePicFront)
	assert BANK(MamoswinePicFront) == BANK(MamoswinePicBack)
