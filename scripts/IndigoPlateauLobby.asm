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
	farcall IndigoPlateauLobbyLeagueDoor ; Lot 16a: the League door leads to Johto's Elite Four for a player with the eight badges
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
	ld [wTrainerClass], a
	ld a, OPPONENT_TRAINER
	ld [wCurOpponent], a ; species-lo ok (the marker OPPONENT_TRAINER, not a species)
	ld a, RANDOM_TRAINER_NO
	ld hl, .WinText
	ld de, .LoseText
	call StartGeneratedTrainerBattle
	ld hl, .GoText
.print
	call PrintText
	jp TextScriptEnd

.Classes:
	db COOLTRAINER_M, COOLTRAINER_F, BLACKBELT, PSYCHIC_TR

.NotYetText:
	text "Je ne combats que"
	line "les plus forts."
	cont "Reviens quand tu"
	cont "seras CHAMPION!"
	done

.ChallengeText:
	text "CHAMPION! Je"
	line "connais des"
	cont "dresseurs de tout"
	cont "KANTO."
	para "Veux-tu en"
	line "affronter un?"
	done

.ComeBackText:
	text "Reviens quand"
	line "tu veux!"
	done

.GoText:
	text "En voici un!"
	done

.WinText:
	text "Quel combat!"
	prompt

.LoseText:
	text "Trop fort pour"
	line "toi?"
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
	set_opponent_trainer PROF_OAK
	ld a, MIRROR_TRAINER_NO
	ld hl, .WinText
	ld de, .LoseText
	call StartGeneratedTrainerBattle
	ld hl, .GoText
.print
	call PrintText
	jp TextScriptEnd

.KeyStoneText:
	text "CHEN: <PLAYER>!"
	line "Toi et tes"
	cont "#MON ne faites"
	cont "qu'un."
	para "Cette gemme le"
	line "prouve. Tiens!"
	prompt

.ReceivedKeyStoneText:
	text "<PLAYER> reçoit"
	line "une GEMME SESAME!@"
	sound_get_key_item
	text_promptbutton
	text_end

.MegaEvolutionText:
	text "CHEN: Avec elle et"
	line "la MEGA-GEMME d'un"
	cont "#MON, il peut"
	cont "MEGA-EVOLUER en"
	cont "combat!"
	para "Dans le menu"
	line "ATTAQ, appuie sur"
	cont "START. Une seule"
	cont "fois par combat!"
	para "Le centre"
	line "commercial de"
	cont "CELADOPOLE vend"
	cont "les MEGA-GEMMES."
	done

.KeyStoneNoRoomText:
	text "CHEN: Oh, ton"
	line "sac est plein!"
	done

.NotYetText:
	text "CHEN: La LIGUE"
	line "t'attend,"
	cont "<PLAYER>!"
	done

.ChallengeText:
	text "CHEN: <PLAYER>!"
	line "Laisse-moi tester"
	cont "l'équipe qui a"
	cont "battu la LIGUE..."
	para "avec les mêmes"
	line "#MON!"
	cont "Prêt?"
	done

.MaybeLaterText:
	text "CHEN: Quand tu"
	line "veux!"
	done

.GoText:
	text "CHEN: J'arrive!"
	done

.WinText:
	text "Ton équipe est"
	line "une merveille!"
	prompt

.LoseText:
	text "Même ta propre"
	line "équipe peut"
	cont "perdre!"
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
	text_asm
	farcall IndigoPlateauLobbyHostess ; Lot 16a: the Johto League, docs/johto-league.md
	jp TextScriptEnd

IndigoPlateauLobbyLinkReceptionistText:
	script_cable_club_receptionist
