; The evolution chain of the debug ROM that crosses 255 (GX 11.4 d, docs/species16.md "11.4 (d)"). Debug ROM only: the release
; has no species of 256 and above, so none of this exists there. The test species keep the learnsets of their clones
; (BULBASAUR, CHARIZARD, MEWTWO: the 11.4 (a) test compares them) and get evolution entries of every method and every
; direction. A row is walked to its end after an evolution (the entries after it are tried with the new species), so the
; triggers of a row are made exclusive: one family per row, and the stat comparisons ordered so that the species they lead
; to matches none of the entries that follow.
;
;   FARFETCHD (Kanto, no evolution in the game)
;       level 13 -> TEST_MON_1, WATER_STONE -> TEST_MON_2, happiness at night -> TEST_MON_3, CABLE_LINK -> TEST_MON_1,
;       Attack < Defense from level 5 -> TEST_MON_2
;   TEST_MON_1 ($0101)  level 15 -> TEST_MON_2, LEAF_STONE -> IVYSAUR, THUNDER_STONE -> TEST_MON_3, happiness -> VENUSAUR
;   TEST_MON_2 ($0102)  level 36 -> CHARIZARD, MOON_STONE -> TEST_MON_3, CABLE_LINK -> ALAKAZAM, trade -> TEST_MON_3,
;                       happiness at night -> TEST_MON_3
;   TEST_MON_3 ($0103)  from level 20: Attack = Defense -> TEST_MON_1, Attack < Defense -> IVYSAUR, Attack > Defense -> TEST_MON_2
;
; The evolutions of FARFETCHD sit in its own row (a macro, so that the text of data/pokemon/evos_moves.asm, which the tools
; read, is the release's).
MACRO farfetchd_test_evolutions
	db EVOLVE_LEVEL, 13
	evo_species TEST_MON_1
	db EVOLVE_ITEM, WATER_STONE, 1
	evo_species TEST_MON_2
	db EVOLVE_HAPPINESS, TR_NITE
	evo_species TEST_MON_3
	db EVOLVE_ITEM, CABLE_LINK, 1
	evo_species TEST_MON_1
	db EVOLVE_STAT, 5, ATK_LT_DEF
	evo_species TEST_MON_2
ENDM

TestMon1EvosMoves: ; learnset of BULBASAUR
; Evolutions
	db EVOLVE_LEVEL, 15
	evo_species TEST_MON_2
	db EVOLVE_ITEM, LEAF_STONE, 1
	evo_species IVYSAUR
	db EVOLVE_ITEM, THUNDER_STONE, 1
	evo_species TEST_MON_3
	db EVOLVE_HAPPINESS, TR_ANYTIME
	evo_species VENUSAUR
	db 0
; Learnset
	db 7, LEECH_SEED
	db 13, VINE_WHIP
	db 20, POISONPOWDER
	db 27, RAZOR_LEAF
	db 34, GROWTH
	db 41, SLEEP_POWDER
	db 48, SOLARBEAM
	; GX 11.5: the moves of 256 and above of the learnset readers' tests (a test mon of level 98-100): ESSAI01, 02 and 03
	learn_move_hi 98, TEST_MOVE_1
	learn_move_hi 99, TEST_MOVE_2
	learn_move_hi 100, TEST_MOVE_3
	db 0

TestMon2EvosMoves: ; learnset of CHARIZARD
; Evolutions
	db EVOLVE_LEVEL, 36
	evo_species CHARIZARD
	db EVOLVE_ITEM, MOON_STONE, 1
	evo_species TEST_MON_3
	db EVOLVE_ITEM, CABLE_LINK, 1
	evo_species ALAKAZAM
	db EVOLVE_TRADE, 1
	evo_species TEST_MON_3
	db EVOLVE_HAPPINESS, TR_NITE
	evo_species TEST_MON_3
	db 0
; Learnset
	db 9, EMBER
	db 12, DRAGONBREATH
	db 15, LEER
	db 24, RAGE
	db 36, SLASH
	db 46, FLAMETHROWER
	db 55, FIRE_SPIN
	db 0

TestMon3EvosMoves: ; learnset of MEWTWO
; Evolutions
	db EVOLVE_STAT, 20, ATK_EQ_DEF
	evo_species TEST_MON_1
	db EVOLVE_STAT, 20, ATK_LT_DEF
	evo_species IVYSAUR
	db EVOLVE_STAT, 20, ATK_GT_DEF
	evo_species TEST_MON_2
	db 0
; Learnset
	db 63, BARRIER
	db 66, PSYCHIC_M
	db 70, RECOVER
	db 75, MIST
	db 81, AMNESIA
	db 0
