; Smart trainer AI (GX): picks the replacement with the best matchup, and lets
; the strongest trainers switch out of a bad matchup. See docs/trainer-ai.md.

; scratch (wBuffer is free during TrainerAI and EnemySendOut; byte 0 is
; FarCopyData's)
DEF wSmartAIDefTypes    EQUS "(wBuffer + 1)" ; 2 bytes, read by CalcTypeEffectivenessFar
DEF wSmartAIOffense     EQUS "(wBuffer + 3)"
DEF wSmartAIDefense     EQUS "(wBuffer + 4)"
DEF wSmartAIBest        EQUS "(wBuffer + 5)" ; party index, $ff = none
DEF wSmartAIBestScore   EQUS "(wBuffer + 6)"
DEF wSmartAIActiveScore EQUS "(wBuffer + 7)"
DEF wSmartAIMove        EQUS "(wBuffer + 8)" ; the move being rated, and the DVs of its mon
DEF wSmartAIDVs         EQUS "(wBuffer + 9)" ; (2 bytes): see HiddenPowerSmartAIType
DEF SMART_AI_NEUTRAL_SCORE EQU 64 ; scores are offense - defense + 64

; trainers that send out their best mon against the player's
SmartSendOutTrainers:
	db GIOVANNI, BROCK, MISTY, LT_SURGE, ERIKA, KOGA, BLAINE, SABRINA
	db LORELEI, BRUNO, AGATHA, LANCE, RIVAL2, RIVAL3, COOLTRAINER_M, COOLTRAINER_F
	johto_smart_send_trainers ; GX 14t: the Johto leaders, Elite Four, Champion, Red, Silver, the Rocket executives and the Cooltrainers
	db -1 ; end

; trainers that also switch out of a bad matchup (gym leaders: rematches only)
SmartSwitchTrainers:
	db GIOVANNI, LORELEI, BRUNO, AGATHA, LANCE, RIVAL3
	johto_smart_switch_trainers ; GX 14t: the Johto Elite Four, the Champion and Red
	db -1 ; end
SmartSwitchRematchTrainers:
	db BROCK, MISTY, LT_SURGE, ERIKA, KOGA, BLAINE, SABRINA
	johto_smart_switch_rematch_trainers ; GX 14t: the Johto gym leaders
	db -1 ; end

; Called by EnemySendOutFirstMon (callfar). Returns in d the party index - 1
; where it starts looking for the next mon ($ff: the first one, as in Gen 1).
SmartAIChooseSendOut::
	ld a, [wEnemyMonPartyPos]
	inc a
	jr z, .gen1Order ; the lead is always the first mon
	call IsHardMode ; HARD: every trainer
	jr nz, .rate
	ld hl, SmartSendOutTrainers
	call IsCurrentTrainerInList ; (overwrites de)
	jr nc, .gen1Order
.rate
	call SmartAIRateParty
	ld a, [wSmartAIBest]
	ld d, a
	inc a
	jr z, .gen1Order ; no candidate (can't happen when a mon must be sent out)
	dec d
	ret
.gen1Order
	ld d, $ff
	ret

; Called by TrainerAI before the trainer's own routine. Switches (carry set, like
; the other AI actions) when the active mon has a bad matchup and a party mon is
; clearly better, the active mon has at least half its HP, and 1 time in 2.
SmartAIConsiderSwitch:
	ld hl, SmartSwitchTrainers
	call IsCurrentTrainerInList
	jr c, .canSwitch
	call IsHardMode ; HARD: gym leaders switch from the first battle
	jr nz, .gymLeaders
	CheckEvent EVENT_BEAT_ELITE_FOUR
	ret z ; (carry clear)
.gymLeaders
	ld hl, SmartSwitchRematchTrainers
	call IsCurrentTrainerInList
	ret nc
.canSwitch
	call SmartAIRateParty
	ld a, [wSmartAIBest]
	inc a
	jr z, .noSwitch
	ld a, [wSmartAIActiveScore]
	cp SMART_AI_NEUTRAL_SCORE - 5 ; offense lower than the threat
	jr nc, .noSwitch
	add 15
	ld b, a
	ld a, [wSmartAIBestScore]
	cp b ; at least 15 better, e.g. a mon that resists the player's type
	jr c, .noSwitch
	ld a, 2
	call AICheckIfHPBelowFraction
	jr c, .noSwitch
	call Random
	cp 50 percent + 1
	jp c, SwitchEnemyMon
.noSwitch
	and a
	ret

; Returns carry if [wTrainerClass] is in the list at hl.
IsCurrentTrainerInList:
	ld a, [wTrainerClass]
	ld de, 1
	jp IsInArray

; Rates the enemy party against the player's active mon. Output:
; wSmartAIBest / wSmartAIBestScore: best mon that can be sent out ($ff: none),
; wSmartAIActiveScore: the active mon.
SmartAIRateParty:
	ld a, $ff
	ld [wSmartAIBest], a
	xor a
	ld [wSmartAIBestScore], a
	ld [wSmartAIActiveScore], a
	ld b, 0
.loop
	ld a, [wEnemyPartyCount]
	cp b
	ret z
	push bc
	ld a, b
	ld hl, wEnemyMon1
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	call SmartAIRateMon
	pop bc
	ld c, a ; score
	ld a, [wEnemyMonPartyPos]
	cp b
	jr nz, .candidate
	ld a, c
	ld [wSmartAIActiveScore], a
	jr .next
.candidate
	ld a, b
	ld hl, wEnemyMon1HP
	push bc
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	pop bc
	ld a, [hli]
	or [hl]
	jr z, .next ; fainted
	ld a, [wSmartAIBestScore]
	cp c
	jr nc, .next
	ld a, c
	ld [wSmartAIBestScore], a
	ld a, b
	ld [wSmartAIBest], a
.next
	inc b
	jr .loop

; hl = party struct. Returns in a: best effectiveness of its damaging moves on
; the player's mon - best effectiveness of the player's types on it, + 64.
SmartAIRateMon:
	push hl
	ld bc, MON_DVS
	add hl, bc
	ld a, [hli]
	ld [wSmartAIDVs], a
	ld a, [hl]
	ld [wSmartAIDVs + 1], a
	pop hl
	push hl
	xor a
	ld [wSmartAIOffense], a
	ld a, [wBattleMonType1]
	ld [wSmartAIDefTypes], a
	ld a, [wBattleMonType2]
	ld [wSmartAIDefTypes + 1], a
	push hl ; GX 11.5: the high bits of the four moves (byte 25) wait in wMovesHi
	ld bc, MON_BALL
	add hl, bc
	ld a, [hl]
	ld [wMovesHi], a
	pop hl
	ld bc, MON_MOVES
	add hl, bc
	ld e, NUM_MOVES
.moveLoop
	ld a, [hli]
	and a
	jr z, .movesDone
	push hl
	push de
	ld [wSmartAIMove], a ; (8-bit: HiddenPowerSmartAIType compares it with HIDDEN_POWER, above the new moves' low bytes)
	ld c, a
	ld a, NUM_MOVES
	sub e
	call MoveHiMask
	ld b, a
	ld a, [wMovesHi]
	and b
	jr z, .gotHighBit
	ld a, 1
.gotHighBit
	ld [wMoveArgHi], a
	ld a, c
	call MoveRowPointer
	inc hl
	inc hl ; MOVE_POWER
	ld a, [hli] ; power
	and a
	jr z, .nextMove
	ld d, [hl] ; type
	callfar HiddenPowerSmartAIType ; Hidden Power: the type of the DVs
	callfar CalcTypeEffectivenessFar
	ld a, [wTypeEffectiveness]
	ld hl, wSmartAIOffense
	cp [hl]
	jr c, .nextMove
	ld [hl], a
.nextMove
	pop de
	pop hl
	dec e
	jr nz, .moveLoop
.movesDone
	pop hl
	ld bc, MON_TYPE1
	add hl, bc
	ld a, [hli]
	ld [wSmartAIDefTypes], a
	ld a, [hl]
	ld [wSmartAIDefTypes + 1], a
	ld a, [wBattleMonType1]
	ld d, a
	callfar CalcTypeEffectivenessFar
	ld a, [wTypeEffectiveness]
	ld [wSmartAIDefense], a
	ld a, [wBattleMonType2]
	ld d, a
	callfar CalcTypeEffectivenessFar
	ld a, [wTypeEffectiveness]
	ld hl, wSmartAIDefense
	cp [hl]
	jr c, .gotDefense
	ld [hl], a
.gotDefense
	ld a, [wSmartAIOffense]
	add SMART_AI_NEUTRAL_SCORE
	sub [hl]
	ret
