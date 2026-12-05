; Lot 13c: the effects of the 70 Crystal moves (docs/johto-moves.md).
;
; Every effect of the moves $101-$146 whose id is FIRST_JOHTO_EFFECT or more is reached through HOOK_J_EFFECT from
; _JumpMoveEffect (Battle Core): JohtoEffectHook indexes JohtoEffectPointers and jumps to the handler, which runs with
; hWhoseTurn = the user and returns with a plain `ret`. The state of the lingering effects (Protect, Perish Song, Encore,
; Spikes, ...) is the 14 bytes per side of wPlayerMoveState / wEnemyMoveState (constants/battle_constants.asm, MS_*).
;
; This section is not the Battle Core's bank: a routine of the core is reached with `callfar` (it loses a, b, c, hl) and a text
; of the core cannot be printed from here, so the small texts and the small helpers are written again below. The
; texts are Crystal's, in the French of pokecrystal-mobile-fra (rows of 17 tiles or fewer).

SECTION "Johto Moves", ROMX

; HOOK_J_EFFECT: a = the effect id (FIRST_JOHTO_EFFECT or more), hWhoseTurn = the user. Runs the effect; clobbers all.
JohtoEffectHook:
	sub FIRST_JOHTO_EFFECT
	add a
	ld c, a
	ld b, 0
	ld hl, JohtoEffectPointers
	add hl, bc
	ld a, [hli]
	ld h, [hl]
	ld l, a
	jp hl

JohtoEffectPointers:
	table_width 2
	dw SketchEffect              ; SKETCH_EFFECT
	dw TrapEffect                ; TRAP_EFFECT
	dw LockOnEffect              ; LOCK_ON_EFFECT
	dw NightmareEffect           ; NIGHTMARE_EFFECT
	dw CurseEffect               ; CURSE_EFFECT
	dw Conversion2Effect         ; CONVERSION2_EFFECT
	dw SpiteEffect               ; SPITE_EFFECT
	dw ProtectEffect             ; PROTECT_EFFECT
	dw EndureEffect              ; ENDURE_EFFECT
	dw BellyDrumEffect           ; BELLY_DRUM_EFFECT
	dw SpikesEffect              ; SPIKES_EFFECT
	dw ForesightEffect           ; FORESIGHT_EFFECT
	dw DestinyBondEffect         ; DESTINY_BOND_EFFECT
	dw PerishSongEffect          ; PERISH_SONG_EFFECT
	dw SwaggerEffect             ; SWAGGER_EFFECT
	dw HealBellEffect            ; HEAL_BELL_EFFECT
	dw SafeguardEffect           ; SAFEGUARD_EFFECT
	dw PainSplitEffect           ; PAIN_SPLIT_EFFECT
	dw BatonPassEffect           ; BATON_PASS_EFFECT
	dw EncoreEffect              ; ENCORE_EFFECT
	dw DayHealEffect             ; DAY_HEAL_EFFECT
	dw PsychUpEffect             ; PSYCH_UP_EFFECT
	dw FutureSightEffect         ; FUTURE_SIGHT_EFFECT
	dw PresentHealEffect         ; PRESENT_HEAL_EFFECT
	dw JNothing                  ; SLEEP_TALK_EFFECT (the called move: HOOK_J_CALL_MOVE)
	dw TripleKickEffect          ; TRIPLE_KICK_EFFECT (HOOK_J_MULTI_HIT scales the hits)
	dw ThiefEffect               ; THIEF_EFFECT
	dw SnoreEffect               ; SNORE_EFFECT (HOOK_J_SLEEP_MOVE and HOOK_J_HIT_TEST: only while asleep)
	dw JNothing                  ; FLAIL_EFFECT (HOOK_J_MOVE_LOAD)
	dw JNothing                  ; PRESENT_EFFECT (HOOK_J_MOVE_LOAD)
	dw JNothing                  ; MAGNITUDE_EFFECT (HOOK_J_MOVE_LOAD)
	dw FuryCutterEffect          ; FURY_CUTTER_EFFECT
	dw RolloutEffect             ; ROLLOUT_EFFECT
	dw JNothing                  ; FALSE_SWIPE_EFFECT (the damage is capped in HOOK_J_SURVIVE)
	dw JNothing                  ; PURSUIT_EFFECT (HOOK_J_MOVE_LOAD)
	dw RapidSpinEffect           ; RAPID_SPIN_EFFECT
	dw BeatUpEffect              ; BEAT_UP_EFFECT
	dw JNothing                  ; MIRROR_COAT_EFFECT (HOOK_J_COUNTER)
	dw MudSlapEffect             ; MUD_SLAP_EFFECT
	dw OctazookaEffect           ; OCTAZOOKA_EFFECT
	dw Paralyze100Effect         ; PARALYZE_100_EFFECT
	dw Confusion100Effect        ; CONFUSION_100_EFFECT
	dw DefenseUpSideEffect       ; DEFENSE_UP_SIDE_EFFECT
	dw AllUpSideEffect           ; ALL_UP_SIDE_EFFECT
	assert_table_length NUM_MOVE_EFFECTS - FIRST_JOHTO_EFFECT + 1

JNothing:
	ret

; ---------------------------------------------------------------- small helpers

; hl = the state of hWhoseTurn's Pokemon. Keeps bc, de.
JUserState:
	ld hl, wPlayerMoveState
	ldh a, [hWhoseTurn]
	and a
	ret z
	ld hl, wEnemyMoveState
	ret

; hl = the state of the foe of hWhoseTurn's Pokemon. Keeps bc, de.
JTargetState:
	ld hl, wEnemyMoveState
	ldh a, [hWhoseTurn]
	and a
	ret z
	ld hl, wPlayerMoveState
	ret

; a = a side (0 the player's, 1 the enemy's) -> hl = its state. Keeps bc, de.
JStateOf:
	ld hl, wPlayerMoveState
	and a
	ret z
	ld hl, wEnemyMoveState
	ret

; "Mais échoue!". Clobbers all.
JFail:
	ld hl, JButItFailedText
	jp PrintText

JButItFailedText:
	text_far _ButItFailedText
	text_end

; z = the foe of hWhoseTurn's Pokemon has no substitute (as CheckTargetSubstitute). Keeps bc, de, hl.
JTargetSubstitute:
	push hl
	ld hl, wEnemyBattleStatus2
	ldh a, [hWhoseTurn]
	and a
	jr z, .next
	ld hl, wPlayerBattleStatus2
.next
	bit HAS_SUBSTITUTE_UP, [hl]
	pop hl
	ret

; hl = the status byte of the foe of hWhoseTurn's Pokemon. Keeps bc, de.
JTargetStatus:
	ld hl, wEnemyMonStatus
	ldh a, [hWhoseTurn]
	and a
	ret z
	ld hl, wBattleMonStatus
	ret

; hl = the status byte of hWhoseTurn's Pokemon. Keeps bc, de.
JUserStatus:
	ld hl, wBattleMonStatus
	ldh a, [hWhoseTurn]
	and a
	ret z
	ld hl, wEnemyMonStatus
	ret

