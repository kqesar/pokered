; Day / night clock (GX, batch 5), see docs/day-night.md. Ported from pokecrystal
; (home/time.asm, engine/rtc/rtc.asm): the MBC3 real-time clock, a start offset set by
; the player (wStartDay..wStartSecond, saved) and the period of the day (wTimeOfDay).
;
; MBC3 hardware, as used here:
; - writing $0a to rRAMG enables SRAM *and* the RTC registers; writing 0 disables both;
; - rRAMB values $08-$0c map one RTC register at $a000-$bfff (S, M, H, DL, DH) instead of
;   a SRAM bank, so every access sets rRAMB itself and leaves RAMG disabled;
; - the registers are a snapshot: writing $00 then $01 to rRTCLATCH copies the running
;   counters into them, so S, M, H, DL, DH are read consistently;
; - DH: bit 0 = day counter bit 8, bit 6 = halt, bit 7 = day counter overflow (carry).
;   The counter holds 0-511 days, then wraps and sets the carry bit.
; Nothing else may touch rRAMB / rRAMG between two RTC accesses: all of this runs in
; the main thread, never from an interrupt (the VBlank handler never uses SRAM).

; Initial call, once at boot (Init): start the clock if it was halted and remember
; whether it is trustworthy. A halted or overflowed clock means the cartridge battery
; was lost or the cartridge was left off for over a year: the stored start offset no
; longer matches, a CONTINUE asks the time again (wRTCBootStatus, see timeset.asm).
StartClock::
	call GetClock
	ld a, b
	and RTCREG_DH_CARRY | RTCREG_DH_HALT
	jr z, .valid
	ld hl, wRTCBootStatus
	set BIT_RTC_LOST, [hl]
.valid
	call FixDays
	; fall through: StartRTC
StartRTC:
; clear the halt bit (the clock runs from now on)
	ld a, RAMG_SRAM_ENABLE
	ld [rRAMG], a
	call LatchClock
	ld a, RAMB_RTC_DH
	ld [rRAMB], a
	ld a, [rRTCREG]
	res B_RTCREG_DH_HALT, a
	ld [rRTCREG], a
	jr CloseClock

