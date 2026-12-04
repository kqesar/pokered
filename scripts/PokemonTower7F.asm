PokemonTower7F_Script:
	call EnableAutoTextBoxDrawing
	ld hl, PokemonTower7TrainerHeaders
	ld de, PokemonTower7F_ScriptPointers
	ld a, [wPokemonTower7FCurScript]
	call ExecuteCurMapScriptInTable
	ld [wPokemonTower7FCurScript], a
	ret

PokemonTower7FSetDefaultScript:
	xor a
	ld [wJoyIgnore], a
	ld [wPokemonTower7FCurScript], a ; SCRIPT_POKEMONTOWER7F_DEFAULT
	ld [wCurMapScript], a ; SCRIPT_POKEMONTOWER7F_DEFAULT
	ret

PokemonTower7F_ScriptPointers:
	def_script_pointers
	dw_const PokemonTower7FDefaultScript,           SCRIPT_POKEMONTOWER7F_DEFAULT
	dw_const DisplayEnemyTrainerTextAndStartBattle, SCRIPT_POKEMONTOWER7F_START_BATTLE
	dw_const PokemonTower7FEndBattleScript,         SCRIPT_POKEMONTOWER7F_END_BATTLE
	dw_const PokemonTower7FHideNPCScript,           SCRIPT_POKEMONTOWER7F_HIDE_NPC
	dw_const PokemonTower7FWarpToMrFujiHouseScript, SCRIPT_POKEMONTOWER7F_WARP_TO_MR_FUJI_HOUSE
	dw_const PokemonTower7FJessieJamesMoveJessieScript,  SCRIPT_POKEMONTOWER7F_JESSIE_JAMES_MOVE_JESSIE
	dw_const PokemonTower7FJessieJamesMoveJamesScript,   SCRIPT_POKEMONTOWER7F_JESSIE_JAMES_MOVE_JAMES
	dw_const PokemonTower7FJessieJamesChallengeScript,   SCRIPT_POKEMONTOWER7F_JESSIE_JAMES_CHALLENGE
	dw_const PokemonTower7FJessieJamesAfterBattleScript, SCRIPT_POKEMONTOWER7F_JESSIE_JAMES_AFTER_BATTLE
	dw_const PokemonTower7FJessieJamesBlastOffScript,    SCRIPT_POKEMONTOWER7F_JESSIE_JAMES_BLAST_OFF
	dw_const PokemonTower7FJessieJamesEndScript,         SCRIPT_POKEMONTOWER7F_JESSIE_JAMES_END

PokemonTower7FDefaultScript:
	CheckEvent EVENT_BEAT_POKEMONTOWER_7_JESSIE_JAMES
	jr nz, .no_jessie_james
	CheckEvent EVENT_RESCUED_MR_FUJI
	jr nz, .no_jessie_james ; (an older save: Mr. Fuji is rescued already, the pair were to shut the player in before)
	call PokemonTower7FEncounterJessieJamesScript
	ret c
.no_jessie_james
	jp CheckFightingMapTrainers

; Jessie, James and Meowth (B10.3, docs/jessie-james.md), as in pokeyellow: the only way up passes (10, 12) or (11, 12), in
; front of the three grunts' lines of sight. The pair come down from (10, 8) and (11, 8) and shut the player in.
PokemonTower7FEncounterJessieJamesScript:
	ld a, [wYCoord]
	cp 12
	jr nz, .no
	ResetEvent EVENT_POKEMONTOWER_7_JESSIE_JAMES_ON_LEFT
	ld a, [wXCoord]
	cp 10
	jr z, .got_side
	cp 11
	jr nz, .no
	SetEvent EVENT_POKEMONTOWER_7_JESSIE_JAMES_ON_LEFT
.got_side
	jj_music
	xor a
	ldh [hJoyHeld], a
	jj_lock_text
	jj_snap_follower
	jj_show TOGGLE_POKEMON_TOWER_7F_JESSIE
	call PokemonTower7FJessieJamesUpdateSprites
	jj_show TOGGLE_POKEMON_TOWER_7F_JAMES
	call PokemonTower7FJessieJamesUpdateSprites
	ld a, $1
	ld [wDoNotWaitForButtonPressAfterDisplayingText], a
	ld a, TEXT_POKEMONTOWER7F_JESSIE_JAMES_HALT
	ldh [hTextID], a
	call DisplayTextID
	xor a
	ld [wDoNotWaitForButtonPressAfterDisplayingText], a
	jj_lock_all
	ld a, SCRIPT_POKEMONTOWER7F_JESSIE_JAMES_MOVE_JESSIE
	ld [wPokemonTower7FCurScript], a
	ld [wCurMapScript], a
	scf
	ret
