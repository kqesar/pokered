Trade_PrintPlayerMonInfoText:
	hlcoord 5, 0
	ld de, Trade_MonInfoText
	call PlaceString
	ld a, [wTradedPlayerMonSpeciesHi] ; GX 11.4 g: the species word, the number a word (194 and above)
	ld [wPokedexNumHi], a
	ld a, [wTradedPlayerMonSpecies]
	ld [wPokedexNum], a
	predef IndexToPokedex
	hlcoord 9, 0
	call PrintDexNum ; GX 11.4 e: a 16-bit number
	xor a
	ld [wPokedexNumHi], a
	hlcoord 5, 2
	ld de, wStringBuffer
	call PlaceString
	hlcoord 8, 4
	ld de, wTradedPlayerMonOT
	call PlaceString
	hlcoord 8, 6
	ld de, wTradedPlayerMonOTID
	lb bc, LEADING_ZEROES | 2, 5
	jp PrintNumber

Trade_PrintEnemyMonInfoText:
	hlcoord 5, 10
	ld de, Trade_MonInfoText
	call PlaceString
	ld a, [wTradedEnemyMonSpeciesHi] ; GX 11.4 g: the species word, the number a word (194 and above)
	ld [wPokedexNumHi], a
	ld a, [wTradedEnemyMonSpecies]
	ld [wPokedexNum], a
	predef IndexToPokedex
	hlcoord 9, 10
	call PrintDexNum ; GX 11.4 e: a 16-bit number
	xor a
	ld [wPokedexNumHi], a
	hlcoord 5, 12
	ld de, wNameBuffer
	call PlaceString
	hlcoord 8, 14
	ld de, wTradedEnemyMonOT
	call PlaceString
	hlcoord 8, 16
	ld de, wTradedEnemyMonOTID
	lb bc, LEADING_ZEROES | 2, 5
	jp PrintNumber

Trade_MonInfoText:
	db   "──№<DOT>"
	next ""
	next "DO/"
	next "№<ID><DOT>@"
