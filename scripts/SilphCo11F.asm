SilphCo11F_Script:
	call SilphCo11FGateCallbackScript
	call EnableAutoTextBoxDrawing
	ld hl, SilphCo11TrainerHeaders
	ld de, SilphCo11F_ScriptPointers
	ld a, [wSilphCo11FCurScript]
	call ExecuteCurMapScriptInTable
	ld [wSilphCo11FCurScript], a
	ret

SilphCo11FGateCallbackScript:
	ld hl, wCurrentMapScriptFlags
	bit BIT_CUR_MAP_LOADED_1, [hl]
	res BIT_CUR_MAP_LOADED_1, [hl]
	ret z
	ld hl, SilphCo11GateCoords
	call SilphCo11F_SetCardKeyDoorYScript
	call SilphCo11FSetUnlockedDoorEventScript
	CheckEvent EVENT_SILPH_CO_11_UNLOCKED_DOOR
	ret nz
	ld a, $20
	ld [wNewTileBlockID], a
	lb bc, 6, 3
	predef_jump ReplaceTileBlock

SilphCo11GateCoords:
	dbmapcoord  3,  6
	db -1 ; end

SilphCo11F_SetCardKeyDoorYScript:
	push hl
	ld hl, wCardKeyDoorY
	ld a, [hli]
	ld b, a
	ld a, [hl]
	ld c, a
	xor a
	ldh [hUnlockedSilphCoDoors], a
	pop hl
.loop_check_doors
	ld a, [hli]
	cp $ff
	jr z, .exit_loop
	push hl
	ld hl, hUnlockedSilphCoDoors
	inc [hl]
	pop hl
	cp b
	jr z, .check_y_coord
	inc hl
	jr .loop_check_doors
.check_y_coord
	ld a, [hli]
	cp c
	jr nz, .loop_check_doors
	ld hl, wCardKeyDoorY
	xor a
	ld [hli], a
	ld [hl], a
	ret
.exit_loop
	xor a
	ldh [hUnlockedSilphCoDoors], a
	ret

SilphCo11FSetUnlockedDoorEventScript:
	ldh a, [hUnlockedSilphCoDoors]
	and a
	ret z
	SetEvent EVENT_SILPH_CO_11_UNLOCKED_DOOR
	ret

SilphCo11FTeamRocketLeavesScript:
	ld hl, .HideToggleableObjectIDs
.hide_loop
	ld a, [hli]
	cp $ff
	jr z, .done_hiding
	push hl
	ld [wToggleableObjectIndex], a
	predef HideObject
	pop hl
	jr .hide_loop
.done_hiding
	ld hl, .ShowToggleableObjectIDs
.show_loop
	ld a, [hli]
	cp -1
	ret z
	push hl
	ld [wToggleableObjectIndex], a
	predef ShowObject
	pop hl
	jr .show_loop

.ShowToggleableObjectIDs:
	db TOGGLE_SAFFRON_CITY_8
	db TOGGLE_SAFFRON_CITY_9
	db TOGGLE_SAFFRON_CITY_A
	db TOGGLE_SAFFRON_CITY_B
	db TOGGLE_SAFFRON_CITY_C
	db TOGGLE_SAFFRON_CITY_D
	db -1 ; end

