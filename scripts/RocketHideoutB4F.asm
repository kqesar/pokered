RocketHideoutB4F_Script:
	call RocketHideoutB4FDoorCallbackScript
	call EnableAutoTextBoxDrawing
	ld hl, RocketHideout4TrainerHeaders
	ld de, RocketHideoutB4F_ScriptPointers
	ld a, [wRocketHideoutB4FCurScript]
	call ExecuteCurMapScriptInTable
	ld [wRocketHideoutB4FCurScript], a
	ret

RocketHideoutB4FDoorCallbackScript:
	ld hl, wCurrentMapScriptFlags
	bit BIT_CUR_MAP_LOADED_1, [hl]
	res BIT_CUR_MAP_LOADED_1, [hl]
	ret z
	CheckEvent EVENT_ROCKET_HIDEOUT_4_DOOR_UNLOCKED
	jr nz, .door_already_unlocked
	ld a, $2d ; Door block: it opens when Jessie and James come through it (RocketHideoutB4FEncounterJessieJamesScript)
	jr .set_block
.door_already_unlocked
	ld a, $e ; Floor block
.set_block
	ld [wNewTileBlockID], a
	lb bc, 5, 12
	predef_jump ReplaceTileBlock

RocketHideoutB4FSetDefaultScript:
	xor a
	ld [wJoyIgnore], a
	ld [wRocketHideoutB4FCurScript], a
	ld [wCurMapScript], a
	ret

RocketHideoutB4F_ScriptPointers:
	def_script_pointers
	dw_const RocketHideoutB4FDefaultScript,         SCRIPT_ROCKETHIDEOUTB4F_DEFAULT
	dw_const DisplayEnemyTrainerTextAndStartBattle, SCRIPT_ROCKETHIDEOUTB4F_START_BATTLE
	dw_const EndTrainerBattle,                      SCRIPT_ROCKETHIDEOUTB4F_END_BATTLE
	dw_const RocketHideoutB4FBeatGiovanniScript,    SCRIPT_ROCKETHIDEOUTB4F_BEAT_GIOVANNI
	dw_const RocketHideoutB4FJessieJamesMoveJamesScript,   SCRIPT_ROCKETHIDEOUTB4F_JESSIE_JAMES_MOVE_JAMES
	dw_const RocketHideoutB4FJessieJamesMoveJessieScript,  SCRIPT_ROCKETHIDEOUTB4F_JESSIE_JAMES_MOVE_JESSIE
	dw_const RocketHideoutB4FJessieJamesChallengeScript,   SCRIPT_ROCKETHIDEOUTB4F_JESSIE_JAMES_CHALLENGE
	dw_const RocketHideoutB4FJessieJamesAfterBattleScript, SCRIPT_ROCKETHIDEOUTB4F_JESSIE_JAMES_AFTER_BATTLE
	dw_const RocketHideoutB4FJessieJamesBlastOffScript,    SCRIPT_ROCKETHIDEOUTB4F_JESSIE_JAMES_BLAST_OFF
	dw_const RocketHideoutB4FJessieJamesEndScript,         SCRIPT_ROCKETHIDEOUTB4F_JESSIE_JAMES_END

RocketHideoutB4FDefaultScript:
	CheckEvent EVENT_BEAT_ROCKET_HIDEOUT_4_JESSIE_JAMES
	jr nz, .no_jessie_james
	CheckEvent EVENT_BEAT_ROCKET_HIDEOUT_GIOVANNI
	jr nz, .no_jessie_james ; (an older save: Giovanni is down already)
	call RocketHideoutB4FEncounterJessieJamesScript
	ret c
.no_jessie_james
	jp CheckFightingMapTrainers

