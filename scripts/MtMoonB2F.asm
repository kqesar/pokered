MtMoonB2F_Script:
	call EnableAutoTextBoxDrawing
	ld hl, MtMoon3TrainerHeaders
	ld de, MtMoonB2F_ScriptPointers
	ld a, [wMtMoonB2FCurScript]
	call ExecuteCurMapScriptInTable
	ld [wMtMoonB2FCurScript], a
	CheckEvent EVENT_BEAT_MT_MOON_EXIT_SUPER_NERD
	ret z
	ld hl, MtMoonB2FFossilAreaCoords
	call ArePlayerCoordsInArray
	jr nc, .enable_battles
	ld hl, wStatusFlags4
	set BIT_NO_BATTLES, [hl]
	ret
.enable_battles
	ld hl, wStatusFlags4
	res BIT_NO_BATTLES, [hl]
	ret

MtMoonB2FFossilAreaCoords:
	dbmapcoord 11,  5
	dbmapcoord 12,  5
	dbmapcoord 13,  5
	dbmapcoord 14,  5
	dbmapcoord 11,  6
	dbmapcoord 12,  6
	dbmapcoord 13,  6
	dbmapcoord 14,  6
	dbmapcoord 11,  7
	dbmapcoord 12,  7
	dbmapcoord 13,  7
	dbmapcoord 14,  7
	dbmapcoord 11,  8
	dbmapcoord 12,  8
	dbmapcoord 13,  8
	dbmapcoord 14,  8
	db -1 ; end

MtMoonB2FResetScripts:
	xor a ; SCRIPT_MTMOONB2F_DEFAULT
	ld [wJoyIgnore], a
	ld [wMtMoonB2FCurScript], a
	ld [wCurMapScript], a
	ret

MtMoonB2F_ScriptPointers:
	def_script_pointers
	dw_const MtMoonB2FDefaultScript,                   SCRIPT_MTMOONB2F_DEFAULT
	dw_const DisplayEnemyTrainerTextAndStartBattle,    SCRIPT_MTMOONB2F_START_BATTLE
	dw_const EndTrainerBattle,                         SCRIPT_MTMOONB2F_END_BATTLE
	dw_const MtMoonB2FDefeatedSuperNerdScript,         SCRIPT_MTMOONB2F_DEFEATED_SUPER_NERD
	dw_const MtMoonB2FMoveSuperNerdScript,             SCRIPT_MTMOONB2F_MOVE_SUPER_NERD
	dw_const MtMoonB2FSuperNerdTakesOtherFossilScript, SCRIPT_MTMOONB2F_SUPER_NERD_TAKES_OTHER_FOSSIL
	dw_const MtMoonB2FJessieJamesMoveJessieScript,     SCRIPT_MTMOONB2F_JESSIE_JAMES_MOVE_JESSIE
	dw_const MtMoonB2FJessieJamesMoveJamesScript,      SCRIPT_MTMOONB2F_JESSIE_JAMES_MOVE_JAMES
	dw_const MtMoonB2FJessieJamesChallengeScript,      SCRIPT_MTMOONB2F_JESSIE_JAMES_CHALLENGE
	dw_const MtMoonB2FJessieJamesAfterBattleScript,    SCRIPT_MTMOONB2F_JESSIE_JAMES_AFTER_BATTLE
	dw_const MtMoonB2FJessieJamesBlastOffScript,       SCRIPT_MTMOONB2F_JESSIE_JAMES_BLAST_OFF
	dw_const MtMoonB2FJessieJamesEndScript,            SCRIPT_MTMOONB2F_JESSIE_JAMES_END

MtMoonB2FDefaultScript:
	CheckEvent EVENT_BEAT_MT_MOON_3_JESSIE_JAMES
	jr nz, .no_jessie_james
	call MtMoonB2FEncounterJessieJamesScript
	ret c ; the scene has started: nothing else this frame