; A random byte: HOOK_BATTLE_RANDOM keeps bc, de, hl (the link's shared list).
; JRandom: a = random. Keeps bc, de, hl.
JRandom:
	gxhook HOOK_BATTLE_RANDOM
	ret

; Plays the animation of the move in use (the one of its row), like an effect of the core. Clobbers all.
JPlayMoveAnim:
	callfar PlayCurrentMoveAnimation
	ret

; a = an animation id: plays it (the core's PlayBattleAnimation). Clobbers all.
JPlayAnim:
	ld [wAnimationID], a
	callfar PlayBattleAnimationGotID
	ret

; Accuracy test of the effect (the core's MoveHitTest): z = it hit. Clobbers all.
JHitTest:
	callfar MoveHitTest
	ld a, [wMoveMissed]
	and a
	ret

; hl = a text; prints it with the side `d` as hWhoseTurn ("<USER>"), which comes back after. Clobbers all.
JPrintFor:
	ldh a, [hWhoseTurn]
	push af
	ld a, d
	ldh [hWhoseTurn], a
	call PrintText
	pop af
	ldh [hWhoseTurn], a
	ret

; ---------------------------------------------------------------- stat stages

; d = a side (0 the player's Pokemon, 1 the enemy's), c = MOD_*, b = the change (+1, +2, -1, -2), e = 0: print the line, 1: silent.
; Moves the stage (1-13, 7 = +0) and recalculates the stat (the burn and paralysis penalties are not applied again, as the Gen 1
; effects). Returns carry = the stage is at its limit (nothing changed, nothing printed). Clobbers all.
JChangeStat:
	push de
	push bc
	ld a, d
	ld [wCalculateWhoseStats], a
	ld hl, wPlayerMonStatMods
	and a
	jr z, .mods
	ld hl, wEnemyMonStatMods
.mods
	ld e, c
	ld d, 0
	add hl, de
	bit 7, b
	ld a, [hl]
	jr nz, .lower
	cp 13
	jr nc, .limit
	add b
	cp 14
	jr c, .store
	ld a, 13
	jr .store
.lower
	cp 2
	jr c, .limit
	add b
	jr nz, .store
	ld a, 1
.store
	ld [hl], a
	pop bc
	pop de
	push de
	push bc
	ld a, c
	cp MOD_SP_DEF
	jr z, .spDef
	cp MOD_ACCURACY
	jr nc, .recalculated ; accuracy and evasion are read from the stages
	call JCalcStat ; c = the stat (0-3), wCalculateWhoseStats = the side
	jr .recalculated
.spDef
	callfar ApplySpDefMod
.recalculated
	pop bc
	pop de
	ld a, e
	and a
	jr nz, .silent
	push de
	push bc
	call JStatName ; c = the stage index: the name goes to wStringBuffer
	pop bc
	pop de
	ld a, b
	ld hl, JStatUp1Text
	cp 1
	jr z, .print
	ld hl, JStatUp2Text
	cp 2
	jr z, .print
	ld hl, JStatDown1Text
	cp -1
	jr z, .print
	ld hl, JStatDown2Text
.print
	ldh a, [hWhoseTurn]
	push af
	ld a, d
	ldh [hWhoseTurn], a
	call PrintText
	pop af
	ldh [hWhoseTurn], a
.silent
	and a
	ret
.limit
	pop bc
	pop de
	scf
	ret

; c = a stat index (MOD_*) -> its short name in wStringBuffer ("FOR", "DEF"...; the MODERN rules call the Special stat ATQ.SPE). Keeps bc, de.
JStatName:
	push bc
	push de
	ld a, c
	cp MOD_SPECIAL
	jr nz, .gotIndex
	call ModernRulesActive
	ld a, c
	jr z, .gotIndex
	ld a, 7 ; ATQ.SPE
.gotIndex
	ld c, a
	ld b, 0
	ld hl, JStatNames
	ld a, c
	add a
	add a
	add a ; 8 bytes a name
	ld e, a
	ld d, 0
	add hl, de
	ld de, wStringBuffer
	ld bc, 8
	call CopyData
	pop de
	pop bc
	ret

JStatNames:
	db "FOR@@@@@"
	db "DEF@@@@@"
	db "VIT@@@@@"
	db "SPE@@@@@"
	db "PRE@@@@@"
	db "ESQ@@@@@"
	db "DEF.SPE@"
	db "ATQ.SPE@"

; c = a stat (0-3: Attack, Defense, Speed, Special), wCalculateWhoseStats = the side: its modified stat is its unmodified stat times the
; ratio of its stage (the core's CalculateModifiedStat, lifted: callfar would lose c). Keeps bc, de.
JCalcStat:
	push bc
	push de
	ld b, c
	ld a, [wCalculateWhoseStats]
	and a
	ld hl, wPlayerMonStatMods
	jr z, .mods
	ld hl, wEnemyMonStatMods
.mods
	ld e, b
	ld d, 0
	add hl, de
	ld a, [hl] ; the stage (1-13)
	push af
	ld a, [wCalculateWhoseStats]
	and a
	ld hl, wBattleMonAttack
	ld de, wPlayerMonUnmodifiedAttack
	jr z, .stats
	ld hl, wEnemyMonAttack
	ld de, wEnemyMonUnmodifiedAttack
.stats
	ld a, b
	add a
	ld c, a
	ld b, 0
	add hl, bc ; the modified stat
	ld a, e
	add c
	ld e, a
	jr nc, .unmodified
	inc d ; the unmodified stat
.unmodified
	pop af
	push hl
	dec a
	add a
	ld c, a
	ld b, 0
	ld hl, StatModifierRatios
	add hl, bc
	ld a, BANK(StatModifierRatios)
	call GetFarByte ; the numerator
	ld b, a
	inc hl
	ld a, BANK(StatModifierRatios)
	call GetFarByte ; the denominator
	ld c, a
	xor a
	ldh [hMultiplicand], a
	ld a, [de]
	ldh [hMultiplicand + 1], a
	inc de
	ld a, [de]
	ldh [hMultiplicand + 2], a
	ld a, b
	ldh [hMultiplier], a
	call Multiply
	ld a, c
	ldh [hDivisor], a
	ld b, 4
	call Divide
	pop hl
	ldh a, [hDividend + 3]
	sub LOW(MAX_STAT_VALUE)
	ldh a, [hDividend + 2]
	sbc HIGH(MAX_STAT_VALUE)
	jr c, .store
	ld a, HIGH(MAX_STAT_VALUE)
	ldh [hDividend + 2], a
	ld a, LOW(MAX_STAT_VALUE)
	ldh [hDividend + 3], a
.store
	ldh a, [hDividend + 2]
	ld [hli], a
	ld b, a
	ldh a, [hDividend + 3]
	ld [hl], a
	or b
	jr nz, .done
	inc [hl] ; a stat is never 0
.done
	pop de
	pop bc
	ret

JStatUp1Text:
	text "<USER>"
	line "gagne"
	cont "@"
	text_ram wStringBuffer
	text "!"
	prompt

JStatUp2Text:
	text "<USER>"
	line "gagne"
	cont "@"
	text_ram wStringBuffer
	text_start
	cont "à fond!"
	prompt

JStatDown1Text:
	text "<USER>"
	line "perd"
	cont "@"
	text_ram wStringBuffer
	text "!"
	prompt

JStatDown2Text:
	text "<USER>"
	line "perd"
	cont "@"
	text_ram wStringBuffer
	text_start
	cont "à fond!"
	prompt

; ---------------------------------------------------------------- side effects of damaging moves (after the damage, the foe still stands)

; Mud-Slap: the foe's accuracy -1, always. Octazooka: 50 %.
MudSlapEffect:
	jr JAccuracyDownSide
OctazookaEffect:
	gxhook HOOK_ABILITY_SIDE_RANDOM
	cp 50 percent + 1
	ret nc
JAccuracyDownSide:
	call JTargetSubstitute
	ret nz
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a
	ld c, MOD_ACCURACY
	ld b, -1
	ld e, 0
	jp JChangeStat

; Steel Wing: 10 % of Defense +1 for the user. Ancientpower: 10 % of every stat +1.
DefenseUpSideEffect:
	gxhook HOOK_ABILITY_SIDE_RANDOM
	cp 10 percent + 1
	ret nc
	ldh a, [hWhoseTurn]
	ld d, a
	ld c, MOD_DEFENSE
	ld b, 1
	ld e, 0
	jp JChangeStat

AllUpSideEffect:
	gxhook HOOK_ABILITY_SIDE_RANDOM
	cp 10 percent + 1
	ret nc
	ldh a, [hWhoseTurn]
	ld d, a
	ld c, MOD_ATTACK
.loop
	push de
	push bc
	ld b, 1
	ld e, 1
	call JChangeStat
	pop bc
	pop de
	inc c
	ld a, c
	cp MOD_ACCURACY
	jr nz, .loop ; attack, defense, speed, special; the Special Defense stage follows with the modern rules
	call ModernRulesActive
	jr z, .done
	push de
	ld c, MOD_SP_DEF
	ld b, 1
	ld e, 1
	call JChangeStat
	pop de
.done
	ld hl, JAllStatsUpText
	jp JPrintFor

JAllStatsUpText:
	text "Les stats de"
	line "<USER>"
	cont "montent!"
	prompt

; Zap Cannon and DynamicPunch: the foe is paralysed / confused, always (Crystal's 100 % side effect).
Paralyze100Effect:
	call JTargetSubstitute
	ret nz
	call JTargetStatus
	ld a, [hl]
	and a
	ret nz
	ldh a, [hWhoseTurn]
	and a
	ld a, [wPlayerMoveType]
	jr z, .gotType
	ld a, [wEnemyMoveType]
.gotType
	ld b, a
	ld de, 0
	ldh a, [hWhoseTurn]
	and a
	ld hl, wEnemyMonType1
	jr z, .types
	ld hl, wBattleMonType1
.types
	ld a, [hli]
	cp b
	ret z ; as Gen 1: the target's own type is never paralysed by the move
	ld a, [hl]
	cp b
	ret z
	ld a, 1 << PAR
	gxhook HOOK_STATUS_TYPE_IMMUNE
	ret c
	call JTargetStatus
	ld [hl], 1 << PAR
	callfar QuarterSpeedDueToParalysis
	ldh a, [hWhoseTurn]
	and a
	ld a, ENEMY_HUD_SHAKE_ANIM
	call z, JPlayAnim
	ld hl, JParalyzedText
	jp PrintText

JParalyzedText:
	text_far _ParalyzedMayNotAttackText
	text_end

Confusion100Effect:
	call JTargetSubstitute
	ret nz
	ld hl, wEnemyBattleStatus1
	ld bc, wEnemyConfusedCounter
	ldh a, [hWhoseTurn]
	and a
	jr z, .gotTarget
	ld hl, wPlayerBattleStatus1
	ld bc, wPlayerConfusedCounter
.gotTarget
	bit CONFUSED, [hl]
	ret nz
	set CONFUSED, [hl]
	push bc
	call JRandom
	pop bc
	and 3
	inc a
	inc a
	ld [bc], a ; 2-5 turns
	ld hl, JBecameConfusedText
	jp PrintText

JBecameConfusedText:
	text_far _BecameConfusedText
	text_end


; ---------------------------------------------------------------- HP

; a = a side -> hl = its HP, de = its max HP. Keeps bc.
JSideHP:
	ld hl, wBattleMonHP
	ld de, wBattleMonMaxHP
	and a
	ret z
	ld hl, wEnemyMonHP
	ld de, wEnemyMonMaxHP
	ret

; d = a side, hl = the bar's wHPBar* values are set: animates the bar of that side. Clobbers all.
JAnimateHPBar:
	ld a, d
	and a
	ld a, 1
	hlcoord 10, 9
	jr z, .go
	hlcoord 2, 2
	xor a
.go
	ld [wHPBarType], a
	predef UpdateHPBar2
	ret

; d = a side, bc = HP lost (at most what it has): subtracts it and animates the bar. Returns z = it fainted. Clobbers all.
JLoseHP:
	push de
	ld a, d
	call JSideHP
	ld a, [de]
	ld [wHPBarMaxHP + 1], a
	inc de
	ld a, [de]
	ld [wHPBarMaxHP], a
	inc hl
	ld a, [hl]
	ld [wHPBarOldHP], a
	sub c
	ld [hld], a
	ld [wHPBarNewHP], a
	ld a, [hl]
	ld [wHPBarOldHP + 1], a
	sbc b
	ld [hl], a
	ld [wHPBarNewHP + 1], a
	jr nc, .stored
	xor a
	ld [hli], a
	ld [hl], a
	ld [wHPBarNewHP], a
	ld [wHPBarNewHP + 1], a
.stored
	pop de
	push de
	call JAnimateHPBar
	pop de
	ld a, d
	call JSideHP
	ld a, [hli]
	or [hl]
	ret

; d = a side, bc = its new HP (capped at its max): writes it and animates the bar. Clobbers all.
JSetHP:
	push de
	ld a, d
	call JSideHP
	ld a, [de]
	cp b
	jr c, .cap
	jr nz, .ok
	inc de
	ld a, [de]
	dec de
	cp c
	jr nc, .ok
.cap
	ld a, [de]
	ld b, a
	inc de
	ld a, [de]
	ld c, a
	dec de
.ok
	ld a, [de]
	ld [wHPBarMaxHP + 1], a
	inc de
	ld a, [de]
	ld [wHPBarMaxHP], a
	ld a, [hli]
	ld [wHPBarOldHP + 1], a
	ld a, [hl]
	ld [wHPBarOldHP], a
	ld a, c
	ld [hld], a
	ld [wHPBarNewHP], a
	ld a, b
	ld [hl], a
	ld [wHPBarNewHP + 1], a
	pop de
	jp JAnimateHPBar

; d = a side, bc = HP gained (capped at its max): adds it and animates the bar. Clobbers all.
JGainHP:
	push de
	ld a, d
	call JSideHP
	inc hl
	ld a, [hld]
	add c
	ld c, a
	ld a, [hl]
	adc b
	ld b, a
	pop de
	jr JSetHP

; d = a side -> bc = half its max HP (at least 1). Keeps d. Clobbers a, e, hl.
JHalfMaxHP:
	push de
	ld a, d
	call JSideHP
	ld a, [de]
	ld b, a
	inc de
	ld a, [de]
	ld c, a
	srl b
	rr c
	pop de
	ld a, b
	or c
	ret nz
	inc c
	ret

; d = a side -> bc = a quarter of its max HP (at least 1). Keeps d. Clobbers a, e, hl.
JQuarterMaxHP:
	call JHalfMaxHP
	srl b
	rr c
	ld a, b
	or c
	ret nz
	inc c
	ret

; d = a side -> z = its HP is at its max. Keeps d. Clobbers a, e, hl.
JHPIsFull:
	push de
	ld a, d
	call JSideHP
	ld a, [de]
	cp [hl]
	jr nz, .done
	inc de
	inc hl
	ld a, [de]
	cp [hl]
.done
	pop de
	ret

; hWhoseTurn's move is loaded: computes its damage into wDamage the way a normal hit does (GetDamageVars, CalculateDamage,
; the type chart, the random factor), nothing is applied. Returns z = it has no power. Clobbers all.
JComputeDamage:
	xor a
	ld [wCriticalHitOrOHKO], a
	ldh a, [hWhoseTurn]
	and a
	jr nz, .enemy
	callfar GetDamageVarsForPlayerAttack
	jr .calc
.enemy
	callfar GetDamageVarsForEnemyAttack
.calc
	callfar CalculateDamage
	ret z
	callfar AdjustDamageForMoveType
	callfar RandomizeDamage
	or 1
	ret

; ---------------------------------------------------------------- SKETCH

; Crystal's three guards (13c review I1): no SKETCH in a link battle (the partner sees only the enemy's copy of the moves, which a switch reloads
; from the party: the two Game Boys would then run different moves in the same slot), none by a transformed user (it would overwrite the
; Pokemon's own moves in the party), none against a substitute.
SketchEffect:
	ld a, [wLinkState]
	cp LINK_STATE_BATTLING
	jp z, JFail
	ld hl, wPlayerBattleStatus3
	ldh a, [hWhoseTurn]
	and a
	jr z, .gotStatus3
	ld hl, wEnemyBattleStatus3
.gotStatus3
	bit TRANSFORMED, [hl]
	jp nz, JFail
	call JTargetSubstitute
	jp nz, JFail
	ldh a, [hWhoseTurn]
	and a
	ld hl, wEnemyUsedMove
	ld de, wEnemyUsedMoveHi
	jr z, .gotFoeMove
	ld hl, wPlayerUsedMove
	ld de, wPlayerUsedMoveHi
.gotFoeMove
	ld a, [de]
	ld d, a
	ld a, [hl]
	ld e, a ; de = the foe's last move
	and a
	jp z, JFail
	ld a, d
	and a
	jr nz, .notStruggle
	ld a, e
	cp STRUGGLE
	jp z, JFail
	jr .notSketch
.notStruggle
	ld a, e
	cp LOW(SKETCH)
	jp z, JFail ; SKETCH cannot be sketched
.notSketch
; the user must not know it already
	ld c, 0
.known
	push de
	call JGetUserMove
	ld a, d
	ld b, a
	ld a, e
	pop de
	cp e
	jr nz, .next
	ld a, b
	cp d
	jp z, JFail
.next
	inc c
	ld a, c
	cp NUM_MOVES
	jr nz, .known
	call JSketchSlot
	jp c, JFail
	push de
	call JPlayMoveAnim
	pop de
; the slot of SKETCH becomes the sketched move: the battle copy first (de = the move)
	call JSketchSlot ; c = the slot
	ldh a, [hWhoseTurn]
	and a
	ld hl, wBattleMonMoves
	ld a, [wBattleMonMovesHi]
	ld b, a
	jr z, .gotBattleList
	ld hl, wEnemyMonMoves
	ld a, [wEnemyMonMovesHi]
	ld b, a
.gotBattleList
	call SetMove9Bits ; the low byte at hl + c, the high bit into b
	ldh a, [hWhoseTurn]
	and a
	ld a, b
	jr nz, .storeEnemyBits
	ld [wBattleMonMovesHi], a
	jr .bitsStored
.storeEnemyBits
	ld [wEnemyMonMovesHi], a
.bitsStored
; its PP are the row's
	ld a, e
	ld [wNamedObjectIndex], a ; species-lo ok (a move id)
	ld a, d
	ld [wMoveArgHi], a
	push de
	push bc
	call JMovePP
	pop bc
	pop de
	ld b, a ; b = the PP, c = the slot
	ldh a, [hWhoseTurn]
	and a
	ld hl, wBattleMonPP
	jr z, .gotPP
	ld hl, wEnemyMonPP
.gotPP
	ld a, c
	add l
	ld l, a
	jr nc, .ppAddr
	inc h
.ppAddr
	ld [hl], b
; the party struct of the player's Pokemon keeps it for good
	ldh a, [hWhoseTurn]
	and a
	jr nz, .named
	push de
	push bc
	ld hl, wPartyMon1PP
	ld a, [wPlayerMonNumber]
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	pop bc
	ld a, c
	add l
	ld l, a
	jr nc, .partyPP
	inc h
.partyPP
	ld [hl], b
	push bc
	ld hl, wPartyMon1Moves
	ld a, [wPlayerMonNumber]
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	pop bc
	pop de
	call SetStructMove9 ; hl = the moves of the struct, c = the slot, de = the move
.named
	ld a, e
	ld [wNamedObjectIndex], a ; species-lo ok (a move id)
	ld a, d
	ld [wMoveArgHi], a
	call GetMoveName
	ld hl, JSketchedText
	jp PrintText

; -> c = the slot of hWhoseTurn's Pokemon that holds SKETCH (the slot just used, else the first one: SLEEP TALK and MIRROR MOVE can call it from
; another slot, 13c review minor 4), carry = none. Keeps de.
JSketchSlot:
	ldh a, [hWhoseTurn]
	and a
	ld a, [wPlayerMoveListIndex]
	jr z, .gotSlot
	ld a, [wEnemyMoveListIndex]
.gotSlot
	ld c, a
	call .isSketch
	jr z, .found
	ld c, 0
.scan
	call .isSketch
	jr z, .found
	inc c
	ld a, c
	cp NUM_MOVES
	jr nz, .scan
	scf
	ret
.found
	and a
	ret
.isSketch ; z = the move of slot c is SKETCH
	push de
	call JGetUserMove
	ld a, d
	and a
	jr z, .notSketch
	ld a, e
	cp LOW(SKETCH)
	pop de
	ret
.notSketch
	pop de
	or 1 ; nz
	ret

JSketchedText:
	text "<USER>"
	line "GRIBOUILLE"
	cont "@"
	text_ram wNameBuffer
	text "!"
	prompt

; c = a slot (0-3) -> de = that move of hWhoseTurn's battle Pokemon. Keeps bc.
JGetUserMove:
	ldh a, [hWhoseTurn]
	and a
	jp z, GetBattleMonMove9
	jp GetEnemyMonMove9

; [wNamedObjectIndex] = the low byte of a move, [wMoveArgHi] = its high bit (consumed) -> a = its base PP. Clobbers hl, de, bc.
JMovePP:
	ld a, [wNamedObjectIndex] ; species-lo ok (a move id)
JMovePPOf:
	call MoveRowPointer ; hl = its row in BANK(Moves)
	ld de, MOVE_PP
	add hl, de
	ld a, BANK(Moves)
	jp GetFarByte

; ---------------------------------------------------------------- MEAN LOOK / SPIDER WEB, LOCK-ON / MIND READER

; The foe cannot switch out or flee (MSF_TRAPPED of its state; it ends when the user leaves the field).
TrapEffect:
	call JHitTest
	jp nz, JFail
	call JTargetSubstitute
	jp nz, JFail
	call JTargetState
	bit MSF_TRAPPED, [hl]
	jp nz, JFail
	set MSF_TRAPPED, [hl]
	call JPlayMoveAnim
	ld hl, JTrappedText
	jp PrintText

JTrappedText:
	text "<TARGET>"
	line "ne peut plus"
	cont "s'échapper!"
	prompt

; The user's next move cannot miss (MSF_LOCKED_ON of its own state, consumed by HOOK_J_HIT_TEST).
LockOnEffect:
	call JTargetSubstitute
	jp nz, JFail
	call JUserState
	set MSF_LOCKED_ON, [hl]
	call JPlayMoveAnim
	ld hl, JTookAimText
	jp PrintText

JTookAimText:
	text "<USER>"
	line "vise"
	cont "<TARGET>"
	prompt

; ---------------------------------------------------------------- NIGHTMARE, CURSE

NightmareEffect:
	call JHitTest
	jp nz, JFail
	call JTargetSubstitute
	jp nz, JFail
	call JTargetStatus
	ld a, [hl]
	and SLP_MASK
	jp z, JFail
	call JTargetState
	bit MSF_NIGHTMARE, [hl]
	jp nz, JFail
	set MSF_NIGHTMARE, [hl]
	call JPlayMoveAnim
	ld hl, JNightmareText
	jp PrintText

JNightmareText:
	text "<TARGET>"
	line "commence à"
	cont "CAUCHEMARDER!"
	prompt

; Ghost: the user loses half its HP and the foe is cursed (it loses a quarter every turn). Others: Speed -1, Attack +1, Defense +1.
CurseEffect:
	ld hl, wBattleMonType
	ldh a, [hWhoseTurn]
	and a
	jr z, .gotTypes
	ld hl, wEnemyMonType
.gotTypes
	ld a, [hli]
	cp GHOST
	jr z, .ghost
	ld a, [hl]
	cp GHOST
	jr z, .ghost
; the stat curse: fails if neither Attack nor Defense can rise
	ld hl, wPlayerMonStatMods
	ldh a, [hWhoseTurn]
	and a
	jr z, .gotMods
	ld hl, wEnemyMonStatMods
.gotMods
	ld a, [hli]
	cp 13
	jr c, .raise
	ld a, [hl]
	cp 13
	jp nc, JFail
.raise
	call JPlayMoveAnim
	ldh a, [hWhoseTurn]
	ld d, a
	ld c, MOD_SPEED
	ld b, -1
	ld e, 0
	push de
	call JChangeStat
	pop de
	ld c, MOD_ATTACK
	ld b, 1
	push de
	call JChangeStat
	pop de
	ld c, MOD_DEFENSE
	ld b, 1
	ld e, 0
	jp JChangeStat
.ghost
	call JTargetSubstitute
	jp nz, JFail
	call JTargetState
	bit MSF_CURSED, [hl]
	jp nz, JFail
	set MSF_CURSED, [hl]
	call JPlayMoveAnim
	ldh a, [hWhoseTurn]
	ld d, a
	call JHalfMaxHP
	call JLoseHP
	ld hl, JCurseText
	jp PrintText

JCurseText:
	text "<USER>"
	line "sacrifie ses PV.."
	para "...et MAUDIT"
	line "<TARGET>"
	prompt

; ---------------------------------------------------------------- CONVERSION2, SPITE

; The user takes a type that resists the foe's last move.
Conversion2Effect:
	ldh a, [hWhoseTurn]
	and a
	ld hl, wEnemyUsedMove
	ld de, wEnemyUsedMoveHi
	jr z, .gotUsed
	ld hl, wPlayerUsedMove
	ld de, wPlayerUsedMoveHi
.gotUsed
	ld a, [hl]
	and a
	jp z, JFail
	ld a, [de]
	and a
	ld a, [hl]
	jr nz, .newMove
	cp STRUGGLE
	jp z, JFail
.newMove
	push af
	ld a, [de]
	ld [wMoveArgHi], a
	pop af
	call MoveRowPointer
	ld de, MOVE_TYPE
	add hl, de
	ld a, BANK(Moves)
	call GetFarByte
	ld d, a ; d = the type of the foe's last move
	cp BIRD
	jp z, JFail
; the candidate types, starting at a random one: the first that resists it
	push de
	call JRandom
	pop de
	and 15
	ld b, a
	ld e, 0 ; (tries)
.try
	ld a, b
	cp JTypeListEnd - JTypeList
	jr c, .inRange
	sub JTypeListEnd - JTypeList
	ld b, a
.inRange
	ld hl, JTypeList
	ld c, b
	ld a, c
	add l
	ld l, a
	jr nc, .read
	inc h
.read
	ld a, [hl]
	ld [wBuffer + 1], a
	ld [wBuffer + 2], a
	push bc
	push de
	callfar CalcTypeEffectivenessFar
	pop de
	pop bc
	ld a, [wTypeEffectiveness] ; (callfar loses a)
	cp EFFECTIVE
	jr c, .found ; resists it, or is immune
	inc b
	inc e
	ld a, e
	cp JTypeListEnd - JTypeList
	jr nz, .try
	jp JFail
.found
	ld a, [wBuffer + 1]
	ld b, a
	ld hl, wBattleMonType
	ldh a, [hWhoseTurn]
	and a
	jr z, .setTypes
	ld hl, wEnemyMonType
.setTypes
	ld a, b
	ld [hli], a
	ld [hl], a
	call JPlayMoveAnim
	ld hl, JConvertedTypeText
	jp PrintText

JTypeList:
	db NORMAL, FIGHTING, FLYING, POISON, GROUND, ROCK, BUG, GHOST, STEEL, FIRE, WATER, GRASS, ELECTRIC, PSYCHIC_TYPE, ICE, DRAGON, DARK, FAIRY
JTypeListEnd:

JConvertedTypeText:
	text_far _ConvertedTypeText
	text_end

; The PP of the foe's last move fall by 2-5.
SpiteEffect:
	call JHitTest
	jp nz, JFail
	ldh a, [hWhoseTurn]
	and a
	ld hl, wEnemyUsedMove
	ld de, wEnemyUsedMoveHi
	jr z, .gotUsed
	ld hl, wPlayerUsedMove
	ld de, wPlayerUsedMoveHi
.gotUsed
	ld a, [de]
	ld d, a
	ld a, [hl]
	ld e, a ; de = the foe's last move
	and a
	jp z, JFail
	ld a, d
	and a
	jr nz, .slot
	ld a, e
	cp STRUGGLE
	jp z, JFail
.slot
	ld c, 0
.find
	push de
	call JGetFoeMove
	ld a, e
	ld b, d
	pop de
	cp e
	jr nz, .next
	ld a, b
	cp d
	jr z, .found
.next
	inc c
	ld a, c
	cp NUM_MOVES
	jp z, JFail
	jr .find
.found
	ldh a, [hWhoseTurn]
	and a
	ld hl, wEnemyMonPP
	jr z, .gotPP
	ld hl, wBattleMonPP
.gotPP
	ld a, c
	add l
	ld l, a
	jr nc, .ppAddr
	inc h
.ppAddr
	ld a, [hl]
	and PP_MASK
	jp z, JFail
	push hl
	push bc
	push de
	call JRandom
	pop de
	pop bc
	pop hl
	and 3
	add 2 ; 2-5
	ld b, a
	ld a, [hl]
	and PP_MASK
	cp b
	jr nc, .lose
	ld b, a ; at most what it has
.lose
	ld a, [hl]
	sub b
	ld [hl], a
	ld a, b
	ld [wBuffer], a
; the party struct of the foe's Pokemon (the enemy's too in a link battle: its Game Boy lowers its own, and a switch reloads the PP from the
; struct), unless it is transformed: the PP it has are those of the moves it copied
	ldh a, [hWhoseTurn]
	and a
	jr z, .enemyFoe
	ld a, [wPlayerBattleStatus3]
	bit TRANSFORMED, a
	jr nz, .noParty
	ld hl, wPartyMon1PP
	ld a, [wPlayerMonNumber]
	jr .partyBase
.enemyFoe
	ld a, [wLinkState]
	cp LINK_STATE_BATTLING
	jr nz, .noParty
	ld a, [wEnemyBattleStatus3]
	bit TRANSFORMED, a
	jr nz, .noParty
	ld hl, wEnemyMon1PP
	ld a, [wEnemyMonPartyPos]
.partyBase
	push bc
	push de
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	pop de
	pop bc
	ld a, c
	add l
	ld l, a
	jr nc, .partyAddr
	inc h
.partyAddr
	ld a, [hl]
	sub b
	jr nc, .partyStore
	xor a
.partyStore
	ld [hl], a
.noParty
	ld a, e
	ld [wNamedObjectIndex], a ; species-lo ok (a move id)
	ld a, d
	ld [wMoveArgHi], a
	call GetMoveName
	call JPlayMoveAnim
	ld hl, JSpiteText
	jp PrintText

JSpiteText:
	text_ram wNameBuffer
	text " de"
	line "<TARGET>"
	cont "baisse de @"
	text_decimal wBuffer, 1, 1
	text "!"
	prompt

; c = a slot (0-3) -> de = that move of the foe of hWhoseTurn's battle Pokemon. Keeps bc.
JGetFoeMove:
	ldh a, [hWhoseTurn]
	and a
	jp z, GetEnemyMonMove9
	jp GetBattleMonMove9

; ---------------------------------------------------------------- PROTECT / DETECT, ENDURE

; Crystal's ProtectChance: fails if the foe went first this turn (MSM_WENT: its turn is over, it moved or not) or if the user has a substitute; each consecutive
; use halves the chance (255, 127, 63...). Returns carry = it failed (the line is printed). Clobbers all.
JProtectChance:
	call JTargetState
	ld de, MS_MISC
	add hl, de
	bit MSM_WENT, [hl]
	jr nz, .failed
	ld hl, wPlayerBattleStatus2
	ldh a, [hWhoseTurn]
	and a
	jr z, .gotStatus2
	ld hl, wEnemyBattleStatus2
.gotStatus2
	bit HAS_SUBSTITUTE_UP, [hl]
	jr nz, .failed
	call JUserState
	ld de, MS_PROTECT
	add hl, de
	push hl
	ld b, $ff
	ld c, [hl]
.halve
	ld a, c
	and a
	jr z, .roll
	dec c
	srl b
	ld a, b
	and a
	jr nz, .halve
	pop hl
	jr .failed
.roll
	push bc
	call JRandom
	pop bc
	and a
	jr nz, .rolled
	ld a, 1
.rolled
	dec a
	cp b
	pop hl
	jr nc, .failed
	inc [hl]
	and a
	ret
.failed
	call JUserState
	ld de, MS_PROTECT
	add hl, de
	ld [hl], 0
	call JFail
	scf
	ret

ProtectEffect:
	call JProtectChance
	ret c
	call JUserState
	set MSF_PROTECTED, [hl]
	call JPlayMoveAnim
	ld hl, JProtectedItselfText
	jp PrintText

JProtectedItselfText:
	text "<USER>"
	line "se met à l'ABRI!"
	prompt

EndureEffect:
	call JProtectChance
	ret c
	call JUserState
	set MSF_ENDURING, [hl]
	call JPlayMoveAnim
	ld hl, JBracedItselfText
	jp PrintText

JBracedItselfText:
	text "<USER>"
	line "rassemble ses"
	cont "forces!"
	prompt

; ---------------------------------------------------------------- BELLY DRUM, SWAGGER

; Half the user's max HP buys Attack +6 (the move fails at half its HP or less).
BellyDrumEffect:
	ldh a, [hWhoseTurn]
	ld d, a
	ld hl, wPlayerMonStatMods
	and a
	jr z, .gotMods
	ld hl, wEnemyMonStatMods
.gotMods
	ld a, [hl]
	cp 13
	jp nc, JFail
	push hl
	call JHalfMaxHP ; bc = the price
	ldh a, [hWhoseTurn]
	call JSideHP
	ld a, [hli]
	ld d, a
	ld e, [hl] ; de = its HP
	ld a, e
	sub c
	ld e, a
	ld a, d
	sbc b
	ld d, a
	pop hl
	jp c, JFail
	ld a, d
	or e
	jp z, JFail
	ld [hl], 13
	ldh a, [hWhoseTurn]
	ld [wCalculateWhoseStats], a
	ld c, MOD_ATTACK
	call JCalcStat
	call JPlayMoveAnim
	ldh a, [hWhoseTurn]
	ld d, a
	call JHalfMaxHP
	call JLoseHP
	ld hl, JBellyDrumText
	jp PrintText

JBellyDrumText:
	text "<USER>"
	line "sacrifie ses PV"
	cont "pour monter son"
	cont "ATTAQUE au max!"
	prompt

; The foe's Attack +2 and it is confused.
SwaggerEffect:
	call JHitTest
	jp nz, JFail
	call JTargetSubstitute
	jp nz, JFail
	call JPlayMoveAnim
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a
	ld c, MOD_ATTACK
	ld b, 2
	ld e, 0
	call JChangeStat
	jr nc, .raised
	call JFail ; the Attack was at +6: said, and the confusion still comes
.raised
	jp Confusion100Effect

; ---------------------------------------------------------------- SPIKES, FORESIGHT, DESTINY BOND, PERISH SONG

; Up to 3 layers on the foe's side: the Pokemon that comes in is hurt (HOOK_J_ENTRY).
SpikesEffect:
	call JTargetState
	ld de, MS_SPIKES
	add hl, de
	ld a, [hl]
	cp 3
	jp nc, JFail
	inc [hl]
	call JPlayMoveAnim
	ld hl, JSpikesText
	jp PrintText

JSpikesText:
	text "Des PICOTS s'épar-"
	line "pillent autour de"
	cont "<TARGET>"
	prompt

ForesightEffect:
	call JHitTest
	jp nz, JFail
	call JTargetState
	set MSF_FORESEEN, [hl]
	call JPlayMoveAnim
	ld hl, JIdentifiedText
	jp PrintText

JIdentifiedText:
	text "<USER>"
	line "identifie"
	cont "<TARGET>"
	prompt

DestinyBondEffect:
	call JUserState
	set MSF_DESTINY_BOND, [hl]
	call JPlayMoveAnim
	ld hl, JDestinyBondText
	jp PrintText

JDestinyBondText:
	text "<USER>"
	line "veut emmener son"
	cont "ennemi au tapis!"
	prompt

; Both Pokemon faint in 3 turns (the count of each is shown at the end of its turn, HOOK_J_END_TURN).
PerishSongEffect:
	ld hl, wPlayerMoveState + MS_PERISH
	ld de, wEnemyMoveState + MS_PERISH
	ld a, [hl]
	and a
	jr z, .ok
	ld a, [de]
	and a
	jp nz, JFail
.ok
; A SOUNDPROOF foe stops the move before it gets here (AbilityEffectPre); the user's own ANTI-BRUIT (MODERN rules; a link battle has none) keeps
; the count off itself, the foe's goes on
	ld b, 0 ; 1 = the player's count stays off, 2 = the enemy's
	call ModernRulesActive
	jr z, .immunityKnown
	ldh a, [hWhoseTurn]
	and a
	ld a, [wPlayerAbility]
	jr z, .gotAbility
	ld a, [wEnemyAbility]
.gotAbility
	cp ABILITY_SOUNDPROOF
	jr nz, .immunityKnown
	ldh a, [hWhoseTurn]
	inc a
	ld b, a
.immunityKnown
	ld a, [hl]
	and a
	jr nz, .player
	bit 0, b
	jr nz, .player
	ld [hl], 4
.player
	ld a, [de]
	and a
	jr nz, .done
	bit 1, b
	jr nz, .done
	ld a, 4
	ld [de], a
.done
	call JPlayMoveAnim
	ld hl, JPerishText
	jp PrintText

JPerishText:
	text "Les deux #MON"
	line "sont K.O. dans..."
	cont "3 tours!!!"
	prompt

; ---------------------------------------------------------------- SAFEGUARD, PAIN SPLIT, PSYCH UP, HEAL BELL

; The user's side is safe from the foe's status moves for 5 turns (HOOK_J_EFFECT_PRE, counted down by HOOK_J_END_TURN).
SafeguardEffect:
	call JUserState
	ld de, MS_SAFEGUARD
	add hl, de
	ld a, [hl]
	and a
	jp nz, JFail
	ld [hl], 5
	call JPlayMoveAnim
	ld hl, JSafeguardText
	jp PrintText

JSafeguardText:
	text "<USER>"
	line "est couvert d'un"
	cont "voile!"
	prompt

; Both Pokemon end with the mean of their HP (capped at their max).
PainSplitEffect:
	call JTargetSubstitute
	jp nz, JFail
	ldh a, [hWhoseTurn]
	call JSideHP
	ld a, [hli]
	ld b, a
	ld c, [hl] ; bc = the user's HP
	ldh a, [hWhoseTurn]
	xor 1
	call JSideHP
	ld a, [hli]
	ld d, a
	ld e, [hl] ; de = the foe's HP
	ld h, b
	ld l, c
	add hl, de
	srl h
	rr l
	ld b, h
	ld c, l ; bc = the mean
	push bc
	call JPlayMoveAnim
	pop bc
	ldh a, [hWhoseTurn]
	ld d, a
	push bc
	call JSetHP
	pop bc
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a
	call JSetHP
	ld hl, JSharedPainText
	jp PrintText

JSharedPainText:
	text "Les adversaires"
	line "partagent les"
	cont "dégâts!"
	prompt

; The user copies the foe's stat stages.
PsychUpEffect:
	ld hl, wEnemyMonStatMods
	ld de, wPlayerMonStatMods
	ldh a, [hWhoseTurn]
	and a
	jr z, .copy
	ld hl, wPlayerMonStatMods
	ld de, wEnemyMonStatMods
.copy
	ld bc, NUM_STAT_MODS
	call CopyData
	ldh a, [hWhoseTurn]
	ld [wCalculateWhoseStats], a
	callfar CalculateModifiedStats
	call JPlayMoveAnim
	ld hl, JCopiedStatsText
	jp PrintText

JCopiedStatsText:
	text "<USER>"
	line "copie les change-"
	para "ments de statut de"
	line "<TARGET>"
	prompt

; The user and its party lose their status conditions.
HealBellEffect:
	call JPlayMoveAnim
	ldh a, [hWhoseTurn]
	and a
	ld hl, wBattleMonStatus
	ld de, wPartyMon1Status
	ld a, [wPartyCount]
	jr z, .clear
	ld hl, wEnemyMonStatus
	ld de, wEnemyMon1Status
	call JEnemyPartyCount
.clear
	ld b, a
	ld [hl], 0
	ld h, d
	ld l, e
	ld de, PARTYMON_STRUCT_LENGTH
	inc b
	jr .partyNext ; (a wild enemy has no roster: JEnemyPartyCount gives 0)
.party
	ld [hl], 0
	add hl, de
.partyNext
	dec b
	jr nz, .party
	ldh a, [hWhoseTurn]
	and a
	ld hl, wPlayerBattleStatus3
	jr z, .gotStatus3
	ld hl, wEnemyBattleStatus3
.gotStatus3
	res BADLY_POISONED, [hl]
	ld hl, JBellChimedText
	jp PrintText

JBellChimedText:
	text "Une cloche sonne!"
	prompt

; ---------------------------------------------------------------- ENCORE, MORNING SUN / SYNTHESIS / MOONLIGHT, PRESENT

; The foe is locked into its last move for 3-6 turns (HOOK_J_SELECT forces it, HOOK_J_END_TURN counts it down).
EncoreEffect:
	call JHitTest
	jp nz, JFail
	call JTargetState
	ld de, MS_ENCORE
	add hl, de
	ld a, [hl]
	and a
	jp nz, JFail
	ldh a, [hWhoseTurn]
	and a
	ld hl, wEnemyUsedMove
	ld de, wEnemyUsedMoveHi
	jr z, .gotUsed
	ld hl, wPlayerUsedMove
	ld de, wPlayerUsedMoveHi
.gotUsed
	ld a, [de]
	ld d, a
	ld a, [hl]
	ld e, a ; de = the foe's last move
	and a
	jp z, JFail
	ld a, d
	and a
	jr nz, .newMove
	ld a, e
	cp STRUGGLE
	jp z, JFail
	cp MIRROR_MOVE
	jp z, JFail
	jr .slot
.newMove
	ld a, e
	cp LOW(ENCORE)
	jp z, JFail
.slot
	ld c, 0
.find
	push de
	call JGetFoeMove
	ld a, d
	ld b, a
	ld a, e
	pop de
	cp e
	jr nz, .next
	ld a, b
	cp d
	jr z, .found
.next
	inc c
	ld a, c
	cp NUM_MOVES
	jp z, JFail
	jr .find
.found
	ldh a, [hWhoseTurn]
	and a
	ld hl, wEnemyMonPP
	jr z, .gotPP
	ld hl, wBattleMonPP
.gotPP
	ld a, c
	add l
	ld l, a
	jr nc, .ppAddr
	inc h
.ppAddr
	ld a, [hl]
	and PP_MASK
	jp z, JFail
	push de
	push bc
	call JRandom
	and 3
	add 3 ; 3-6 turns
	ld b, a
	call JTargetState
	ld de, MS_ENCORE
	add hl, de
	ld [hl], b
	pop bc
	pop de
	inc hl
	ld [hl], e
	inc hl
	ld [hl], d
; if the foe has not moved yet this turn, its choice is replaced now
	push bc
	call JTargetState
	ld de, MS_MISC
	add hl, de
	ld a, [hl]
	pop bc
	bit MSM_ACTED, a
	jr nz, .announce
	call JTargetState
	ld de, MS_ENCORE_MOVE
	add hl, de
	ldh a, [hWhoseTurn]
	and a
	jr nz, .forcePlayer
	ld a, [hli]
	ld [wEnemySelectedMove], a
	ld a, [hl]
	ld [wEnemySelectedMoveHi], a
	ld a, c
	ld [wEnemyMoveListIndex], a
	jr .announce
.forcePlayer
	ld a, [hli]
	ld [wPlayerSelectedMove], a
	ld a, [hl]
	ld [wPlayerSelectedMoveHi], a
	ld a, c
	ld [wPlayerMoveListIndex], a
.announce
	call JPlayMoveAnim
	ld hl, JEncoreText
	jp PrintText

JEncoreText:
	text "<TARGET>"
	line "reçoit un ENCORE!"
	prompt

; Heals half the max HP, 2/3 in the sun, a quarter in the rain, the sandstorm or the snow.
DayHealEffect:
	ldh a, [hWhoseTurn]
	ld d, a
	call JHPIsFull
	jp z, JFail
	call JHalfMaxHP
	ld a, [wBattleWeather]
	and WEATHER_TYPE_MASK
	cp WEATHER_SUN
	jr z, .sun
	cp WEATHER_NONE
	jr z, .heal
	srl b ; a quarter
	rr c
	jr .heal
.sun
; 2/3 of the max HP = the half + an eighth + a thirty-second + a hundred-and-twenty-eighth (0.664)
	ld h, b
	ld l, c
	ld d, 3
.sunTerm
	srl h
	rr l
	srl h
	rr l ; the previous term / 4
	ld a, c
	add l
	ld c, a
	ld a, b
	adc h
	ld b, a
	dec d
	jr nz, .sunTerm
.heal
	push bc
	call JPlayMoveAnim
	pop bc
	ldh a, [hWhoseTurn]
	ld d, a
	call JGainHP
	ld hl, JRegainedHealthText
	jp PrintText

JRegainedHealthText:
	text_far _RegainedHealthText
	text_end

; The healing case of PRESENT (HOOK_J_MOVE_LOAD swapped the effect): the foe gets a quarter of its max HP.
PresentHealEffect:
	call JHitTest ; (a ResidualEffects1 effect: the core did not roll the accuracy or look at PROTECT, 13c review minor 6)
	jp nz, JFail
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a
	call JHPIsFull
	jr nz, .heal
	call JPlayMoveAnim
	ld hl, JPresentFailedText
	jp PrintText
.heal
	call JQuarterMaxHP
	push bc
	call JPlayMoveAnim
	pop bc
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a
	call JGainHP
	ld hl, JRegainedHealthText
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a
	jp JPrintFor

JPresentFailedText:
	text "<TARGET>"
	line "ne veut pas"
	cont "le cadeau!"
	prompt

; ---------------------------------------------------------------- FUTURE SIGHT

; The damage is worked out now (stored in the user's state); the foe takes it at the end of the user's second turn after this one.
FutureSightEffect:
	call JUserState
	ld de, MS_FUTURE
	add hl, de
	ld a, [hl]
	and a
	jp nz, JFail
	push hl
	call JComputeDamage
	pop hl
	ld [hl], 3
	inc hl
	ld a, [wDamage]
	ld [hli], a
	ld a, [wDamage + 1]
	ld [hl], a
	xor a
	ld [wDamage], a
	ld [wDamage + 1], a
	call JPlayMoveAnim
	ld hl, JForesawText
	jp PrintText

JForesawText:
	text "<USER>"
	line "prévoit une"
	cont "attaque!"
	prompt

; ---------------------------------------------------------------- THIEF, RAPID SPIN, SNORE, FURY CUTTER, ROLLOUT (after the damage)

; Steals the foe's held item when the user holds none.
ThiefEffect:
	ld hl, wBattleMonItem
	ld de, wEnemyMonItem
	ldh a, [hWhoseTurn]
	and a
	jr z, .gotItems
	ld hl, wEnemyMonItem
	ld de, wBattleMonItem
.gotItems
	ld a, [hl]
	and a
	ret nz ; the user already holds one
	ld a, [de]
	and a
	ret z ; nothing to steal
	ld [hl], a
	ld [wNamedObjectIndex], a ; species-lo ok (an item id)
	xor a
	ld [de], a
; the party struct of the player's Pokemon follows: the item it stole, or nothing when it was robbed
	ld a, [wNamedObjectIndex] ; species-lo ok (an item id)
	ld b, a
	ldh a, [hWhoseTurn]
	and a
	jr z, .setParty
	ld b, 0
.setParty
	push bc
	ld hl, wPartyMon1Item
	ld a, [wPlayerMonNumber]
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	pop bc
	ld [hl], b
	callfar GetItemName
	ld hl, JStoleText
	jp PrintText

JStoleText:
	text "<USER>"
	line "vole"
	cont "@"
	text_ram wNameBuffer
	text_start
	cont "à son ennemi!"
	prompt

; Rapid Spin frees the user from the trapping move and Leech Seed and clears the PICOTS of its side.
RapidSpinEffect:
	ld hl, wPlayerBattleStatus1
	ld de, wPlayerBattleStatus2
	ldh a, [hWhoseTurn]
	and a
	jr z, .gotStatus
	ld hl, wEnemyBattleStatus1
	ld de, wEnemyBattleStatus2
.gotStatus
	res USING_TRAPPING_MOVE, [hl]
	ld a, [de]
	and ~(1 << SEEDED)
	ld [de], a
	call JUserState
	ld de, MS_SPIKES
	add hl, de
	ld a, [hl]
	and a
	ret z
	ld [hl], 0
	ld hl, JBlewSpikesText
	jp PrintText

JBlewSpikesText:
	text "<USER>"
	line "balaie PICOTS!"
	prompt

; Snore: 30 % of flinching the foe.
SnoreEffect:
	call JTargetSubstitute
	ret nz
	gxhook HOOK_ABILITY_SIDE_RANDOM
	cp 30 percent + 1
	ret nc
	ld hl, wEnemyBattleStatus1
	ldh a, [hWhoseTurn]
	and a
	jr z, .gotStatus
	ld hl, wPlayerBattleStatus1
.gotStatus
	set FLINCHED, [hl]
	ret

; Fury Cutter: a hit counts for the next one (MS_FURY, MSM_FURY_HIT; the power is set by HOOK_J_MOVE_LOAD).
FuryCutterEffect:
	call JUserState
	ld de, MS_MISC
	add hl, de
	set MSM_FURY_HIT, [hl]
	ld de, MS_FURY - MS_MISC
	add hl, de
	ld a, [hl]
	cp 4
	ret nc
	inc [hl]
	ret

; Rollout: five turns, the power doubling each time. The next turn is forced like a charged move's (CHARGING_UP stays set); a miss
; or a paralysis ends it (JohtoEndTurn); the fifth hit ends it. MS_ROLLOUT counts the hits; the power of the next hit is written now,
; because the enemy's forced turn does not load its move again (the player's does: JohtoMoveLoad computes the same number).
RolloutEffect:
	call JUserState
	ld de, MS_ROLLOUT
	add hl, de
	inc [hl]
	ld a, [hl]
	cp 5
	jr c, .goOn
	ld [hl], 0
	ret
.goOn
	ld b, a
	push hl
	ld hl, wPlayerMovePower
	ldh a, [hWhoseTurn]
	and a
	jr z, .gotPower
	ld hl, wEnemyMovePower
.gotPower
	ld a, 30
	call JShiftPower
	ld [hl], a
	pop hl
	ld de, MS_MISC - MS_ROLLOUT
	add hl, de
	set MSM_ROLLOUT_ARMED, [hl]
	ld hl, wPlayerBattleStatus1
	ldh a, [hWhoseTurn]
	and a
	jr z, .gotStatus
	ld hl, wEnemyBattleStatus1
.gotStatus
	set CHARGING_UP, [hl]
	ret

; ---------------------------------------------------------------- BATON PASS

; -> a = the number of Pokemon in the enemy's party: 0 in a wild battle, where wEnemyPartyCount and wEnemyMons still hold the last trainer's (or link
; partner's) team, since only ReadTrainer and the link exchange write them (13c review I5). Keeps bc, de, hl.
JEnemyPartyCount:
	ld a, [wIsInBattle]
	dec a ; WILD_BATTLE
	jr nz, .roster
	ret ; (a = 0)
.roster
	ld a, [wEnemyPartyCount]
	ret

; d = a side -> nz = a party member other than the one that is out can still fight. Clobbers all.
JHasOtherMon:
	ld a, d
	and a
	ld hl, wPartyMon1HP
	ld a, [wPartyCount]
	ld b, a
	ld a, [wPlayerMonNumber]
	jr z, .go
	ld hl, wEnemyMon1HP
	call JEnemyPartyCount
	ld b, a
	and a
	ret z ; (a wild Pokemon is alone)
	ld a, [wEnemyMonPartyPos]
.go
	ld c, a ; the one that is out
	ld e, 0
.loop
	ld a, e
	cp c
	jr z, .skip
	ld a, [hli]
	or [hl]
	dec hl
	jr nz, .found
.skip
	push de
	ld de, PARTYMON_STRUCT_LENGTH
	add hl, de
	pop de
	inc e
	ld a, e
	cp b
	jr nz, .loop
	xor a
	ret
.found
	or 1
	ret

; The user is replaced by the Pokemon of its choice (the player: the party menu, the enemy: its next Pokemon) and the newcomer
; keeps the stat stages, the confusion, Leech Seed and Focus Energy.
BatonPassEffect:
	ldh a, [hWhoseTurn]
	ld d, a
	call JHasOtherMon
	jp z, JFail
	call JPlayMoveAnim
; the passed state goes on the stack: stages 0-5, stage 6 and the confusion, the status bits and the confusion counter
	ldh a, [hWhoseTurn]
	and a
	ld hl, wPlayerMonStatMods
	ld de, wPlayerBattleStatus1
	jr z, .gotUser
	ld hl, wEnemyMonStatMods
	ld de, wEnemyBattleStatus1
.gotUser
	ld a, [hli]
	ld b, a
	ld a, [hli]
	ld c, a
	push bc
	ld a, [hli]
	ld b, a
	ld a, [hli]
	ld c, a
	push bc
	ld a, [hli]
	ld b, a
	ld a, [hli]
	ld c, a
	push bc
	ld a, [hl]
	ld b, a ; stage 6 (the Special Defense one)
	ld a, [de]
	and 1 << CONFUSED
	ld c, a
	push bc
	inc de
	ld a, [de]
	and (1 << SEEDED) | (1 << GETTING_PUMPED)
	ld b, a
	ldh a, [hWhoseTurn]
	and a
	ld a, [wPlayerConfusedCounter]
	jr z, .gotCounter
	ld a, [wEnemyConfusedCounter]
.gotCounter
	ld c, a
	push bc
	ldh a, [hWhoseTurn]
	and a
	jr nz, .enemySwitch
; the player chooses
.choose
	ld a, BATTLE_PARTY_MENU
	ld [wPartyMenuTypeOrMessageID], a
	call DisplayPartyMenu
.check
	jr nc, .chosen
.back
	call GoBackToPartyMenu
	jr .check
.chosen
	ld a, [wPlayerMonNumber]
	ld d, a
	ld a, [wWhichPokemon]
	cp d
	jr z, .back
	callfar HasMonFainted
	jr z, .back
; a link battle: the partner is told the choice as for a switch (the other Game Boy runs the exchange below before its SwitchEnemyMon)
	ld a, [wLinkState]
	cp LINK_STATE_BATTLING
	jr nz, .notLinked
	ld a, 1
	ld [wActionResultOrTookBattleTurn], a
	callfar LinkBattleExchangeData
	xor a
	ld [wActionResultOrTookBattleTurn], a
.notLinked
	call GBPalWhiteOut
	call ClearSprites
	callfar LoadHudTilePatterns
	call LoadScreenTilesFromBuffer1
	call RunDefaultPaletteCommand
	call GBPalNormal
	callfar SwitchPlayerMon
	xor a
	ldh [hWhoseTurn], a ; (SendOutMon leaves it on the foe)
	jr .passed
.enemySwitch
; a trapped Pokemon passes too, as the player's does (Gen 2: BATON PASS ignores MEAN LOOK / SPIDER WEB, and the trap ends as it leaves)
	ld hl, wEnemyMoveState + MS_FLAGS
	res MSF_TRAPPED, [hl]
	ld a, [wLinkState]
	cp LINK_STATE_BATTLING
	jr nz, .aiSwitch
; a link battle: the partner chose in its party menu and sent the index; SwitchEnemyMon sends out that one (EnemySendOut reads it)
	callfar LinkBattleExchangeData
	callfar SwitchEnemyMon
	ld a, 1
	ldh [hWhoseTurn], a
	jr .passed
.aiSwitch
	callfar SwitchEnemyMon
	ld a, 1
	ldh [hWhoseTurn], a
	jr c, .passed
; it stayed in (trapped): the passed state is dropped
	pop bc
	pop bc
	pop bc
	pop bc
	pop bc
	jp JFail
.passed
; the newcomer gets the state back (hWhoseTurn is the user's side again)
	ldh a, [hWhoseTurn]
	and a
	ld hl, wPlayerMonStatMods + 7
	ld de, wPlayerBattleStatus1
	jr z, .gotNew
	ld hl, wEnemyMonStatMods + 7
	ld de, wEnemyBattleStatus1
.gotNew
	pop bc ; b = the status 2 bits, c = the confusion counter
	push bc
	ldh a, [hWhoseTurn]
	and a
	ld a, c
	jr z, .playerCounter
	ld [wEnemyConfusedCounter], a
	jr .counterStored
.playerCounter
	ld [wPlayerConfusedCounter], a
.counterStored
	pop bc
	inc de
	ld a, [de]
	or b
	ld [de], a
	dec de
	pop bc ; b = stage 6, c = the confusion bit
	dec hl
	ld a, b
	ld [hld], a
	ld a, [de]
	or c
	ld [de], a
	pop bc
	ld a, c
	ld [hld], a
	ld a, b
	ld [hld], a
	pop bc
	ld a, c
	ld [hld], a
	ld a, b
	ld [hld], a
	pop bc
	ld a, c
	ld [hld], a
	ld [hl], b
	ldh a, [hWhoseTurn]
	ld [wCalculateWhoseStats], a
	callfar CalculateModifiedStats
	ret

; ---------------------------------------------------------------- TRIPLE KICK, BEAT UP (armed after the first hit: AlwaysHappenSideEffects)

; Three hits; HOOK_J_MULTI_HIT makes the second and the third stronger.
TripleKickEffect:
	ld b, 3
	jr JArmMultiHit

; One hit for each healthy member of the user's party, itself included (no status condition, not fainted).
BeatUpEffect:
	ldh a, [hWhoseTurn]
	ld d, a
	and a
	ld hl, wPartyMon1HP
	ld a, [wPartyCount]
	jr z, .gotParty
	ld hl, wEnemyMon1HP
	call JEnemyPartyCount
.gotParty
	ld c, a
	ld b, 0 ; the hits
	and a
	jr nz, .member
	ld b, 1 ; a wild enemy has no roster (JEnemyPartyCount: 0): it is alone
	jr .counted
.member
	ld a, [hli]
	or [hl] ; HP
	jr z, .next
	push hl
	ld de, wPartyMon1Status - wPartyMon1HP - 1
	add hl, de
	ld a, [hl]
	pop hl
	and a
	jr nz, .next
	inc b
.next
	ld de, PARTYMON_STRUCT_LENGTH - 1
	add hl, de
	dec c
	jr nz, .member
.counted
	ld a, b
	and a
	ret z
	cp 1
	ret z ; a lone Pokemon hits once: no multi-hit
; fall through with b = the number of hits

; b = the number of hits (2 or more): the move goes on as a multi-hit move (TwoToFiveAttacksEffect's state).
JArmMultiHit:
	ld hl, wPlayerBattleStatus1
	ld de, wPlayerNumAttacksLeft
	ldh a, [hWhoseTurn]
	and a
	jr z, .gotSide
	ld hl, wEnemyBattleStatus1
	ld de, wEnemyNumAttacksLeft
.gotSide
	bit ATTACKING_MULTIPLE_TIMES, [hl]
	ret nz
	set ATTACKING_MULTIPLE_TIMES, [hl]
	ld a, b
	ld [de], a
	ldh a, [hWhoseTurn]
	and a
	ld de, wPlayerNumHits
	jr z, .storeHits
	ld de, wEnemyNumHits
.storeHits
	ld a, b
	ld [de], a
	ret
