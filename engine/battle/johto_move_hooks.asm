; Lot 13c: the hooks the Battle Core calls for the 70 Crystal moves (docs/johto-moves.md). Each routine states which registers its
; site keeps; the routines that print something work with hWhoseTurn as the core has it at the site.
;
; Same section as johto_moves.asm (main.asm includes both after its SECTION line): the helpers (JUserState, JLoseHP...) are plain calls.

; ---------------------------------------------------------------- the start of every turn

; HOOK_J_TURN (top of MainInBattleLoop): what lasts only for one turn ends. Clobbers all.
JohtoTurnStart:
	ld hl, wPlayerMoveState
	call .side
	ld hl, wEnemyMoveState
.side
	res MSF_PROTECTED, [hl]
	res MSF_ENDURING, [hl]
	ld de, MS_MISC
	add hl, de
	res MSM_ACTED, [hl]
	res MSM_WENT, [hl]
	res MSM_SWITCHED_IN, [hl]
	ret

; HOOK_J_PRIORITY (MainInBattleLoop, after the moves are chosen): a = 0 the speeds decide, 1 the player moves first,
; 2 the enemy. A move's priority is 4 + its bracket (QUICK ATTACK +1, MACH PUNCH +1, EXTREMESPEED +2, PROTECT / DETECT / ENDURE +3,
; COUNTER, MIRROR COAT and VITAL THROW -1). Clobbers all.
JohtoPriority:
	ld a, [wPlayerSelectedMoveHi]
	ld b, a
	ld a, [wPlayerSelectedMove]
	call JMovePriority
	ld c, a
	ld a, [wEnemySelectedMoveHi]
	ld b, a
	ld a, [wEnemySelectedMove]
	call JMovePriority
	cp c
	jr z, .equal
	jr c, .playerFirst
	ld a, 2
	ret
.playerFirst
	ld a, 1
	ret
.equal
	xor a
	ret

; b = the high bit of a move, a = its low byte -> a = its priority (4 = normal). Clobbers b, d, hl.
JMovePriority:
	inc b
	dec b
	jr nz, .newMove
	cp QUICK_ATTACK
	jr z, .plus1
	cp COUNTER ; move-lo ok (b = 0: a Kanto move, the new ones are above)
	ld a, 4
	ret nz
	ld a, 3
	ret
.plus1
	ld a, 5
	ret
.newMove
	ld d, a
	ld hl, JNewMovePriorities
.find
	ld a, [hli]
	and a
	jr z, .normal
	cp d
	ld a, [hli]
	jr nz, .find
	ret
.normal
	ld a, 4
	ret

JNewMovePriorities:
	db LOW(MACH_PUNCH), 5
	db LOW(EXTREMESPEED), 6
	db LOW(PROTECT), 7
	db LOW(DETECT), 7
	db LOW(ENDURE), 7
	db LOW(VITAL_THROW), 3
	db LOW(MIRROR_COAT), 3
	db 0

; ---------------------------------------------------------------- what a move does to the state

; HOOK_J_USED_MOVE (start of DisplayUsedMoveText): hWhoseTurn's Pokemon is about to use wXMoveNum. The Pokemon has acted this
; turn; DESTINY BOND lasts until its next move, the PROTECT count and the FURY CUTTER run end with any other move. Clobbers all.
JohtoUsedMove:
	call JDrawMovePower
	call JMirrorEnemyPP
	call JUserState
	ld de, MS_MISC
	add hl, de
	set MSM_ACTED, [hl]
	ldh a, [hWhoseTurn]
	and a
	ld a, [wPlayerMoveNumHi]
	ld b, a
	ld hl, wPlayerMoveNum
	jr z, .gotMove
	ld a, [wEnemyMoveNumHi]
	ld b, a
	ld hl, wEnemyMoveNum
.gotMove
	ld c, [hl] ; bc = the move
	inc hl
	ld d, [hl] ; d = its effect
	call JUserState
	ld a, b
	and a
	jr z, .notDestinyBond
	ld a, c
	cp LOW(DESTINY_BOND)
	jr z, .keepBond
.notDestinyBond
	res MSF_DESTINY_BOND, [hl]
.keepBond
	ld c, d ; c = the effect (the `ld de` below would lose d)
	ld a, d
	cp PROTECT_EFFECT
	jr z, .protectMove
	cp ENDURE_EFFECT
	jr z, .protectMove
	push hl
	ld de, MS_PROTECT
	add hl, de
	ld [hl], 0
	pop hl
.protectMove
; FURY CUTTER and ROLLOUT: a run goes on only through its own move, and only while its last use hit (the effect sets the bit again)
	ld de, MS_MISC
	add hl, de
	res MSM_FURY_HIT, [hl]
	res MSM_ROLLOUT_ARMED, [hl]
	ld a, c
	cp FURY_CUTTER_EFFECT
	jr z, .runKept
	cp ROLLOUT_EFFECT
	jr z, .runKept
; any other move ends both runs
	ld de, MS_FURY - MS_MISC
	add hl, de
	ld [hl], 0
	ld de, MS_ROLLOUT - MS_FURY
	add hl, de
	ld [hl], 0
.runKept
	ret

; In a link battle the partner's PP are lowered here, on the enemy's turn, as DecrementPP lowers the player's (13c review I2): without it each Game
; Boy keeps the PP its party data had for the foe, ENCORE and SPITE read the foe's PP, and the two sides then disagree. Same exclusions as
; DecrementPP (no PRESSION in a link battle: the rules are Gen 1 there); the party struct is lowered too, because a switch reloads the battle PP
; from it. IncrementMovePP (the called moves) already did the enemy's side. Clobbers all.
JMirrorEnemyPP:
	ldh a, [hWhoseTurn]
	and a
	ret z
	ld a, [wLinkState]
	cp LINK_STATE_BATTLING
	ret nz
	ld a, [wEnemySelectedMoveHi]
	and a
	jr nz, .notStruggle
	ld a, [wEnemySelectedMove] ; move-lo ok (Hi is 0)
	cp STRUGGLE
	ret z