.HideToggleableObjectIDs:
	db TOGGLE_SAFFRON_CITY_1
	db TOGGLE_SAFFRON_CITY_2
	db TOGGLE_SAFFRON_CITY_3
	db TOGGLE_SAFFRON_CITY_4
	db TOGGLE_SAFFRON_CITY_5
	db TOGGLE_SAFFRON_CITY_6
	db TOGGLE_SAFFRON_CITY_7
	db TOGGLE_SAFFRON_CITY_E
	db TOGGLE_SAFFRON_CITY_F
	db TOGGLE_SILPH_CO_2F_2
	db TOGGLE_SILPH_CO_2F_3
	db TOGGLE_SILPH_CO_2F_4
	db TOGGLE_SILPH_CO_2F_5
	db TOGGLE_SILPH_CO_3F_1
	db TOGGLE_SILPH_CO_3F_2
	db TOGGLE_SILPH_CO_4F_1
	db TOGGLE_SILPH_CO_4F_2
	db TOGGLE_SILPH_CO_4F_3
	db TOGGLE_SILPH_CO_5F_1
	db TOGGLE_SILPH_CO_5F_2
	db TOGGLE_SILPH_CO_5F_3
	db TOGGLE_SILPH_CO_5F_4
	db TOGGLE_SILPH_CO_6F_1
	db TOGGLE_SILPH_CO_6F_2
	db TOGGLE_SILPH_CO_6F_3
	db TOGGLE_SILPH_CO_7F_1
	db TOGGLE_SILPH_CO_7F_2
	db TOGGLE_SILPH_CO_7F_3
	db TOGGLE_SILPH_CO_7F_4
	db TOGGLE_SILPH_CO_8F_1
	db TOGGLE_SILPH_CO_8F_2
	db TOGGLE_SILPH_CO_8F_3
	db TOGGLE_SILPH_CO_9F_1
	db TOGGLE_SILPH_CO_9F_2
	db TOGGLE_SILPH_CO_9F_3
	db TOGGLE_SILPH_CO_10F_1
	db TOGGLE_SILPH_CO_10F_2
	db TOGGLE_SILPH_CO_11F_1
	db TOGGLE_SILPH_CO_11F_2
	db TOGGLE_SILPH_CO_11F_3
	db -1 ; end

SilphCo11FResetCurScript:
	xor a
	ld [wJoyIgnore], a
; fallthrough
SilphCo11FSetCurScript:
	ld [wSilphCo11FCurScript], a
	ld [wCurMapScript], a
	ret

SilphCo11F_ScriptPointers:
	def_script_pointers
	dw_const SilphCo11FDefaultScript,               SCRIPT_SILPHCO11F_DEFAULT
	dw_const DisplayEnemyTrainerTextAndStartBattle, SCRIPT_SILPHCO11F_START_BATTLE
	dw_const EndTrainerBattle,                      SCRIPT_SILPHCO11F_END_BATTLE
	dw_const SilphCo11FGiovanniBattleFacingScript,  SCRIPT_SILPHCO11F_GIOVANNI_FACING
	dw_const SilphCo11FGiovanniStartBattleScript,   SCRIPT_SILPHCO11F_GIOVANNI_START_BATTLE
	dw_const SilphCo11FGiovanniAfterBattleScript,   SCRIPT_SILPHCO11F_GIOVANNI_AFTER_BATTLE
	dw_const SilphCo11FJessieJamesMoveJamesScript,   SCRIPT_SILPHCO11F_JESSIE_JAMES_MOVE_JAMES
	dw_const SilphCo11FJessieJamesMoveJessieScript,  SCRIPT_SILPHCO11F_JESSIE_JAMES_MOVE_JESSIE
	dw_const SilphCo11FJessieJamesChallengeScript,   SCRIPT_SILPHCO11F_JESSIE_JAMES_CHALLENGE
	dw_const SilphCo11FJessieJamesAfterBattleScript, SCRIPT_SILPHCO11F_JESSIE_JAMES_AFTER_BATTLE
	dw_const SilphCo11FJessieJamesBlastOffScript,    SCRIPT_SILPHCO11F_JESSIE_JAMES_BLAST_OFF
	dw_const SilphCo11FJessieJamesEndScript,         SCRIPT_SILPHCO11F_JESSIE_JAMES_END

SilphCo11FDefaultScript:
	CheckEvent EVENT_BEAT_SILPH_CO_GIOVANNI
	ret nz
	CheckEvent EVENT_BEAT_SILPH_CO_11F_JESSIE_JAMES
	jr nz, .no_jessie_james
	call SilphCo11FEncounterJessieJamesScript
	ret c
.no_jessie_james
	ld hl, .PlayerCoordsArray
	call ArePlayerCoordsInArray
	jp nc, CheckFightingMapTrainers
	ld a, [wCoordIndex]
	ld [wSavedCoordIndex], a
	xor a
	ldh [hJoyHeld], a
	ld a, PAD_CTRL_PAD
	ld [wJoyIgnore], a
	ld a, TEXT_SILPHCO11F_GIOVANNI
	ldh [hTextID], a
	call DisplayTextID
	ld a, SILPHCO11F_GIOVANNI
	ldh [hSpriteIndex], a
	call SetSpriteMovementBytesToFF
	ld de, .GiovanniMovement
	call MoveSprite
	ld a, SCRIPT_SILPHCO11F_GIOVANNI_FACING
	jp SilphCo11FSetCurScript