.no
	and a
	ret

PokemonTower7FJessieJamesUpdateSprites:
	call UpdateSprites
	jp Delay3

; the player on x = 10: Jessie walks 3 (in front of the player), James 4 (beside); on x = 11: the other way round
PokemonTower7FJessieJamesLongMovementData:
	db NPC_MOVEMENT_DOWN
PokemonTower7FJessieJamesShortMovementData:
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_DOWN
	db -1 ; end

PokemonTower7FJessieJamesMoveJessieScript:
	ld de, PokemonTower7FJessieJamesShortMovementData
	CheckEvent EVENT_POKEMONTOWER_7_JESSIE_JAMES_ON_LEFT
	jr z, .got_side
	ld de, PokemonTower7FJessieJamesLongMovementData
.got_side
	ld a, POKEMONTOWER7F_JESSIE
	ldh [hSpriteIndex], a
	call MoveSprite
	jj_lock_all
	ld a, SCRIPT_POKEMONTOWER7F_JESSIE_JAMES_MOVE_JAMES
	jp PokemonTower7FJessieJamesSetScript

PokemonTower7FJessieJamesMoveJamesScript:
	jj_lock_all
	jj_wait_move
	ld a, SPRITE_FACING_DOWN
	CheckEvent EVENT_POKEMONTOWER_7_JESSIE_JAMES_ON_LEFT
	jr z, .jessie_facing
	ld a, SPRITE_FACING_RIGHT
.jessie_facing
	ld b, a
	ld a, $2
	ld [wSpriteStateData1 + POKEMONTOWER7F_JESSIE * SPRITESTATEDATA1_LENGTH + SPRITESTATEDATA1_MOVEMENTSTATUS], a
	ld a, b
	ld [wSpriteStateData1 + POKEMONTOWER7F_JESSIE * SPRITESTATEDATA1_LENGTH + SPRITESTATEDATA1_FACINGDIRECTION], a
	ld de, PokemonTower7FJessieJamesLongMovementData
	CheckEvent EVENT_POKEMONTOWER_7_JESSIE_JAMES_ON_LEFT
	jr z, .got_side
	ld de, PokemonTower7FJessieJamesShortMovementData
.got_side
	ld a, POKEMONTOWER7F_JAMES
	ldh [hSpriteIndex], a
	call MoveSprite
	ld a, SCRIPT_POKEMONTOWER7F_JESSIE_JAMES_CHALLENGE
	jp PokemonTower7FJessieJamesSetScript

PokemonTower7FJessieJamesChallengeScript:
	jj_lock_all
	jj_wait_move
	ld a, SPRITE_FACING_LEFT
	CheckEvent EVENT_POKEMONTOWER_7_JESSIE_JAMES_ON_LEFT
	jr z, .james_facing
	ld a, SPRITE_FACING_DOWN
.james_facing
	ld b, a
	ld a, $2
	ld [wSpriteStateData1 + POKEMONTOWER7F_JAMES * SPRITESTATEDATA1_LENGTH + SPRITESTATEDATA1_MOVEMENTSTATUS], a
	ld a, b
	ld [wSpriteStateData1 + POKEMONTOWER7F_JAMES * SPRITESTATEDATA1_LENGTH + SPRITESTATEDATA1_FACINGDIRECTION], a
	jj_show TOGGLE_POKEMON_TOWER_7F_MEOWTH
	ld a, MEOWTH
	call PlayCry
	call PokemonTower7FJessieJamesUpdateSprites
	jj_lock_text
	ld a, TEXT_POKEMONTOWER7F_JESSIE_JAMES_CHALLENGE
	ldh [hTextID], a
	call DisplayTextID
	jj_start_battle 3, PokemonTower7FJessieJamesEndBattleText
	ld a, SCRIPT_POKEMONTOWER7F_JESSIE_JAMES_AFTER_BATTLE
	jp PokemonTower7FJessieJamesSetScript

