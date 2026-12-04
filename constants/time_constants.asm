; GX day / night clock (engine/rtc, docs/day-night.md), values as in pokecrystal

; hours at which the period changes: 0400-0959 morning, 1000-1759 day, 1800-0359 night
DEF MORN_HOUR EQU 4
DEF DAY_HOUR  EQU 10
DEF NITE_HOUR EQU 18
DEF MAX_HOUR  EQU 24
DEF NOON_HOUR EQU 12
DEF DAISY_GROOMING_HOUR EQU 15 ; Daisy grooms from 15:00 to 15:59

; wTimeOfDay: the period number, and the same as a bit mask (wild tables, evolutions)
	const_def
	const MORN_F     ; 0
	const DAY_F      ; 1
	const NITE_F     ; 2
	const DARKNESS_F ; 3 (palettes only, unused for now)

DEF MORN     EQU 1 << MORN_F
DEF DAY      EQU 1 << DAY_F
DEF NITE     EQU 1 << NITE_F
DEF DARKNESS EQU 1 << DARKNESS_F

; the MBC3 day counter wraps every 140 days (20 weeks): the weekday never shifts
DEF RTC_DAY_CYCLE EQU 140

; wCurDay % 7
	const_def
	const SUNDAY
	const MONDAY
	const TUESDAY
	const WEDNESDAY
	const THURSDAY
	const FRIDAY
	const SATURDAY

; wRTCFlags (saved)
	const_def
	const BIT_RTC_CLOCK_SET ; the player has set the clock (0 in an older save)

; wRTCBootStatus (not saved)
	const_def
	const BIT_RTC_LOST ; at boot the RTC was halted or had overflowed

; the clock-set screens edit the chosen weekday (0 = Sunday), hour, minute and second in
; wStartDay..wStartSecond themselves (saved bytes, never overlaid by another screen's
; buffer, unlike wStringBuffer's union); InitTime then replaces them, in place, by
; the offsets from the RTC
DEF wClockSetBuffer EQUS "wStartDay"

; W2_EzFlags (WRAM bank 2, $dfff, not saved, kept across a soft reset): the Goomba Color GBA emulator
; (docs/ezflash-goomba.md)
	const_def
	const BIT_EZ_GOOMBA     ; InitGbcMode saw Goomba's entry registers: single speed
	const BIT_EZ_SOFT_CLOCK ; the RTC is frozen (checked at boot): the clock is the play time
	const BIT_EZ_CHECKED    ; the freeze check has been made (a soft reset does not wait again)
