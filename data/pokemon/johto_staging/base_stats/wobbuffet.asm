	db DEX_WOBBUFFET ; pokedex id

	db 190,  33,  58,  33,  33
	;   hp  atk  def  spd  spc

	db PSYCHIC_TYPE, PSYCHIC_TYPE ; type
	db 45 ; catch rate
	db 142 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/wobbuffet.pic", 0, 1 ; sprite dimensions
	dw WobbuffetPicFront, WobbuffetPicBack

	db COUNTER, MIRROR_COAT, SAFEGUARD, DESTINY_BOND ; level 1 learnset ; MIRROR_COAT is MISSING in GX ; SAFEGUARD is MISSING in GX ; DESTINY_BOND is MISSING in GX
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm COUNTER
	; end

	db BANK(WobbuffetPicFront)
	assert BANK(WobbuffetPicFront) == BANK(WobbuffetPicBack)
