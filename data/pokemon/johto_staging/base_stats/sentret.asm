	db DEX_SENTRET ; pokedex id

	db  35,  46,  34,  20,  35
	;   hp  atk  def  spd  spc

	db NORMAL, NORMAL ; type
	db 255 ; catch rate
	db 43 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/sentret.pic", 0, 1 ; sprite dimensions
	dw SentretPicFront, SentretPicBack

	db TACKLE, NO_MOVE, NO_MOVE, NO_MOVE ; level 1 learnset
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm CUT, SURF, TOXIC, BODY_SLAM, TAKE_DOWN, \
	     DOUBLE_EDGE, ICE_BEAM, BLIZZARD, SOLARBEAM, THUNDERBOLT, \
	     THUNDER, DIG, MIMIC, DOUBLE_TEAM, SWIFT, \
	     REST, SUBSTITUTE
	; end

	db BANK(SentretPicFront)
	assert BANK(SentretPicFront) == BANK(SentretPicBack)
