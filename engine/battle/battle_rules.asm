; Modern battle rules (Options > BATTLE RULES: MODERN), see docs/battle-rules.md.
; Every routine here is reached from a ModernRulesActive test in the Gen 1 code,
; so the GEN 1 setting runs the original code paths unchanged.

; Returns carry if move a uses the special stats.
; Gen 1 rules: by type ([hl] = move type, types >= SPECIAL are special).
; Modern rules: by move (Gen 4+ physical/special split, SpecialMoveFlags).
; Preserves bc, de and hl.
; IsSpecialAttackFar: the same for the player's move, for callfar callers (callfar overwrites hl and a).
; GX 11.5: a move of 256 and above is handed over in wMoveArgHi (consumed), as to every lookup of home/moves16.asm.
IsSpecialAttackFar::
	ld hl, wPlayerMoveType
	set_move_arg wPlayerMoveNumHi
	ld a, [wPlayerMoveNum]
IsSpecialAttack:
	push bc
	ld b, a
	call ModernRulesActive
	jr nz, .byMove
	xor a
	ld [wMoveArgHi], a ; (consumed: the type decides)
	ld a, [hl]
	cp SPECIAL
	ccf
	pop bc
	ret
.byMove
	push de
	push hl
	ld a, b
	dec a
	ld b, a
	and 7
	ld c, a ; bit
	ld a, b
	srl a
	srl a
	srl a
	ld e, a
	ld d, 0
	call SpecialMoveFlagsPointer ; GX 11.5: the table of the new moves for a move of 256 and above (wMoveArgHi)
	add hl, de
	ld a, [hl]
	inc c
.shift
	rrca ; carry = bit c after c + 1 rotations (dec keeps the carry)
	dec c
	jr nz, .shift
	pop hl
	pop de
	pop bc
	ret

INCLUDE "data/moves/special_moves.asm"

; Gen 6+ critical hits: stage +1 for a high critical hit move, +2 for Focus
; Energy (Gen 1 divided the rate by 4 instead: a bug).
; Stage 0: 1/24, 1: 1/8, 2: 1/2, 3+: always. Damage keeps the Gen 1 formula.
; c = move id, de = attacker's battle status 2.
ModernCriticalHitTest:
	gxhook HOOK_ABILITY_CRIT ; GX: ARMURBASTON, COQUE ARMURE: carry = no critical hit
	ret c
	ld b, 0
	ld a, [de]
	bit GETTING_PUMPED, a
	jr z, .noFocusEnergy
	ld b, 2
.noFocusEnergy
	ld hl, HighCriticalMoves
.loop
	ld a, [hli]
	cp c
	jr z, .highCritical
	inc a
	jr nz, .loop
	jr .gotStage
.highCritical
	inc b
.gotStage
	gxhook HOOK_HELD_CRIT_BONUS ; GX: a = the stages LENTILSCOPE, POING CHANCE or BATON add
	add b
	cp 3
	jr nc, .criticalHit
	ld e, a
	ld d, 0
	ld hl, .rates
	add hl, de
	call BattleRandom
	cp [hl]
	ret nc
.criticalHit
	ld a, 1
	ld [wCriticalHitOrOHKO], a
	ret

.rates ; out of 256
	db 11  ; stage 0: 1/24
	db 32  ; stage 1: 1/8
	db 128 ; stage 2: 1/2

; Modern rules: a frozen mon thaws out with a 20% chance at the start of its
; turn and then moves (Gen 1: frozen until hit by a Fire move).
; hl = status. Returns nz if it thawed out.
ModernThawCheck:
	call ModernRulesActive
	ret z
	call BattleRandom
	cp 20 percent + 1
	jr nc, .stillFrozen
	res FRZ, [hl]
	ld hl, ThawedOutText
	call PrintText
	or 1
	ret
.stillFrozen
	xor a
	ret

ThawedOutText:
	text_far _ThawedOutText
	text_end

