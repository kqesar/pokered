; Clock-set screens (GX, batch 5), see docs/day-night.md. Crystal's InitClock and
; SetDayOfWeek in one flow, in French: hour, minute and weekday are chosen with the
; D-pad (UP / DOWN, A to confirm), each confirmed with YES / NO, then InitTime
; (rtc.asm) turns them into the start offset saved in wMainData.
;
; Callers: Oak's speech at New Game (before his first word), CONTINUE on a save that
; has no clock (older than B5.6) or whose RTC was lost, and Down + Select + B on the
; title screen (re-set the clock of the saved game, no password).

DEF TIMESET_UP_ARROW_TILE EQU $01 ; BG tile $01 (vChars2), free on these screens

; New Game: the screen is empty (Oak's speech has not started).
InitClock::
	call ClockSetScreenSetup
	ld hl, .WokeUpText
	call PrintText
; defaults, as in Crystal: 10:00 (the player is not asked for seconds)
	ld a, 10
	ld [wClockSetBuffer + 1], a
	xor a
	ld [wClockSetBuffer + 2], a
	ld [wClockSetBuffer + 3], a
	ld a, MONDAY
	ld [wClockSetBuffer], a

.hourLoop
	ld hl, .WhatTimeText
	call PrintText
	call ClockDrawHour
.hourInput
	ld hl, wClockSetBuffer + 1
	ld b, 24
	call ClockSetInput
	cp 2
	jr nz, .hourChanged
	call ClearScreen
	ld hl, .HourConfirmText
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jr z, .hourOK
	call ClearScreen
	jr .hourLoop
.hourChanged
	call ClockDrawHour
	jr .hourInput

.hourOK
	call ClearScreen
.minuteLoop
	ld hl, .WhatMinutesText
	call PrintText
	call ClockDrawMinute
.minuteInput
	ld hl, wClockSetBuffer + 2
	ld b, 60
	call ClockSetInput
	cp 2
	jr nz, .minuteChanged
	call ClearScreen
	ld hl, .MinuteConfirmText
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jr z, .minuteOK
	call ClearScreen
	jr .minuteLoop
.minuteChanged
	call ClockDrawMinute
	jr .minuteInput

.minuteOK
	call ClearScreen
.dayLoop
	ld hl, .WhatDayText
	call PrintText
	call ClockDrawWeekday
.dayInput
	ld hl, wClockSetBuffer
	ld b, 7
	call ClockSetInput
	cp 2
	jr nz, .dayChanged
	call ClearScreen
	ld a, [wClockSetBuffer]
	add a
	ld e, a
	ld d, 0
	ld hl, .DayConfirmTexts
	add hl, de
	ld a, [hli]
	ld h, [hl]
	ld l, a
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jr z, .dayOK
	call ClearScreen
	jr .dayLoop
.dayChanged
	call ClockDrawWeekday
	jr .dayInput

.dayOK
; the response depends on the chosen hour: pick it before InitTime turns
; wStartHour into the offset
	ld a, [wClockSetBuffer + 1]
	ld hl, .NightResponseText
	cp MORN_HOUR
	jr c, .gotResponse
	ld hl, .MorningResponseText
	cp DAY_HOUR
	jr c, .gotResponse
	ld hl, .DayResponseText
	cp NITE_HOUR
	jr c, .gotResponse
	ld hl, .NightResponseText
.gotResponse
	push hl
	call InitTime
	xor a
	ld [wRTCBootStatus], a ; the clock is trustworthy again
	call ClearScreen
	pop hl
	call PrintText
	xor a
	ldh [hJoy7], a
	ldh [hJoy6], a
	call GBFadeOutToWhite
	jp ClearScreen

.WokeUpText:
	text "...Zzz... Hein?"
	line "Quoi? Tu m'as"
	cont "réveillé!"
	para "Tu peux regarder"
	line "l'horloge pour"
	cont "moi?"
	prompt

.WhatTimeText:
	text "Quelle heure"
	line "est-il?"
	done

.HourConfirmText:
	text "Il est @"
	text_decimal wClockSetBuffer + 1, 1, 2
	text " h,"
	line "c'est bien ça?"
	done

.WhatMinutesText:
	text "Et combien de"
	line "minutes?"
	done

.MinuteConfirmText:
	text "Ah, @"
	text_decimal wClockSetBuffer + 2, 1, 2
	text " min?"
	line "C'est bien ça?"
	done

.WhatDayText:
	text "Et quel jour"
	line "sommes-nous?"
	done

; "Nous sommes bien JEUDI?" for each weekday, as wCurDay % 7 (0 = Sunday)
.DayConfirmTexts:
	dw .SundayText, .MondayText, .TuesdayText, .WednesdayText
	dw .ThursdayText, .FridayText, .SaturdayText
.SundayText:    text "Nous sommes bien"
	line "DIMANCHE?"
	done
.MondayText:    text "Nous sommes bien"
	line "LUNDI?"
	done
.TuesdayText:   text "Nous sommes bien"
	line "MARDI?"
	done
.WednesdayText: text "Nous sommes bien"
	line "MERCREDI?"
	done
.ThursdayText:  text "Nous sommes bien"
	line "JEUDI?"
	done
.FridayText:    text "Nous sommes bien"
	line "VENDREDI?"
	done
.SaturdayText:  text "Nous sommes bien"
	line "SAMEDI?"
	done

.MorningResponseText:
	text "Quoi, déjà le"
	line "matin? J'ai trop"
	cont "dormi!"
	prompt

.DayResponseText:
	text "Mince! J'ai dormi"
	line "presque toute la"
	cont "journée!"
	prompt

.NightResponseText:
	text "Il fait si noir..."
	line "Je me rendors!"
	prompt

; The screen, fonts and palette of a fresh text screen, the up arrow tile, and the
; D-pad auto-repeat (hJoy7 = 1: held buttons repeat 12 times a second).
ClockSetScreenSetup:
	call GBPalNormal
	call ClearScreen
	call RunDefaultPaletteCommand
	call LoadFontTilePatterns
	call LoadTextBoxTilePatterns
	ld de, TimeSetUpArrowGFX
	ld hl, vChars2 tile TIMESET_UP_ARROW_TILE
	lb bc, BANK(TimeSetUpArrowGFX), 1
	call CopyVideoDataDouble
	ld a, 1
	ldh [hJoy7], a
	ldh [hJoy6], a
	ld c, 10
	jp DelayFrames

; Waits for an input on the value at hl (b values, 0 to b - 1, wrapping).
; Returns a = 1: UP / DOWN changed it, a = 2: A pressed.
ClockSetInput:
	push hl
	push bc ; (the joypad code does not keep them)
	call DelayFrame
	call JoypadLowSensitivity
	pop bc
	pop hl
	ldh a, [hJoy5]
	bit B_PAD_A, a
	jr nz, .confirm
	bit B_PAD_UP, a
	jr nz, .up
	bit B_PAD_DOWN, a
	jr z, ClockSetInput
	ld a, [hl]
	and a
	jr nz, .decrease
	ld a, b
.decrease
	dec a
	jr .store
.up
	ld a, [hl]
	inc a
	cp b
	jr c, .store
	xor a
.store
	ld [hl], a
	ld a, 1
	ret
.confirm
	ld a, 2
	ret

; The box of the value being chosen (columns 3-16, centered on the screen), with the
; arrows on its borders above and below the value (hl = the arrow's column on the top border).
ClockDrawBox:
	push hl
	hlcoord 3, 6
	lb bc, 1, 12
	call TextBoxBorder
	pop hl
	ld [hl], TIMESET_UP_ARROW_TILE
	ld bc, 2 * SCREEN_WIDTH
	add hl, bc
	ld [hl], '▼'
	ret

ClockDrawHour:
	hlcoord 11, 6
	call ClockDrawBox
; "MATIN 07 h": the period of the day (right-aligned), then the 24-hour clock
	ld a, [wClockSetBuffer + 1]
	ld de, .nightString
	cp MORN_HOUR
	jr c, .gotPeriod
	ld de, .morningString
	cp DAY_HOUR
	jr c, .gotPeriod
	ld de, .dayString
	cp NITE_HOUR
	jr c, .gotPeriod
	ld de, .nightString
.gotPeriod
	hlcoord 5, 7
	call PlaceString
	hlcoord 11, 7
	ld de, wClockSetBuffer + 1
	lb bc, 1 | LEADING_ZEROES, 2
	call PrintNumber
	hlcoord 14, 7
	ld de, .hourString
	jp PlaceString

.nightString:   db " NUIT@"
.morningString: db "MATIN@"
.dayString:     db " JOUR@"
.hourString:    db "h@"

ClockDrawMinute:
	hlcoord 7, 6
	call ClockDrawBox
	hlcoord 7, 7
	ld de, wClockSetBuffer + 2
	lb bc, 1 | LEADING_ZEROES, 2
	call PrintNumber
	hlcoord 10, 7
	ld de, .minString
	jp PlaceString

.minString: db "min@"

ClockDrawWeekday:
	hlcoord 9, 6
	call ClockDrawBox
	ld a, [wClockSetBuffer]
	ld hl, WeekdayNames
	ld bc, WEEKDAY_NAME_LENGTH
	call AddNTimes
	ld d, h
	ld e, l
	hlcoord 6, 7
	jp PlaceString

; Weekday names, indexed like wCurDay % 7 (0 = Sunday), fixed length, '@' padded
DEF WEEKDAY_NAME_LENGTH EQU 9
WeekdayNames:
	table_width WEEKDAY_NAME_LENGTH
	db "DIMANCHE@"
	db "LUNDI@@@@"
	db "MARDI@@@@"
	db "MERCREDI@"
	db "JEUDI@@@@"
	db "VENDREDI@"
	db "SAMEDI@@@"
	assert_table_length 7

GetWeekdayName::
; copy the name of weekday a (0 = Sunday) to de, WEEKDAY_NAME_LENGTH bytes ('@' ended,
; so PlaceString and text_ram can print it). callfar-able (B5.11: trainer card).
	push de
	ld hl, WeekdayNames
	ld bc, WEEKDAY_NAME_LENGTH
	call AddNTimes
	pop de
	ld bc, WEEKDAY_NAME_LENGTH
	jp CopyData

TimeSetUpArrowGFX:
	INCBIN "gfx/town_map/up_arrow.1bpp"

; CONTINUE, once the game is chosen: ask the time for a save without a clock (made
; before B5.6, wRTCFlags = 0) or when the RTC was lost since (battery).
ContinueClockCheck::
	ld a, [wRTCFlags]
	bit BIT_RTC_CLOCK_SET, a
	jr z, ClockSetAndSave
	ld a, [wRTCBootStatus]
	bit BIT_RTC_LOST, a
	ret z
	; fall through

; Asks the time, then rewrites the save file so the answer is asked once, not once
; per session: the save is exactly what was loaded, plus the clock.
ClockSetAndSave:
	call InitClock
	farjp SaveGameData

; Title screen, Down + Select + B: set the clock of the saved game again.
; Nothing happens without a (valid) save.
ResetClockCombo::
	ld a, 1 ; wSaveFileStatus: no file (the main menu does the same)
	ld [wSaveFileStatus], a
	callfar InitOptions ; text speed and so on, until the save's own options load
	callfar CheckForPlayerNameInSRAM
	ret nc
	predef TryLoadSaveFile
	ld a, [wSaveFileStatus]
	cp 2
	ret nz
	jr ClockSetAndSave