.PlayerCoordsArray:
	dbmapcoord  6, 13
	dbmapcoord  7, 12
	db -1 ; end

.GiovanniMovement:
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_DOWN
	db -1 ; end

; Jessie, James and Meowth (B10.3, docs/jessie-james.md), as in pokeyellow: they wait in the west hall, and stop whoever comes
; out of the 7F stairs at (x < 4, y = 3), before Giovanni; once Giovanni is beaten Team Rocket has left, so they are gone.
SilphCo11FEncounterJessieJamesScript:
	ld a, [wYCoord]
	cp 3
	jr nz, .no
	ld a, [wXCoord]
	cp 4
	jr nc, .no
	ResetEvent EVENT_SILPH_CO_11_JESSIE_JAMES_ON_MIDDLE
	ResetEvent EVENT_SILPH_CO_11_JESSIE_JAMES_ON_LEFT
	ld a, [wXCoord]
	cp 3
	jr z, .got_column
	SetEvent EVENT_SILPH_CO_11_JESSIE_JAMES_ON_MIDDLE
	cp 2
	jr z, .got_column
	ResetEvent EVENT_SILPH_CO_11_JESSIE_JAMES_ON_MIDDLE
	SetEvent EVENT_SILPH_CO_11_JESSIE_JAMES_ON_LEFT
.got_column
	jj_music
	xor a
	ldh [hJoyHeld], a
	jj_lock_text
	jj_snap_follower
	jj_show TOGGLE_SILPH_CO_11F_JESSIE
	call SilphCo11FJessieJamesUpdateSprites
	jj_show TOGGLE_SILPH_CO_11F_JAMES
	call SilphCo11FJessieJamesUpdateSprites
	ld a, $1
	ld [wDoNotWaitForButtonPressAfterDisplayingText], a
	ld a, TEXT_SILPHCO11F_JESSIE_JAMES_HALT
	ldh [hTextID], a
	call DisplayTextID
	xor a
	ld [wDoNotWaitForButtonPressAfterDisplayingText], a
	jj_lock_all
	ld a, SCRIPT_SILPHCO11F_JESSIE_JAMES_MOVE_JAMES
	ld [wSilphCo11FCurScript], a
	ld [wCurMapScript], a
	scf
	ret
.no
	and a
	ret

SilphCo11FJessieJamesUpdateSprites:
	call UpdateSprites
	jp Delay3

; The player on x = 3 ("right"): James comes up to (2, 3) beside the player, Jessie to (3, 4) in front. On x = 2 ("middle"):
; James (2, 4) in front, Jessie (3, 3) beside. On x = 1 ("left"): James (1, 4) in front, Jessie (2, 3) beside.
SilphCo11FUp5MovementData:
	db NPC_MOVEMENT_UP
SilphCo11FUp4MovementData:
	db NPC_MOVEMENT_UP
	db NPC_MOVEMENT_UP
	db NPC_MOVEMENT_UP
	db NPC_MOVEMENT_UP
	db -1 ; end

SilphCo11FJamesLeftMovementData:
	db NPC_MOVEMENT_UP
	db NPC_MOVEMENT_UP
	db NPC_MOVEMENT_LEFT
	db NPC_MOVEMENT_UP
	db NPC_MOVEMENT_UP
	db -1 ; end

SilphCo11FJessieLeftMovementData:
	db NPC_MOVEMENT_UP
	db NPC_MOVEMENT_UP
	db NPC_MOVEMENT_UP
	db NPC_MOVEMENT_LEFT
	db NPC_MOVEMENT_UP
	db NPC_MOVEMENT_UP
	db -1 ; end

; de = the movement of James (b = 0) or of Jessie (b = 1) for the column the player is on
SilphCo11FJessieJamesGetMovement:
	CheckEvent EVENT_SILPH_CO_11_JESSIE_JAMES_ON_LEFT
	jr nz, .left
	CheckEvent EVENT_SILPH_CO_11_JESSIE_JAMES_ON_MIDDLE
	jr nz, .middle