; Jessie, James and Meowth (B10.3, docs/jessie-james.md). As in pokeyellow they wait behind Giovanni's door and meet the
; player at the lift exit, on (24, 14) or (25, 14). Red had two grunts and the door there: the pair replace the grunts (as
; in Yellow) and the door opens for them. The door is only reachable from (24, 12) and (25, 12), so the scene starts on
; any of the cells x = 24 / 25, y = 12-14 (a player who walked round the lift exit meets them too), and they stop in
; front of and beside the player whatever the row.
RocketHideoutB4FEncounterJessieJamesScript:
	ld a, [wYCoord]
	cp 12
	jp c, .no
	cp 15
	jp nc, .no
	ResetEvent EVENT_ROCKET_HIDEOUT_4_JESSIE_JAMES_ON_LEFT
	ld a, [wXCoord]
	cp 24
	jr z, .got_side
	cp 25
	jr nz, .no
	SetEvent EVENT_ROCKET_HIDEOUT_4_JESSIE_JAMES_ON_LEFT
.got_side
	xor a
	ldh [hJoyHeld], a
	jj_lock_text
	jj_snap_follower
	SetEvent EVENT_ROCKET_HIDEOUT_4_DOOR_UNLOCKED
	ld a, SFX_GO_INSIDE
	call PlaySound
	call WaitForSoundToFinish ; the door is heard: jj_music stops every channel, the sound effect included
	jj_music
	ld a, $e ; Floor block
	ld [wNewTileBlockID], a
	lb bc, 5, 12
	predef ReplaceTileBlock
	call RocketHideoutB4FJessieJamesUpdateSprites
	jj_show TOGGLE_ROCKET_HIDEOUT_B4F_JAMES
	jj_show TOGGLE_ROCKET_HIDEOUT_B4F_JESSIE
	call RocketHideoutB4FJessieJamesUpdateSprites
	ld a, $1
	ld [wDoNotWaitForButtonPressAfterDisplayingText], a
	ld a, TEXT_ROCKETHIDEOUTB4F_JESSIE_JAMES_HALT
	ldh [hTextID], a
	call DisplayTextID
	xor a
	ld [wDoNotWaitForButtonPressAfterDisplayingText], a
	jj_lock_all
	ld a, SCRIPT_ROCKETHIDEOUTB4F_JESSIE_JAMES_MOVE_JAMES
	ld [wRocketHideoutB4FCurScript], a
	ld [wCurMapScript], a
	scf
	ret
.no
	and a
	ret

RocketHideoutB4FJessieJamesUpdateSprites:
	call UpdateSprites
	jp Delay3

RocketHideoutB4FJessieJamesDownMovementData:
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_DOWN
	db NPC_MOVEMENT_DOWN
	db -1 ; end

; de = the walk down from y = 10 of Jessie (b = 1) or James (b = 0): to the player's row (beside the player) or to the one
; before (in front). The player on x = 24: James is beside (the long walk), Jessie in front; on x = 25 the other way round.
RocketHideoutB4FJessieJamesGetMovement:
	ld c, 0
	CheckEvent EVENT_ROCKET_HIDEOUT_4_JESSIE_JAMES_ON_LEFT
	jr z, .got_side
	inc c
.got_side
	ld a, b
	xor c ; 0 = the long walk, 1 = the short one
	add 14
	ld b, a
	ld a, [wYCoord]
	ld e, a
	ld a, b
	sub e
	ld e, a
	ld d, 0
	ld hl, RocketHideoutB4FJessieJamesDownMovementData
	add hl, de
	ld d, h
	ld e, l
	ret

RocketHideoutB4FJessieJamesMoveJamesScript:
	ld b, 0
	call RocketHideoutB4FJessieJamesGetMovement
	ld a, ROCKETHIDEOUTB4F_JAMES
	ldh [hSpriteIndex], a
	call MoveSprite
	jj_lock_all
	ld a, SCRIPT_ROCKETHIDEOUTB4F_JESSIE_JAMES_MOVE_JESSIE
	jp RocketHideoutB4FJessieJamesSetScript

RocketHideoutB4FJessieJamesMoveJessieScript:
	jj_lock_all
	jj_wait_move
	ld a, SPRITE_FACING_LEFT
	CheckEvent EVENT_ROCKET_HIDEOUT_4_JESSIE_JAMES_ON_LEFT
	jr z, .james_facing
	ld a, SPRITE_FACING_DOWN