.notStruggle
	ld hl, wEnemyBattleStatus1
	ld a, [hli]
	and (1 << STORING_ENERGY) | (1 << THRASHING_ABOUT) | (1 << ATTACKING_MULTIPLE_TIMES)
	ret nz
	bit USING_RAGE, [hl]
	ret nz
	ld a, [wEnemyMoveListIndex]
	ld c, a
	ld b, 0
	ld hl, wEnemyMonPP
	add hl, bc
	ld a, [hl]
	and PP_MASK
	ret z ; (nothing left: no underflow)
	dec [hl]
	ld a, [wEnemyBattleStatus3]
	bit TRANSFORMED, a
	ret nz ; the copied moves' PP belong to the battle only
	ld hl, wEnemyMon1PP
	ld a, [wEnemyMonPartyPos]
	push bc
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	pop bc
	add hl, bc
	dec [hl]
	ret

; ---------------------------------------------------------------- the power of the move that was just loaded

; HOOK_J_MOVE_LOAD (SetHappinessMovePower, a move of 256 and above): hl = wPlayerMoveNum / wEnemyMoveNum (effect, power, type follow).
; FLAIL / REVERSAL (the HP bar), FURY CUTTER and ROLLOUT (the run), PURSUIT (a foe that just came in). MAGNITUDE and PRESENT keep the row's power 1 here:
; the FIGHT menu loads a move on every cursor step and the partner Game Boy does not, so a draw made by the load would split the link's shared random
; list (13c review C1). They are drawn once, when the move is used (JDrawMovePower).
; Clobbers all.
JohtoMoveLoad:
	push hl
	inc hl
	ld a, [hl]
	pop hl
	cp FLAIL_EFFECT
	jr z, .flail
	cp FURY_CUTTER_EFFECT
	jp z, .furyCutter
	cp ROLLOUT_EFFECT
	jp z, .rollout
	cp PURSUIT_EFFECT
	ret nz
; PURSUIT: the foe came in this turn
	push hl
	call JTargetState
	ld de, MS_MISC
	add hl, de
	bit MSM_SWITCHED_IN, [hl]
	pop hl
	ret z
	inc hl
	inc hl
	sla [hl]
	ret
.flail
	push hl
	ldh a, [hWhoseTurn]
	call JSideHP
	ld a, [hli]
	ld b, a
	ld c, [hl] ; bc = its HP
	ld a, [de]
	ld h, a
	inc de
	ld a, [de]
	ld l, a ; hl = its max HP
	ld d, h
	ld e, l
	call JHPBarPixels ; e = the pixels of its HP bar (1-48)
	ld a, e
	pop hl
	inc hl
	inc hl ; the power byte
	ld b, 200
	cp 2
	jr c, .flailPower
	ld b, 150
	cp 5
	jr c, .flailPower
	ld b, 100
	cp 10
	jr c, .flailPower
	ld b, 80
	cp 17
	jr c, .flailPower
	ld b, 40
	cp 33
	jr c, .flailPower
	ld b, 20
.flailPower
	ld [hl], b
	ret
.furyCutter
	push hl
	call JUserState
	ld de, MS_FURY
	add hl, de
	ld a, [hl]
	cp 3
	jr c, .furyCount
	ld a, 2 ; the power stops at 160
.furyCount
	ld b, a
	pop hl
	inc hl
	inc hl
	ld a, [hl]
.furyShift
	inc b
	dec b
	jr z, .furyDone
	sla a
	dec b
	jr .furyShift
.furyDone
	ld [hl], a
	ret
.rollout
	push hl
	call JUserState
	ld de, MS_ROLLOUT
	add hl, de
	ld b, [hl]
	pop hl
	inc hl
	inc hl
	ld a, [hl]
	call JShiftPower
	ld [hl], a
	ret

; The draw of MAGNITUDE and PRESENT, made once per use: JohtoUsedMove runs on both Game Boys, for each move used, in the same order (a called move
; too: METRONOME / BLABLA DODO / Mirror Move go back through DisplayUsedMoveText). hWhoseTurn = the user. Clobbers all.
JDrawMovePower:
	ldh a, [hWhoseTurn]
	and a
	ld hl, wPlayerMoveNum ; move-lo ok (a pointer)
	jr z, .gotMove
	ld hl, wEnemyMoveNum ; move-lo ok (a pointer)
.gotMove
	inc hl
	ld a, [hl]
	cp MAGNITUDE_EFFECT
	jr z, .magnitude
	cp PRESENT_EFFECT
	ret nz
	jr .present
.magnitude
	inc hl ; the power byte
	push hl
	call JRandom
	pop hl
	ld de, JMagnitudeTable
.magnitudeRow
	ld b, a
	ld a, [de]
	inc de
	cp b
	jr nc, .magnitudeFound
	inc de
	inc de
	ld a, b
	jr .magnitudeRow
.magnitudeFound
	ld a, [de]
	inc de
	ld [hl], a
	ld a, [de]
	ld [wMoveSpare], a ; the magnitude: "Ampleur N!" is printed by the hit test
	ret
.present
	push hl
	call JRandom
	pop hl
	ld b, a
	inc hl ; the power byte
	ld a, b
	cp 40 percent
	ld c, 40
	jr c, .presentPower
	cp 70 percent + 1
	ld c, 80
	jr c, .presentPower
	cp 80 percent
	ld c, 120
	jr c, .presentPower
; the 20 % that heal instead
	xor a
	ld [hl], a
	dec hl
	ld [hl], PRESENT_HEAL_EFFECT
	ret
