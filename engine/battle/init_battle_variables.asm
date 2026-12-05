InitBattleVariables:
	ldh a, [hTileAnimations]
	ld [wSavedTileAnimations], a
	xor a
	ld [wActionResultOrTookBattleTurn], a
	ld [wBattleResult], a
	ld hl, wPartyAndBillsPCSavedMenuItem
	ld [hli], a
	ld [hli], a
	ld [hli], a
	ld [hl], a
	ld [wListScrollOffset], a
	ld [wCriticalHitOrOHKO], a
	ld [wBattleMonSpecies], a
	ld [wBattleMonSpeciesHi], a ; GX 11.4 c
	ld [wEnemyMonSpeciesHi], a
	ld [wPartyGainExpFlags], a
	ld [wPlayerMonNumber], a
	ld [wEscapedFromBattle], a
	ld [wMapPalOffset], a
	ld [wBattleGXFlags], a ; GX: battle flags (docs/held-items.md)
	ld [wBattleGXFlags2], a ; B9.8: the berries eaten (RECOLTE)
	ld [wBattleWeather], a ; B9.13: no weather
	ld [wBattleGXFlags3], a ; B9.13: nobody has just come in
	ld [wBattleGXFlags4], a ; B9.14: bounce, gas
	ld hl, wGXMoveBattleState ; Lot 13c: the state of the new moves' effects
	ld b, 2 * MOVE_STATE_SIZE
.clearMoveState
	ld [hli], a
	dec b
	jr nz, .clearMoveState
	ld hl, wPlayerHPBarColor
	ld [hli], a ; wPlayerHPBarColor
	ld [hl], a ; wEnemyHPBarColor
	ld hl, wCanEvolveFlags
	ld b, wMiscBattleDataEnd - wMiscBattleData
.loop
	ld [hli], a
	dec b
	jr nz, .loop
	inc a ; POUND
	ld [wTestBattlePlayerSelectedMove], a ; move-lo ok (the test battle's move is a byte)
	ld_kanto_map ; region: Kanto id (the Safari Zone)
	cp SAFARI_ZONE_EAST
	jr c, .notSafariBattle
	cp SAFARI_ZONE_CENTER_REST_HOUSE
	jr nc, .notSafariBattle
	ld a, BATTLE_TYPE_SAFARI
	ld [wBattleType], a
.notSafariBattle
	jpfar PlayBattleMusic
