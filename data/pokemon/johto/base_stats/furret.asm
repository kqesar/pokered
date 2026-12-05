	db LOW(DEX_FURRET) ; pokedex id (the low byte: the number is a word, GetMonHeader does not read this one)

	db  85,  76,  64,  90,  45
	;   hp  atk  def  spd  spc

	db NORMAL, NORMAL ; type
	db 90 ; catch rate
	db 145 ; base exp

	INCBIN "gfx/pokemon/johto_staging/gsfront/furret.pic", 0, 1 ; sprite dimensions
	dw FurretPicFront, FurretPicBack

	db SCRATCH, DEFENSE_CURL, QUICK_ATTACK, NO_MOVE ; level 1 learnset (the moves of $0101 and above are level 1 entries of the learnset)
	db GROWTH_MEDIUM_FAST ; growth rate

	; tm/hm learnset
	tmhm CUT, SURF, STRENGTH, TOXIC, BODY_SLAM, \
	     TAKE_DOWN, DOUBLE_EDGE, ICE_BEAM, BLIZZARD, HYPER_BEAM, \
	     SOLARBEAM, THUNDERBOLT, THUNDER, DIG, MIMIC, \
	     DOUBLE_TEAM, SWIFT, REST, SUBSTITUTE
	; end

	db BANK(FurretPicFront)
	assert BANK(FurretPicFront) == BANK(FurretPicBack)
