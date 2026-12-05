PrizeDifferentMenuPtrs:
	dw PrizeMenuMon1Entries, PrizeMenuMon1Cost
	dw PrizeMenuMon2Entries, PrizeMenuMon2Cost
	dw PrizeMenuTMsEntries,  PrizeMenuTMsCost
	dw PrizeMenuItemsEntries, PrizeMenuItemsCost ; GX (B9.6): the fourth window, held items

NoThanksText:
	db "NON MERCI@"

PrizeMenuMon1Entries:
	db JYNX
	db ELECTABUZZ
	db TANGELA
	db "@"

PrizeMenuMon1Cost:
	bcd2 500
	bcd2 500
	bcd2 500
	db "@"

PrizeMenuMon2Entries:
	db DRATINI
	db DITTO
	db PORYGON
	db "@"

PrizeMenuMon2Cost:
	bcd2 2000
	bcd2 1000
	bcd2 5000
	db "@"

PrizeMenuTMsEntries:
	db DRAGON_RAGE_TMNUM
	db HYPER_BEAM_TMNUM
	db SUBSTITUTE_TMNUM
	db "@"

PrizeMenuTMsCost:
	bcd2 3300
	bcd2 5500
	bcd2 7700
	db "@"

PrizeMenuItemsEntries:
	db QUICK_CLAW
	db SCOPE_LENS
	db SMOKE_BALL
	db "@"

PrizeMenuItemsCost:
	bcd2 2000
	bcd2 2000
	bcd2 800
	db "@"
