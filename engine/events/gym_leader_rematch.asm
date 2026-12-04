; GX: a gym leader's rematch once the League is beaten (docs/new-pokemon.md), from
; the leader's text script (hSpriteIndex set). A short challenge instead of the first
; speech, the rematch team, a short end text instead of the badge one. The caller then
; sets wGymLeaderNo and leaves its map script at the default one (no badge nor TM again), except
; Giovanni's, which sets the step that makes him say goodbye and leave (B10.4).
GymLeaderRematch::
	ld hl, GymLeaderRematchChallengeText
	ld de, GymLeaderRematchWinText
	jr StartGymLeaderRematch

; Giovanni's own challenge and end text (B8.5): a retired boss, not a leader who trained. Back in
; his gym once the League is beaten (ViridianGym_Script); same battle flow as the other leaders.
GiovanniRematch::
	ld hl, GiovanniRematchChallengeText
	ld de, GiovanniRematchWinText
StartGymLeaderRematch:
	push de
	call PrintText
	pop de
	ld hl, wStatusFlags3
	set BIT_TALKED_TO_TRAINER, [hl]
	set BIT_PRINT_END_BATTLE_TEXT, [hl]
	ld h, d
	ld l, e
	call SaveEndBattleTextPointers ; (this bank: the end text is printed from it; the win text twice)
	ldh a, [hSpriteIndex]
	ld [wSpriteIndex], a
	call EngageMapTrainer
	call InitBattleEnemyParameters
	jp RematchTeam

GymLeaderRematchChallengeText:
	text "Te revoilà,"
	line "<PLAYER>!"
	para "Mes #MON se"
	line "sont entraînés."
	cont "En garde!"
	done

; after "<leader name>: " (MAJOR BOB, the longest, leaves 7 tiles)
GymLeaderRematchWinText:
	text "Bravo!"
	line "Tu mérites bien"
	cont "ton titre de"
	cont "CHAMPION!"
	prompt

GiovanniRematchChallengeText:
	text "Fwahaha! Te voilà,"
	line "<PLAYER>."
	para "Retiré, mais pas"
	line "fini! Mes #MON"
	cont "se sont endurcis."
	para "Voyons si tu es"
	line "un vrai CHAMPION!"
	done

; after "GIOVANNI: " (8 tiles left on the first line)
GiovanniRematchWinText:
	text "Superbe!"
	line "Tu es bien le"
	cont "meilleur dresseur"
	cont "que j'aie connu."
	prompt
