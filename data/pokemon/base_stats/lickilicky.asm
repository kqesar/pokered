	db DEX_LICKILICKY ; pokedex id

	db 110,  85,  95,  50,  80
	;   hp  atk  def  spd  spc

	db NORMAL, NORMAL ; type
	db 30 ; catch rate
	db 180 ; base exp

	INCBIN "gfx/pokemon/gsfront/lickilicky.pic", 0, 1 ; sprite dimensions
	dw LickilickyPicFront, LickilickyPicBack

	db DEFENSE_CURL, LICK, SUPERSONIC, NO_MOVE ; level 1 learnset
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm CUT, SURF, STRENGTH, MEGA_PUNCH, SWORDS_DANCE, \
	     MEGA_KICK, TOXIC, BODY_SLAM, DOUBLE_EDGE, ICE_BEAM, \
	     BLIZZARD, HYPER_BEAM, SOLARBEAM, THUNDERBOLT, THUNDER, \
	     EARTHQUAKE, DIG, DOUBLE_TEAM, SELFDESTRUCT, FIRE_BLAST, \
	     DREAM_EATER, REST, EXPLOSION, ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(LickilickyPicFront)
	assert BANK(LickilickyPicFront) == BANK(LickilickyPicBack)