ClearRTCCarry::
; the player has just set the clock: forget an old overflow (Crystal's SaveRTC)
	ld a, RAMG_SRAM_ENABLE
	ld [rRAMG], a
	call LatchClock
	ld a, RAMB_RTC_DH
	ld [rRAMB], a
	ld a, [rRTCREG]
	res B_RTCREG_DH_CARRY, a
	ld [rRTCREG], a
	jr CloseClock

; Refresh the in-game time: hHours, hMinutes, hSeconds, wCurDay and wTimeOfDay.
; Call with farcall / callfar from any bank (the overworld loop does it every
; iteration; the encounter, palette and evolution code can call it for a fresh value
; before reading wTimeOfDay). Preserves nothing: save what you need.
UpdateTime::
	ld a, [wTimeOfDay]
	push af
	call GetClock
	call FixDays
	call FixTime
	call GetTimeOfDay
	pop bc ; b = the period before
	ld a, [wTimeOfDay]
	cp b
	ret z
	; the period changed: the grass table of the map follows it (B5.8, docs/day-night.md)
	callfar ReloadGrassWildData
	ret

GetTimeOfDay:
; wTimeOfDay from hHours: 0400-0959 morning, 1000-1759 day, 1800-0359 night
	ldh a, [hHours]
	ld hl, TimesOfDay
.check
; the first entry whose limit is above the hour
	cp [hl]
	jr c, .match
	inc hl
	inc hl
	jr .check
.match
	inc hl
	ld a, [hl]
	ld [wTimeOfDay], a
	ret

TimesOfDay:
	db MORN_HOUR, NITE_F ; 0000-0359
	db DAY_HOUR,  MORN_F ; 0400-0959
	db NITE_HOUR, DAY_F  ; 1000-1759
	db MAX_HOUR,  NITE_F ; 1800-2359
	db -1,        MORN_F ; (not reached)

GetWeekday::
; a = wCurDay % 7 (0 = Sunday)
	ld a, [wCurDay]
.mod
	sub 7
	jr nc, .mod
	add 7
	ret

LatchClock:
	xor a
	ld [rRTCLATCH], a
	inc a
	ld [rRTCLATCH], a
	ret

CloseClock:
; disable the RTC / SRAM again
	xor a
	ld [rRAMG], a
	ret

GetClock:
; the raw RTC into hSeconds, hMinutes, hHours and wCurDay (day counter low byte);
; b = DH (the day counter high bit and the halt / overflow flags)
	ld a, RAMG_SRAM_ENABLE
	ld [rRAMG], a
	call LatchClock
	ld hl, rRAMB
	ld de, rRTCREG
	ld [hl], RAMB_RTC_S
	ld a, [de]
	and %111111 ; (60 values)
	ldh [hSeconds], a
	ld [hl], RAMB_RTC_M
	ld a, [de]
	and %111111
	ldh [hMinutes], a
	ld [hl], RAMB_RTC_H
	ld a, [de]
	and %11111 ; (24 values)
	ldh [hHours], a
	ld [hl], RAMB_RTC_DL
	ld a, [de]
	ld [wCurDay], a
	ld [hl], RAMB_RTC_DH
	ld a, [de]
	ld b, a
	jr CloseClock

SetClock:
; write hSeconds, hMinutes, hHours, wCurDay and b (DH) to the RTC, clock running.
; The clock is halted while the registers are written so no tick (or carry) lands in
; the middle of the update.
	ld a, RAMG_SRAM_ENABLE
	ld [rRAMG], a
	ld hl, rRAMB
	ld de, rRTCREG
	ld [hl], RAMB_RTC_DH
	ld a, b
	set B_RTCREG_DH_HALT, a
	ld [de], a
	ld [hl], RAMB_RTC_S
	ldh a, [hSeconds]
	ld [de], a
	ld [hl], RAMB_RTC_M
	ldh a, [hMinutes]
	ld [de], a
	ld [hl], RAMB_RTC_H
	ldh a, [hHours]
	ld [de], a
	ld [hl], RAMB_RTC_DL
	ld a, [wCurDay]
	ld [de], a
	ld [hl], RAMB_RTC_DH
	ld a, b
	res B_RTCREG_DH_HALT, a
	ld [de], a
	jr CloseClock

FixDays:
; keep the RTC day counter in 0-139 (a multiple of 7: the weekday does not shift).
; in: b = DH, wCurDay = day counter low byte. Writes the clock back when it changes
; (b is the new DH). The hardware counts to 511, the overflow bit stays in b.
	bit B_RTCREG_DH_HIGH, b
	jr z, .daylo
; 256 + DL: reduce DL, then the 256 (two subtractions, as in Crystal)
	res B_RTCREG_DH_HIGH, b
	ld a, [wCurDay]
.modh
	sub RTC_DAY_CYCLE
	jr nc, .modh
.modl
	sub RTC_DAY_CYCLE
	jr nc, .modl
	add RTC_DAY_CYCLE
	jr .set
.daylo
	ld a, [wCurDay]
	cp RTC_DAY_CYCLE
	ret c
.mod
	sub RTC_DAY_CYCLE
	jr nc, .mod
	add RTC_DAY_CYCLE
.set
	ld [wCurDay], a
	jr SetClock

FixTime:
; add the start offset to the raw time, in place: hSeconds, hMinutes, hHours,
; wCurDay (= weekday + 7k) become the in-game time. The carry runs from the seconds up
; to the day: each step is a - 60 (24) with the borrow turned into the next carry.
	ldh a, [hSeconds]
	ld c, a
	ld a, [wStartSecond]
	add c
	sub 60
	jr nc, .updatesec
	add 60
.updatesec
	ldh [hSeconds], a

	ccf ; the carry is set when there was no overflow: invert it
	ldh a, [hMinutes]
	ld c, a
	ld a, [wStartMinute]
	adc c
	sub 60
	jr nc, .updatemin
	add 60
.updatemin
	ldh [hMinutes], a

	ccf
	ldh a, [hHours]
	ld c, a
	ld a, [wStartHour]
	adc c
	sub 24
	jr nc, .updatehr
	add 24
.updatehr
	ldh [hHours], a

	ccf
	ld a, [wCurDay]
	ld c, a
	ld a, [wStartDay]
	adc c
	ld [wCurDay], a
	ret

; Set the start offset so that the in-game time is now the one in wClockSetBuffer
; (weekday, hour, minute, second): offset = wanted - RTC, field by field with the
; borrow, so FixTime gives the wanted time back. Weekday borrows add 140 days, then are
; reduced to 0-6 (wStartDay).
InitTime::
	call GetClock
	call FixDays
	ld hl, hSeconds
	ld de, wStartSecond
	ld a, [wClockSetBuffer + 3]
	sub [hl]
	dec hl
	jr nc, .okay_secs
	add 60
.okay_secs
	ld [de], a
	dec de

	ld a, [wClockSetBuffer + 2]
	sbc [hl]
	dec hl
	jr nc, .okay_mins
	add 60
.okay_mins
	ld [de], a
	dec de

	ld a, [wClockSetBuffer + 1]
	sbc [hl]
	jr nc, .okay_hrs
	add 24
.okay_hrs
	ld [de], a
	dec de

	ld a, [wClockSetBuffer]
	ld hl, wCurDay
	sbc [hl]
	jr nc, .okay_days
	add RTC_DAY_CYCLE
.mod7
	sub 7
	jr nc, .mod7
	add 7
.okay_days
	ld [de], a
	ld hl, wRTCFlags
	set BIT_RTC_CLOCK_SET, [hl]
	jp ClearRTCCarry
