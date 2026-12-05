	db DEX_QWILFISH ; pokedex id

	db  65,  95,  85,  85,  55
	;   hp  atk  def  spd  spc

	db WATER, POISON ; type
	db 45 ; catch rate
	db 88 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/qwilfish.pic", 0, 1 ; sprite dimensions
	dw QwilfishPicFront, QwilfishPicBack

	db SPIKES, TACKLE, POISON_STING, NO_MOVE ; level 1 learnset ; SPIKES is MISSING in GX
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm SURF, SWORDS_DANCE, TOXIC, TAKE_DOWN, DOUBLE_EDGE, \
	     BUBBLEBEAM, WATER_GUN, ICE_BEAM, BLIZZARD, MIMIC, \
	     DOUBLE_TEAM, SELFDESTRUCT, SWIFT, REST, THUNDER_WAVE, \
	     EXPLOSION, SUBSTITUTE
	; end

	db BANK(QwilfishPicFront)
	assert BANK(QwilfishPicFront) == BANK(QwilfishPicBack)