.james_facing
	ld b, a
	ld a, $2
	ld [wSpriteStateData1 + ROCKETHIDEOUTB4F_JAMES * SPRITESTATEDATA1_LENGTH + SPRITESTATEDATA1_MOVEMENTSTATUS], a
	ld a, b
	ld [wSpriteStateData1 + ROCKETHIDEOUTB4F_JAMES * SPRITESTATEDATA1_LENGTH + SPRITESTATEDATA1_FACINGDIRECTION], a
	ld b, 1
	call RocketHideoutB4FJessieJamesGetMovement
	ld a, ROCKETHIDEOUTB4F_JESSIE
	ldh [hSpriteIndex], a
	call MoveSprite
	ld a, SCRIPT_ROCKETHIDEOUTB4F_JESSIE_JAMES_CHALLENGE
	jp RocketHideoutB4FJessieJamesSetScript

RocketHideoutB4FJessieJamesChallengeScript:
	jj_lock_all
	jj_wait_move
	ld a, SPRITE_FACING_DOWN
	CheckEvent EVENT_ROCKET_HIDEOUT_4_JESSIE_JAMES_ON_LEFT
	jr z, .jessie_facing
	ld a, SPRITE_FACING_RIGHT
.jessie_facing
	ld b, a
	ld a, $2
	ld [wSpriteStateData1 + ROCKETHIDEOUTB4F_JESSIE * SPRITESTATEDATA1_LENGTH + SPRITESTATEDATA1_MOVEMENTSTATUS], a
	ld a, b
	ld [wSpriteStateData1 + ROCKETHIDEOUTB4F_JESSIE * SPRITESTATEDATA1_LENGTH + SPRITESTATEDATA1_FACINGDIRECTION], a
	jj_show TOGGLE_ROCKET_HIDEOUT_B4F_MEOWTH
	ld a, MEOWTH
	call PlayCry
	call RocketHideoutB4FJessieJamesUpdateSprites
	jj_lock_text
	ld a, TEXT_ROCKETHIDEOUTB4F_JESSIE_JAMES_CHALLENGE
	ldh [hTextID], a
	call DisplayTextID
	jj_start_battle 2, RocketHideoutB4FJessieJamesEndBattleText
	ld a, SCRIPT_ROCKETHIDEOUTB4F_JESSIE_JAMES_AFTER_BATTLE
	jp RocketHideoutB4FJessieJamesSetScript

RocketHideoutB4FJessieJamesAfterBattleScript:
	jj_lock_all
	ld a, [wIsInBattle]
	cp LOST_BATTLE
	jr z, RocketHideoutB4FJessieJamesLostScript
	jj_face ROCKETHIDEOUTB4F_JESSIE, SPRITE_FACING_DOWN
	jj_face ROCKETHIDEOUTB4F_JAMES, SPRITE_FACING_DOWN
	jj_face ROCKETHIDEOUTB4F_MEOWTH, SPRITE_FACING_DOWN
	jj_lock_text
	ld a, $1
	ld [wDoNotWaitForButtonPressAfterDisplayingText], a
	ld a, TEXT_ROCKETHIDEOUTB4F_JESSIE_JAMES_BLAST_OFF
	ldh [hTextID], a
	call DisplayTextID
	xor a
	ld [wDoNotWaitForButtonPressAfterDisplayingText], a
	jj_music
	jj_lock_all
	ld a, SCRIPT_ROCKETHIDEOUTB4F_JESSIE_JAMES_BLAST_OFF
	jp RocketHideoutB4FJessieJamesSetScript

RocketHideoutB4FJessieJamesBlastOffScript:
	jj_lock_all
	call GBFadeOutToBlack
	call RocketHideoutB4FHideJessieJames
	call RocketHideoutB4FJessieJamesUpdateSprites
	call GBFadeInFromBlack
	ld a, SCRIPT_ROCKETHIDEOUTB4F_JESSIE_JAMES_END
	jp RocketHideoutB4FJessieJamesSetScript