PokemonTower7FJessieJamesAfterBattleScript:
	jj_lock_all
	ld a, [wIsInBattle]
	cp LOST_BATTLE
	jr z, PokemonTower7FJessieJamesLostScript
	jj_face POKEMONTOWER7F_JESSIE, SPRITE_FACING_DOWN
	jj_face POKEMONTOWER7F_JAMES, SPRITE_FACING_DOWN
	jj_face POKEMONTOWER7F_MEOWTH, SPRITE_FACING_RIGHT
	jj_lock_text
	ld a, $1
	ld [wDoNotWaitForButtonPressAfterDisplayingText], a
	ld a, TEXT_POKEMONTOWER7F_JESSIE_JAMES_BLAST_OFF
	ldh [hTextID], a
	call DisplayTextID
	xor a
	ld [wDoNotWaitForButtonPressAfterDisplayingText], a
	jj_music
	jj_lock_all
	ld a, SCRIPT_POKEMONTOWER7F_JESSIE_JAMES_BLAST_OFF
	jp PokemonTower7FJessieJamesSetScript

PokemonTower7FJessieJamesBlastOffScript:
	jj_lock_all
	call GBFadeOutToBlack
	call PokemonTower7FHideJessieJames
	call PokemonTower7FJessieJamesUpdateSprites
	call GBFadeInFromBlack
	ld a, SCRIPT_POKEMONTOWER7F_JESSIE_JAMES_END
	jp PokemonTower7FJessieJamesSetScript

PokemonTower7FJessieJamesEndScript:
	call PlayDefaultMusic
	xor a
	ldh [hJoyHeld], a
	ld [wJoyIgnore], a
	SetEvent EVENT_BEAT_POKEMONTOWER_7_JESSIE_JAMES
	ld a, SCRIPT_POKEMONTOWER7F_DEFAULT
PokemonTower7FJessieJamesSetScript:
	ld [wPokemonTower7FCurScript], a
	ld [wCurMapScript], a
	ret

; Whiteout: they are gone and nothing is set: the scene plays again from (10 or 11, 12).
PokemonTower7FJessieJamesLostScript:
	call PokemonTower7FHideJessieJames
	jp PokemonTower7FSetDefaultScript

PokemonTower7FHideJessieJames:
	jj_hide TOGGLE_POKEMON_TOWER_7F_JESSIE
	jj_hide TOGGLE_POKEMON_TOWER_7F_JAMES
	jj_hide TOGGLE_POKEMON_TOWER_7F_MEOWTH
	ret

PokemonTower7FEndBattleScript:
	ld hl, wMiscFlags
	res BIT_SEEN_BY_TRAINER, [hl]
	ld a, [wIsInBattle]
	cp LOST_BATTLE
	jp z, PokemonTower7FSetDefaultScript
	call EndTrainerBattle
	ld a, PAD_CTRL_PAD
	ld [wJoyIgnore], a
	ld a, [wSpriteIndex]
	ldh [hSpriteIndex], a
	call DisplayTextID
	call PokemonTower7FRocketLeaveMovementScript
	ld a, SCRIPT_POKEMONTOWER7F_HIDE_NPC
	ld [wPokemonTower7FCurScript], a
	ld [wCurMapScript], a
	ret

PokemonTower7FHideNPCScript:
	ld a, [wStatusFlags5]
	bit BIT_SCRIPTED_NPC_MOVEMENT, a
	ret nz
	ld hl, wToggleableObjectList
	ld a, [wSpriteIndex]
	ld b, a
.toggleableObjectsListLoop
	ld a, [hli]
	cp b            ; search for sprite ID in toggleable objects list
	ld a, [hli]
	jr nz, .toggleableObjectsListLoop
	ld [wToggleableObjectIndex], a   ; remove toggleable object
	predef HideObject
	xor a
	ld [wJoyIgnore], a
	ld [wSpriteIndex], a
	ld [wTrainerHeaderFlagBit], a
	ld [wOpponentAfterWrongAnswer], a ; not used here; likely a mistake copied from maps/CinnabarGym.asm
	ld a, SCRIPT_POKEMONTOWER7F_DEFAULT
	ld [wPokemonTower7FCurScript], a
	ld [wCurMapScript], a
	ret