.no_jessie_james
	CheckEvent EVENT_BEAT_MT_MOON_EXIT_SUPER_NERD
	jp nz, MtMoonB2FCheckGotAFossil
	ld a, [wYCoord]
	cp 8
	jp nz, MtMoonB2FCheckGotAFossil
	ld a, [wXCoord]
	cp 13
	jp nz, MtMoonB2FCheckGotAFossil
	xor a
	ldh [hJoyHeld], a
	ld a, TEXT_MTMOONB2F_SUPER_NERD
	ldh [hTextID], a
	jp DisplayTextID

MtMoonB2FCheckGotAFossil:
	CheckEitherEventSet EVENT_GOT_DOME_FOSSIL, EVENT_GOT_HELIX_FOSSIL
	jp z, CheckFightingMapTrainers
	ret

MtMoonB2FDefeatedSuperNerdScript:
	ld a, [wIsInBattle]
	cp LOST_BATTLE
	jp z, MtMoonB2FResetScripts
	call UpdateSprites
	call Delay3
	SetEvent EVENT_BEAT_MT_MOON_EXIT_SUPER_NERD
	xor a
	ld [wJoyIgnore], a
	ld a, SCRIPT_MTMOONB2F_DEFAULT
	ld [wMtMoonB2FCurScript], a
	ld [wCurMapScript], a
	ret

MtMoonB2FMoveSuperNerdScript:
	ld a, MTMOONB2F_SUPER_NERD
	ldh [hSpriteIndex], a
	call SetSpriteMovementBytesToFF
	ld hl, MtMoonB2FPlayerNearDomeFossilCoords
	call ArePlayerCoordsInArray
	jr c, .player_near_dome_fossil
	ld hl, MtMoonB2FPlayerNearHelixFossilCoords
	call ArePlayerCoordsInArray
	jp nc, CheckFightingMapTrainers
	ld de, MtMoon3FSuperNerdMoveUpMovementData
	jr .continue
.player_near_dome_fossil
	ld de, MtMoon3FSuperNerdMoveRightMovementData
.continue
	ld a, MTMOONB2F_SUPER_NERD
	ldh [hSpriteIndex], a
	call MoveSprite
	ld a, SCRIPT_MTMOONB2F_SUPER_NERD_TAKES_OTHER_FOSSIL
	ld [wMtMoonB2FCurScript], a
	ld [wCurMapScript], a
	ret

MtMoonB2FPlayerNearDomeFossilCoords:
	dbmapcoord 12,  7
	dbmapcoord 11,  6
	dbmapcoord 12,  5
	db -1 ; end

MtMoonB2FPlayerNearHelixFossilCoords:
	dbmapcoord 13,  7
	dbmapcoord 14,  6
	dbmapcoord 14,  5
	db -1 ; end

MtMoon3FSuperNerdMoveRightMovementData:
	db NPC_MOVEMENT_RIGHT
MtMoon3FSuperNerdMoveUpMovementData:
	db NPC_MOVEMENT_UP
	db -1 ; end

MtMoonB2FSuperNerdTakesOtherFossilScript:
	ld a, [wStatusFlags5]
	bit BIT_SCRIPTED_NPC_MOVEMENT, a
	ret nz
	ld a, PAD_CTRL_PAD
	ld [wJoyIgnore], a
	ld a, $1
	ld [wDoNotWaitForButtonPressAfterDisplayingText], a
	ld a, TEXT_MTMOONB2F_SUPER_NERD_THEN_THIS_IS_MINE
	ldh [hTextID], a
	call DisplayTextID
	CheckEvent EVENT_GOT_DOME_FOSSIL
	jr z, .got_dome_fossil
	ld a, TOGGLE_MT_MOON_B2F_FOSSIL_2
	jr .continue
.got_dome_fossil
	ld a, TOGGLE_MT_MOON_B2F_FOSSIL_1
.continue
	ld [wToggleableObjectIndex], a
	predef HideObject
	xor a
	ld [wJoyIgnore], a
	ld a, SCRIPT_MTMOONB2F_DEFAULT
	ld [wMtMoonB2FCurScript], a
	ld [wCurMapScript], a
	ret

