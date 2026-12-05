; Time-of-day colours (GX, batch 5, B5.7; Crystal's own colours from 10.6b), see docs/day-night.md "Colors".
;
; Outdoor maps change at morning and at night. Two mechanisms share this file:
;
; * GBC colour style (the default): Crystal's own palette rows, picked by period (color/data/
;   period_palettes.asm for the map, roofpalettes.asm for the town's roof, SpritePalettesNite
;   for the objects). The map loader writes them as the palette data (ApplyPeriodRows,
;   LoadTownPalette, LoadOverworldSpritePalettes), so nothing runs per frame, and a fade blends
;   the data of the two periods (BlendPalettes).
; * RED and YELLOW colour styles, and the follower's object palette 6 in every style (Crystal
;   has no colours for them): a computed filter. The palette data is never modified:
;   SetColor, which builds the buffers the hardware gets, runs each colour through three
;   32-byte tables (one per channel) while W2_TintOn is set, for the palettes that
;   W2_TintPalMask names. A change of the time of day only rebuilds the tables and asks for a
;   refresh, so the 60 fps overworld pays nothing.
;
;   new = (old * k >> 5) + o      per channel, 5-bit values, one (k, o) pair each
;
; BG palette 7 (text) is never tinted. Indoor maps, caves and every non-overworld screen keep
; the day colours: _RunPaletteCommand clears W2_TintOn and W2_PeriodRows for any command but
; SET_PAL_OVERWORLD.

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
		FOR fade_step, 1, TINT_FADE_STEPS + 1
		FOR i, 6
			db (TINT_{d:src}_{d:i} * (8 - fade_step) + TINT_{d:dst}_{d:i} * fade_step) / 8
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
	cp FIRST_JOHTO_TILESET
	jr c, .gx
	ld a, 2 ; GX 12.6: a Johto map follows the clock when its palette mode is PALETTE_AUTO (Crystal's rule, W2_T1MapAttr bits 4-6)
	ldh [rWBK], a
	ld a, [W2_T1MapAttr]
	and %01110000
	ld a, 0 ; (no flags)
	ldh [rWBK], a
	ret ; z = automatic
.gx
	and a ; OVERWORLD
	ret z
	cp FOREST
	ret z
	cp PLATEAU
	ret

; z = the GBC colour style (Crystal's colours), nz = RED or YELLOW. Wram bank 1 mapped; clobbers a.
IsGbcStyle:
	ld a, [wOptions2]
	and PALETTE_STYLE_MASK
	ret z
	cp PALETTE_STYLE_MASK ; unused value: treated as GBC, like in SetPal_Overworld
	ret

; a = W2_PeriodRows whatever wram bank is mapped; keeps every other register
GetPeriodRows:
	push bc
	ldh a, [rWBK]
	ld b, a
	ld a, 2
	ldh [rWBK], a
	ld a, [W2_PeriodRows]
	ld c, a
	ld a, b
	ldh [rWBK], a
	ld a, c
	pop bc
	ret

; BG palettes 0-6 take Crystal's colours of the period (W2_PeriodRows says which table).
; Called by LoadTilesetPalette after it wrote the day's, with wram bank 2 mapped; the town's
; roof pair is written after it, by LoadTownPalette. Clobbers a, b, de, hl.
ApplyPeriodRows:
	ld a, [W2_PeriodRows]
	and a
	ret z
	dec a
	add a
	ld e, a
	ld d, 0
	ld hl, PeriodRowsTable
	add hl, de
	ld a, [hli]
	ld h, [hl]
	ld l, a
	ld de, W2_BgPaletteData
	ld b, 7 * 8
	jr CopyPaletteBytes

; hl = source, de = destination, b = count; wram bank 2 mapped. Clobbers a, b.
CopyPaletteBytes:
.copy
	ld a, [hli]
	ld [de], a
	inc de
	dec b
	jr nz, .copy
	ret

; a = period, wram bank 1 mapped. The state of this map at that period: the palette set the
; loaders use (W2_PeriodRows), the palettes the filter reaches (W2_TintPalMask), and the
; filter's tables and switch (W2_TintOn). The palette data itself is not touched.
SetPeriodState:
	ld d, a
	call IsTintedMap
	jr z, .tinted
	ld a, 2
	ldh [rWBK], a
	xor a
	ld [W2_TintOn], a
	ld [W2_PeriodRows], a
	ldh [rWBK], a
	ret
.tinted
	ld e, 0 ; palette set, 0 = the day's
	ld b, 0 ; 1 = RED or YELLOW: the filter reaches every palette but the text
	call IsGbcStyle
	jr z, .gbc
	inc b
	jr .gotRows
.gbc
	ld a, d
	cp DAY_F
	jr z, .gotRows
	ld e, 1 ; morning
	cp NITE_F
	jr nz, .notNight
	inc e ; night
.notNight
	ld a, [wCurMapTileset]
	cp FOREST
	jr nz, .gotRows
	inc e
	inc e ; Viridian Forest's tables
.gotRows
	ld a, [wFollowerTilesSpecies] ; wram0. A follower's palette is always filtered ; species-lo ok (a nonzero test: 0 is no follower)
	and a
	ld c, 0
	jr z, .noFollower
	inc c
.noFollower
	ld a, 2
	ldh [rWBK], a ; nothing is pushed until the bank is back
	ld a, e
	ld [W2_PeriodRows], a
	ld hl, W2_TintPalMask
	ld a, b
	ld e, 16
.fill
	ld [hli], a
	dec e
	jr nz, .fill
	and a
	jr z, .gbcMask
	xor a
	ld [W2_TintPalMask + 7], a
	jr .maskDone
.gbcMask
	ld hl, W2_TintPalMask + 8 + FOLLOWER_PALETTE ; GX 14s: palette 7 on a map with fruit trees
	ld a, [wFollowerFlags]
	bit BIT_FOLLOWER_PAL7, a
	jr z, .maskSix
	inc hl
.maskSix
	ld [hl], c
.maskDone
	xor a
	ldh [rWBK], a
	ld a, d
	jp ApplyPeriodTint

; SetPal_Overworld, before it loads the map's palettes: the state of this map now, at once.
SetOverworldTint::
	xor a
	ldh [rWBK], a
	farcall UpdateTime ; a fresh wTimeOfDay (a save's, or a battle's, may be hours old)
	ld a, [wTimeOfDay]
	ld [wCurTimeOfDay], a
	jr SetPeriodState

; a = the period that the fade is going to, wram bank 1 mapped. Sets that period's state (see
; SetPeriodState) and, in the GBC colour style, prepares the blend: W2_FadeFrom = the
; palette data now on screen, W2_FadeTo = the data the loaders write for the new period.
; Clobbers all.
BeginPeriodFade:
	ld d, a
	call IsGbcStyle
	ld a, 1
	jr z, .gotStyle
	xor a
.gotStyle
	ld e, a
	ld a, 2
	ldh [rWBK], a
	ld a, e
	ld [W2_FadeBlend], a
	ld a, d
	ld [W2_FadeTarget], a
	xor a
	ldh [rWBK], a
	push de
	ld a, d
	call SetPeriodState
	pop de
	ld a, e
	and a
	ret z
	ld a, 2
	ldh [rWBK], a
	ld hl, W2_BgPaletteData
	ld de, W2_FadeFrom
	ld b, 128
	call CopyPaletteBytes
	xor a
	ldh [rWBK], a
	call LoadTilesetPalette ; BG palettes 0-7 and roofs of the new period, now in the data
	ld a, 2
	ldh [rWBK], a
	ld hl, W2_BgPaletteData
	ld de, W2_FadeTo
	ld b, 64
	call CopyPaletteBytes
	ld a, [W2_FadeTarget]
	ld hl, SpritePalettes
	cp NITE_F
	jr nz, .sprites
	ld hl, SpritePalettesNite
.sprites
	ld b, 64
	call CopyPaletteBytes
	xor a
	ldh [rWBK], a
	ld a, [wFollowerTilesSpecies] ; species-lo ok (idem)
	and a
	jr z, .done
	ld a, 2
	ldh [rWBK], a
	ld a, [wFollowerFlags] ; GX 14s: palette 7 on a map with fruit trees
	bit BIT_FOLLOWER_PAL7, a
	ld hl, W2_FadeFrom + 64 + FOLLOWER_PALETTE * 8
	ld de, W2_FadeTo + 64 + FOLLOWER_PALETTE * 8
	jr z, .copyFollower
	ld hl, W2_FadeFrom + 64 + (FOLLOWER_PALETTE + 1) * 8
	ld de, W2_FadeTo + 64 + (FOLLOWER_PALETTE + 1) * 8
.copyFollower
	ld b, 8
	call CopyPaletteBytes
.done
	xor a
	ldh [rWBK], a
	ret

; c = step (1-8). The palette data = the way from W2_FadeFrom to W2_FadeTo, step / 8 of it
; (GBC colour style only). Clobbers all.
BlendFadeStep:
	ld a, 2
	ldh [rWBK], a
	ld a, [W2_FadeBlend]
	and a
	jr z, .done
	ld a, c
	ld [W2_BlendStep], a
	call BlendPalettes
.done
	xor a
	ldh [rWBK], a
	ret

; hl = 3 bytes (R, G, B, 0-31 each) of the colour held in \1 (high byte) and \2 (low byte)
MACRO unpack_color
	ld a, \2
	and $1f
	ld [hli], a
	ld a, \2
	swap a
	and $0f
	srl a ; the low 3 bits of green
	ld [hl], a
	ld a, \1
	and 3
	add a
	add a
	add a
	or [hl]
	ld [hli], a
	ld a, \1
	srl a
	srl a
	ld [hli], a
ENDM

; The 128 bytes of palette data (BG, then objects) = W2_FadeFrom + (W2_FadeTo - W2_FadeFrom) *
; W2_BlendStep / 8, per colour and per 5-bit channel (the same integer average as the filter
; fade: (from * (8 - step) + to * step) / 8). Colours equal in both are copied. The three
; arrays share their low byte: l is the index. Wram bank 2 mapped; the only pushes are
; popped here, with bank 2 mapped.
BlendPalettes:
	ld l, 0
.color
	ld h, HIGH(W2_FadeFrom)
	ld a, [hli]
	ld e, a
	ld a, [hld]
	ld d, a ; de = colour before
	ld h, HIGH(W2_FadeTo)
	ld a, [hli]
	ld c, a
	ld a, [hld]
	ld b, a ; bc = colour after
	ld a, c
	cp e
	jr nz, .differ
	ld a, b
	cp d
	jp z, .store
.differ
	push hl
	ld hl, W2_BlendFrom
	unpack_color d, e
	ld hl, W2_BlendTo
	unpack_color b, c
	ld hl, W2_BlendFrom
	ld de, W2_BlendTo
	ld a, [W2_BlendStep]
	ld c, a
.channel
	ld a, [de]
	sub [hl]
	ld b, a ; after - before, modulo 256
	ld a, [hl]
	add a
	add a
	add a ; before * 8
	bit 0, c
	jr z, .no1
	add b
.no1
	sla b
	bit 1, c
	jr z, .no2
	add b
.no2
	sla b
	bit 2, c
	jr z, .no4
	add b
.no4
	sla b
	bit 3, c
	jr z, .no8
	add b
.no8
	srl a
	srl a
	srl a ; (before * 8 + (after - before) * step) / 8, 0-31
	ld [hli], a
	inc de
	ld a, l
	cp LOW(W2_BlendFrom + 3)
	jr nz, .channel
	ld hl, W2_BlendFrom
	ld a, [hli]
	ld c, a ; red
	ld a, [hli]
	rrca
	rrca
	rrca ; green: bits 7-5 = its low 3 bits, bits 1-0 = its high 2
	ld b, a
	and $e0
	or c
	ld e, a
	ld a, b
	and 3
	ld d, a
	ld a, [hl] ; blue
	add a
	add a
	or d
	ld d, a
	pop hl
.store
	ld h, HIGH(W2_BgPaletteData)
	ld a, e
	ld [hli], a
	ld a, d
	ld [hli], a
	ld a, l
	cp 128
	jp nz, .color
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
	push hl
	ld a, b
	call BeginPeriodFade
	pop hl
	ld b, TINT_FADE_STEPS
.step
	push bc
	push hl
	ld a, 8
	sub b
	ld c, a
	call BlendFadeStep
	pop hl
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
	ld c, 8
	call BlendFadeStep
	ld a, 2
	ldh [rWBK], a
	ld a, [W2_FadeTarget]
	ld b, a
	xor a
	ldh [rWBK], a
	ld a, b
	ld [wCurTimeOfDay], a
	call SetPeriodState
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
