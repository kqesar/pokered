Route2WildMons:
	def_grass_wildmons 40, 40, 40 ; encounter rates: morning, day, night
	; morning
	db  3, RATTATA
	db  3, CATERPIE
	db  4, EKANS
	db  4, GROWLITHE
	db  5, SPEAROW
	db  3, CATERPIE
	db  2, GROWLITHE
	db  5, EKANS
	db  4, SPEAROW
	db  5, CATERPIE
	; day
	db  3, RATTATA
	db  3, PIDGEY
	db  4, EKANS
	db  4, GROWLITHE
	db  5, SPEAROW
	db  3, CATERPIE
	db  2, GROWLITHE
	db  5, EKANS
	db  4, SPEAROW
	db  5, PIDGEY
	; night
	db  3, RATTATA
	db  3, ZUBAT
	db  4, RATTATA
	db  4, GASTLY
	db  5, RATTATA
	db  3, VENONAT
	db  2, GASTLY
	db  5, RATTATA
	db  4, RATTATA
	db  5, ZUBAT
	end_grass_wildmons

	def_water_wildmons 0 ; encounter rate
	end_water_wildmons