; Jessie, James and Meowth (B10.3, docs/jessie-james.md). As in pokeyellow: the player steps on (3, 5) on the way into the
; north-west room; they run in from the east and surround the player's next cell (3, 4): Jessie (3, 3), James (4, 4),
; and Meowth jumps in at (4, 3).
MtMoonB2FEncounterJessieJamesScript:
	ld a, [wXCoord]
	cp 3
	jr nz, .no
	ld a, [wYCoord]
	cp 5
	jr nz, .no
	jj_music
	xor a
	ldh [hJoyHeld], a
	jj_lock_text
	jj_snap_follower
	jj_show TOGGLE_MT_MOON_B2F_JESSIE
	call MtMoonB2FJessieJamesUpdateSprites
	jj_show TOGGLE_MT_MOON_B2F_JAMES
	call MtMoonB2FJessieJamesUpdateSprites
	ld a, $1
	ld [wDoNotWaitForButtonPressAfterDisplayingText], a
	ld a, TEXT_MTMOONB2F_JESSIE_JAMES_HALT
	ldh [hTextID], a
	call DisplayTextID
	xor a
	ld [wDoNotWaitForButtonPressAfterDisplayingText], a
	ld a, $1
	ld [wSimulatedJoypadStatesIndex], a
	ld a, PAD_UP
	ld [wSimulatedJoypadStatesEnd], a
	call StartSimulatingJoypadStates
	jj_lock_all
	ld a, SCRIPT_MTMOONB2F_JESSIE_JAMES_MOVE_JESSIE
	ld [wMtMoonB2FCurScript], a
	ld [wCurMapScript], a
	scf
	ret
.no
	and a
	ret

MtMoonB2FJessieJamesUpdateSprites:
	call UpdateSprites
	jp Delay3

MtMoonB2FJessieMovementData:
	db NPC_MOVEMENT_LEFT
MtMoonB2FJamesMovementData:
	db NPC_MOVEMENT_LEFT
	db NPC_MOVEMENT_LEFT
	db NPC_MOVEMENT_LEFT
	db NPC_MOVEMENT_LEFT
	db NPC_MOVEMENT_LEFT
	db -1 ; end

MtMoonB2FJessieJamesMoveJessieScript:
	jj_lock_all
	ld a, [wSimulatedJoypadStatesIndex]
	and a
	ret nz
	call Delay3
	jj_move MTMOONB2F_JESSIE, MtMoonB2FJessieMovementData
	ld a, SCRIPT_MTMOONB2F_JESSIE_JAMES_MOVE_JAMES
	jp MtMoonB2FJessieJamesSetScript

MtMoonB2FJessieJamesMoveJamesScript:
	jj_lock_all
	jj_wait_move
	jj_face MTMOONB2F_JESSIE, SPRITE_FACING_DOWN
	jj_move MTMOONB2F_JAMES, MtMoonB2FJamesMovementData
	ld a, SCRIPT_MTMOONB2F_JESSIE_JAMES_CHALLENGE
	jp MtMoonB2FJessieJamesSetScript

MtMoonB2FJessieJamesChallengeScript:
	jj_lock_all
	jj_wait_move
	jj_face MTMOONB2F_JAMES, SPRITE_FACING_LEFT
	jj_show TOGGLE_MT_MOON_B2F_MEOWTH
	ld a, MEOWTH
	call PlayCry
	call MtMoonB2FJessieJamesUpdateSprites
	jj_lock_text
	ld a, TEXT_MTMOONB2F_JESSIE_JAMES_CHALLENGE
	ldh [hTextID], a
	call DisplayTextID
	jj_start_battle 1, MtMoonB2FJessieJamesEndBattleText
	ld a, SCRIPT_MTMOONB2F_JESSIE_JAMES_AFTER_BATTLE
	jp MtMoonB2FJessieJamesSetScript

MtMoonB2FJessieJamesAfterBattleScript:
	jj_lock_all
	ld a, [wIsInBattle]
	cp LOST_BATTLE
	jr z, MtMoonB2FJessieJamesLostScript
	jj_face MTMOONB2F_JESSIE, SPRITE_FACING_DOWN
	jj_face MTMOONB2F_JAMES, SPRITE_FACING_DOWN
	jj_face MTMOONB2F_MEOWTH, SPRITE_FACING_DOWN
	jj_lock_text
	ld a, $1
	ld [wDoNotWaitForButtonPressAfterDisplayingText], a
	ld a, TEXT_MTMOONB2F_JESSIE_JAMES_BLAST_OFF
	ldh [hTextID], a
	call DisplayTextID
	xor a
	ld [wDoNotWaitForButtonPressAfterDisplayingText], a
	jj_music
	jj_lock_all
	ld a, SCRIPT_MTMOONB2F_JESSIE_JAMES_BLAST_OFF
	jp MtMoonB2FJessieJamesSetScript