; Modern rules: regular poison deals 1/8 of the max HP instead of 1/16 (burn
; and Toxic keep theirs): applies a second 1/16 after the first one.
; hl = HP of the mon whose turn it is.
ModernPoisonExtraDamage:
	call ModernRulesActive
	ret z
	ldh a, [hWhoseTurn]
	and a
	ld a, [wBattleMonStatus]
	ld de, wPlayerBattleStatus3
	jr z, .gotMon
	ld a, [wEnemyMonStatus]
	ld de, wEnemyBattleStatus3
.gotMon
	and 1 << PSN
	ret z
	ld a, [de]
	bit BADLY_POISONED, a
	ret nz
	jp HandlePoisonBurnLeechSeed_DecreaseOwnHP

; Paralysis divides the speed at hl by 4 (Gen 1) or 2 (modern rules), min 1.
DropSpeedDueToParalysis:
	call ModernRulesActive
	ld c, 2
	jr z, .gotShifts
	dec c
.gotShifts
	ld a, [hli]
	ld b, [hl]
.shift
	srl a
	rr b
	dec c
	jr nz, .shift
	dec hl
	ld [hli], a
	or b
	jr nz, .store
	ld b, 1
.store
	ld [hl], b
	ret

; M1, modern rules: a STEEL Pokémon cannot be poisoned and an ELECTRIC one cannot be paralysed, whatever inflicts it (a
; status move or a side effect; the abilities have the same test in AbilityCanInflict). a = 1 << PSN or 1 << PAR; the
; target is the side that is not hWhoseTurn. Carry = immune. GEN 1 rules and link battles: never. Keeps bc, de, hl.
; (Also the target of HOOK_STATUS_TYPE_IMMUNE, for ParalyzeEffect_ in another bank.)
ModernStatusTypeImmune::
	push bc
	push hl
	ld b, a
	call ModernRulesActive
	jr z, .no
	ld a, b
	ld b, ELECTRIC
	cp 1 << PAR
	jr z, .gotType
	ld b, STEEL
.gotType
	ld hl, wEnemyMonType
	ldh a, [hWhoseTurn]
	and a
	jr z, .gotTypes
	ld hl, wBattleMonType
.gotTypes
	ld a, [hli]
	cp b
	jr z, .yes
	ld a, [hl]
	cp b
	jr z, .yes
.no
	and a
	jr .done
.yes
	scf
.done
	pop hl
	pop bc
	ret

; M1, modern rules: SUPER FANG and the fixed-damage moves (SetDamageEffects: SEISMIC TOSS, NIGHT SHADE, SONICBOOM, DRAGON
; RAGE, PSYWAVE) skip the damage formula, and with it the type chart. Here they get its immunities: Normal and Fighting on
; Ghost, Ghost on Normal, Dragon on Fairy, Psychic on Dark... (QUERELLEUR is honoured, as for any move). MoveHitTest, after
; the abilities. Carry = immune: wDamageMultipliers is 0, so PrintMoveFailureText says "Pas d'effet sur". Keeps bc, de, hl.
FixedDamageTypeImmune::
	call ModernRulesActive
	ret z
	push bc
	push de
	push hl
	ld hl, wEnemyMonType
	ld a, [wPlayerMoveType]
	ld c, a
	ld a, [wPlayerMoveEffect]
	ld b, a
	ldh a, [hWhoseTurn]
	and a
	jr z, .gotMove
	ld hl, wBattleMonType
	ld a, [wEnemyMoveType]
	ld c, a
	ld a, [wEnemyMoveEffect]
	ld b, a
.gotMove
	ld a, b
	cp SUPER_FANG_EFFECT
	jr z, .fixed
	cp SPECIAL_DAMAGE_EFFECT
	jr nz, .no
.fixed
	ld a, c
	ld [wMoveType], a
	ld a, [hli]
	ld d, a
	ld e, [hl]
	gxhook HOOK_ABILITY_TYPE_CHART ; QUERELLEUR (keeps all but d, e)
	ld b, d
	ld c, e
	ld a, [wMoveType]
	ld d, a
	call CalcTypeEffectiveness ; a = 0 for no effect
	and a
	jr nz, .no
	ld [wDamageMultipliers], a
	scf
	jr .done
.no
	and a
.done
	pop hl
	pop de
	pop bc
	ret