; right
	ld a, b
	and a
	ld de, SilphCo11FUp5MovementData ; James: 5 up
	ret z
	ld de, SilphCo11FUp4MovementData ; Jessie: 4 up
	ret
.middle
	ld a, b
	and a
	ld de, SilphCo11FUp4MovementData ; James: 4 up
	ret z
	ld de, SilphCo11FUp5MovementData ; Jessie: 5 up
	ret
.left
	ld a, b
	and a
	ld de, SilphCo11FJamesLeftMovementData
	ret z
	ld de, SilphCo11FJessieLeftMovementData
	ret

SilphCo11FJessieJamesMoveJamesScript:
	jj_lock_all
	ld b, 0
	call SilphCo11FJessieJamesGetMovement
	ld a, SILPHCO11F_JAMES
	ldh [hSpriteIndex], a
	call MoveSprite
	ld a, SCRIPT_SILPHCO11F_JESSIE_JAMES_MOVE_JESSIE
	jp SilphCo11FJessieJamesSetScript

SilphCo11FJessieJamesMoveJessieScript:
	jj_lock_all
	jj_wait_move
	ld a, SPRITE_FACING_RIGHT ; James beside the player...
	CheckEvent EVENT_SILPH_CO_11_JESSIE_JAMES_ON_LEFT
	jr nz, .james_in_front
	CheckEvent EVENT_SILPH_CO_11_JESSIE_JAMES_ON_MIDDLE
	jr z, .james_facing
.james_in_front
	ld a, SPRITE_FACING_UP
.james_facing
	ld b, a
	ld a, $2
	ld [wSpriteStateData1 + SILPHCO11F_JAMES * SPRITESTATEDATA1_LENGTH + SPRITESTATEDATA1_MOVEMENTSTATUS], a
	ld a, b
	ld [wSpriteStateData1 + SILPHCO11F_JAMES * SPRITESTATEDATA1_LENGTH + SPRITESTATEDATA1_FACINGDIRECTION], a
	ld b, 1
	call SilphCo11FJessieJamesGetMovement
	ld a, SILPHCO11F_JESSIE
	ldh [hSpriteIndex], a
	call MoveSprite
	ld a, SCRIPT_SILPHCO11F_JESSIE_JAMES_CHALLENGE
	jp SilphCo11FJessieJamesSetScript

; Meowth beside the pair, on the row of Jessie (y = 4): the row it is created on (y = 5) is under the text box, where the game
; draws no sprite. Column 3 and column 1: (2, 4); column 2: (3, 4), the cell beside Jessie, who is at (3, 3). It is hidden
; while this runs, so its map cell and its pixels (the player is at 64, 60, the cells are 16 pixels wide) are set by hand.
SilphCo11FJessieJamesPlaceMeowth:
	ld a, [wXCoord]
	ld b, a
	ld c, 2
	CheckEvent EVENT_SILPH_CO_11_JESSIE_JAMES_ON_MIDDLE
	jr z, .got_cell
	ld c, 3
.got_cell
	ld a, c
	add 4
	ld [wSpriteStateData2 + SILPHCO11F_MEOWTH * SPRITESTATEDATA2_LENGTH + SPRITESTATEDATA2_MAPX], a
	ld a, 4 + 4
	ld [wSpriteStateData2 + SILPHCO11F_MEOWTH * SPRITESTATEDATA2_LENGTH + SPRITESTATEDATA2_MAPY], a
	ld a, 60 + 16
	ld [wSpriteStateData1 + SILPHCO11F_MEOWTH * SPRITESTATEDATA1_LENGTH + SPRITESTATEDATA1_YPIXELS], a
	ld a, c
	cp b
	ld a, 64 + 16 ; one cell right of the player...
	jr nc, .got_pixels
	ld a, 64 - 16 ; ...or left of it
.got_pixels
	ld [wSpriteStateData1 + SILPHCO11F_MEOWTH * SPRITESTATEDATA1_LENGTH + SPRITESTATEDATA1_XPIXELS], a
	ret

SilphCo11FJessieJamesChallengeScript:
	jj_lock_all
	jj_wait_move
	ld a, SPRITE_FACING_UP ; Jessie in front of the player...
	ld b, a
	CheckEvent EVENT_SILPH_CO_11_JESSIE_JAMES_ON_LEFT
	jr nz, .jessie_beside
	CheckEvent EVENT_SILPH_CO_11_JESSIE_JAMES_ON_MIDDLE
	jr z, .jessie_facing
