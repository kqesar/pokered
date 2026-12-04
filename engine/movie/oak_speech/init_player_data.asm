InitPlayerData:
InitPlayerData2:

	call Random
	ldh a, [hRandomSub]
	ld [wPlayerID], a

	call Random
	ldh a, [hRandomAdd]
	ld [wPlayerID + 1], a

	xor a ; NORMAL, no level cap (Oak asks during his speech)
	ld [wGameSettings], a
	ld a, GX_SAVE_VERSION ; a new game is in the current save format (docs/happiness.md);
	ld [wGXSaveVersion], a ; PrepareOakSpeech zeroed the rest of wMainData (the step count too)
	callfar ClearGXExtPlay ; the SRAM extension block of a previous game is not this one's

	ld hl, wPartyCount
	call InitializeEmptyList
	ld hl, wBoxCount
	call InitializeEmptyList
	ld hl, wNumBagItems
	call InitializeEmptyList
	; the PC list: ClearGXExtPlay above emptied it (GX, 11.1, W1: it is in SRAM since save v6)

DEF START_MONEY EQU $3000
	ld hl, wPlayerMoney + 1
	ld a, HIGH(START_MONEY)
	ld [hld], a
	xor a ; LOW(START_MONEY)
	ld [hli], a
	inc hl
	ld [hl], a

	ld [wMonDataLocation], a

	ld [wObtainedBadges], a
	; the next byte is wOptions2 (options page 2): like wOptions,
	; it survives a New Game, so it isn't cleared here anymore

	ld hl, wPlayerCoins
	ld [hli], a
	ld [hl], a

	ld hl, wGameProgressFlags
	ld bc, wGameProgressFlagsEnd - wGameProgressFlags
	call FillMemory ; clear all game progress flags

	jp InitializeToggleableObjectsFlags

InitializeEmptyList:
	xor a ; count
	ld [hli], a
	dec a ; terminator
	ld [hl], a
	ret
