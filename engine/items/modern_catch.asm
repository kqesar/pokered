; Modern catch formula (Options > BATTLE RULES: MODERN), see docs/battle-rules.md.
;
; a = (3 * MaxHP - 2 * HP) * CatchRate * Ball / (3 * MaxHP) * Status
;   Ball:   Poké Ball 1, Great Ball / Safari Ball 1.5, Ultra Ball 2, Lure Ball 3 on a Water type else 1 (Lot 14i)
;           (the Master Ball is handled by ItemUseBall)
;   Status: sleep / freeze 2.5, paralysis / poison / burn 1.5 (Gen 5+)
; a >= 255: caught. Otherwise caught with probability a / 256 (Gen 3-4: 4 shake
; checks of probability (a / 255) ^ (1/4) each), see .roll for the shakes.
;
; Called with callfar from ItemUseBall. Output: carry = caught; otherwise
; d = the wPokeBallAnimData value for the number of shakes (0-3).
ModernCatchCalc::
; HP above 255: divide both values by 4, like the Gen 1 formula
	ld hl, wEnemyMonMaxHP
	ld a, [hli]
	ld b, a
	ld c, [hl]
	ld hl, wEnemyMonHP
	ld a, [hli]
	ld d, a
	ld e, [hl]
	ld a, b
	and a
	jr z, .hpFitsInAByte
	srl b
	rr c
	srl b
	rr c
	srl d
	rr e
	srl d
	rr e
.hpFitsInAByte
	ld a, c
	and a
	jr nz, .gotMaxHP
	inc c ; no division by 0
.gotMaxHP
	push bc ; c = MaxHP'
; hl = 3 * MaxHP' - 2 * HP'
	ld b, 0
	ld h, b
	ld l, c
	add hl, hl
	add hl, bc
	ld d, b
	ld a, l
	sub e
	ld l, a
	jr nc, .noBorrow1
	dec h
.noBorrow1
	ld a, l
	sub e
	ld l, a
	jr nc, .noBorrow2
	dec h
.noBorrow2
; * CatchRate * Ball (in halves): at most 765 * 255 * 4, fits in 3 bytes
	xor a
	ldh [hMultiplicand], a
	ld a, h
	ldh [hMultiplicand + 1], a
	ld a, l
	ldh [hMultiplicand + 2], a
	ld a, [wEnemyMonActualCatchRate]
	ldh [hMultiplier], a
	call Multiply
	ld a, [wCurItem]
	ld b, 4
	cp ULTRA_BALL
	jr z, .gotBall
	dec b
	cp POKE_BALL
	jr nz, .notPokeBall
	dec b
	jr .gotBall
.notPokeBall
	cp LURE_BALL
	jr nz, .gotBall ; Great Ball, Safari Ball
; Lot 14i: Crystal's Lure Ball is x4 on a Pokémon that bit the lure; the hook leaves no flag in the battle, so the stand-in is
; x3 on a Water type (what a lure fishes), x1 otherwise
	ld b, 2
	ld a, [wEnemyMonType1]
	cp WATER
	jr z, .lureBonus
	ld a, [wEnemyMonType2]
	cp WATER
	jr nz, .gotBall
.lureBonus
	ld b, 6
.gotBall
	ld a, b
	ldh [hMultiplier], a
	call Multiply
; / (3 * MaxHP')
	pop bc
	ld a, c
	ldh [hDivisor], a
	ld b, 4
	call Divide
	ld a, 3
	ldh [hDivisor], a
	ld b, 4
	call Divide
; * Status (in halves), then / 4 for the two halves
	ld a, [wEnemyMonStatus]
	ld b, 2
	and a
	jr z, .gotStatus
	and (1 << FRZ) | SLP_MASK
	ld b, 3
	jr z, .gotStatus
	ld b, 5
.gotStatus
	ld a, b
	ldh [hMultiplier], a
	call Multiply
	ld a, 4
	ldh [hDivisor], a
	ld b, 4
	call Divide
; a >= 255: caught
	ldh a, [hQuotient + 1]
	ld b, a
	ldh a, [hQuotient + 2]
	or b
	jr nz, .caught
	ldh a, [hQuotient + 3]
	cp 255
	jr nc, .caught
	and a
	jr nz, .roll
	inc a
.roll
; One random byte r decides everything: the game's RNG returns correlated values
; when called several times in a row, so 4 separate shake checks would not be
; independent. Caught if r < a (probability a / 256, Gen 3-4 odds). Otherwise
; shake k (1-3) shows if r < 256 * (a / 255) ^ (k / 4): the same shake counts
; as 4 independent checks of probability t = CatchShakeThresholds[a] / 256.
	ld b, a
	call Random
	cp b
	jr c, .caught
	ld c, a ; r
	ld e, b
	ld d, 0
	ld hl, CatchShakeThresholds
	add hl, de
	ld e, [hl] ; t
	ld d, e ; threshold of the next shake: t, t^2 / 256, t^3 / 256^2
	ld b, 0 ; shakes
.shakeLoop
	ld a, c
	cp d
	jr nc, .brokeFree
	inc b
	ld a, b
	cp 3
	jr z, .brokeFree
	xor a
	ldh [hMultiplicand], a
	ldh [hMultiplicand + 1], a
	ld a, d
	ldh [hMultiplicand + 2], a
	ld a, e
	ldh [hMultiplier], a
	push bc
	call Multiply
	pop bc
	ldh a, [hProduct + 2]
	ld d, a
	jr .shakeLoop
.caught
	scf
	ret
.brokeFree
	ld c, b
	ld b, 0
	ld hl, .shakeAnimData
	add hl, bc
	ld d, [hl]
	and a
	ret

.shakeAnimData
	db $20 ; 0 shakes: missed
	db $61 ; 1 shake
	db $62 ; 2 shakes
	db $63 ; 3 shakes

INCLUDE "data/battle/catch_shake_thresholds.asm"
