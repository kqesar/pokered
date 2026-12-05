	db DEX_SMEARGLE ; pokedex id

	db  55,  20,  35,  75,  20
	;   hp  atk  def  spd  spc

	db NORMAL, NORMAL ; type
	db 45 ; catch rate
	db 88 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/smeargle.pic", 0, 1 ; sprite dimensions
	dw SmearglePicFront, SmearglePicBack

	db SKETCH, NO_MOVE, NO_MOVE, NO_MOVE ; level 1 learnset ; SKETCH is MISSING in GX
	db GROWTH_FAST ; growth rate

	; tm/hm learnset
	tmhm
	; end

	db BANK(SmearglePicFront)
	assert BANK(SmearglePicFront) == BANK(SmearglePicBack)
