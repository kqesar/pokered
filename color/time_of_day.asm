; Time-of-day colours (GX, batch 5, B5.7), see docs/day-night.md "Colors".
;
; Outdoor maps are tinted at morning and at night by a computed filter, not by hand-drawn
; palettes. The palette data (W2_BgPaletteData, W2_SprPaletteData) is never modified:
; SetColor, which builds the buffers the hardware gets, runs each colour through three
; 32-byte tables (one per channel) while W2_TintOn is set. A change of the time of day
; only rebuilds the tables and asks for a refresh, so the 60 fps overworld pays nothing.
;
;   new = (old * k >> 5) + o      per channel, 5-bit values, one (k, o) pair each
;
; BG palette 7 (text) is skipped by SetColor; every OBJ palette is tinted (the follower's
; is palette 6). Indoor maps, caves and every non-overworld screen keep the day colours:
; _RunPaletteCommand clears W2_TintOn for any command but SET_PAL_OVERWORLD.

; one filter per period: kR, oR, kG, oG, kB, oB
MACRO tint_filter
	DEF TINT_{d:\1}_0 = \2
	DEF TINT_{d:\1}_1 = \3
	DEF TINT_{d:\1}_2 = \4
	DEF TINT_{d:\1}_3 = \5
	DEF TINT_{d:\1}_4 = \6
	DEF TINT_{d:\1}_5 = \7
	db \2, \3, \4, \5, \6, \7
ENDM

; index = wTimeOfDay (MORN_F, DAY_F, NITE_F)
TintFilters:
; morning: a little warm, the blue lifted out
	tint_filter MORN_F, 32, 0, 31, 0, 27, 0
; day: unchanged
	tint_filter DAY_F,  32, 0, 32, 0, 32, 0
; night: red and green halved, blue kept and lifted (pokecrystal's night palettes:
; white 27,31,27 -> 15,14,24; grey 21 -> 11,11,19; dark grey 13 -> 7,7,12)
	tint_filter NITE_F, 17, 0, 16, 0, 21, 5

DEF TINT_FADE_STEPS EQU 7 ; between two periods; the 8th step is the new filter itself

; Fade rows: for each (from, to) pair, the filters at 1/8 .. 7/8 of the way, 6 bytes each
TintFadeRows:
	FOR src, 3
	FOR dst, 3
		dw TintFade_{d:src}_{d:dst}
	ENDR
	ENDR

	FOR src, 3
	FOR dst, 3
TintFade_{d:src}_{d:dst}:
		FOR step, 1, TINT_FADE_STEPS + 1
		FOR i, 6
			db (TINT_{d:src}_{d:i} * (8 - step) + TINT_{d:dst}_{d:i} * step) / 8
		ENDR
		ENDR
	ENDR
	ENDR


; de = 6 bytes in ROM (k, o of red, green, blue), wram bank 2 mapped by the caller:
; fills W2_TintTables with ((v * k) >> 5) + o for v = 0-31
BuildTintTables:
	ld hl, W2_TintTables
	ld a, 3
.channel
	push af
	ld a, [de]
	inc de
	ld c, a ; k
	ld a, [de]
	inc de
	ld b, a ; o
	push de
	ld de, 0 ; v * k
.fill
	ld a, d
	add a
	add a
	add a
	ld [hl], a ; high byte of (v * k) >> 5
	ld a, e
	rlca
	rlca
	rlca
	and 7 ; low byte >> 5
	add b
	add [hl]
	ld [hli], a
	ld a, e
	add c
	ld e, a
	jr nc, .noCarry
	inc d
.noCarry
	ld a, l
	and $1f
	jr nz, .fill
	pop de
	pop af
	dec a
	jr nz, .channel
	ret

; hl = filter (6 bytes in ROM), c = 1 to tint (W2_TintOn), 0 for no tint.
; Callers ask for the refresh themselves (ForceTintRefresh).
ApplyTintParams:
	ldh a, [rWBK]
	ld b, a
	ld a, 2
	ldh [rWBK], a
	push bc ; pushed and popped with bank 2 mapped
	ld d, h
	ld e, l
	call BuildTintTables
	pop bc
	ld a, c
	ld [W2_TintOn], a
	ld a, b
	ldh [rWBK], a
	ret