MtMoonB2FJessieJamesBlastOffScript:
	jj_lock_all
	call GBFadeOutToBlack
	call MtMoonB2FHideJessieJames
	call MtMoonB2FJessieJamesUpdateSprites
	call GBFadeInFromBlack
	ld a, SCRIPT_MTMOONB2F_JESSIE_JAMES_END
	jp MtMoonB2FJessieJamesSetScript

MtMoonB2FJessieJamesEndScript:
	call PlayDefaultMusic
	xor a
	ldh [hJoyHeld], a
	ld [wJoyIgnore], a
	SetEvent EVENT_BEAT_MT_MOON_3_JESSIE_JAMES
	ld a, SCRIPT_MTMOONB2F_DEFAULT
MtMoonB2FJessieJamesSetScript:
	ld [wMtMoonB2FCurScript], a
	ld [wCurMapScript], a
	ret

; Whiteout: they are gone and nothing is set, so the scene plays again the next time the player steps on (3, 5).
MtMoonB2FJessieJamesLostScript:
	call MtMoonB2FHideJessieJames
	jp MtMoonB2FResetScripts

MtMoonB2FHideJessieJames:
	jj_hide TOGGLE_MT_MOON_B2F_JESSIE
	jj_hide TOGGLE_MT_MOON_B2F_JAMES
	jj_hide TOGGLE_MT_MOON_B2F_MEOWTH
	ret

MtMoonB2F_TextPointers:
	def_text_pointers
	dw_const MtMoonB2FSuperNerdText,               TEXT_MTMOONB2F_SUPER_NERD
	dw_const MtMoonB2FRocket1Text,                 TEXT_MTMOONB2F_ROCKET1
	dw_const MtMoonB2FRocket2Text,                 TEXT_MTMOONB2F_ROCKET2
	dw_const MtMoonB2FRocket3Text,                 TEXT_MTMOONB2F_ROCKET3
	dw_const MtMoonB2FRocket4Text,                 TEXT_MTMOONB2F_ROCKET4
	dw_const MtMoonB2FDomeFossilText,              TEXT_MTMOONB2F_DOME_FOSSIL
	dw_const MtMoonB2FHelixFossilText,             TEXT_MTMOONB2F_HELIX_FOSSIL
	dw_const PickUpItemText,                       TEXT_MTMOONB2F_HP_UP
	dw_const PickUpItemText,                       TEXT_MTMOONB2F_TM_MEGA_PUNCH
	dw_const MtMoonB2FJessieJamesText,             TEXT_MTMOONB2F_JESSIE
	dw_const MtMoonB2FJessieJamesText,             TEXT_MTMOONB2F_JAMES
	dw_const MtMoonB2FJessieJamesText,             TEXT_MTMOONB2F_MEOWTH
	dw_const MtMoonB2FSuperNerdThenThisIsMineText, TEXT_MTMOONB2F_SUPER_NERD_THEN_THIS_IS_MINE
	dw_const MtMoonB2FJessieJamesHaltText,         TEXT_MTMOONB2F_JESSIE_JAMES_HALT
	dw_const MtMoonB2FJessieJamesChallengeText,    TEXT_MTMOONB2F_JESSIE_JAMES_CHALLENGE
	dw_const MtMoonB2FJessieJamesBlastOffText,     TEXT_MTMOONB2F_JESSIE_JAMES_BLAST_OFF

MtMoon3TrainerHeaders:
	def_trainers 2
MtMoon3TrainerHeader0:
	trainer EVENT_BEAT_MT_MOON_3_TRAINER_0, 4, MtMoonB2FRocket1BattleText, MtMoonB2FRocket1EndBattleText, MtMoonB2FRocket1AfterBattleText
