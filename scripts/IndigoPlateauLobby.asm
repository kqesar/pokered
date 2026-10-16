IndigoPlateauLobby_Script:
; GX: the generated battles have no trainer header, so EndTrainerBattle never runs:
; clear its flags here once back on the map
	ld hl, wStatusFlags3
	bit BIT_PRINT_END_BATTLE_TEXT, [hl]
	jr z, .noGeneratedBattle
	res BIT_PRINT_END_BATTLE_TEXT, [hl]
	res BIT_TALKED_TO_TRAINER, [hl]
.noGeneratedBattle
	call Serial_TryEstablishingExternallyClockedConnection
	call EnableAutoTextBoxDrawing
	ld hl, wCurrentMapScriptFlags
	bit BIT_CUR_MAP_LOADED_2, [hl]
	res BIT_CUR_MAP_LOADED_2, [hl]
	ret z
	ResetEvent EVENT_VICTORY_ROAD_1_BOULDER_ON_SWITCH
	; Reset Elite Four events if the player started challenging them before
	ld hl, wElite4Flags
	bit BIT_STARTED_ELITE_4, [hl]
	res BIT_STARTED_ELITE_4, [hl]
	ret z
	ResetEventRange INDIGO_PLATEAU_EVENTS_START, EVENT_LANCES_ROOM_LOCK_DOOR
	ret

IndigoPlateauLobby_TextPointers:
	def_text_pointers
	dw_const IndigoPlateauLobbyNurseText,            TEXT_INDIGOPLATEAULOBBY_NURSE
	dw_const IndigoPlateauLobbyGymGuideText,         TEXT_INDIGOPLATEAULOBBY_GYM_GUIDE
	dw_const IndigoPlateauLobbyCooltrainerFText,     TEXT_INDIGOPLATEAULOBBY_COOLTRAINER_F
	dw_const IndigoPlateauLobbyClerkText,            TEXT_INDIGOPLATEAULOBBY_CLERK
	dw_const IndigoPlateauLobbyLinkReceptionistText, TEXT_INDIGOPLATEAULOBBY_LINK_RECEPTIONIST
	dw_const IndigoPlateauLobbyBattleManiacText,     TEXT_INDIGOPLATEAULOBBY_BATTLE_MANIAC
	dw_const IndigoPlateauLobbyOakText,              TEXT_INDIGOPLATEAULOBBY_OAK

; GX post-game battles (docs/post-game-battles.md)
IndigoPlateauLobbyBattleManiacText:
	text_asm
	ld hl, .NotYetText
	CheckEvent EVENT_BEAT_ELITE_FOUR
	jr z, .print
	ld hl, .ChallengeText
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	ld hl, .ComeBackText
	jr nz, .print
	call Random
	and %11
	ld c, a
	ld b, 0
	ld hl, .Classes
	add hl, bc
	ld a, [hl]
	ld [wCurOpponent], a
	ld a, RANDOM_TRAINER_NO
	ld hl, .WinText
	ld de, .LoseText
	call StartGeneratedTrainerBattle
	ld hl, .GoText
.print
	call PrintText
	jp TextScriptEnd

.Classes:
	db OPP_COOLTRAINER_M, OPP_COOLTRAINER_F, OPP_BLACKBELT, OPP_PSYCHIC_TR

.NotYetText:
	text "I battle only the"
	line "strongest. Come"
	cont "back when you are"
	cont "the CHAMPION!"
	done

.ChallengeText:
	text "CHAMPION! I know"
	line "trainers from all"
	cont "over KANTO."
	para "Want to battle"
	line "one of them?"
	done

.ComeBackText:
	text "Come back any"
	line "time!"
	done

.GoText:
	text "Here comes one!"
	done

.WinText:
	text "What a battle!"
	prompt

.LoseText:
	text "Too strong for"
	line "you?"
	prompt

IndigoPlateauLobbyOakText:
	text_asm
	ld hl, .NotYetText
	CheckEvent EVENT_BEAT_ELITE_FOUR
	jr z, .print
; GX: the KEY STONE first (Mega Evolution, docs/mega-evolution.md)
	CheckEvent EVENT_GOT_KEY_STONE
	jr nz, .challenge
	ld hl, .KeyStoneText
	call PrintText
	lb bc, KEY_STONE, 1
	call GiveItem
	ld hl, .KeyStoneNoRoomText
	jr nc, .print
	SetEvent EVENT_GOT_KEY_STONE
	ld hl, .ReceivedKeyStoneText
	call PrintText
	ld hl, .MegaEvolutionText
	jr .print
.challenge
	ld hl, .ChallengeText
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	ld hl, .MaybeLaterText
	jr nz, .print
	ld a, OPP_PROF_OAK
	ld [wCurOpponent], a
	ld a, MIRROR_TRAINER_NO
	ld hl, .WinText
	ld de, .LoseText
	call StartGeneratedTrainerBattle
	ld hl, .GoText
.print
	call PrintText
	jp TextScriptEnd

.KeyStoneText:
	text "OAK: <PLAYER>!"
	line "Your #MON and"
	cont "you are one now."
	para "This stone proves"
	line "it. Take it!"
	prompt

.ReceivedKeyStoneText:
	text "<PLAYER> received"
	line "a KEY STONE!@"
	sound_get_key_item
	text_promptbutton
	text_end

.MegaEvolutionText:
	text "OAK: With it and"
	line "a #MON's own"
	cont "MEGA STONE, it"
	cont "can MEGA EVOLVE"
	cont "in battle!"
	para "Press START in"
	line "the FIGHT menu."
	cont "Once per battle!"
	para "CELADON DEPT."
	line "STORE sells the"
	cont "MEGA STONES."
	done

.KeyStoneNoRoomText:
	text "OAK: Oh, your"
	line "bag is full!"
	done

.NotYetText:
	text "OAK: The LEAGUE"
	line "awaits you,"
	cont "<PLAYER>!"
	done

.ChallengeText:
	text "OAK: <PLAYER>!"
	line "Let me test the"
	cont "team that beat"
	cont "the LEAGUE..."
	para "with the very"
	line "same #MON!"
	cont "Ready?"
	done

.MaybeLaterText:
	text "OAK: Whenever you"
	line "are ready!"
	done

.GoText:
	text "OAK: Here I come!"
	done

.WinText:
	text "Your team is"
	line "truly a marvel!"
	prompt

.LoseText:
	text "Even your own"
	line "team can lose!"
	prompt

; a = trainer number, hl / de = texts when the player wins / loses (in this bank).
; The battle starts when the text script ends (wCurOpponent is set).
StartGeneratedTrainerBattle:
	ld [wTrainerNo], a
	push hl
	ld hl, wStatusFlags3
	set BIT_TALKED_TO_TRAINER, [hl]
	set BIT_PRINT_END_BATTLE_TEXT, [hl]
	pop hl
	jp SaveEndBattleTextPointers

IndigoPlateauLobbyNurseText:
	script_pokecenter_nurse

IndigoPlateauLobbyGymGuideText:
	text_far _IndigoPlateauLobbyGymGuideText
	text_end

IndigoPlateauLobbyCooltrainerFText:
	text_far _IndigoPlateauLobbyCooltrainerFText
	text_end

IndigoPlateauLobbyLinkReceptionistText:
	script_cable_club_receptionist