.jessie_beside
	ld b, SPRITE_FACING_LEFT
.jessie_facing
	ld a, $2
	ld [wSpriteStateData1 + SILPHCO11F_JESSIE * SPRITESTATEDATA1_LENGTH + SPRITESTATEDATA1_MOVEMENTSTATUS], a
	ld a, b
	ld [wSpriteStateData1 + SILPHCO11F_JESSIE * SPRITESTATEDATA1_LENGTH + SPRITESTATEDATA1_FACINGDIRECTION], a
	call SilphCo11FJessieJamesPlaceMeowth
	jj_show TOGGLE_SILPH_CO_11F_MEOWTH
	ld a, MEOWTH
	call PlayCry
	call SilphCo11FJessieJamesUpdateSprites
	jj_lock_text
	ld a, TEXT_SILPHCO11F_JESSIE_JAMES_CHALLENGE
	ldh [hTextID], a
	call DisplayTextID
	jj_start_battle 4, SilphCo11FJessieJamesEndBattleText
	ld a, SCRIPT_SILPHCO11F_JESSIE_JAMES_AFTER_BATTLE
	jp SilphCo11FJessieJamesSetScript

SilphCo11FJessieJamesAfterBattleScript:
	jj_lock_all
	ld a, [wIsInBattle]
	cp LOST_BATTLE
	jr z, SilphCo11FJessieJamesLostScript
	jj_face SILPHCO11F_JESSIE, SPRITE_FACING_DOWN
	jj_face SILPHCO11F_JAMES, SPRITE_FACING_DOWN
	jj_face SILPHCO11F_MEOWTH, SPRITE_FACING_DOWN
	jj_lock_text
	ld a, $1
	ld [wDoNotWaitForButtonPressAfterDisplayingText], a
	ld a, TEXT_SILPHCO11F_JESSIE_JAMES_BLAST_OFF
	ldh [hTextID], a
	call DisplayTextID
	xor a
	ld [wDoNotWaitForButtonPressAfterDisplayingText], a
	jj_music
	jj_lock_all
	ld a, SCRIPT_SILPHCO11F_JESSIE_JAMES_BLAST_OFF
	jp SilphCo11FJessieJamesSetScript

SilphCo11FJessieJamesBlastOffScript:
	jj_lock_all
	call GBFadeOutToBlack
	call SilphCo11FHideJessieJames
	call SilphCo11FJessieJamesUpdateSprites
	call GBFadeInFromBlack
	ld a, SCRIPT_SILPHCO11F_JESSIE_JAMES_END
	jp SilphCo11FJessieJamesSetScript

SilphCo11FJessieJamesEndScript:
	call PlayDefaultMusic
	xor a
	ldh [hJoyHeld], a
	ld [wJoyIgnore], a
	SetEvent EVENT_BEAT_SILPH_CO_11F_JESSIE_JAMES
	ld a, SCRIPT_SILPHCO11F_DEFAULT
SilphCo11FJessieJamesSetScript:
	ld [wSilphCo11FCurScript], a
	ld [wCurMapScript], a
	ret

; Whiteout: they are gone and nothing is set: the scene plays again from the 7F stairs.
SilphCo11FJessieJamesLostScript:
	call SilphCo11FHideJessieJames
	jp SilphCo11FResetCurScript

SilphCo11FHideJessieJames:
	jj_hide TOGGLE_SILPH_CO_11F_JESSIE
	jj_hide TOGGLE_SILPH_CO_11F_JAMES
	jj_hide TOGGLE_SILPH_CO_11F_MEOWTH
	ret

SilphCo11FSetPlayerAndSpriteFacingDirectionScript:
	ld [wPlayerMovingDirection], a
	ld a, SILPHCO11F_GIOVANNI
	ldh [hSpriteIndex], a
	ld a, b
	ldh [hSpriteFacingDirection], a
	jp SetSpriteFacingDirectionAndDelay

