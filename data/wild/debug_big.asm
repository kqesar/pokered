; Debug ROM only (GX 11.4 f): the wild data of the unused map $0B names species of 256 and above, so that LoadWildData, the
; encounter, the surf table, the fishing code and the Pokédex area are tested with the wild_mon rows (macros/data.asm).
; The Kanto rows stay plain `db level, species`; TEST_MON_x rows have bit 7 of the level byte set.
DebugBigWildMons:
	def_grass_wildmons 25, 25, 25 ; encounter rates: morning, day, night
	; morning
	wild_mon  5, TEST_MON_1
	db        6, PIDGEY
	wild_mon  7, TEST_MON_2
	db        8, RATTATA
	wild_mon  9, TEST_MON_3
	wild_mon 10, TEST_MON_1
	db       11, PIDGEY
	wild_mon 12, TEST_MON_2
	db       13, RATTATA
	wild_mon 14, TEST_MON_3
	; day
	db        5, RATTATA
	wild_mon  6, TEST_MON_2
	db        7, PIDGEY
	wild_mon  8, TEST_MON_3
	db        9, RATTATA
	db       10, PIDGEY
	wild_mon 11, TEST_MON_1
	db       12, RATTATA
	wild_mon 13, TEST_MON_2
	db       14, PIDGEY
	; night
	wild_mon 15, TEST_MON_3
	wild_mon 16, TEST_MON_3
	wild_mon 17, TEST_MON_3
	wild_mon 18, TEST_MON_3
	wild_mon 19, TEST_MON_3
	wild_mon 20, TEST_MON_3
	wild_mon 21, TEST_MON_3
	wild_mon 22, TEST_MON_3
	wild_mon 23, TEST_MON_3
	wild_mon 24, TEST_MON_3
	end_grass_wildmons

	def_water_wildmons 10 ; encounter rate
	db       20, TENTACOOL
	wild_mon 21, TEST_MON_2
	db       22, TENTACOOL
	wild_mon 23, TEST_MON_2
	db       24, TENTACOOL
	wild_mon 25, TEST_MON_2
	db       26, TENTACOOL
	wild_mon 27, TEST_MON_2
	db       28, TENTACOOL
	wild_mon 29, TEST_MON_2
	end_water_wildmons
