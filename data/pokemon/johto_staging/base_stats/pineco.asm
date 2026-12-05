	db DEX_PINECO ; pokedex id

	db  50,  65,  90,  15,  35
	;   hp  atk  def  spd  spc

	db BUG, BUG ; type
	db 190 ; catch rate
	db 58 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/pineco.pic", 0, 1 ; sprite dimensions
	dw PinecoPicFront, PinecoPicBack

	db TACKLE, PROTECT, NO_MOVE, NO_MOVE ; level 1 learnset ; PROTECT is MISSING in GX
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm STRENGTH, TOXIC, BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, \
	     COUNTER, SOLARBEAM, EARTHQUAKE, DIG, MIMIC, \
	     DOUBLE_TEAM, REFLECT, BIDE, SELFDESTRUCT, SWIFT, \
	     REST, EXPLOSION, ROCK_SLIDE, SUBSTITUTE
	; end

	db BANK(PinecoPicFront)
	assert BANK(PinecoPicFront) == BANK(PinecoPicBack)
