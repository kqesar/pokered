	db DEX_DUDUNSPARCE ; pokedex id

	db 125, 100,  80,  55,  85
	;   hp  atk  def  spd  spc

	db NORMAL, NORMAL ; type
	db 45 ; catch rate
	db 182 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/dudunsparce.pic", 0, 1 ; sprite dimensions
	dw DudunsparcePicFront, DudunsparcePicBack

	db DEFENSE_CURL, FLAIL, NO_MOVE, NO_MOVE ; level 1 learnset ; FLAIL is MISSING in GX
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm TOXIC, BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, ICE_BEAM, \
	     BLIZZARD, HYPER_BEAM, SOLARBEAM, THUNDERBOLT, THUNDER, \
	     EARTHQUAKE, DIG, FIRE_BLAST, REST, ROCK_SLIDE, \
	     SUBSTITUTE
	; end

	db BANK(DudunsparcePicFront)
	assert BANK(DudunsparcePicFront) == BANK(DudunsparcePicBack)