SilphCo11FGiovanniAfterBattleScript:
	ld a, [wIsInBattle]
	cp LOST_BATTLE
	jp z, SilphCo11FResetCurScript
	ld a, [wSavedCoordIndex]
	cp 1 ; index of second, upper-right entry in SilphCo11FDefaultScript.PlayerCoordsArray
	jr z, .face_player_up
	ld a, PLAYER_DIR_LEFT
	ld b, SPRITE_FACING_RIGHT
	jr .continue
.face_player_up
	ld a, PLAYER_DIR_UP
	ld b, SPRITE_FACING_DOWN
.continue
	call SilphCo11FSetPlayerAndSpriteFacingDirectionScript
	ld a, PAD_CTRL_PAD
	ld [wJoyIgnore], a
	ld a, TEXT_SILPHCO11F_GIOVANNI_YOU_RUINED_OUR_PLANS
	ldh [hTextID], a
	call DisplayTextID
	call GBFadeOutToBlack
	call SilphCo11FTeamRocketLeavesScript
	call UpdateSprites
	call Delay3
	call GBFadeInFromBlack
	SetEvent EVENT_BEAT_SILPH_CO_GIOVANNI
	xor a
	ld [wJoyIgnore], a
	jp SilphCo11FSetCurScript

SilphCo11FGiovanniBattleFacingScript:
	ld a, [wStatusFlags5]
	bit BIT_SCRIPTED_NPC_MOVEMENT, a
	ret nz
	ld a, SILPHCO11F_GIOVANNI
	ldh [hSpriteIndex], a
	call SetSpriteMovementBytesToFF
	ld a, [wSavedCoordIndex]
	cp 1 ; index of second, upper-right entry in SilphCo11FDefaultScript.PlayerCoordsArray
	jr z, .face_player_up
	ld a, PLAYER_DIR_LEFT
	ld b, SPRITE_FACING_RIGHT
	jr .continue
.face_player_up
	ld a, PLAYER_DIR_UP
	ld b, SPRITE_FACING_DOWN
.continue
	call SilphCo11FSetPlayerAndSpriteFacingDirectionScript
	call Delay3
	ld a, SCRIPT_SILPHCO11F_GIOVANNI_START_BATTLE
	jp SilphCo11FSetCurScript

SilphCo11FGiovanniStartBattleScript:
	ld hl, wStatusFlags3
	set BIT_TALKED_TO_TRAINER, [hl]
	set BIT_PRINT_END_BATTLE_TEXT, [hl]
	ld hl, SilphCo11FGiovanniILostAgainText
	ld de, SilphCo11FGiovanniILostAgainText
	call SaveEndBattleTextPointers
	ldh a, [hSpriteIndex]
	ld [wSpriteIndex], a
	call EngageMapTrainer
	call InitBattleEnemyParameters
	xor a
	ld [wJoyIgnore], a
	ld a, SCRIPT_SILPHCO11F_GIOVANNI_AFTER_BATTLE
	jp SilphCo11FSetCurScript

SilphCo11F_TextPointers:
	def_text_pointers
	dw_const SilphCo11FSilphPresidentText,            TEXT_SILPHCO11F_SILPH_PRESIDENT
	dw_const SilphCo11FBeautyText,                    TEXT_SILPHCO11F_BEAUTY
	dw_const SilphCo11FGiovanniText,                  TEXT_SILPHCO11F_GIOVANNI
	dw_const SilphCo11FRocket1Text,                   TEXT_SILPHCO11F_ROCKET1
	dw_const SilphCo11FRocket2Text,                   TEXT_SILPHCO11F_ROCKET2
	dw_const SilphCo11FJessieJamesText,               TEXT_SILPHCO11F_JESSIE
	dw_const SilphCo11FJessieJamesText,               TEXT_SILPHCO11F_JAMES
	dw_const SilphCo11FJessieJamesText,               TEXT_SILPHCO11F_MEOWTH
	dw_const SilphCo11FGiovanniYouRuinedOurPlansText, TEXT_SILPHCO11F_GIOVANNI_YOU_RUINED_OUR_PLANS
	dw_const SilphCo11FJessieJamesHaltText,           TEXT_SILPHCO11F_JESSIE_JAMES_HALT
	dw_const SilphCo11FJessieJamesChallengeText,      TEXT_SILPHCO11F_JESSIE_JAMES_CHALLENGE
	dw_const SilphCo11FJessieJamesBlastOffText,       TEXT_SILPHCO11F_JESSIE_JAMES_BLAST_OFF