RocketHideoutB4FJessieJamesEndScript:
	call PlayDefaultMusic
	xor a
	ldh [hJoyHeld], a
	ld [wJoyIgnore], a
	SetEvent EVENT_BEAT_ROCKET_HIDEOUT_4_JESSIE_JAMES
	ld a, SCRIPT_ROCKETHIDEOUTB4F_DEFAULT
RocketHideoutB4FJessieJamesSetScript:
	ld [wRocketHideoutB4FCurScript], a
	ld [wCurMapScript], a
	ret

; Whiteout: they are gone, the door stays open and nothing else is set: the scene plays again from the lift exit.
RocketHideoutB4FJessieJamesLostScript:
	call RocketHideoutB4FHideJessieJames
	jp RocketHideoutB4FSetDefaultScript

RocketHideoutB4FHideJessieJames:
	jj_hide TOGGLE_ROCKET_HIDEOUT_B4F_JESSIE
	jj_hide TOGGLE_ROCKET_HIDEOUT_B4F_JAMES
	jj_hide TOGGLE_ROCKET_HIDEOUT_B4F_MEOWTH
	ret

RocketHideoutB4FBeatGiovanniScript:
	ld a, [wIsInBattle]
	cp LOST_BATTLE
	jp z, RocketHideoutB4FSetDefaultScript
	call UpdateSprites
	ld a, PAD_CTRL_PAD
	ld [wJoyIgnore], a
	SetEvent EVENT_BEAT_ROCKET_HIDEOUT_GIOVANNI
	ld a, TEXT_ROCKETHIDEOUTB4F_GIOVANNI_HOPE_WE_MEET_AGAIN
	ldh [hTextID], a
	call DisplayTextID
	call GBFadeOutToBlack
	ld a, TOGGLE_ROCKET_HIDEOUT_B4F_GIOVANNI
	ld [wToggleableObjectIndex], a
	predef HideObject
	ld a, TOGGLE_ROCKET_HIDEOUT_B4F_ITEM_4
	ld [wToggleableObjectIndex], a
	predef ShowObject
	call UpdateSprites
	call GBFadeInFromBlack
	xor a
	ld [wJoyIgnore], a
	ld hl, wCurrentMapScriptFlags
	set BIT_CUR_MAP_LOADED_1, [hl]
	ld a, SCRIPT_ROCKETHIDEOUTB4F_DEFAULT
	ld [wRocketHideoutB4FCurScript], a
	ld [wCurMapScript], a
	ret

RocketHideoutB4F_TextPointers:
	def_text_pointers
	dw_const RocketHideoutB4FGiovanniText,                TEXT_ROCKETHIDEOUTB4F_GIOVANNI
	dw_const RocketHideoutB4FJessieJamesText,             TEXT_ROCKETHIDEOUTB4F_JESSIE
	dw_const RocketHideoutB4FJessieJamesText,             TEXT_ROCKETHIDEOUTB4F_JAMES
	dw_const RocketHideoutB4FRocketText,                  TEXT_ROCKETHIDEOUTB4F_ROCKET
	dw_const PickUpItemText,                              TEXT_ROCKETHIDEOUTB4F_HP_UP
	dw_const PickUpItemText,                              TEXT_ROCKETHIDEOUTB4F_TM_RAZOR_WIND
	dw_const PickUpItemText,                              TEXT_ROCKETHIDEOUTB4F_IRON
	dw_const PickUpItemText,                              TEXT_ROCKETHIDEOUTB4F_SILPH_SCOPE
	dw_const PickUpItemText,                              TEXT_ROCKETHIDEOUTB4F_LIFT_KEY
	dw_const RocketHideoutB4FJessieJamesText,             TEXT_ROCKETHIDEOUTB4F_MEOWTH
	dw_const RocketHideoutB4FGiovanniHopeWeMeetAgainText, TEXT_ROCKETHIDEOUTB4F_GIOVANNI_HOPE_WE_MEET_AGAIN
	dw_const RocketHideoutB4FJessieJamesHaltText,         TEXT_ROCKETHIDEOUTB4F_JESSIE_JAMES_HALT
	dw_const RocketHideoutB4FJessieJamesChallengeText,    TEXT_ROCKETHIDEOUTB4F_JESSIE_JAMES_CHALLENGE
	dw_const RocketHideoutB4FJessieJamesBlastOffText,     TEXT_ROCKETHIDEOUTB4F_JESSIE_JAMES_BLAST_OFF