PokemonTower7FWarpToMrFujiHouseScript:
	ld a, PAD_BUTTONS | PAD_CTRL_PAD
	ld [wJoyIgnore], a
	ld a, TOGGLE_POKEMON_TOWER_7F_MR_FUJI
	ld [wToggleableObjectIndex], a
	predef HideObject
	ld a, SPRITE_FACING_UP
	ld [wSpritePlayerStateData1FacingDirection], a
	ld a, MR_FUJIS_HOUSE
	ldh [hWarpDestinationMap], a
	ld a, $1
	ld [wDestinationWarpID], a
	ld a, LAVENDER_TOWN
	ld [wLastMap], a
	ld hl, wStatusFlags3
	set BIT_WARP_FROM_CUR_SCRIPT, [hl]
	ld a, SCRIPT_POKEMONTOWER7F_DEFAULT
	ld [wPokemonTower7FCurScript], a
	ld [wCurMapScript], a
	ret

PokemonTower7FRocketLeaveMovementScript:
	ld hl, PokemonTower7FNPCCoordMovementTable
	ld a, [wSpriteIndex]
	dec a
	swap a
	ld d, $0
	ld e, a
	add hl, de
	ld a, [wYCoord]
	ld b, a
	ld a, [wXCoord]
	ld c, a
.loop
	ld a, [hli]
	cp b
	jr nz, .inc_and_skip
	ld a, [hli]
	cp c
	jr nz, .skip
	ld a, [hli]
	ld d, [hl]
	ld e, a
	ld a, [wSpriteIndex]
	ldh [hSpriteIndex], a
	jp MoveSprite
.inc_and_skip
	inc hl
.skip
	inc hl
	inc hl
	jr .loop

PokemonTower7FNPCCoordMovementTable:
	map_coord_movement  9, 12, PokemonTower7FRocket1ExitRightDownMovement
	map_coord_movement 10, 11, PokemonTower7FRocket1ExitDownRightMovement
	map_coord_movement 11, 11, PokemonTower7FRocketExitDownMovement
	map_coord_movement 12, 11, PokemonTower7FRocketExitDownMovement
	map_coord_movement 12, 10, PokemonTower7FRocket2ExitLeftDownMovement
	map_coord_movement 11,  9, PokemonTower7FRocket2ExitDownLeftMovement
	map_coord_movement 10,  9, PokemonTower7FRocketExitDownMovement
	map_coord_movement  9,  9, PokemonTower7FRocketExitDownMovement
	map_coord_movement  9,  8, PokemonTower7FRocket3ExitRightDownMovement
	map_coord_movement 10,  7, PokemonTower7FRocketExitDownMovement
	map_coord_movement 11,  7, PokemonTower7FRocketExitDownMovement
	map_coord_movement 12,  7, PokemonTower7FRocketExitDownMovement

PokemonTower7FRocket1ExitRightDownMovement:
	db NPC_MOVEMENT_RIGHT
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_LEFT
	db -1 ; end

PokemonTower7FRocket1ExitDownRightMovement:
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_RIGHT
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_DOWN
	db -1 ; end

PokemonTower7FRocketExitDownMovement:
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_DOWN
	db -1 ; end

PokemonTower7FRocket2ExitLeftDownMovement:
	db NPC_MOVEMENT_LEFT
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_DOWN
	db -1 ; end

PokemonTower7FRocket2ExitDownLeftMovement:
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_LEFT
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_DOWN
	db -1 ; end

PokemonTower7FRocket3ExitRightDownMovement:
	db NPC_MOVEMENT_RIGHT
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_DOWN
	db -1 ; end

PokemonTower7F_TextPointers:
	def_text_pointers
	dw_const PokemonTower7FRocket1Text, TEXT_POKEMONTOWER7F_ROCKET1
	dw_const PokemonTower7FRocket2Text, TEXT_POKEMONTOWER7F_ROCKET2
	dw_const PokemonTower7FRocket3Text, TEXT_POKEMONTOWER7F_ROCKET3
	dw_const PokemonTower7FMrFujiText,  TEXT_POKEMONTOWER7F_MR_FUJI
	dw_const PokemonTower7FJessieJamesText,          TEXT_POKEMONTOWER7F_JESSIE
	dw_const PokemonTower7FJessieJamesText,          TEXT_POKEMONTOWER7F_JAMES
	dw_const PokemonTower7FJessieJamesText,          TEXT_POKEMONTOWER7F_MEOWTH
	dw_const PokemonTower7FJessieJamesHaltText,      TEXT_POKEMONTOWER7F_JESSIE_JAMES_HALT
	dw_const PokemonTower7FJessieJamesChallengeText, TEXT_POKEMONTOWER7F_JESSIE_JAMES_CHALLENGE
	dw_const PokemonTower7FJessieJamesBlastOffText,  TEXT_POKEMONTOWER7F_JESSIE_JAMES_BLAST_OFF

