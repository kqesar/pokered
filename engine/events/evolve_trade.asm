InGameTrade_CheckForTradeEvo:
; In Japanese Blue, TradeMons include a Graveler and a Haunter, which
; evolve on receipt. The check was on the received Pokemon's name initials
; (English / Japanese); it compares the species now, so that it does not
; depend on the language of the names.
	ld a, [wInGameTradeReceiveMonSpecies]
	cp GRAVELER
	jr z, .nameMatched
	cp HAUNTER
	ret nz
.nameMatched
	ld a, [wPartyCount]
	dec a
	ld [wWhichPokemon], a
	ld a, TRUE
	ld [wForceEvolution], a
	ld a, LINK_STATE_TRADING
	ld [wLinkState], a
	callfar TryEvolvingMon
	xor a ; LINK_STATE_NONE
	ld [wLinkState], a
	jp PlayDefaultMusic