; a = period: its filter, unless it is the day (no tint at all)
ApplyPeriodTint:
	ld c, a
	add a
	add c
	add a ; period * 6
	ld e, a
	ld d, 0
	ld hl, TintFilters
	add hl, de
	ld a, c
	cp DAY_F
	ld c, 0
	jr z, ApplyTintParams
	inc c
	jr ApplyTintParams

ForceTintRefresh:
	ldh a, [rWBK]
	ld b, a
	ld a, 2
	ldh [rWBK], a
	ld a, 1
	ld [W2_ForceBGPUpdate], a
	ld [W2_ForceOBPUpdate], a
	ld a, b
	ldh [rWBK], a
	ret

; z = a map that follows the time of day: the town / route tileset, Viridian Forest and
; the Indigo Plateau (Route 23). Houses, shops, gyms, caves... stay at day colours.
IsTintedMap:
	ld a, [wCurMapTileset]
	and a ; OVERWORLD
	ret z
	cp FOREST
	ret z
	cp PLATEAU
	ret

; SetPal_Overworld, before it loads the map's palettes: the tint of this map, at once.
SetOverworldTint::
	xor a
	ldh [rWBK], a
	farcall UpdateTime ; a fresh wTimeOfDay (a save's, or a battle's, may be hours old)
	ld a, [wTimeOfDay]
	ld [wCurTimeOfDay], a
	ld d, a
	call IsTintedMap
	ld a, d
	jr z, ApplyPeriodTint
	ldh a, [rWBK]
	ld b, a
	ld a, 2
	ldh [rWBK], a
	xor a
	ld [W2_TintOn], a
	ld a, b
	ldh [rWBK], a
	ret

; OverworldLoopDelay: the clock, then the fade when the period changed under the player's
; feet. It waits for a still moment (between two steps) and for a map that is tinted;
; elsewhere the new period is simply noted (SetPal_Overworld applies it on the next map).
UpdateTimeAndPals::
	farcall UpdateTime
	ld a, [wTimeOfDay]
	ld b, a
	ld a, [wCurTimeOfDay]
	cp b
	ret z
	call IsTintedMap
	jr z, .outside
	ld a, b
	ld [wCurTimeOfDay], a
	ret
.outside
	ld a, [wWalkCounter]
	and a
	ret nz
	ld a, [wCurTimeOfDay]
	ld c, a
	add a
	add c ; from * 3
	add b ; + to
	add a
	ld e, a
	ld d, 0
	ld hl, TintFadeRows
	add hl, de
	ld a, [hli]
	ld h, [hl]
	ld l, a
	ld b, TINT_FADE_STEPS
.step
	push bc
	push hl
	ld c, 1
	call ApplyTintParams
	call ForceTintRefresh
	ld c, 4
	call DelayFrames
	farcall UpdateTime ; the loop is blocked for 32 frames: keep the clock fresh meanwhile
	pop hl
	ld de, 6
	add hl, de
	pop bc
	dec b
	jr nz, .step
	ld a, [wTimeOfDay]
	ld [wCurTimeOfDay], a
	call ApplyPeriodTint
	jp ForceTintRefresh

; de = colour at [de] (2 bytes, RGB555), hl = where its tint goes (2 bytes)
TintColor:
	push bc
	ld a, [de]
	inc de
	ld c, a ; GGGRRRRR
	ld a, [de]
	ld b, a ; 0BBBBBGG
	ld d, HIGH(W2_TintTables)
	ld a, c
	and $1f
	ld e, a ; + $00: red table
	ld a, [de]
	ld [hl], a ; red, in the low byte
	ld a, c
	rlca
	rlca
	rlca
	and 7 ; green, low 3 bits
	ld c, a
	ld a, b
	and 3
	rlca
	rlca
	rlca ; green, high 2 bits
	or c
	add LOW(W2_TintTables + $20)
	ld e, a
	ld a, [de]
	ld c, a ; tinted green
	and 7
	swap a
	add a ; low 3 bits of green: bits 7-5 of the low byte
	or [hl]
	ld [hli], a
	ld a, b
	srl a
	srl a
	and $1f ; blue
	add LOW(W2_TintTables + $40)
	ld e, a
	ld a, [de]
	add a
	add a ; blue in bits 6-2
	ld e, a
	ld a, c
	srl a
	srl a
	srl a ; high 2 bits of green
	or e
	ld [hli], a
	pop bc
	ret