.presentPower
; PEAU FEERIQUE / PEAU CELESTE already turned the loaded copy into a Fairy / Flying move with 6/5 of power 1: the drawn power gets the same raise
	inc hl
	ld a, [hl] ; the type
	dec hl
	and a ; NORMAL
	jr z, .presentStore
	ld a, c
	ld b, 0
.presentFifth
	sub 5
	jr c, .presentRaised
	inc b
	jr .presentFifth
.presentRaised
	ld a, c
	add b
	ld c, a
.presentStore
	ld [hl], c
	ret

; chance (upper bound), power, magnitude
JMagnitudeTable:
	db 5 percent + 1, 10, 4
	db 15 percent, 30, 5
	db 35 percent, 50, 6
	db 65 percent + 1, 70, 7
	db 85 percent + 1, 90, 8
	db 95 percent, 110, 9
	db 255, 150, 10

; ---------------------------------------------------------------- the hit test

; HOOK_J_HIT_TEST (MoveHitTest, after the abilities): a = 0 the test goes on, 1 the move missed (PROTECT, SNORE while awake).
; hWhoseTurn = the user. Clobbers a, b, c, d, e, hl.
JohtoHitTest:
; MAGNITUDE shows its number first (JDrawMovePower made the draw when the move was used)
	ld hl, wPlayerMoveEffect
	ldh a, [hWhoseTurn]
	and a
	jr z, .gotMagnitudeEffect
	ld hl, wEnemyMoveEffect
.gotMagnitudeEffect
	ld a, [hl]
	cp MAGNITUDE_EFFECT
	ld a, [wMoveSpare]
	jr nz, .noMagnitude
	and a
	jr z, .noMagnitude
	ld [wBuffer], a
	xor a
	ld [wMoveSpare], a
	ld hl, JMagnitudeText
	call PrintText
.noMagnitude
	call JTargetState
	bit MSF_PROTECTED, [hl]
	jr nz, .missed
; SNORE only works while the user sleeps
	ld hl, wPlayerMoveEffect
	ldh a, [hWhoseTurn]
	and a
	jr z, .gotEffect
	ld hl, wEnemyMoveEffect
.gotEffect
	ld a, [hl]
	cp SNORE_EFFECT
	jr nz, .notSnore
	call JUserStatus
	ld a, [hl]
	and SLP_MASK
	jr z, .missed
.notSnore
	xor a
	ret
.missed
	ld a, 1
	ret

; HOOK_J_LOCK_ON (MoveHitTest, just before the accuracy roll): carry = the user is locked on, which spares only the roll (13c review I4: it used to
; skip the whole test, so DREAM EATER hit an awake target). The lock lasts one move. Clobbers all but carry.
JohtoLockOn:
	call JUserState
	bit MSF_LOCKED_ON, [hl]
	ret z ; (no carry)
	res MSF_LOCKED_ON, [hl]
	scf
	ret

JMagnitudeText:
	text "Ampleur @"
	text_decimal wBuffer, 1, 1
	text "!"
	prompt

; HOOK_J_MISS_TEXT (start of PrintMoveFailureText): carry = the text was printed here (PROTECT, SNORE while awake).
JohtoMissText:
	call JTargetState
	bit MSF_PROTECTED, [hl]
	jr z, .notProtected
	ld hl, JProtectingText
	call PrintText
	scf
	ret
.notProtected
	ld hl, wPlayerMoveEffect
	ldh a, [hWhoseTurn]
	and a
	jr z, .gotEffect
	ld hl, wEnemyMoveEffect
.gotEffect
	ld a, [hl]
	cp SNORE_EFFECT
	jr nz, .no
	call JUserStatus
	ld a, [hl]
	and SLP_MASK
	jr nz, .no
	call JFail
	scf
	ret
.no
	and a
	ret

JProtectingText:
	text "<TARGET>"
	line "s'ABRITE!"
	prompt

; HOOK_J_EFFECT_PRE (JumpMoveEffect): carry = the effect is skipped. RUNE PROTECT keeps the foe's status moves (and their side effects)
; out of the protected side. Clobbers all.
JohtoEffectPre:
	call JTargetState
	ld de, MS_SAFEGUARD
	add hl, de
	ld a, [hl]
	and a
	jr z, .no
	ld hl, wPlayerMoveEffect
	ldh a, [hWhoseTurn]
	and a
	jr z, .gotEffect
	ld hl, wEnemyMoveEffect
.gotEffect
	ld a, [hl]
	ld hl, JSafeguardedMoves
	ld bc, 1
	call IsInArray ; carry = it is one of them
	jr nc, .sideEffects
	ld hl, JSafeguardProtectText
	call PrintText
	scf
	ret
.sideEffects
	ld hl, wPlayerMoveEffect
	ldh a, [hWhoseTurn]
	and a
	jr z, .gotSideEffect
	ld hl, wEnemyMoveEffect
.gotSideEffect
	ld a, [hl]
	ld hl, JSafeguardedSideEffects
	ld de, 1
	call IsInArray
	ret
.no
	and a
	ret

JSafeguardedMoves:
	db SLEEP_EFFECT, POISON_EFFECT, PARALYZE_EFFECT, CONFUSION_EFFECT, SWAGGER_EFFECT, -1
JSafeguardedSideEffects:
	db POISON_SIDE_EFFECT1, POISON_SIDE_EFFECT2, BURN_SIDE_EFFECT1, BURN_SIDE_EFFECT2, FREEZE_SIDE_EFFECT1, PARALYZE_SIDE_EFFECT1
	db PARALYZE_SIDE_EFFECT2, CONFUSION_SIDE_EFFECT, TWINEEDLE_EFFECT, PARALYZE_100_EFFECT, CONFUSION_100_EFFECT, -1