MtMoon3TrainerHeader1:
	trainer EVENT_BEAT_MT_MOON_3_TRAINER_1, 4, MtMoonB2FRocket2BattleText, MtMoonB2FRocket2EndBattleText, MtMoonB2FRocket2AfterBattleText
MtMoon3TrainerHeader2:
	trainer EVENT_BEAT_MT_MOON_3_TRAINER_2, 4, MtMoonB2FRocket3BattleText, MtMoonB2FRocket3EndBattleText, MtMoonB2FRocket3AfterBattleText
MtMoon3TrainerHeader3:
	trainer EVENT_BEAT_MT_MOON_3_TRAINER_3, 4, MtMoonB2FRocket4BattleText, MtMoonB2FRocket4EndBattleText, MtMoonB2FRocket4AfterBattleText
	db -1 ; end

; The three have nothing to say when they are on screen (the scene runs from the map script).
MtMoonB2FJessieJamesText:
	text_end

MtMoonB2FJessieJamesHaltText:
	text_far _MtMoonJessieJamesText1
	text_asm
	jj_surprise_text_end PLAYER_DIR_UP
	jp TextScriptEnd

MtMoonB2FJessieJamesChallengeText:
	text_far _MtMoonJessieJamesText2
	text_end

MtMoonB2FJessieJamesEndBattleText:
	text_far _MtMoonJessieJamesText3
	text_end

MtMoonB2FJessieJamesBlastOffText:
	text_far _MtMoonJessieJamesText4
	text_asm
	ld c, 64
	call DelayFrames
	jp TextScriptEnd

MtMoonB2FSuperNerdText:
	text_asm
	CheckEvent EVENT_BEAT_MT_MOON_EXIT_SUPER_NERD
	jr z, .beat_super_nerd
	CheckEitherEventSet EVENT_GOT_DOME_FOSSIL, EVENT_GOT_HELIX_FOSSIL, 1
	jr nz, .got_a_fossil
	ld hl, MtMoonB2fSuperNerdEachTakeOneText
	call PrintText
	jr .done
.beat_super_nerd
	ld hl, MtMoonB2FSuperNerdTheyreBothMineText
	call PrintText
	ld hl, wStatusFlags3
	set BIT_TALKED_TO_TRAINER, [hl]
	set BIT_PRINT_END_BATTLE_TEXT, [hl]
	ld hl, MtMoonB2FSuperNerdOkIllShareText
	ld de, MtMoonB2FSuperNerdOkIllShareText
	call SaveEndBattleTextPointers
	ldh a, [hSpriteIndex]
	ld [wSpriteIndex], a
	call EngageMapTrainer
	call InitBattleEnemyParameters
	ld a, SCRIPT_MTMOONB2F_DEFEATED_SUPER_NERD
	ld [wMtMoonB2FCurScript], a
	ld [wCurMapScript], a
	jr .done
.got_a_fossil
	ld hl, MtMoonB2FSuperNerdTheresAPokemonLabText
	call PrintText
.done
	jp TextScriptEnd

MtMoonB2FRocket1Text:
	text_asm
	ld hl, MtMoon3TrainerHeader0
	call TalkToTrainer
	jp TextScriptEnd

MtMoonB2FRocket2Text:
	text_asm
	ld hl, MtMoon3TrainerHeader1
	call TalkToTrainer
	jp TextScriptEnd

MtMoonB2FRocket3Text:
	text_asm
	ld hl, MtMoon3TrainerHeader2
	call TalkToTrainer
	jp TextScriptEnd

MtMoonB2FRocket4Text:
	text_asm
	ld hl, MtMoon3TrainerHeader3
	call TalkToTrainer
	jp TextScriptEnd

