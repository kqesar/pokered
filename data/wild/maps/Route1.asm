Route1WildMons:
	def_grass_wildmons 25, 25, 25 ; encounter rates: morning, day, night
	; morning
	db  3, PIDGEY
	db  3, RATTATA
	db  3, RATTATA
	db  2, RATTATA
	db  2, PIDGEY
	db  3, EEVEE
	db  3, PIDGEY
	db  4, RATTATA
	db  4, EEVEE
	db  5, PIDGEY
	; day
	db  3, PIDGEY
	db  3, RATTATA
	db  3, RATTATA
	db  2, RATTATA
	db  2, PIDGEY
	db  3, EEVEE
	db  3, PIDGEY
	db  4, RATTATA
	db  4, EEVEE
	db  5, PIDGEY
	; night
	db  3, ZUBAT
	db  3, RATTATA
	db  3, RATTATA
	db  2, RATTATA
	db  2, ZUBAT
	db  3, EEVEE
	db  3, ZUBAT
	db  4, RATTATA
	db  4, EEVEE
	db  5, ZUBAT
	end_grass_wildmons

	def_water_wildmons 0 ; encounter rate
	end_water_wildmons
