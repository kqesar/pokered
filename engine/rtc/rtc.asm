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

; Initial call, once at boot (Init). A halted clock (the cartridge battery was lost),
; one whose day counter overflowed (left off for over 511 days) or one that shows a
; time no running clock can show (registers never set: S or M >= 60, H >= 24) no longer
; matches the saved start offset: wRTCBootStatus notes it, a CONTINUE asks the time
; again (timeset.asm). Such a clock is reset to day 0, 00:00:00 and left halted until
; the player sets the time (InitTime starts it), so a game turned off before that is
; still asked at the next boot (Crystal keeps an SRAM flag, sRTCStatusFlags, instead).
StartClock::
	call CheckSoftClock
	call GetClock
	ld a, b
	and RTCREG_DH_CARRY | RTCREG_DH_HALT
	jr nz, .lost
	ldh a, [hSeconds]
	cp 60
	jr nc, .lost
	ldh a, [hMinutes]
	cp 60
	jr nc, .lost
	ldh a, [hHours]
	cp MAX_HOUR
	jp c, FixDays
.lost
	ld hl, wRTCBootStatus
	set BIT_RTC_LOST, [hl]
	ld b, RTCREG_DH_HALT
	; fall through

ResetClock:
; the RTC to day 0, 00:00:00; b = DH (RTCREG_DH_HALT: halted, 0: running)
	xor a
	ldh [hSeconds], a
	ldh [hMinutes], a
	ldh [hHours], a
	ld [wCurDay], a
	jp SetClock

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
; $00 then $01: the rising edge copies the counters. The MBC3 wants about 4 us between
; two accesses (Pan Docs): 8 M-cycles in CGB double speed, where this game runs
; (tools/gx/tests/day-night/b56_rtc_timing.py checks every RTC access of this file)
	xor a
	ld [rRTCLATCH], a
	nop
	nop
	nop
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
	call SoftClockOn
	jp nz, GetSoftClock
.rtc ; (b56_rtc_timing walks the chip's accesses from here)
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
; write hSeconds, hMinutes, hHours, wCurDay and b (DH: halt and overflow bits as given)
; to the RTC. The clock is halted while the registers are written so no tick (or
; carry) lands in the middle of the update (Pan Docs: set the halt bit before writing).
	call SoftClockOn
	ret nz ; the soft clock has nothing to write: the start offset does the setting
.rtc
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
	nop ; (4 us after the DL write)
	nop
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
	ld a, [wRTCBootStatus]
	bit BIT_RTC_LOST, a
	ld b, 0
	call nz, ResetClock ; a lost clock starts again from day 0, 00:00:00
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
	ret

; ---------------------------------------------------------------------------------------------------------------------
; The soft clock (docs/ezflash-goomba.md). The Goomba Color GBA emulator reads the GBA cartridge's clock chip for the
; MBC3 registers and ignores every write; an EZ-Flash IV has no such chip, so the registers never move. When
; InitGbcMode saw Goomba and the registers stay equal for two seconds, GetClock gives the play time (saved, counted by
; the VBlank handler while the game runs, stopped while the console is off) in place of the raw RTC, and SetClock does
; nothing. FixTime and InitTime need no change: the in-game time is still raw + the saved start offset.
; Real clock chips are never affected: the flags are 0 unless Goomba's entry registers were seen.

SoftClockOn:
; nz = the soft clock is on. Keeps b, hl and e (GetClock and SetClock still need them), clobbers a, c, d.
	ldh a, [rWBK]
	ld c, a
	ld a, 2
	ldh [rWBK], a
	ld a, [W2_EzFlags]
	ld d, a
	ld a, c
	ldh [rWBK], a
	bit BIT_EZ_SOFT_CLOCK, d
	ret

GetSoftClock:
; the play time as the raw clock: seconds, minutes, hours mod 24, and the days in wCurDay (255 h is 10 days)
	ld a, [wPlayTimeSeconds]
	ldh [hSeconds], a
	ld a, [wPlayTimeMinutes]
	ldh [hMinutes], a
	ld a, [wPlayTimeHours]
	ld c, 0
.days
	cp 24
	jr c, .done
	sub 24
	inc c
	jr .days
.done
	ldh [hHours], a
	ld a, c
	ld [wCurDay], a
	ld b, 0
	ret

CheckSoftClock:
; At boot under Goomba (not at a soft reset after the first check): read the RTC twice, 130 frames (2.2 s) apart.
; Equal readings: no clock chip ticks, so the soft clock goes on. Runs before the first GetClock of StartClock.
	ld a, 2
	ldh [rWBK], a
	ld a, [W2_EzFlags]
	ld e, a
	xor a
	ldh [rWBK], a
	bit BIT_EZ_GOOMBA, e
	ret z
	bit BIT_EZ_CHECKED, e
	ret nz
	call GetClock
	ldh a, [hSeconds]
	ld b, a
	ldh a, [hMinutes]
	ld c, a
	push bc
	ldh a, [hHours]
	ld b, a
	ld a, [wCurDay]
	ld c, a
	push bc
	ld c, 130
	call DelayFrames
	call GetClock
	pop de ; hours, day
	pop bc ; seconds, minutes
	ldh a, [hSeconds]
	cp b
	jr nz, .live
	ldh a, [hMinutes]
	cp c
	jr nz, .live
	ldh a, [hHours]
	cp d
	jr nz, .live
	ld a, [wCurDay]
	cp e
	jr nz, .live
	ld e, 1 << BIT_EZ_GOOMBA | 1 << BIT_EZ_SOFT_CLOCK | 1 << BIT_EZ_CHECKED
	jr .store
.live
	ld e, 1 << BIT_EZ_GOOMBA | 1 << BIT_EZ_CHECKED
.store
	ld a, 2
	ldh [rWBK], a
	ld a, e
	ld [W2_EzFlags], a
	xor a
	ldh [rWBK], a
	ret