SilphCo11TrainerHeaders:
	def_trainers 4
SilphCo11TrainerHeader0:
	trainer EVENT_BEAT_SILPH_CO_11F_TRAINER_0, 4, SilphCo11FRocket1BattleText, SilphCo11FRocket1EndBattleText, SilphCo11FRocket1AfterBattleText
SilphCo11TrainerHeader1:
	trainer EVENT_BEAT_SILPH_CO_11F_TRAINER_1, 3, SilphCo11FRocket2BattleText, SilphCo11FRocket2EndBattleText, SilphCo11FRocket2AfterBattleText
	db -1 ; end

; The three have nothing to say when they are on screen (the scene runs from the map script).
SilphCo11FJessieJamesText:
	text_end

SilphCo11FJessieJamesHaltText:
	text_far _SilphCoJessieJamesText1
	text_asm
	jj_surprise_text_end PLAYER_DIR_UP
	jp TextScriptEnd

SilphCo11FJessieJamesChallengeText:
	text_far _SilphCoJessieJamesText2
	text_end

SilphCo11FJessieJamesEndBattleText:
	text_far _SilphCoJessieJamesText3
	text_end

SilphCo11FJessieJamesBlastOffText:
	text_far _SilphCoJessieJamesText4
	text_asm
	ld c, 64
	call DelayFrames
	jp TextScriptEnd

SilphCo11FSilphPresidentText:
	text_asm
	CheckEvent EVENT_GOT_MASTER_BALL
	jp nz, .got_item
	ld hl, .Text
	call PrintText
	lb bc, MASTER_BALL, 1
	call GiveItem
	jr nc, .bag_full
	ld hl, .ReceivedMasterBallText
	call PrintText
	SetEvent EVENT_GOT_MASTER_BALL
	jr .done
.bag_full
	ld hl, .NoRoomText
	call PrintText
	jr .done
.got_item
	ld hl, .MasterBallDescriptionText
	call PrintText
.done
	jp TextScriptEnd

.Text:
	text_far _SilphCo11FSilphPresidentText
	text_end

.ReceivedMasterBallText:
	text_far _SilphCo11FSilphPresidentReceivedMasterBallText
	sound_get_key_item
	text_end

.MasterBallDescriptionText:
	text_far _SilphCo11FSilphPresidentMasterBallDescriptionText
	text_end

.NoRoomText:
	text_far _SilphCo11FSilphPresidentNoRoomText
	text_end

SilphCo11FBeautyText:
	text_far _SilphCo11FBeautyText
	text_end

SilphCo11FGiovanniText:
	text_far _SilphCo11FGiovanniText
	text_end

SilphCo11FGiovanniILostAgainText:
	text_far _SilphCo11FGiovanniILostAgainText
	text_end

SilphCo11FGiovanniYouRuinedOurPlansText:
	text_far _SilphCo11FGiovanniYouRuinedOurPlansText
	text_end

SilphCo11FRocket1Text:
	text_asm
	ld hl, SilphCo11TrainerHeader0
	call TalkToTrainer
	jp TextScriptEnd

SilphCo11FRocket1BattleText:
	text_far _SilphCo11FRocket1BattleText
	text_end

SilphCo11FRocket1EndBattleText:
	text_far _SilphCo11FRocket1EndBattleText
	text_end

SilphCo11FRocket1AfterBattleText:
	text_far _SilphCo11FRocket1AfterBattleText
	text_end

SilphCo11FRocket2Text:
	text_asm
	ld hl, SilphCo11TrainerHeader1
	call TalkToTrainer
	jp TextScriptEnd

SilphCo11FRocket2BattleText:
	text_far _SilphCo11FRocket2BattleText
	text_end

SilphCo11FRocket2EndBattleText:
	text_far _SilphCo11FRocket2EndBattleText
	text_end

SilphCo11FRocket2AfterBattleText:
	text_far _SilphCo11FRocket2AfterBattleText
	text_end

SilphCo11FPorygonText: ; unreferenced
	text_asm
	ld hl, .Text
	call PrintText
	ld a, PORYGON
	call DisplayPokedex
	jp TextScriptEnd

.Text:
	text_far _SilphCo11FPorygonText
	text_end
