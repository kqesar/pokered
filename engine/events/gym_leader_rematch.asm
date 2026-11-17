; GX: a gym leader's rematch once the League is beaten (docs/new-pokemon.md), from
; the leader's text script (hSpriteIndex set). A short challenge instead of the first
; speech, the rematch team, a short end text instead of the badge one. The caller then
; sets wGymLeaderNo and leaves its map script at the default one: no badge nor TM again.
GymLeaderRematch::
	ld hl, .ChallengeText
	call PrintText
	ld hl, wStatusFlags3
	set BIT_TALKED_TO_TRAINER, [hl]
	set BIT_PRINT_END_BATTLE_TEXT, [hl]
	ld hl, .WinText
	ld d, h
	ld e, l
	call SaveEndBattleTextPointers ; (this bank: the end text is printed from it)
	ldh a, [hSpriteIndex]
	ld [wSpriteIndex], a
	call EngageMapTrainer
	call InitBattleEnemyParameters
	jp RematchTeam

.ChallengeText:
	text "Te revoilà,"
	line "<PLAYER>!"
	para "Mes #MON se"
	line "sont entraînés."
	cont "En garde!"
	done

; after "<leader name>: " (MAJOR BOB, the longest, leaves 7 tiles)
.WinText:
	text "Bravo!"
	line "Tu mérites bien"
	cont "ton titre de"
	cont "CHAMPION!"
	prompt