PokemonTower7TrainerHeaders:
	def_trainers
PokemonTower7TrainerHeader0:
	trainer EVENT_BEAT_POKEMONTOWER_7_TRAINER_0, 3, PokemonTower7FRocket1BattleText, PokemonTower7FRocket1EndBattleText, PokemonTower7FRocket1AfterBattleText
PokemonTower7TrainerHeader1:
	trainer EVENT_BEAT_POKEMONTOWER_7_TRAINER_1, 3, PokemonTower7FRocket2BattleText, PokemonTower7FRocket2EndBattleText, PokemonTower7FRocket2AfterBattleText
PokemonTower7TrainerHeader2:
	trainer EVENT_BEAT_POKEMONTOWER_7_TRAINER_2, 3, PokemonTower7FRocket3BattleText, PokemonTower7FRocket3EndBattleText, PokemonTower7FRocket3AfterBattleText
	db -1 ; end

PokemonTower7FRocket1Text:
	text_asm
	ld hl, PokemonTower7TrainerHeader0
	call TalkToTrainer
	jp TextScriptEnd

PokemonTower7FRocket2Text:
	text_asm
	ld hl, PokemonTower7TrainerHeader1
	call TalkToTrainer
	jp TextScriptEnd

PokemonTower7FRocket3Text:
	text_asm
	ld hl, PokemonTower7TrainerHeader2
	call TalkToTrainer
	jp TextScriptEnd

PokemonTower7FMrFujiText:
	text_asm
	ld hl, .RescueText
	call PrintText
	SetEvent EVENT_RESCUED_MR_FUJI
	SetEvent EVENT_RESCUED_MR_FUJI_2
	ld a, TOGGLE_MR_FUJIS_HOUSE_MR_FUJI
	ld [wToggleableObjectIndex], a
	predef ShowObject
	ld a, TOGGLE_SAFFRON_CITY_E
	ld [wToggleableObjectIndex], a
	predef HideObject
	ld a, TOGGLE_SAFFRON_CITY_F
	ld [wToggleableObjectIndex], a
	predef ShowObject
	ld a, SCRIPT_POKEMONTOWER7F_WARP_TO_MR_FUJI_HOUSE
	ld [wPokemonTower7FCurScript], a
	ld [wCurMapScript], a
	jp TextScriptEnd

.RescueText:
	text_far _PokemonTower7FMrFujiRescueText
	text_end

PokemonTower7FRocket1BattleText:
	text_far _PokemonTower7FRocket1BattleText
	text_end

PokemonTower7FRocket1EndBattleText:
	text_far _PokemonTower7FRocket1EndBattleText
	text_end

PokemonTower7FRocket1AfterBattleText:
	text_far _PokemonTower7FRocket1AfterBattleText
	text_end

PokemonTower7FRocket2BattleText:
	text_far _PokemonTower7FRocket2BattleText
	text_end

PokemonTower7FRocket2EndBattleText:
	text_far _PokemonTower7FRocket2EndBattleText
	text_end

PokemonTower7FRocket2AfterBattleText:
	text_far _PokemonTower7FRocket2AfterBattleText
	text_end

PokemonTower7FRocket3BattleText:
	text_far _PokemonTower7FRocket3BattleText
	text_end

PokemonTower7FRocket3EndBattleText:
	text_far _PokemonTower7FRocket3EndBattleText
	text_end

PokemonTower7FRocket3AfterBattleText:
	text_far _PokemonTower7FRocket3AfterBattleText
	text_end

; The three have nothing to say when they are on screen (the scene runs from the map script).
PokemonTower7FJessieJamesText:
	text_end

PokemonTower7FJessieJamesHaltText:
	text_far _PokemonTowerJessieJamesText1
	text_asm
	jj_surprise_text_end PLAYER_DIR_UP
	jp TextScriptEnd

PokemonTower7FJessieJamesChallengeText:
	text_far _PokemonTowerJessieJamesText2
	text_end

PokemonTower7FJessieJamesEndBattleText:
	text_far _PokemonTowerJessieJamesText3
	text_end

PokemonTower7FJessieJamesBlastOffText:
	text_far _PokemonTowerJessieJamesText4
	text_asm
	ld c, 64
	call DelayFrames
	jp TextScriptEnd
