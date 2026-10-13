	db DEX_BLISSEY ; pokedex id

	db 255,  10,  10,  55,  75
	;   hp  atk  def  spd  spc

	db NORMAL, NORMAL ; type
	db 30 ; catch rate
	db 255 ; base exp

	INCBIN "gfx/pokemon/gsfront/blissey.pic", 0, 1 ; sprite dimensions
	dw BlisseyPicFront, BlisseyPicBack

	db CHARM, DEFENSE_CURL, POUND, SWEET_KISS ; level 1 learnset
	db GROWTH_FAST ; growth rate

	; tm/hm learnset
	tmhm STRENGTH, FLASH, MEGA_PUNCH, MEGA_KICK, TOXIC, \
	     BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, ICE_BEAM, BLIZZARD, \
	     HYPER_BEAM, COUNTER, SEISMIC_TOSS, SOLARBEAM, THUNDERBOLT, \
	     THUNDER, EARTHQUAKE, PSYCHIC_M, MIMIC, DOUBLE_TEAM, \
	     METRONOME, EGG_BOMB, FIRE_BLAST, SWIFT, SOFTBOILED, \
	     DREAM_EATER, REST, THUNDER_WAVE, ROCK_SLIDE, TRI_ATTACK, \
	     SUBSTITUTE
	; end

	db BANK(BlisseyPicFront)
	assert BANK(BlisseyPicFront) == BANK(BlisseyPicBack)