JSafeguardProtectText:
	text "<TARGET>"
	line "est protégé par"
	cont "RUNE PROTECT!"
	prompt

; ---------------------------------------------------------------- the damage

; HOOK_J_SURVIVE (ApplyDamageTo*Pokemon, after the Focus Band's hook; keeps hl): ENDURE and FALSE SWIPE leave 1 HP. a = the defender's side, given by
; the site: a Pokemon that hurts itself in confusion runs the same routine with hWhoseTurn = itself, and neither a foe's ENDURE nor its own FALSE
; SWIPE applies to that damage (13c review I3). Clobbers a, b, c, d, e.
JohtoSurvive:
	push hl
	ld b, a
	ldh a, [hWhoseTurn]
	cp b
	jr z, .done ; it hurts itself
	ld a, b
	call JSideHP ; hl = the defender's HP
	ld a, [hli]
	ld d, a
	ld e, [hl]
	or e
	jr z, .done
	ld a, [wDamage + 1]
	sub e
	ld a, [wDamage]
	sbc d
	jr c, .done ; the hit leaves it standing
; it would faint: ENDURE, or FALSE SWIPE (the attacker's move)
	call JTargetState
	bit MSF_ENDURING, [hl]
	jr nz, .endure
	ld hl, wPlayerMoveEffect
	ldh a, [hWhoseTurn]
	and a
	jr z, .gotEffect
	ld hl, wEnemyMoveEffect
.gotEffect
	ld a, [hl]
	cp FALSE_SWIPE_EFFECT
	jr nz, .done
	call .leaveOne
	jr .done
.endure
	call .leaveOne
	ld hl, JEnduredText
	call PrintText
.done
	pop hl
	ret
.leaveOne
	dec de
	ld a, d
	ld [wDamage], a
	ld a, e
	ld [wDamage + 1], a
	ld a, [wCriticalHitOrOHKO]
	cp 2
	ret nz
	xor a
	ld [wCriticalHitOrOHKO], a ; an OHKO move that was survived: no "one-hit KO!" text
	ret

JEnduredText:
	text "<TARGET>"
	line "tient bon!"
	prompt

; HOOK_J_FAINT_BOND (ExecutePlayerMove / ExecuteEnemyMove, after the hit): the target fainted with DESTINY BOND set and takes the attacker
; with it. hWhoseTurn = the attacker. Keeps all but a. Clobbers hl.
JohtoFaintBond:
	push bc
	push de
	push hl
	ldh a, [hWhoseTurn]
	xor 1
	call JSideHP
	ld a, [hli]
	or [hl]
	jr nz, .no
	call JTargetState
	bit MSF_DESTINY_BOND, [hl]
	jr z, .no
	res MSF_DESTINY_BOND, [hl]
	ldh a, [hWhoseTurn]
	ld d, a
	ld bc, $ffff
	push de
	call JLoseHP
	pop de
	ld hl, JTookDownText
	call PrintText
.no
	pop hl
	pop de
	pop bc
	ret

JTookDownText:
	text "<TARGET>"
	line "emmène"
	cont "<USER>"
	cont "avec lui!"
	prompt

; ---------------------------------------------------------------- the end of the turn of one Pokemon

; HOOK_J_END_TURN (HandlePoisonBurnLeechSeed, after the berries; keeps hl = its HP): hWhoseTurn's Pokemon has moved. NIGHTMARE, the
; Ghost CURSE, PERISH SONG, FUTURE SIGHT cast by it, then the counts of RUNE PROTECT and ENCORE. Clobbers all but hl.
JohtoEndTurn:
	push hl
	ldh a, [hWhoseTurn]
	ld d, a
	call JSideHP
	ld a, [hli]
	or [hl]
	jp z, .done ; fainted already
; its turn is over; a Pokemon that did not use a move (asleep, fully paralyzed, flinched...) starts its PROTECT / ENDURE count again
	call JUserState
	ld de, MS_MISC
	add hl, de
	set MSM_WENT, [hl]
	bit MSM_ACTED, [hl]
	jr nz, .hasActed
	ld de, MS_PROTECT - MS_MISC
	add hl, de
	ld [hl], 0
.hasActed
; a ROLLOUT or FURY CUTTER run whose last use missed or was broken (no CHARGING_UP left) is over
	call JUserState
	ld de, MS_MISC
	add hl, de
	ld a, [hl]
	bit MSM_ROLLOUT_ARMED, a
	jr z, .rolloutOver
	ld hl, wPlayerBattleStatus1
	ldh a, [hWhoseTurn]
	and a
	jr z, .gotRunStatus
	ld hl, wEnemyBattleStatus1
.gotRunStatus
	bit CHARGING_UP, [hl]
	jr nz, .rolloutGoesOn
.rolloutOver
	call JUserState
	ld de, MS_MISC
	add hl, de
	res MSM_ROLLOUT_ARMED, [hl]
	ld de, MS_ROLLOUT - MS_MISC
	add hl, de
	ld [hl], 0
.rolloutGoesOn
	call JUserState
	ld de, MS_MISC
	add hl, de
	bit MSM_FURY_HIT, [hl]
	jr nz, .furyGoesOn
	ld de, MS_FURY - MS_MISC
	add hl, de
	ld [hl], 0
.furyGoesOn
; NIGHTMARE
	call JUserState
	bit MSF_NIGHTMARE, [hl]
	jr z, .noNightmare
	call JUserStatus
	ld a, [hl]
	and SLP_MASK
	jr nz, .nightmare
	call JUserState
	res MSF_NIGHTMARE, [hl] ; it woke up
	jr .noNightmare
.nightmare
	ld hl, JNightmareHurtText
	call JPrintUser
	ldh a, [hWhoseTurn]
	ld d, a
	call JQuarterMaxHP
	call JLoseHP
	jp z, .done
.noNightmare
; CURSE
	call JUserState
	bit MSF_CURSED, [hl]
	jr z, .noCurse
	ld hl, JCursedHurtText
	call JPrintUser
	ldh a, [hWhoseTurn]
	ld d, a
	call JQuarterMaxHP
	call JLoseHP
	jp z, .done
.noCurse
; PERISH SONG
	call JUserState
	ld de, MS_PERISH
	add hl, de
	ld a, [hl]
	and a
	jr z, .noPerish
	dec [hl]
	ld a, [hl]
	ld [wBuffer], a
	ld hl, JPerishCountText
	call JPrintUser
	call JUserState
	ld de, MS_PERISH
	add hl, de
	ld a, [hl]
	and a
	jr nz, .noPerish
	ldh a, [hWhoseTurn]
	ld d, a
	ld bc, $ffff
	call JLoseHP
	jp z, .done
.noPerish
; FUTURE SIGHT, cast by this side
	call JUserState
	ld de, MS_FUTURE
	add hl, de
	ld a, [hl]
	and a
	jr z, .noFuture
	dec [hl]
	jr nz, .noFuture
	inc hl
	ld a, [hli]
	ld b, a
	ld c, [hl]
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a
	ld hl, JFutureSightText
	push bc
	push de
	call JPrintFor
	pop de
	pop bc
	ld a, d
	push de
	call JSideHP
	ld a, [hli]
	or [hl]
	pop de
	jr z, .noFuture ; the target is gone already
	call JLoseHP
.noFuture
; RUNE PROTECT, ENCORE: the counts of the Pokemon's side
	call JUserState
	ld de, MS_SAFEGUARD
	add hl, de
	ld a, [hl]
	and a
	jr z, .noSafeguard
	dec [hl]
	jr nz, .noSafeguard
	ld hl, JSafeguardEndText
	call JPrintUser
.noSafeguard
	call JUserState
	ld de, MS_ENCORE
	add hl, de
	ld a, [hl]
	and a
	jr z, .done
	dec [hl]
	jr nz, .done
	ld hl, JEncoreEndText
	call JPrintUser
.done
	pop hl
	ret

; hl = a text printed with hWhoseTurn's Pokemon as "<USER>". Clobbers all.
JPrintUser:
	jp PrintText

JNightmareHurtText:
	text "<USER>"
	line "a un CAUCHEMAR!"
	prompt

JCursedHurtText:
	text "<USER>"
	line "est MAUDIT!"
	prompt

JPerishCountText:
	text "Compte à rebours"
	line "de"
	cont "<USER>"
	cont "@"
	text_decimal wBuffer, 1, 1
	text "!"
	prompt

JFutureSightText:
	text "<USER>"
	line "subit l'attaque"
	cont "PRESCIENCE!"
	prompt

JSafeguardEndText:
	text "Le voile de"
	line "<USER>"
	cont "se dissipe!"
	prompt

JEncoreEndText:
	text "L'effet d'ENCORE"
	line "de"
	cont "<USER>"
	cont "se dissipe!"
	prompt

; ---------------------------------------------------------------- coming in

; HOOK_J_ENTRY (the end of SendOutMon with a = 0, of EnemySendOutFirstMon with a = 1): the Pokemon of side a is on the field.
; What belonged to the Pokemon that left is gone (the state of its side stays: RUNE PROTECT, PICOTS, PRESCIENCE), the trap it held
; on the foe ends, and the PICOTS of its side hurt it. Keeps all.
JohtoEntry:
	push af
	push bc
	push de
	push hl
	ld d, a
	ld a, d
	call JStateOf
	ld b, 8
.clear
	ld [hl], 0 ; MS_FLAGS .. MS_FURY: the Pokemon's own state
	inc hl
	dec b
	jr nz, .clear
	ld a, d
	call JStateOf
	push de
	ld de, MS_MISC
	add hl, de
	pop de
	ld [hl], 1 << MSM_SWITCHED_IN
	ld a, d
	xor 1
	call JStateOf
	res MSF_TRAPPED, [hl] ; the trapper left: the foe is free
	xor a
	ld [wMoveSpare], a
; the PICOTS of its side
	ld a, d
	call JStateOf
	push de
	ld de, MS_SPIKES
	add hl, de
	pop de
	ld a, [hl]
	and a
	jr z, .done
	ld b, a ; the layers
	ld hl, wBattleMonType
	ld a, d
	and a
	jr z, .types
	ld hl, wEnemyMonType
.types
	ld a, [hli]
	cp FLYING
	jr z, .done
	ld a, [hl]
	cp FLYING
	jr z, .done
	push bc
	call ModernRulesActive
	pop bc
	jr z, .hurt
	ld a, [wPlayerAbility]
	ld c, a
	ld a, d
	and a
	ld a, c
	jr z, .gotAbility
	ld a, [wEnemyAbility]
.gotAbility
	cp ABILITY_LEVITATE
	jr z, .done
.hurt
	push de
	ld a, b
	push af
	call JQuarterMaxHP ; bc = a quarter of the max HP
	pop af
	cp 3
	jr nc, .damage ; 3 layers: a quarter
	cp 2
	jr z, .twoLayers
	srl b ; 1 layer: an eighth
	rr c
	jr .damage
.twoLayers
	ld h, b
	ld l, c
	srl b
	rr c ; a half of the quarter
	srl h
	rr l
	srl h
	rr l
	srl h
	rr l ; an eighth of the quarter
	ld a, c
	add l
	ld c, a
	ld a, b
	adc h
	ld b, a ; about a sixth of the max
.damage
	ld a, b
	or c
	jr nz, .amount
	inc c
.amount
	pop de
	push bc
	push de
	ld hl, JSpikesHurtText
	call JPrintFor
	pop de
	pop bc
	call JLoseHP
.done
	pop hl
	pop de
	pop bc
	pop af
	ret

JSpikesHurtText:
	text "<USER>"
	line "est blessé par"
	cont "les PICOTS!"
	prompt

; ---------------------------------------------------------------- switching, fleeing, choosing

; HOOK_J_TRAP (the player's switch in the party menu with a = 0, the AI's switch with a = 1): carry = REGARD NOIR / TOILE hold the
; Pokemon of side a. The player is told; the AI just plays a move. Keeps hl, de.
JohtoTrap:
	push hl
	push de
	ld d, a
	call JStateOf
	bit MSF_TRAPPED, [hl]
	jr z, .free
	ld a, d
	and a
	jr nz, .trapped
	ld hl, JCantSwitchText
	call JPrintFor
.trapped
	pop de
	pop hl
	scf
	ret
.free
	pop de
	pop hl
	and a
	ret

JCantSwitchText:
	text "<USER>"
	line "ne peut plus"
	cont "s'échapper!"
	prompt

; HOOK_J_ESCAPE (TryRunningFromBattle, wild): carry = the player's Pokemon is held (the core says "can't escape"). Keeps hl, de.
JohtoEscape:
	push hl
	ld hl, wPlayerMoveState
	bit MSF_TRAPPED, [hl]
	pop hl
	jr nz, .held
	and a
	ret
.held
	scf
	ret

; HOOK_J_SELECT (the player's move chosen with a = 0, the enemy's with a = 1): ENCORE puts the Pokemon's last move back; when that
; move is gone or has no PP left the encore ends. Keeps all.
JohtoSelect:
	push af
	push bc
	push de
	push hl
	ld b, a ; b = the side
	call JStateOf
	ld de, MS_ENCORE
	add hl, de
	ld a, [hl]
	and a
	jp z, .done
	push hl ; the address of MS_ENCORE
	ld a, b
	and a
	ld hl, wPlayerBattleStatus1
	ld de, wPlayerBattleStatus2
	jr z, .gotStatus
	ld hl, wEnemyBattleStatus1
	ld de, wEnemyBattleStatus2
.gotStatus
; a Pokemon that is charging, thrashing, storing energy, trapping, recharging or raging does not choose
	ld a, [hl]
	and (1 << CHARGING_UP) | (1 << THRASHING_ABOUT) | (1 << STORING_ENERGY) | (1 << USING_TRAPPING_MOVE)
	jr nz, .skip
	ld a, [de]
	and (1 << NEEDS_TO_RECHARGE) | (1 << USING_RAGE)
	jr nz, .skip
	ld a, b
	and a
	ld a, [wPlayerSelectedMove] ; move-lo ok (CANNOT_MOVE test)
	jr z, .gotSelected
	ld a, [wEnemySelectedMove] ; move-lo ok (CANNOT_MOVE test)
.gotSelected
	inc a
	jr z, .skip ; CANNOT_MOVE
	pop hl
	inc hl
	ld a, [hli]
	ld [wBuffer], a
	ld a, [hl]
	ld [wBuffer + 1], a ; the encored move
	ld c, 0
.slot
	ld a, b
	call JSideMove ; de = the move of slot c (keeps bc, hl)
	ld a, [wBuffer]
	cp e
	jr nz, .next
	ld a, [wBuffer + 1]
	cp d
	jr z, .found
.next
	inc c
	ld a, c
	cp NUM_MOVES
	jr nz, .slot
	jr .over
.found
	ld a, b
	and a
	ld hl, wBattleMonPP
	jr z, .gotPP
	ld hl, wEnemyMonPP
.gotPP
	ld e, c
	ld d, 0
	add hl, de
	ld a, [hl]
	and PP_MASK
	jr z, .over
	ld a, b
	and a
	jr nz, .enemy
	ld a, [wBuffer]
	ld [wPlayerSelectedMove], a
	ld a, [wBuffer + 1]
	ld [wPlayerSelectedMoveHi], a
	ld a, c
	ld [wPlayerMoveListIndex], a
	jr .done
.enemy
	ld a, [wBuffer]
	ld [wEnemySelectedMove], a
	ld a, [wBuffer + 1]
	ld [wEnemySelectedMoveHi], a
	ld a, c
	ld [wEnemyMoveListIndex], a
	jr .done
.over
	ld a, b
	call JStateOf
	ld de, MS_ENCORE
	add hl, de
	ld [hl], 0
	jr .done
.skip
	pop hl
.done
	pop hl
	pop de
	pop bc
	pop af
	ret

; a = a side, c = a slot -> de = that move of the side's battle Pokemon. Keeps bc, hl.
JSideMove:
	and a
	jp z, GetBattleMonMove9
	jp GetEnemyMonMove9

; HOOK_J_SLEEP_MOVE (CheckPlayerStatusConditions / CheckEnemyStatusConditions, a sleeping Pokemon): carry = it chose SNORE or BLABLA DODO,
; which work while asleep. hWhoseTurn = the Pokemon. Keeps all.
JohtoSleepMove:
	push af
	push hl
	call ModernRulesActive
	jr z, .no ; GEN 1 rules: a sleeping Pokemon never chooses a move (the selected one is stale)
	ldh a, [hWhoseTurn]
	and a
	ld a, [wPlayerSelectedMoveHi]
	ld hl, wPlayerSelectedMove
	jr z, .gotMove
	ld a, [wEnemySelectedMoveHi]
	ld hl, wEnemySelectedMove
.gotMove
	and a
	jr z, .no
	ld a, [hl]
	cp LOW(SNORE)
	jr z, .yes
	cp LOW(SLEEP_TALK)
	jr nz, .no
.yes
	pop hl
	pop af
	scf
	ret
.no
	pop hl
	pop af
	and a
	ret

; HOOK_J_THAW (the frozen check of Check*StatusConditions, hl = the Pokemon's status byte): carry = it chose ROUE DE FEU or FEU SACRE,
; which melt the ice. Keeps hl.
JohtoThaw:
	push af
	push bc
	call ModernRulesActive
	jr z, .no ; GEN 1 rules: a frozen Pokemon never chooses a move
	ldh a, [hWhoseTurn]
	and a
	ld a, [wPlayerSelectedMoveHi]
	ld b, a
	ld a, [wPlayerSelectedMove]
	jr z, .gotMove
	ld a, [wEnemySelectedMoveHi]
	ld b, a
	ld a, [wEnemySelectedMove]
.gotMove
	inc b
	dec b
	jr z, .no
	cp LOW(FLAME_WHEEL)
	jr z, .thaw
	cp LOW(SACRED_FIRE)
	jr nz, .no
.thaw
	res FRZ, [hl]
	push hl
	ld hl, JThawedText
	call PrintText
	pop hl
	pop bc
	pop af
	scf
	ret
.no
	pop bc
	pop af
	and a
	ret

JThawedText:
	text "<USER>"
	line "est dégelé!"
	prompt

; ---------------------------------------------------------------- damage and accuracy

; HOOK_J_CRIT (CriticalHitTest, c = the move's low byte): a move of 256 and above is KARATE CHOP (a high-critical move of the tables)
; when it is AEROBLAST or COUP-CROIX and "no move" otherwise, so that its low byte matches no Kanto move. Keeps all but c.
JohtoCrit:
	push af
	call GetTurnMoveNumHi
	and a
	jr z, .kanto
	ld a, c
	ld c, 0
	cp LOW(AEROBLAST)
	jr z, .high
	cp LOW(CROSS_CHOP)
	jr nz, .kanto
.high
	ld c, KARATE_CHOP ; move-lo ok (the high-critical Kanto id of the tables)
.kanto
	pop af
	ret

; HOOK_J_TYPE_CHART (AdjustDamageForMoveType, before the chart): d and e = the defender's types. A foe identified by CLAIRVOYANCE
; loses the immunity of its Ghost type to Normal and Fighting moves (the type becomes a neutral one for them). Keeps all but d, e.
JohtoTypeChart:
	push af
	push hl
	call JTargetState
	bit MSF_FORESEEN, [hl]
	jr z, .done
	ld hl, wPlayerMoveType
	ldh a, [hWhoseTurn]
	and a
	jr z, .gotType
	ld hl, wEnemyMoveType
.gotType
	ld a, [hl]
	and a ; NORMAL
	jr z, .hide
	cp FIGHTING
	jr nz, .done
.hide
	ld a, d
	cp GHOST
	jr nz, .notD
	ld d, DRAGON
.notD
	ld a, e
	cp GHOST
	jr nz, .done
	ld e, DRAGON
.done
	pop hl
	pop af
	ret

; HOOK_J_EVASION (CalcHitChance, c = 14 - the target's evasion stage): the foe identified by CLAIRVOYANCE cannot dodge above +0.
; Keeps all but c.
JohtoEvasion:
	push af
	push hl
	call JTargetState
	bit MSF_FORESEEN, [hl]
	jr z, .done
	ld a, c
	cp 7
	jr nc, .done
	ld c, 7
.done
	pop hl
	pop af
	ret

; HOOK_J_MULTI_HIT (the multi-hit loop, before wXNumAttacksLeft goes down; keeps hl): TRIPLE PIED's second and third hits deal 2 and 3
; times the first one's damage. Clobbers all but hl.
JohtoMultiHit:
	push hl
	ldh a, [hWhoseTurn]
	and a
	ld a, [wPlayerMoveEffect]
	ld hl, wPlayerNumAttacksLeft
	jr z, .gotSide
	ld a, [wEnemyMoveEffect]
	ld hl, wEnemyNumAttacksLeft
.gotSide
	cp TRIPLE_KICK_EFFECT
	jr nz, .done
	ld a, [hl] ; 3 after the first hit, 2 after the second
	ld b, a
	ld a, 4
	sub b ; the hits done: 1, then 2
	ld b, a
	ld a, [wDamage]
	ld h, a
	ld a, [wDamage + 1]
	ld l, a
	ld d, h
	ld e, l
	srl d
	rr e
	dec b
	jr z, .whole ; after one hit: damage + damage
	jr .half
.whole
	ld d, h
	ld e, l
.half
	add hl, de ; one hit done: x2, two hits done: x1.5 (that is 3 times the first)
	jr nc, .store
	ld hl, $ffff
.store
	ld a, h
	ld [wDamage], a
	ld a, l
	ld [wDamage + 1], a
.done
	pop hl
	ret

; HOOK_J_CALL_MOVE (the call-another-move step of ExecutePlayerMove / ExecuteEnemyMove, for BLABLA DODO): the sleeping user uses one
; of its other moves. Carry = it failed (the user is awake, or has nothing to call): the line is printed. On success the move is
; loaded like Metronome's, ready for the charge test. Clobbers all.
JohtoCallMove:
	call JUserStatus
	ld a, [hl]
	and SLP_MASK
	jp z, .failed
; up to 16 draws among the four slots
	ld e, 16
.draw
	push de
	call JRandom
	pop de
	and 3
	ld c, a
	push de
	call JGetUserMove ; de = the move of slot c
	ld a, e
	ld b, d
	pop de
	and a
	jr z, .next
	ld l, a
	ld a, b
	and a
	jr z, .kantoMove
	ld a, l
	cp LOW(SLEEP_TALK)
	jr z, .next
	jr .allowed
.kantoMove
	ld a, l
	cp STRUGGLE
	jr z, .next
	cp METRONOME
	jr z, .next
	cp MIRROR_MOVE
	jr z, .next
	cp RAZOR_WIND ; move-lo ok (a Kanto move: the new ones are handled above)
	jr z, .next
	cp SOLARBEAM
	jr z, .next
	cp SKULL_BASH
	jr z, .next
	cp SKY_ATTACK
	jr z, .next
	cp FLY ; move-lo ok (the same)
	jr z, .next
	cp DIG
	jr z, .next
	cp BIDE
	jr z, .next
.allowed
	push bc
	push hl
	call JPlayMoveAnim
	pop hl
	pop bc
	ldh a, [hWhoseTurn]
	and a
	ld de, wPlayerMoveNum
	jr nz, .enemy
	ld a, l
	ld [wPlayerSelectedMove], a
	ld a, b
	ld [wPlayerSelectedMoveHi], a
	jr .load
.enemy
	ld a, l
	ld [wEnemySelectedMove], a
	ld a, b
	ld [wEnemySelectedMoveHi], a
	ld de, wEnemyMoveNum
.load
	ld a, b
	ld [wMoveArgHi], a
	ld a, l
	ld [wNamedObjectIndex], a ; species-lo ok (a move id)
	callfar ReloadMoveDataFar ; de = wPlayerMoveNum / wEnemyMoveNum
	and a
	ret
.next
	dec e
	jr nz, .draw
.failed
	call JFail
	scf
	ret

; HOOK_J_COUNTER (HandleCounterMove, the move is not COUNTER): VOILE MIROIR strikes back at double the damage of a special hit.
; z = it was VOILE MIROIR (wMoveMissed and wDamage are set, like Counter's); nz = it was not, nothing done. Clobbers all.
JohtoCounter:
	ldh a, [hWhoseTurn]
	and a
	ld a, [wPlayerSelectedMoveHi]
	ld b, a
	ld a, [wPlayerSelectedMove]
	ld c, a
	jr z, .gotMine
	ld a, [wEnemySelectedMoveHi]
	ld b, a
	ld a, [wEnemySelectedMove]
	ld c, a
.gotMine
	ld a, b
	and a
	jr z, .notMirrorCoat
	ld a, c
	cp LOW(MIRROR_COAT)
	jr nz, .notMirrorCoat
	ld a, 1
	ld [wMoveMissed], a ; it misses unless everything below holds
	ldh a, [hWhoseTurn]
	and a
	ld a, [wEnemySelectedMoveHi]
	ld d, a
	ld a, [wEnemySelectedMove]
	ld e, a
	ld hl, wEnemyMovePower
	jr z, .foeMove
	ld a, [wPlayerSelectedMoveHi]
	ld d, a
	ld a, [wPlayerSelectedMove]
	ld e, a
	ld hl, wPlayerMovePower
.foeMove
	ld a, d
	and a
	jr z, .notBoth
	ld a, e
	cp LOW(MIRROR_COAT)
	jr z, .missed ; two VOILE MIROIR: the second one misses
.notBoth
	ld a, [hli] ; the power of the foe's move, hl = its type
	and a
	jr z, .missed
	ld c, [hl]
	call JIsSpecialMove ; carry = a special move (the rules decide)
	jr nc, .missed
	ld hl, wDamage
	ld a, [hli]
	or [hl]
	jr z, .missed
	ld a, [hl]
	add a
	ld [hld], a
	ld a, [hl]
	adc a
	ld [hl], a
	jr nc, .doubled
	ld a, $ff
	ld [hli], a
	ld [hl], a
.doubled
	xor a
	ld [wMoveMissed], a
	callfar MoveHitTest
.missed
	xor a
	ret
.notMirrorCoat
	or 1
	ret



; bc = HP, de = max HP -> e = the pixels of its HP bar (1-48): GetHPBarLength of the HP bar code, lifted (callfar would lose bc).
JHPBarPixels:
	push hl
	xor a
	ld hl, hMultiplicand
	ld [hli], a
	ld a, b
	ld [hli], a
	ld a, c
	ld [hli], a
	ld [hl], 48
	call Multiply
	ld a, d
	and a
	jr z, .maxSmaller256
	srl d
	rr e
	srl d
	rr e
	ldh a, [hMultiplicand + 1]
	ld b, a
	ldh a, [hMultiplicand + 2]
	srl b
	rr a
	srl b
	rr a
	ldh [hMultiplicand + 2], a
	ld a, b
	ldh [hMultiplicand + 1], a
.maxSmaller256
	ld a, e
	ldh [hDivisor], a
	ld b, 4
	call Divide
	ldh a, [hMultiplicand + 2]
	ld e, a
	pop hl
	and a
	ret nz
	ld e, 1
	ret

; a = a power, b = the number of doublings -> a = the power times 2^b, at most 255. Keeps hl, c, d, e.
JShiftPower:
	inc b
	dec b
	ret z
	sla a
	jr nc, .next
	ld a, 255
.next
	dec b
	jr JShiftPower

; d = the high bit of a move, e = its low byte, c = its type -> carry = a special move (GEN 1 rules: by type; MODERN: the split's table).
; (IsSpecialAttack is in the Battle Core's bank.) Clobbers a, b, hl.
JIsSpecialMove:
	call ModernRulesActive
	jr nz, .byMove
	ld a, c
	cp SPECIAL
	ccf
	ret
.byMove
	ld a, d
	ld [wMoveArgHi], a
	call SpecialMoveFlagsPointer ; hl = the table (consumes wMoveArgHi)
	ld a, e
	dec a
	ld b, a
	srl a
	srl a
	srl a
	add l
	ld l, a
	jr nc, .addr
	inc h
.addr
	ld a, b
	and 7
	ld b, a
	ld a, BANK(SpecialMoveFlags)
	call GetFarByte
	inc b
.rotate
	rrca
	dec b
	jr nz, .rotate
	ret