RocketHideout4TrainerHeaders:
	def_trainers 4 ; the Lift Key grunt is still object 4 and keeps his own flag (EVENT_BEAT_ROCKET_HIDEOUT_4_TRAINER_2)
RocketHideout4TrainerHeader2:
	trainer EVENT_BEAT_ROCKET_HIDEOUT_4_TRAINER_2, 1, RocketHideoutB4FRocketBattleText, RocketHideoutB4FRocketEndBattleText, RocketHideoutB4FRocketAfterBattleText
	db -1 ; end

RocketHideoutB4FGiovanniText:
	text_asm
	CheckEvent EVENT_BEAT_ROCKET_HIDEOUT_GIOVANNI
	jp nz, .beat_giovanni
	ld hl, .ImpressedYouGotHereText
	call PrintText
	ld hl, wStatusFlags3
	set BIT_TALKED_TO_TRAINER, [hl]
	set BIT_PRINT_END_BATTLE_TEXT, [hl]
	ld hl, .WhatCannotBeText
	ld de, .WhatCannotBeText
	call SaveEndBattleTextPointers
	ldh a, [hSpriteIndex]
	ld [wSpriteIndex], a
	call EngageMapTrainer
	call InitBattleEnemyParameters
	xor a
	ldh [hJoyHeld], a
	ld a, SCRIPT_ROCKETHIDEOUTB4F_BEAT_GIOVANNI
	ld [wRocketHideoutB4FCurScript], a
	ld [wCurMapScript], a
	jr .done
.beat_giovanni
	ld hl, RocketHideoutB4FGiovanniHopeWeMeetAgainText
	call PrintText
.done
	jp TextScriptEnd

.ImpressedYouGotHereText:
	text_far _RocketHideoutB4FGiovanniImpressedYouGotHereText
	text_end

.WhatCannotBeText:
	text_far _RocketHideoutB4FGiovanniWhatCannotBeText
	text_end

RocketHideoutB4FGiovanniHopeWeMeetAgainText:
	text_far _RocketHideoutB4FGiovanniHopeWeMeetAgainText
	text_end

RocketHideoutB4FRocketText:
	text_asm
	ld hl, RocketHideout4TrainerHeader2
	call TalkToTrainer
	jp TextScriptEnd

RocketHideoutB4FRocketBattleText:
	text_far _RocketHideoutB4FRocketBattleText
	text_end

RocketHideoutB4FRocketEndBattleText:
	text_far _RocketHideoutB4FRocketEndBattleText
	text_end

RocketHideoutB4FRocketAfterBattleText:
	text_asm
	ld hl, .Text
	call PrintText
	CheckAndSetEvent EVENT_ROCKET_DROPPED_LIFT_KEY
	jr nz, .done
	ld a, TOGGLE_ROCKET_HIDEOUT_B4F_ITEM_5
	ld [wToggleableObjectIndex], a
	predef ShowObject
.done
	jp TextScriptEnd

.Text:
	text_far _RocketHideoutB4FRocketAfterBattleText
	text_end

; The three have nothing to say when they are on screen (the scene runs from the map script).
RocketHideoutB4FJessieJamesText:
	text_end

RocketHideoutB4FJessieJamesHaltText:
	text_far _RocketHideoutJessieJamesText1
	text_asm
	jj_surprise_text_end PLAYER_DIR_UP
	jp TextScriptEnd

RocketHideoutB4FJessieJamesChallengeText:
	text_far _RocketHideoutJessieJamesText2
	text_end

RocketHideoutB4FJessieJamesEndBattleText:
	text_far _RocketHideoutJessieJamesText3
	text_end

RocketHideoutB4FJessieJamesBlastOffText:
	text_far _RocketHideoutJessieJamesText4
	text_asm
	ld c, 64
	call DelayFrames
	jp TextScriptEnd