MtMoonB2FDomeFossilText:
	text_asm
	ld a, $1
	ld [wDoNotWaitForButtonPressAfterDisplayingText], a
	ld hl, .YouWantText
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jr nz, .done
	lb bc, DOME_FOSSIL, 1
	call GiveItem
	jp nc, MtMoonB2FYouHaveNoRoomText
	call MtMoonB2FReceivedFossilText
	ld a, TOGGLE_MT_MOON_B2F_FOSSIL_1
	ld [wToggleableObjectIndex], a
	predef HideObject
	SetEvent EVENT_GOT_DOME_FOSSIL
	ld a, SCRIPT_MTMOONB2F_MOVE_SUPER_NERD
	ld [wMtMoonB2FCurScript], a
	ld [wCurMapScript], a
.done
	jp TextScriptEnd

.YouWantText:
	text_far _MtMoonB2FDomeFossilYouWantText
	text_end

MtMoonB2FHelixFossilText:
	text_asm
	ld a, $1
	ld [wDoNotWaitForButtonPressAfterDisplayingText], a
	ld hl, .YouWantText
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jr nz, .done
	lb bc, HELIX_FOSSIL, 1
	call GiveItem
	jp nc, MtMoonB2FYouHaveNoRoomText
	call MtMoonB2FReceivedFossilText
	ld a, TOGGLE_MT_MOON_B2F_FOSSIL_2
	ld [wToggleableObjectIndex], a
	predef HideObject
	SetEvent EVENT_GOT_HELIX_FOSSIL
	ld a, SCRIPT_MTMOONB2F_MOVE_SUPER_NERD
	ld [wMtMoonB2FCurScript], a
	ld [wCurMapScript], a
.done
	jp TextScriptEnd

.YouWantText:
	text_far _MtMoonB2FHelixFossilYouWantText
	text_end

MtMoonB2FReceivedFossilText:
	ld hl, .Text
	jp PrintText

.Text:
	text_far _MtMoonB2FReceivedFossilText
	sound_get_key_item
	text_waitbutton
	text_end

MtMoonB2FYouHaveNoRoomText:
	ld hl, .Text
	call PrintText
	jp TextScriptEnd

.Text:
	text_far _MtMoonB2FYouHaveNoRoomText
	text_waitbutton
	text_end

MtMoonB2FSuperNerdTheyreBothMineText:
	text_far _MtMoonB2FSuperNerdTheyreBothMineText
	text_end

MtMoonB2FSuperNerdOkIllShareText:
	text_far _MtMoonB2FSuperNerdOkIllShareText
	text_end

MtMoonB2fSuperNerdEachTakeOneText:
	text_far _MtMoonB2fSuperNerdEachTakeOneText
	text_end

MtMoonB2FSuperNerdTheresAPokemonLabText:
	text_far _MtMoonB2FSuperNerdTheresAPokemonLabText
	text_end

MtMoonB2FSuperNerdThenThisIsMineText:
	text_far _MtMoonB2FSuperNerdThenThisIsMineText
	sound_get_key_item
	text_end

MtMoonB2FRocket1BattleText:
	text_far _MtMoonB2FRocket1BattleText
	text_end

MtMoonB2FRocket1EndBattleText:
	text_far _MtMoonB2FRocket1EndBattleText
	text_end

MtMoonB2FRocket1AfterBattleText:
	text_far _MtMoonB2FRocket1AfterBattleText
	text_end

MtMoonB2FRocket2BattleText:
	text_far _MtMoonB2FRocket2BattleText
	text_end

MtMoonB2FRocket2EndBattleText:
	text_far _MtMoonB2FRocket2EndBattleText
	text_end

MtMoonB2FRocket2AfterBattleText:
	text_far _MtMoonB2FRocket2AfterBattleText
	text_end

MtMoonB2FRocket3BattleText:
	text_far _MtMoonB2FRocket3BattleText
	text_end

MtMoonB2FRocket3EndBattleText:
	text_far _MtMoonB2FRocket3EndBattleText
	text_end

MtMoonB2FRocket3AfterBattleText:
	text_far _MtMoonB2FRocket3AfterBattleText
	text_end

MtMoonB2FRocket4BattleText:
	text_far _MtMoonB2FRocket4BattleText
	text_end

MtMoonB2FRocket4EndBattleText:
	text_far _MtMoonB2FRocket4EndBattleText
	text_end

MtMoonB2FRocket4AfterBattleText:
	text_far _MtMoonB2FRocket4AfterBattleText
	text_end
