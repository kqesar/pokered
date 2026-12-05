	db DEX_FORRETRESS ; pokedex id

	db  75,  90, 140,  40,  60
	;   hp  atk  def  spd  spc

	db BUG, STEEL ; type
	db 75 ; catch rate
	db 163 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/forretress.pic", 0, 1 ; sprite dimensions
	dw ForretressPicFront, ForretressPicBack

	db TACKLE, PROTECT, SELFDESTRUCT, NO_MOVE ; level 1 learnset ; PROTECT is MISSING in GX
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm STRENGTH, TOXIC, BODY_SLAM, TAKE_DOWN, DOUBLE_EDGE, \
	     HYPER_BEAM, COUNTER, SOLARBEAM, EARTHQUAKE, DIG, \
	     MIMIC, DOUBLE_TEAM, REFLECT, BIDE, SELFDESTRUCT, \
	     SWIFT, REST, THUNDER_WAVE, EXPLOSION, ROCK_SLIDE, \
	     SUBSTITUTE
	; end

	db BANK(ForretressPicFront)
	assert BANK(ForretressPicFront) == BANK(ForretressPicBack)
