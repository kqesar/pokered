TrackPlayTime::
	call CountDownIgnoreInputBitReset
	ld a, [wStatusFlags6]
	bit BIT_GAME_TIMER_COUNTING, a
	ret z
	ld a, [wPlayTimeMaxed]
	and a
	ret nz
	ld a, [wPlayTimeFrames]
	inc a
	ld [wPlayTimeFrames], a
	cp 60
	ret nz
	xor a
	ld [wPlayTimeFrames], a
	ld a, [wPlayTimeSeconds]
	inc a
	ld [wPlayTimeSeconds], a
	cp 60
	ret nz
	xor a
	ld [wPlayTimeSeconds], a
	ld a, [wPlayTimeMinutes]
	inc a
	ld [wPlayTimeMinutes], a
	cp 60
	ret nz
	xor a
	ld [wPlayTimeMinutes], a
	ld a, [wPlayTimeHours]
	inc a
	ld [wPlayTimeHours], a
	cp $ff
	ret nz
	; GX (EZ-Flash soft clock, docs/ezflash-goomba.md): the play time IS the clock, so it must not stop at 255 h (the time of
	; day and the daily events would freeze). It wraps by 10 days instead (255 h -> 15 h: same time of day, the days count
	; 0-10 again). Same read of W2_EzFlags as SoftClockOn (no stack use while bank 2 is mapped).
	ldh a, [rWBK]
	ld c, a
	ld a, 2
	ldh [rWBK], a
	ld a, [W2_EzFlags]
	ld d, a
	ld a, c
	ldh [rWBK], a
	bit BIT_EZ_SOFT_CLOCK, d
	jr z, .maxed
	ld a, 255 - 10 * 24
	ld [wPlayTimeHours], a
	ret
.maxed
	ld a, $ff
	ld [wPlayTimeMaxed], a
	ret

CountDownIgnoreInputBitReset:
	ld a, [wIgnoreInputCounter]
	and a
	jr nz, .decrement
	ld a, $ff
	jr .continue
.decrement
	dec a
.continue
	ld [wIgnoreInputCounter], a
	and a
	ret nz
	ld a, [wStatusFlags5]
	res BIT_UNKNOWN_5_1, a
	res BIT_UNKNOWN_5_2, a
	bit BIT_DISABLE_JOYPAD, a
	res BIT_DISABLE_JOYPAD, a
	ld [wStatusFlags5], a
	ret z
	xor a
	ldh [hJoyPressed], a
	ldh [hJoyHeld], a
	ret
