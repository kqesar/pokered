	db DEX_MAGNEZONE ; pokedex id

	db  70,  70, 115,  60, 130
	;   hp  atk  def  spd  spc

	db ELECTRIC, STEEL ; type
	db 30 ; catch rate
	db 241 ; base exp

	INCBIN "gfx/pokemon/gsfront/magnezone.pic", 0, 1 ; sprite dimensions
	dw MagnezonePicFront, MagnezonePicBack

	db SUPERSONIC, TACKLE, THUNDERSHOCK, THUNDER_WAVE ; level 1 learnset
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm FLASH, TOXIC, BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, \
	     HYPER_BEAM, THUNDERBOLT, THUNDER, DOUBLE_TEAM, REFLECT, \
	     SELFDESTRUCT, SWIFT, REST, THUNDER_WAVE, EXPLOSION, \
	     TRI_ATTACK, SUBSTITUTE
	; end

	db BANK(MagnezonePicFront)
	assert BANK(MagnezonePicFront) == BANK(MagnezonePicBack)
