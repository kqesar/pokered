; New Game settings: difficulty (NORMAL / HARD) and the optional level cap.
; See docs/difficulty.md.

; Oak's speech, after the rival's name: asks for both settings.
ChooseGameSettings::
	xor a
	ld [wGameSettings], a
	ld hl, .HardModeInfoText
	call PrintText
	callfar OakSpeechSettingsPicLeft ; (the menus would cover the player's pic)
	ld hl, .DifficultyText
	call PrintText
	ld a, NORMAL_HARD_MENU
	ld [wTwoOptionMenuID], a
	hlcoord 8, 7 ; ("DIFFICILE" is the widest choice)
	lb bc, 8, 9
	ld a, TWO_OPTION_MENU
	ld [wTextBoxID], a
	call DisplayTextBoxID
	ld a, [wCurrentMenuItem]
	and a
	jr z, .normal
	ld hl, wGameSettings
	set BIT_HARD_MODE, [hl]
.normal
	ld hl, .LevelCapText
	call PrintText
	xor a ; YES_NO_MENU
	ld [wTwoOptionMenuID], a
	hlcoord 14, 7
	lb bc, 8, 15
	ld a, TWO_OPTION_MENU
	ld [wTextBoxID], a
	call DisplayTextBoxID
	ld a, [wCurrentMenuItem]
	and a
	jr nz, .noCap
	ld hl, wGameSettings
	set BIT_LEVEL_CAP, [hl]
.noCap
	jpfar OakSpeechSettingsPicBack

.HardModeInfoText:
	text "Avant de partir,"
	line "un avertissement."
	para "En DIFFICILE, les"
	line "dresseurs sont"
	cont "plus forts et"
	cont "plus malins, le"
	cont "style DEFINI est"
	cont "imposé et tu ne"
	cont "peux pas utiliser"
	cont "d'objets contre"
	cont "eux."
	prompt

.DifficultyText:
	text "Quelle difficulté"
	line "pour ton aventure?"
	done

.LevelCapText:
	text "Et tes #MON"
	line "doivent-ils être"
	cont "limités au niveau"
	cont "de l'as du"
	cont "prochain CHAMPION"
	cont "d'ARENE?"
	done

; Level cap per number of badges: the level of the next gym leader's strongest
; Pokémon (Brock 14 ... Giovanni 50), then the Champion's (65). +10% on HARD.
; No cap once the player has entered the Hall of Fame.
LevelCaps:
	db 14, 21, 24, 29, 43, 43, 47, 50, 65

; e = the mon's level. Returns in d the highest level it may reach: MAX_LEVEL
; without the level cap, otherwise max(cap, e) so a mon above the cap (traded,
; caught) keeps its level. callfar-safe (uses de for input and output).
GetLevelCapFar::
	ld d, MAX_LEVEL
	ld a, [wGameSettings]
	cp $ff ; older saves: no settings
	ret z
	bit BIT_LEVEL_CAP, a
	ret z
	CheckEvent EVENT_BEAT_ELITE_FOUR
	ret nz
	ld a, [wObtainedBadges]
	ld b, 0
.countBadges
	srl a
	jr nc, .noBadge
	inc b
.noBadge
	and a
	jr nz, .countBadges
	ld c, b
	ld b, 0
	ld hl, LevelCaps
	add hl, bc
	ld d, [hl]
	call IsHardMode
	jr z, .gotCap
	ld a, d
	ld b, 10
	call .divide ; a = d / 10
	add d
	ld d, a
.gotCap
	ld a, e
	cp d
	ret c
	ld d, e
	ret

.divide ; a / b, small values only
	ld c, 0
.divideLoop
	sub b
	jr c, .divided
	inc c
	jr .divideLoop
.divided
	ld a, c
	ret

; ReadTrainer, after reading a level into wCurEnemyLevel: +10% on HARD (at
; least +1), at most MAX_LEVEL.
HardModeTrainerLevel::
	call IsHardMode
	ret z
	ld a, [wCurEnemyLevel]
	ld b, 10
	call GetLevelCapFar.divide
	and a
	jr nz, .gotBonus
	inc a
.gotBonus
	ld b, a
	ld a, [wCurEnemyLevel]
	add b
	cp MAX_LEVEL + 1
	jr c, .store
	ld a, MAX_LEVEL
.store
	ld [wCurEnemyLevel], a
	ret
