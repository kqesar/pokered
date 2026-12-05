	db DEX_ARIADOS ; pokedex id

	db  70,  90,  70,  40,  60
	;   hp  atk  def  spd  spc

	db BUG, POISON ; type
	db 90 ; catch rate
	db 140 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/ariados.pic", 0, 1 ; sprite dimensions
	dw AriadosPicFront, AriadosPicBack

	db POISON_STING, STRING_SHOT, SCARY_FACE, CONSTRICT ; level 1 learnset ; SCARY_FACE is MISSING in GX
	db GROWTH_FAST ; growth rate

	; tm/hm learnset
	tmhm FLASH, SWORDS_DANCE, TOXIC, BODY_SLAM, DOUBLE_EDGE, \
	     HYPER_BEAM, SOLARBEAM, DIG, PSYCHIC_M, MIMIC, \
	     DOUBLE_TEAM, REST, SUBSTITUTE
	; end

	db BANK(AriadosPicFront)
	assert BANK(AriadosPicFront) == BANK(AriadosPicBack)
