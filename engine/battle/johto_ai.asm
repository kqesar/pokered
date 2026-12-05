; Lot 13c: the trainer AI's rating of the new moves (docs/johto-moves.md, docs/trainer-ai.md).
;
; HOOK_J_AI is called by layer 4 of the trainer AI (AIMoveChoiceModification4) for every move, with the move in wEnemyMove* (ReadMove).
; It returns in a the adjustment of the move: 0 neutral, AI_USELESS_MOVE (10) a move that cannot work now, a negative number encourages,
; a positive one discourages (layer 4's convention). The AI is the enemy; the player's Pokemon is the foe. hWhoseTurn is not reliable
; here (the layers run while the player's turn variable may be 0), so every address below names its side.

; Keeps bc, de, hl.
JohtoAI:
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
	ld b, a
	ld a, [wEnemyMoveNumHi]
	and a
	jp nz, .newMove
; a Kanto move: nothing here (RAPID SPIN-like effects are the new moves')
	xor a
	ret
.newMove
	ld a, b
	cp SKETCH_EFFECT
	jp z, .discourage
	cp TRAP_EFFECT
	jp z, .trap
	cp LOCK_ON_EFFECT
	jp z, .lockOn
	cp NIGHTMARE_EFFECT
	jp z, .nightmare
	cp CURSE_EFFECT
	jp z, .curse
	cp CONVERSION2_EFFECT
	jp z, .discourage
	cp SPITE_EFFECT
	jp z, .spite
	cp PROTECT_EFFECT
	jp z, .protect
	cp ENDURE_EFFECT
	jp z, .protect
	cp BELLY_DRUM_EFFECT
	jp z, .bellyDrum
	cp SPIKES_EFFECT
	jp z, .spikes
	cp FORESIGHT_EFFECT
	jp z, .foresight
	cp DESTINY_BOND_EFFECT
	jp z, .destinyBond
	cp PERISH_SONG_EFFECT
	jp z, .perish
	cp SWAGGER_EFFECT
	jp z, .swagger
	cp HEAL_BELL_EFFECT
	jp z, .healBell
	cp SAFEGUARD_EFFECT
	jp z, .safeguard
	cp PAIN_SPLIT_EFFECT
	jp z, .painSplit
	cp BATON_PASS_EFFECT
	jp z, .batonPass
	cp ENCORE_EFFECT
	jp z, .encore
	cp DAY_HEAL_EFFECT
	jp z, .dayHeal
	cp PSYCH_UP_EFFECT
	jp z, .psychUp
	cp FUTURE_SIGHT_EFFECT
	jp z, .futureSight
	cp SLEEP_TALK_EFFECT
	jp z, .asleepOnly
	cp SNORE_EFFECT
	jp z, .asleepOnly
	cp THIEF_EFFECT
	jp z, .thief
	cp BEAT_UP_EFFECT
	jp z, .neutral
.neutral
	xor a
	ret
.useless
	ld a, AI_USELESS_MOVE
	ret
.encourage
	ld a, -1
	ret
.discourage
	ld a, 3
	ret

.trap
	ld a, [wPlayerMoveState + MS_FLAGS]
	bit MSF_TRAPPED, a
	jp nz, .useless
	jp .neutral
.lockOn
	ld a, [wEnemyMoveState + MS_FLAGS]
	bit MSF_LOCKED_ON, a
	jp nz, .useless
	jp .neutral
.nightmare
	ld a, [wBattleMonStatus]
	and SLP_MASK
	jp z, .useless
	ld a, [wPlayerMoveState + MS_FLAGS]
	bit MSF_NIGHTMARE, a
	jp nz, .useless
	ld a, -2
	ret
.curse
	ld a, [wEnemyMonType1]
	cp GHOST
	jp z, .ghostCurse
	ld a, [wEnemyMonType2]
	cp GHOST
	jp z, .ghostCurse
; the stat curse: useless when Attack and Defense are maxed
	ld a, [wEnemyMonStatMods + MOD_ATTACK]
	cp 13
	jp c, .neutral
	ld a, [wEnemyMonStatMods + MOD_DEFENSE]
	cp 13
	jp c, .neutral
	jp .useless
.ghostCurse
	ld a, [wPlayerMoveState + MS_FLAGS]
	bit MSF_CURSED, a
	jp nz, .useless
	ld d, 1
	call .hpIsAtMostHalf
	jp c, .useless
	jp .neutral
.spite
	ld a, [wPlayerUsedMove] ; move-lo ok (only whether the foe used a move: a low byte is never 0)
	and a
	jp z, .useless
	ld a, 2
	ret
.protect
	ld a, [wEnemyMoveState + MS_PROTECT]
	and a
	jp nz, .useless
	ld a, 2
	ret
.bellyDrum
	ld a, [wEnemyMonStatMods + MOD_ATTACK]
	cp 13
	jp nc, .useless
	ld d, 1
	call .hpIsAtMostHalf
	jp c, .useless
	jp .encourage
.spikes
	ld a, [wPlayerMoveState + MS_SPIKES]
	cp 3
	jp nc, .useless
	jp .encourage
.foresight
	ld a, [wPlayerMoveState + MS_FLAGS]
	bit MSF_FORESEEN, a
	jp nz, .useless
	ld a, [wBattleMonType1]
	cp GHOST
	jp z, .encourage
	ld a, [wBattleMonType2]
	cp GHOST
	jp z, .encourage
	jp .useless
.destinyBond
	ld a, [wEnemyMoveState + MS_FLAGS]
	bit MSF_DESTINY_BOND, a
	jp nz, .useless
; worth it when the AI is about to faint: its HP is below a third (the HP bar test: at most a quarter of the bar)
	ld a, [wEnemyMonHP]
	and a
	jp nz, .discourage
	ld a, [wEnemyMonMaxHP]
	ld b, a
	ld a, [wEnemyMonMaxHP + 1]
	ld c, a
	srl b
	rr c
	srl b
	rr c
	ld a, [wEnemyMonHP + 1]
	cp c
	jp c, .encourage ; under a quarter of the max (max < 1024 and HP < 256 here)
	jp .discourage
.perish
	ld a, [wPlayerMoveState + MS_PERISH]
	and a
	jp nz, .useless
	ld a, [wEnemyMoveState + MS_PERISH]
	and a
	jp nz, .useless
	ld a, 2
	ret
.swagger
	ld a, [wPlayerBattleStatus1]
	bit CONFUSED, a
	jp nz, .useless
	jp .encourage
.healBell
	ld a, [wEnemyMonStatus]
	and a
	jp z, .useless
	jp .encourage
.safeguard
	ld a, [wEnemyMoveState + MS_SAFEGUARD]
	and a
	jp nz, .useless
	jp .neutral
.painSplit
	ld a, [wBattleMonHP]
	ld b, a
	ld a, [wBattleMonHP + 1]
	ld c, a
	srl b
	rr c ; half the player's HP
	ld a, [wEnemyMonHP]
	cp b
	jp c, .painSplitGood
	jp nz, .useless
	ld a, [wEnemyMonHP + 1]
	cp c
	jp nc, .useless
.painSplitGood
	ld a, -2
	ret
.batonPass
	ld hl, wEnemyMonStatMods
	ld b, NUM_STAT_MODS
.stage
	ld a, [hli]
	cp 8
	jp nc, .encourage
	dec b
	jp nz, .stage
	jp .useless
.encore
	ld a, [wPlayerMoveState + MS_ENCORE]
	and a
	jp nz, .useless
	ld a, [wPlayerUsedMove] ; move-lo ok (the same)
	and a
	jp z, .useless
	jp .neutral
.dayHeal
	ld hl, wEnemyMonHP
	ld de, wEnemyMonMaxHP
	ld a, [de]
	cp [hl]
	jp nz, .dayHealHurt
	inc hl
	inc de
	ld a, [de]
	cp [hl]
	jp z, .useless ; full HP
.dayHealHurt
	ld d, 1
	call .hpIsAtMostHalf
	jp c, .encourage
	ld a, 1
	ret
.psychUp
	ld hl, wPlayerMonStatMods
	ld b, NUM_STAT_MODS
.copyStage
	ld a, [hli]
	cp 8
	jp nc, .encourage
	dec b
	jp nz, .copyStage
	jp .useless
.futureSight
	ld a, [wEnemyMoveState + MS_FUTURE]
	and a
	jp nz, .useless
	jp .neutral
.asleepOnly
	ld a, [wEnemyMonStatus]
	and SLP_MASK
	jp z, .useless
	ld a, -2
	ret
.thief
	ld a, [wEnemyMonItem]
	and a
	jp nz, .neutral
	ld a, [wBattleMonItem]
	and a
	jp z, .neutral
	jp .encourage

; d = 1 (the enemy's HP): carry = its HP is at most half its max HP (max < 1024). Keeps b, c, d.
.hpIsAtMostHalf
	push bc
	ld a, [wEnemyMonMaxHP]
	ld b, a
	ld a, [wEnemyMonMaxHP + 1]
	ld c, a
	srl b
	rr c
	ld a, [wEnemyMonHP]
	cp b
	jp c, .atMostHalf
	jp nz, .moreThanHalf
	ld a, [wEnemyMonHP + 1]
	cp c
	jp z, .atMostHalf
	jp c, .atMostHalf
.moreThanHalf
	pop bc
	and a
	ret
.atMostHalf
	pop bc
	scf
	ret
