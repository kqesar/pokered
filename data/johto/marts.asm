; The marts of the Johto script command pokemart (docs/script-vm.md "Marts"): JohtoMarts[id] = a list `db count, items..., -1`
; in pokered's clerk format (LoadItemList). Crystal's marts are the converter's (12.4); this holds the debug one.
JohtoMarts:
	table_width 2, JohtoMarts
	dw GxjMartItems ; GXJ_MART
	assert_table_length NUM_JOHTO_MARTS

GxjMartItems:
	db 3, POTION, ANTIDOTE, POKE_BALL, -1
