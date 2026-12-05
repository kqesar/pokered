; Lot 16a (docs/johto-league.md): the Johto League won once is fought again with the stronger team of the class (r1_extra_parties.py).

;! replace loadtrainer R1CLASS_KAREN, R1PARTY_KAREN_KAREN1
	checkevent EVENT_JOHTO_BEAT_ELITE_FOUR
	iftrue .L16aAgain
	loadtrainer R1CLASS_KAREN, R1PARTY_KAREN_KAREN1
	sjump .L16aGo
.L16aAgain:
	loadtrainer R1CLASS_KAREN, R1PARTY_KAREN_REMATCH
.L16aGo:
