; Abilities, stage IV (Batch 9, step B9.14, docs/abilities.md "The last abilities"): the information abilities (FOUILLE,
; PREDICTION, ANTICIPATION), IMPOSTEUR, GAZ INHIBIT., MIROIR MAGIK, INFILTRATION, INCONSCIENT, AMOUR FILIAL, and Low Kick
; by weight with HEAVY METAL and LIGHT METAL. GLU, GLOUTONNERIE (guards: no move of this game steals or burns an item),
; GARDE-AMI and COEUR SOIN (no ally on the field) are assigned and have no trigger. ATTRACTION is in attract.asm.
; Section "Abilities IV" (main.asm), shared with attract.asm, which holds the shims to the other sections. The stage I
; routines are not edited beyond three hook sites: the hook table (engine/gx/hooks.asm) points the five hooks that stage IV
; extends at the wrappers below (AbilityEntry*IV, AbilityEvasionIV, AbilityEffectPreIV, AbilityAIIV, AfterDamageIV), which
; run the stage I routine first (a hook, a callfar or a shim).

DEF PARENTAL_BOND_DIVISOR_SHIFTS EQU 2 ; the second hit does 1/4

; ---------------------------------------------------------------- GAZ INHIBIT.

; HOOK_ABILITY_GAS, AbilityOfSide's last step: a = the ability read, hl = its cache byte (wPlayerAbility or wEnemyAbility).
; The foe's GAZ INHIBIT. on the field (its Pokemon alive) cancels every other ability, so it is read here rather than
; written into the caches: TRANSFORM, a Mega form and the next send-out stay consistent. The abilities come back by
; themselves when the holder leaves (its cache changes, or its HP is 0); GasCheck runs their entry effects again. Returns
; a, keeps bc, de.
AbilityGasHook:
	and a
	ret z
	cp ABILITY_NEUTRALIZING_GAS
	ret z
	push bc
	push af
	ld a, l
	cp LOW(wPlayerAbility)
	ld a, [wEnemyAbility]
	ld b, 1 ; the other side
	jr z, .gotOther
	ld a, [wPlayerAbility]
	ld b, 0
.gotOther
	cp ABILITY_NEUTRALIZING_GAS
	jr nz, .keep
	ld a, b
	call IvSideAlive
	jr z, .keep
	pop af
	pop bc
	xor a
	ret
.keep
	pop af
	pop bc
	ret
	ASSERT HIGH(wPlayerAbility) == HIGH(wEnemyAbility)

; The entry hooks of stage I, then the abilities that were cancelled by a gas that left the field.
AbilityEntryPlayerIV::
	push af
	push bc
	push de
	push hl
	callfar AbilityEntryPlayer
	jr GasReturn
AbilityEntryEnemyIV::
	push af
	push bc
	push de
	push hl
	callfar AbilityEntryEnemy
GasReturn:
	call ModernRulesActive
	call nz, GasCheck
	pop hl
	pop de
	pop bc
	pop af
	ret

; carry = both Pokemon are out and no entry waits for the other (battle start, shift style, double KO).
GasCanRerun:
	ld a, [wBattleGXFlags]
	and (1 << BIT_BATTLE_ENEMY_ENTRY) | (1 << BIT_BATTLE_PLAYER_ENTRY)
	jr nz, .no
	xor a
	call IvSideAlive
	jr z, .no
	ld a, 1
	call IvSideAlive
	jr z, .no
	scf
	ret
.no
	and a
	ret

; A side whose GAZ INHIBIT. was announced (BIT_BATTLE_GAS_*) and does not hold it any more: the other side's entry
; ability works again (INTIMIDATION hits the new Pokemon, as if the foe came in with it).
GasCheck:
	ld a, [wPlayerAbility]
	cp ABILITY_NEUTRALIZING_GAS
	jr z, .enemy
	ld hl, wBattleGXFlags4
	bit BIT_BATTLE_GAS_PLAYER, [hl]
	jr z, .enemy
	call GasCanRerun
	jr nc, .enemy
	ld hl, wBattleGXFlags4
	res BIT_BATTLE_GAS_PLAYER, [hl]
	ld a, 1
	gxhook HOOK_ABILITY_ENTRY_RERUN
.enemy
	ld a, [wEnemyAbility]
	cp ABILITY_NEUTRALIZING_GAS
	ret z
	ld hl, wBattleGXFlags4
	bit BIT_BATTLE_GAS_ENEMY, [hl]
	ret z
	call GasCanRerun
	ret nc
	ld hl, wBattleGXFlags4
	res BIT_BATTLE_GAS_ENEMY, [hl]
	xor a
	gxhook HOOK_ABILITY_ENTRY_RERUN
	ret

; ---------------------------------------------------------------- entry abilities

; HOOK_ABILITY_ENTRY_IV, the top of AbilityEntryEffect: a = an ability, hWhoseTurn = the side that holds it. Keeps all.
AbilityEntryIVHook:
	push af
	push bc
	push de
	push hl
	call GasEntryRuns
	call AbilityEntryEffectIV
	pop hl
	pop de
	pop bc
	pop af
	ret

; The entry ability of the side hWhoseTurn really runs (AbilityEntry returns early on a 0), so the foe's gas, if any,
; does not suppress it any more: forget the foe's announced gas, or GasCheck would run this entry a second time (a
; double KO that removes the holder: the replacement comes out, its entry waits, then runs once with the foe's).
; Keeps af.
GasEntryRuns:
	push af
	ld hl, wBattleGXFlags4
	ldh a, [hWhoseTurn]
	and a
	jr nz, .enemy
	res BIT_BATTLE_GAS_ENEMY, [hl]
	jr .done
.enemy
	res BIT_BATTLE_GAS_PLAYER, [hl]
.done
	pop af
	ret

AbilityEntryEffectIV:
	cp ABILITY_FRISK
	jp z, AbilityFrisk
	cp ABILITY_FOREWARN
	jp z, AbilityForewarn
	cp ABILITY_ANTICIPATION
	jp z, AbilityAnticipation
	cp ABILITY_IMPOSTER
	jp z, AbilityImposter
	cp ABILITY_NEUTRALIZING_GAS
	ret nz
	ld a, ABILITY_NEUTRALIZING_GAS
	call IvAnnounce
	ld hl, wBattleGXFlags4
	ldh a, [hWhoseTurn]
	and a
	jr nz, .enemyGas
	set BIT_BATTLE_GAS_PLAYER, [hl]
	jr .gasText
.enemyGas
	set BIT_BATTLE_GAS_ENEMY, [hl]
.gasText
	ld hl, AbilityGasText
	jp PrintText

; FOUILLE: the foe's held item is named, if it has one.
AbilityFrisk:
	call .foeItem
	ret z
	ld a, ABILITY_FRISK
	call IvAnnounce
	call .foeItem
	ld [wNamedObjectIndex], a ; species-lo ok (an item id)
	call GetItemName
	ld hl, AbilityFriskText
	jp PrintText
.foeItem
	ldh a, [hWhoseTurn]
	xor 1
	call IvHeldItem
	and a
	ret

; PREDICTION: the foe's strongest move is named (ForewarnScore: OHKO 150, COUNTER 120, fixed or variable damage 80, a
; status move 0 and never named; a tie is drawn with BattleRandom).
AbilityForewarn:
	ldh a, [hWhoseTurn]
	xor 1
	ld hl, wBattleMonMoves ; move-lo ok (the foe's slots are read through GetForeMove9, which skips the new moves)
	and a
	jr z, .gotMoves
	ld hl, wEnemyMonMoves ; move-lo ok (the same)
.gotMoves
	ld b, NUM_MOVES
	ld c, 0 ; the best score
	ld e, 0 ; its move
.loop
	ld a, [hli]
	and a
	jr z, .next
	push hl
	push bc
	ld a, NUM_MOVES
	sub b
	ld c, a
	call GetForeMoveHi ; GX 11.5: the moves of 256 and above are not rated (their effects are Lot 13's)
	pop bc
	pop hl
	and a
	jr nz, .next
	dec hl
	ld d, [hl]
	inc hl
	push hl
	push bc
	push de
	call ForewarnScore
	pop de
	pop bc
	pop hl
	and a
	jr z, .next ; a status move scores 0
	cp c
	jr c, .next
	jr nz, .better
	push bc ; a tie: the new move replaces the kept one half of the time
	push de
	push hl
	gxhook HOOK_BATTLE_RANDOM
	pop hl
	pop de
	pop bc
	cp 50 percent
	jr c, .next
	ld e, d
	jr .next
.better
	ld c, a
	ld e, d
.next
	dec b
	jr nz, .loop
	ld a, e
	and a
	ret z
	push af
	ld a, ABILITY_FOREWARN
	call IvAnnounce
	pop af
	ld [wNamedObjectIndex], a ; species-lo ok (a move id)
	call GetMoveName ; move-lo ok (a Kanto move: the new ones are not rated)
	ld hl, AbilityForewarnText
	jp PrintText

; d = a move number. Returns a = its score. Clobbers bc, de, hl.
ForewarnScore:
	ld a, d
	cp COUNTER ; move-lo ok (ForewarnScore only sees Kanto moves)
	ld a, 120
	ret z
	push de
	ld a, d
	ld hl, ForewarnVariable
	ld de, 1
	call IsInArray
	pop de
	ld a, 80
	ret c
	ld a, d
	dec a
	ld hl, Moves
	ld bc, MOVE_LENGTH
	call AddNTimes
	inc hl ; the effect
	ld a, BANK(Moves)
	call GetFarByte
	cp OHKO_EFFECT
	jr z, .ohko
	inc hl ; the power
	ld a, BANK(Moves)
	call GetFarByte
	ret ; the power: 0 for a status move
.ohko
	ld a, 150
	ret

; The moves whose damage is fixed or variable: PREDICTION counts them 80 whatever their table power.
ForewarnVariable:
	db SEISMIC_TOSS, NIGHT_SHADE, PSYWAVE, SUPER_FANG, DRAGON_RAGE, SONICBOOM, RETURN, FRUSTRATION, LOW_KICK
	db -1

; ANTICIPATION: the holder shudders if a move of the foe is super effective against it, or an OHKO move.
AbilityAnticipation:
	ldh a, [hWhoseTurn]
	ld hl, wBattleMonType
	and a
	jr z, .gotTypes
	ld hl, wEnemyMonType
.gotTypes
	ld a, [hli]
	ld [wBuffer + 1], a
	ld a, [hl]
	ld [wBuffer + 2], a
	ldh a, [hWhoseTurn]
	xor 1
	ld hl, wBattleMonMoves ; move-lo ok (the foe's slots are read through GetForeMove9, which skips the new moves)
	and a
	jr z, .gotMoves
	ld hl, wEnemyMonMoves ; move-lo ok (the same)
.gotMoves
	ld b, NUM_MOVES
.loop
	ld a, [hli]
	and a
	jr z, .next
	push hl
	push bc
	ld a, NUM_MOVES
	sub b
	ld c, a
	call GetForeMoveHi ; GX 11.5: the moves of 256 and above are not rated (Lot 13)
	pop bc
	pop hl
	and a
	jr nz, .next
	dec hl
	ld d, [hl]
	inc hl
	push hl
	push bc
	call AnticipationDanger
	pop bc
	pop hl
	jr c, .shudder
.next
	dec b
	jr nz, .loop
	ret
.shudder
	ld a, ABILITY_ANTICIPATION
	call IvAnnounce
	ld hl, AbilityShudderText
	jp PrintText

; d = a move number, wBuffer + 1 / + 2 = the types of the holder. Returns carry = a dangerous move.
AnticipationDanger:
	ld a, d
	dec a
	ld hl, Moves
	ld bc, MOVE_LENGTH
	call AddNTimes
	inc hl ; the effect
	ld a, BANK(Moves)
	call GetFarByte
	cp OHKO_EFFECT
	jr z, .yes
	inc hl ; the power
	ld a, BANK(Moves)
	call GetFarByte
	and a
	ret z
	inc hl ; the type
	ld a, BANK(Moves)
	call GetFarByte
	ld d, a
	ld a, [wMoveType] ; the routine writes its answer there (wTypeEffectiveness): give it back
	push af
	callfar CalcTypeEffectivenessFar ; callfar loses a
	ld a, [wTypeEffectiveness]
	ld d, a
	pop af
	ld [wMoveType], a
	ld a, d
	cp EFFECTIVE + 1
	ccf
	ret
.yes
	scf
	ret

; IMPOSTEUR: the holder transforms into the foe and takes its ability (Gen 5 and later), unless one of them already is.
AbilityImposter:
	ld a, [wPlayerBattleStatus3]
	ld b, a
	ld a, [wEnemyBattleStatus3]
	or b
	bit TRANSFORMED, a
	ret nz
	ld hl, wEnemyBattleStatus1
	ldh a, [hWhoseTurn]
	and a
	jr z, .gotFoe
	ld hl, wPlayerBattleStatus1
.gotFoe
	bit INVULNERABLE, [hl] ; behind a substitute or against a Fly or Dig user it fails silently
	ret nz
	inc hl
	bit HAS_SUBSTITUTE_UP, [hl]
	ret nz
	ld a, ABILITY_IMPOSTER
	call IvAnnounce
; the move animation of the TRANSFORM effect plays the move number of the buffer: it is set to TRANSFORM for the call
	ld hl, wPlayerMoveNum ; move-lo ok (a pointer; the move row is exchanged whole)
	ldh a, [hWhoseTurn]
	and a
	jr z, .gotMove
	ld hl, wEnemyMoveNum ; move-lo ok (the same)
.gotMove
	ld a, [hl]
	push af
	push hl
	ld [hl], TRANSFORM
	callfar TransformEffect_
	pop hl
	pop af
	ld [hl], a
	ldh a, [hWhoseTurn]
	xor 1
	call IvAbilityOfSide
	ld e, a
	ldh a, [hWhoseTurn]
	ld hl, wPlayerAbility
	and a
	jr z, .store
	inc hl
.store
	ld [hl], e
	ret

; ---------------------------------------------------------------- the hooks stage IV extends

; HOOK_ABILITY_EVASION: c = 14 - the target's evasion stage; REGARD VIF, LUMIATTIRANCE and INCONSCIENT ignore it.
; Keeps all but a, f, c.
AbilityEvasionIV::
	call ModernRulesActive
	ret z
	push hl
	ldh a, [hWhoseTurn]
	call IvAbilityOfSide
	pop hl
	cp ABILITY_KEEN_EYE
	jr z, .ignore
	cp ABILITY_ILLUMINATE
	jr z, .ignore
	cp ABILITY_UNAWARE
	ret nz
.ignore
	ld c, 7
	ret

; HOOK_ABILITY_EFFECT_PRE: MIROIR MAGIK first, then the abilities of stage I. Carry = skip the effect.
AbilityEffectPreIV::
	call ModernRulesActive
	jr z, .stageI
	push de
	push hl
	call MagicBounce
	pop hl
	pop de
	ret c
.stageI
	gxhook HOOK_ABILITY_PRE_STAGE_I
	ret

; MIROIR MAGIK: a reflectable move (MOVEFLAG_REFLECTABLE) aimed at its holder is sent back. The two move buffers are)
; exchanged, and the effect runs once more with the sides flipped and BIT_BATTLE_BOUNCING set, so it is never bounced
; twice; the original user is then the target. Its accuracy was rolled once (against the holder). Carry = bounced.
MagicBounce:
	ld hl, wBattleGXFlags4
	bit BIT_BATTLE_BOUNCING, [hl]
	jr nz, .no
	call GetTurnMoveNumHi
	and a
	jr nz, .no ; Lot 13c: the new moves are not bounced (the text and the replay name a Kanto move)
	call IvMoveId
	call IvMoveFlags
	and MOVEFLAG_REFLECTABLE
	jr z, .no
	ldh a, [hWhoseTurn]
	xor 1
	call AbilityOfSideBroken
	cp ABILITY_MAGIC_BOUNCE
	jr nz, .no
	ld c, 30 ; the used-move line stays readable: the ResidualEffects1 moves reach here before any animation
	call DelayFrames
	ld a, ABILITY_MAGIC_BOUNCE
	call IvAnnounceDefender
	call IvMoveId
	ld [wNamedObjectIndex], a ; species-lo ok (a move id)
	call GetMoveName ; move-lo ok (a Kanto move: the new ones are not rated)
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a
	ld hl, AbilityBounceText
	call IvPrintFor
	call BounceSwapMoves
	ld hl, wBattleGXFlags4
	set BIT_BATTLE_BOUNCING, [hl]
	ldh a, [hWhoseTurn]
	push af
	xor 1
	ldh [hWhoseTurn], a
	callfar JumpMoveEffect
	pop af
	ldh [hWhoseTurn], a
	ld hl, wBattleGXFlags4
	res BIT_BATTLE_BOUNCING, [hl]
	call BounceSwapMoves
	scf
	ret
.no
	and a
	ret

; Exchanges the move of the player (wPlayerMoveNum...) and the move of the enemy: Num, Effect, Power, Type, Accuracy, MaxPP.
BounceSwapMoves:
	ld hl, wPlayerMoveNum ; move-lo ok (a pointer; the move row is exchanged whole)
	ld de, wEnemyMoveNum ; move-lo ok (the same)
	ld b, MOVE_LENGTH
.loop
	ld a, [de]
	ld c, [hl]
	ld [hl], a
	ld a, c
	ld [de], a
	inc hl
	inc de
	dec b
	jr nz, .loop
	ld a, [wPlayerMoveNumHi] ; GX 11.5: the high bits go with the moves
	ld hl, wEnemyMoveNumHi
	ld b, [hl]
	ld [hl], a
	ld a, b
	ld [wPlayerMoveNumHi], a
	ret
	ASSERT wPlayerMoveMaxPP - wPlayerMoveNum + 1 == MOVE_LENGTH
	ASSERT wEnemyMoveMaxPP - wEnemyMoveNum + 1 == MOVE_LENGTH

; HOOK_ABILITY_AI: carry = the enemy's move (wEnemyMove*) is useless against the player: ATTRACTION that cannot work
; (the same conditions as the move, under both rule sets), a reflectable move against MIROIR MAGIK, then stage I's rules.)
; Keeps all but a, f.
AbilityAIIV::
	push bc
	push de
	push hl
	call .rate
	pop hl
	pop de
	pop bc
	ret
.rate
	ld a, [wEnemyMoveEffect]
	cp ATTRACT_EFFECT
	jr nz, .notAttract
	ld d, 0 ; the player's Pokemon would be the victim
	call AttractReason
	and a
	jr z, .notAttract ; it would work: still not into MIROIR MAGIK
	scf
	ret
.notAttract
	call ModernRulesActive
	jr z, .no
	xor a
	call IvAbilityOfSide
	cp ABILITY_MAGIC_BOUNCE
	jr nz, .stageI
	ld a, [wEnemyMoveNumHi]
	and a
	ld a, [wEnemyMoveNum]
	jr z, .kantoFlags
	call IvNewMoveFlags ; Lot 13c: a move of 256 and above has its flags (NewMoveFlags)
	jr .gotFlags
.kantoFlags
	call IvMoveFlags
.gotFlags
	and MOVEFLAG_REFLECTABLE
	jr z, .stageI
	scf
	ret
.stageI
	callfar AbilityAI
	ret
.no
	and a
	ret

; HOOK_HELD_AFTER_DAMAGE: the items and abilities of stage I, then JOLI SOURIRE (attract.asm). Keeps all.
AfterDamageIV::
	push af
	push bc
	push de
	push hl
	callfar HeldAfterDamage
	call CuteCharmAfter
	pop hl
	pop de
	pop bc
	pop af
	ret

; The conditions of AbilityAfterDamage: the hit did damage, the defender is alive and has no substitute.
CuteCharmAfter:
	ld a, [wDamage]
	ld hl, wDamage + 1
	or [hl]
	ret z
	call ModernRulesActive
	ret z
	ldh a, [hWhoseTurn]
	xor 1
	call IvSideAlive
	ret z
	ld hl, wPlayerBattleStatus2
	ldh a, [hWhoseTurn]
	and a
	jr nz, .gotDefender
	ld hl, wEnemyBattleStatus2
.gotDefender
	bit HAS_SUBSTITUTE_UP, [hl]
	ret nz
	jp AbilityCuteCharm

; ---------------------------------------------------------------- INFILTRATION, INCONSCIENT, AMOUR FILIAL

; HOOK_INFILTRATOR: carry = hWhoseTurn's Pokemon has INFILTRATION (it ignores a substitute for the damage, and BRUME).
; Keeps all but a, f.
InfiltratorCheck:
	call ModernRulesActive
	jr nz, .on
	and a
	ret
.on
	push hl
	ldh a, [hWhoseTurn]
	call IvAbilityOfSide
	cp ABILITY_INFILTRATOR
	pop hl
	jr z, .yes
	and a
	ret
.yes
	scf
	ret

; HOOK_STATS_IV, at .scaleStats of GetDamageVarsFor*Attack: hl = the offensive stat (an address), bc = the defensive one.
; INCONSCIENT in the attacker takes the unmodified defensive stat of the target (no stage, no Reflect or Light Screen); in
; the target it takes the unmodified offensive stat of the attacker (no stage), halved again when the attacker is burned
; and the move physical (the copy is in hProduct + 2, like WeatherStats' FORCE SOLEIL). The unmodified words have no badge
; boost. INFILTRATION in the attacker takes the target's Reflect or Light Screen off the defensive stat (not on a critical
; hit, which reads the unmodified stat already). Keeps de, and hl and bc unless it changes them.
StatsHookIV:
	call ModernRulesActive
	ret z
	push de
	push hl
	push bc
	ldh a, [hWhoseTurn]
	call IvAbilityOfSide
	cp ABILITY_INFILTRATOR
	jr z, .infiltrator
	cp ABILITY_UNAWARE
	jr nz, .defender
	ld e, 1
	call UnawarePtr
	ld a, [hli]
	ld b, a
	ld c, [hl]
	pop af ; the old defensive stat
	push bc
	jr .defender
.infiltrator
	ld a, [wCriticalHitOrOHKO]
	and a
	jr nz, .defender
	callfar HeldMoveIsSpecial ; carry = special, clobbers a, bc, de, hl
	ld a, 0
	rla
	ld d, a
	ld hl, wEnemyBattleStatus3 ; the target
	ldh a, [hWhoseTurn]
	and a
	jr z, .gotTarget
	ld hl, wPlayerBattleStatus3
.gotTarget
	ld a, [hl]
	bit 0, d
	jr nz, .lightScreen
	bit HAS_REFLECT_UP, a
	jr .screenTested
.lightScreen
	bit HAS_LIGHT_SCREEN_UP, a
.screenTested
	jr z, .defender
	pop bc ; the defensive stat: the screen doubled it, halve it back
	srl b
	rr c
	push bc
.defender
	ldh a, [hWhoseTurn]
	xor 1
	call AbilityOfSideBroken
	cp ABILITY_UNAWARE
	jr nz, .done
	ld e, 0
	call UnawarePtr ; hl = the unmodified word, d bit 0 = a special move
	bit 0, d
	jr nz, .unburnt
	ld a, [wCriticalHitOrOHKO]
	and a
	jr nz, .unburnt
	ldh a, [hWhoseTurn]
	and a
	ld a, [wBattleMonStatus]
	jr z, .gotStatus
	ld a, [wEnemyMonStatus]
.gotStatus
	bit BRN, a
	jr z, .unburnt
	ld a, [hli]
	ld b, a
	ld c, [hl]
	srl b
	rr c
	ld a, b
	or c
	jr nz, .halved
	inc c
.halved
	ld hl, hProduct + 2
	ld a, b
	ld [hli], a
	ld [hl], c
	ld hl, hProduct + 2
.unburnt
	pop bc
	pop af ; the old offensive pointer
	push hl
	push bc
.done
	pop bc
	pop hl
	pop de
	ret

; e = 0: the offensive stat of the attacker, 1: the defensive stat of the target. Returns hl = its unmodified word.
; Clobbers a, bc, de.
UnawarePtr:
	push de
	callfar HeldMoveIsSpecial ; clobbers de
	pop de
	ld a, 0
	rla
	ld d, a ; bit 0: special
	ldh a, [hWhoseTurn]
	xor e ; the side of the stat
	and a
	jr z, .gotSide
	set 1, d ; bit 1: the enemy's
.gotSide
	jr UnmodifiedStatPtr

; d = bit 0 special, bit 1 enemy; e = 0 offence, 1 defence. Returns hl = the unmodified word of the stat (MODERN rules
; keep Sp. Atk in the Special word and Sp. Def in its own). Clobbers a.
UnmodifiedStatPtr:
	bit 1, d
	ld hl, wPlayerMonUnmodifiedAttack
	jr z, .gotBase
	ld hl, wEnemyMonUnmodifiedAttack
.gotBase
	bit 0, d
	jr nz, .special
	ld a, e
	and a
	ret z
	inc hl
	inc hl ; Defense
	ret
.special
	ld a, e
	and a
	jr nz, .specialDefence
	ld a, l
	add 6 ; Special
	ld l, a
	ret nc
	inc h
	ret
.specialDefence
	bit 1, d
	ld hl, wPlayerMonUnmodifiedSpDef
	ret z
	ld hl, wEnemyMonUnmodifiedSpDef
	ret
	ASSERT wPlayerMonUnmodifiedSpecial == wPlayerMonUnmodifiedAttack + 6
	ASSERT wEnemyMonUnmodifiedSpecial == wEnemyMonUnmodifiedAttack + 6

; Moves that stay single hit with AMOUR FILIAL: the multi-hit moves, the OHKO moves, a self-KO move, a trapping move, the
; two-turn moves (charge, Fly, Dig) and Bide (by its number: the release leaves no effect byte). A fixed-damage move hits twice in full and recoil follows each hit.
ParentalBondExcluded:
	db EXPLODE_EFFECT, TWO_TO_FIVE_ATTACKS_EFFECT, ATTACK_TWICE_EFFECT, TWINEEDLE_EFFECT, OHKO_EFFECT, TRAPPING_EFFECT
	db CHARGE_EFFECT, FLY_EFFECT
	db -1

; Carry = hWhoseTurn's move would be doubled by AMOUR FILIAL (MODERN rules, the ability, a damaging move that is not
; excluded). It does not look at the hit itself. Also asked by the ORBE VIE and GRELOT COQUE of the first hit
; (HeldMoveEnded). Clobbers all.
ParentalBondWillDouble::
	ldh a, [hWhoseTurn]
	call IvAbilityOfSide ; 0 under GEN 1 rules
	cp ABILITY_PARENTAL_BOND
	jr nz, .no
	call IvMovePower
	and a
	jr z, .no
	call IvMoveId
	cp BIDE
	jr z, .no
	call IvMoveEffect
	ld hl, ParentalBondExcluded
	ld de, 1
	call IsInArray
	ccf
	ret
.no
	and a
	ret

; HOOK_PARENTAL_BOND: ExecutePlayerMove / ExecuteEnemyMove, after the first hit of a damaging move that did not miss. The
; vanilla multi-hit loop runs once more (ATTACKING_MULTIPLE_TIMES, NumAttacksLeft = NumHits = 2), the damage of the
; second hit being 1/4 of the first (the damage is not rolled again: one critical hit, one roll of the secondary effect).
; The hook runs again after the second hit and does nothing: the bit is set. Clobbers all.
ParentalBond:
	ld hl, wPlayerBattleStatus1
	ldh a, [hWhoseTurn]
	and a
	jr z, .gotStatus
	ld hl, wEnemyBattleStatus1
.gotStatus
	bit ATTACKING_MULTIPLE_TIMES, [hl]
	ret nz
	ld a, [wMoveMissed]
	and a
	ret nz
	call ParentalBondWillDouble
	ret nc
	ld hl, wDamage
	ld a, [hli]
	ld b, a
	ld c, [hl]
	or c
	ret z ; no damage: no second hit
REPT PARENTAL_BOND_DIVISOR_SHIFTS
	srl b
	rr c
ENDR
	ld a, b
	or c
	jr nz, .store
	inc c
.store
	ld a, c
	ld [wDamage + 1], a
	ld a, b
	ld [wDamage], a
	ld hl, wPlayerBattleStatus1
	ld de, wPlayerNumAttacksLeft
	ld bc, wPlayerNumHits
	ldh a, [hWhoseTurn]
	and a
	jr z, .set
	ld hl, wEnemyBattleStatus1
	ld de, wEnemyNumAttacksLeft
	ld bc, wEnemyNumHits
.set
	set ATTACKING_MULTIPLE_TIMES, [hl]
	ld a, 2
	ld [de], a
	ld [bc], a
	ret

; ---------------------------------------------------------------- weight and Low Kick

; Low Kick, MODERN rules: the power by the weight of the target (in 0.1 kg), as in the games: a limit and the power
; under it; the last row (limit 0) catches everything above.
LowKickPowers:
	dw 100
	db 20
	dw 250
	db 40
	dw 500
	db 60
	dw 1000
	db 80
	dw 2000
	db 100
	dw 0
	db 120

; HOOK_LOW_KICK: SetHappinessMovePower, hl = the power byte of hWhoseTurn's Low Kick. Clobbers all.
LowKickPower:
	call ModernRulesActive
	ret z
	push hl
	ldh a, [hWhoseTurn]
	xor 1
	call SideWeight ; hl = the weight of the target
	ld de, LowKickPowers
.row
	ld a, [de]
	inc de
	ld c, a
	ld a, [de]
	inc de
	ld b, a
	or c
	jr z, .found ; the last row
	ld a, h
	cp b
	jr c, .found
	jr nz, .next
	ld a, l
	cp c
	jr c, .found
.next
	inc de ; the power of this row
	jr .row
.found
	ld a, [de]
	pop hl
	ld [hl], a
	dec hl
	ld [hl], NO_ADDITIONAL_EFFECT ; no 30 % flinch under MODERN rules
	ret

; a = a side. Returns hl = the weight of its Pokemon in 0.1 kg: its species (a Transform copies it), or its Mega form;
; HEAVY METAL doubles it, LIGHT METAL halves it (BRISE MOULE of the foe ignores both). Clobbers all.
SideWeight:
	ld d, a
	call AbilityOfSideBroken
	push af ; the ability
	ld a, d
	call IvSpecies
	ld b, a
	ld c, 0
	ld a, d
	and a
	jr nz, .enemy
	ld a, [wPlayerMegaSlot]
	ld e, a
	ld a, [wPlayerMonNumber]
	inc a
	cp e
	jr nz, .gotForm
	ld a, [wPlayerMegaForm]
	ld c, a
	jr .gotForm
.enemy
	ld a, [wEnemyMegaSlot]
	ld e, a
	ld a, [wEnemyMonPartyPos]
	inc a
	cp e
	jr nz, .gotForm
	ld a, [wEnemyMegaForm]
	ld c, a
.gotForm
	gxhook HOOK_SPECIES_WEIGHT ; hl = the weight, keeps bc
	pop af
	cp ABILITY_HEAVY_METAL
	jr z, .heavy
	cp ABILITY_LIGHT_METAL
	ret nz
	srl h
	rr l
	ret
.heavy
	add hl, hl
	ret
