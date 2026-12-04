; GX: page 1 of the status screen waits for A or B like WaitForTextScrollButtonPress
; did; SELECT shows a panel with the DVs over the boxes below the picture,
; SELECT again brings the boxes back. See docs/status-screen.md.
StatusScreenWaitForButton:
	ld c, 0 ; 0: boxes, 1: DV panel
.loop
	push bc
	call JoypadLowSensitivity
	pop bc
	ldh a, [hJoyPressed] ; SELECT: new presses only (no auto-repeat)
	bit B_PAD_SELECT, a
	jr nz, .toggle
	ldh a, [hJoy5]
	and PAD_A | PAD_B
	jr z, .loop
	callfar StatusScreenNatureColorsOff ; page 2 prints its moves where the labels are
	ret

.toggle
	ld a, c
	xor 1
	push af
	jr z, .closePanel
	callfar StatusScreenNatureColorsOff ; the panel covers the coloured labels
	call StatusScreenDVPanel
	jr .toggled
.closePanel
	hlcoord 10, 8
	lb bc, 10, 10
	call ClearScreenArea ; the panel's right half (the stats box clears its own)
	ld a, [wMonHIndex] ; species-lo ok (idem)
	ld [wCurSpecies], a ; species-lo ok (idem)
	callfar StatusScreenBottomBoxes ; (wCurSpecies: PrintMonType reads the header, which is loaded)
	callfar StatusScreenNatureColorsOn
.toggled
	pop af
	ld c, a
	jr .loop

; The DV / EV panel (B7.5): a header and the six stats with their DV (0-15, one Special DV for
; A.SP and D.SP) and EV (0-252), then the EV total (up to 1512 for a migrated Pokémon).
; wBuffer: 0-5 the DVs, 6-7 the EV total (big-endian), 8-13 the EVs.
StatusScreenDVPanel:
	hlcoord 0, 8
	lb bc, 8, 18
	call TextBoxBorder
	hlcoord 10, 9
	ld de, .HeaderText
	call PlaceString
	ldh a, [hUILayoutFlags]
	push af
	set BIT_SINGLE_SPACED_LINES, a
	ldh [hUILayoutFlags], a
	hlcoord 4, 10
	ld de, .StatNamesText
	call PlaceString
	pop af
	ldh [hUILayoutFlags], a
; the six DVs in wBuffer: HP is made of the lowest bit of the four others
	ld a, [wLoadedMonDVs]
	ld b, a ; Attack, Defense
	ld a, [wLoadedMonDVs + 1]
	ld c, a ; Speed, Special
	ld d, 0
	ld a, b
	swap a
	rra
	rl d
	ld a, b
	rra
	rl d
	ld a, c
	swap a
	rra
	rl d
	ld a, c
	rra
	rl d
	ld hl, wBuffer
	ld a, d
	ld [hli], a
	ld a, b
	call .storeNibbles
	ld a, c
	call .storeNibbles
	dec hl
	ld a, [hli]
	ld [hl], a ; Sp. Def: the Special DV again
; the EVs and their total
	ld hl, wLoadedMonHPEV
	ld de, wBuffer + 8
	ld bc, NUM_EVS
	call CopyData ; bc = 0
	ld hl, wBuffer + 8
	ld d, NUM_EVS
.sum
	ld a, [hli]
	add c
	ld c, a
	ld a, b
	adc 0
	ld b, a
	dec d
	jr nz, .sum
	ld hl, wBuffer + 6
	ld a, b
	ld [hli], a
	ld [hl], c
	hlcoord 10, 10
	ld de, wBuffer
	lb bc, 1, 2
	call .printColumn
	hlcoord 13, 10
	ld de, wBuffer + 8
	lb bc, 1, 3
	call .printColumn
	hlcoord 12, 16
	ld de, wBuffer + 6
	lb bc, 2, 4
	jp PrintNumber

; six rows of a number each: hl = first cell, de = the values, b = bytes, c = digits
.printColumn
	ld a, NUM_EVS
.printLoop
	push af
	push de ; (PrintNumber returns de - 1 for a 1-byte number)
	push hl
	call PrintNumber
	pop hl
	pop de
	inc de
	push bc
	ld bc, SCREEN_WIDTH
	add hl, bc
	pop bc
	pop af
	dec a
	jr nz, .printLoop
	ret

; a = two DVs: high nibble at [hl], low nibble at [hl + 1]
.storeNibbles
	push af
	swap a
	and $f
	ld [hli], a
	pop af
	and $f
	ld [hli], a
	ret

.HeaderText:
	db "DV  EV@"

.StatNamesText:
	db   "PV"
	next "FOR"
	next "DEF"
	next "VIT"
	next "A.SP"
	next "D.SP"
	next "TOTAL@"

; a = the nature of wLoadedMon, or 0 (HARDI, neutral: no colours) if the byte is not one: the
; marker bit clear, or bits 0-4 above the 25 natures (a struct can still hold such a byte: a cable
; trade before B7.6, raw bytes). Bits 5-6 are ignored, as NatureEffectOnStat does: the screen shows
; the nature the stats use. Never indexes past the 25-entry tables.
GetLoadedMonNature:
	ld a, [wLoadedMonNature]
	bit BIT_NATURE_V4, a
	jr z, .invalid
	and NATURE_MASK
	cp NUM_NATURES
	ret c
.invalid
	xor a
	ret

; Page 1, last row of the stats box: the nature, in the capitals without accents of the other
; labels (NatureNames, 8 tiles each, "@" padded).
StatusScreenPrintNature::
	call GetLoadedMonNature
	ASSERT NATURE_NAME_LENGTH == 8
	ld l, a
	ld h, 0
	add hl, hl
	add hl, hl
	add hl, hl
	ld de, NatureNames
	add hl, de
	ld de, wStringBuffer
	ld bc, NATURE_NAME_LENGTH
	ld a, BANK(NatureNames)
	call FarCopyData
	hlcoord 1, 16
	ld de, wStringBuffer
	jp PlaceString

; The colours of the stat labels of the nature (CGB, palette map of the status screen). The stats
; rows are the same in both rule sets: Attack on row 10, Defense, Speed, Sp. Atk (the Special
; stat of the GEN 1 rules), Sp. Def on row 14; the label tiles are columns 1-4.
; Off: every label on the palette of the page (the panel and page 2 print over them).
; On: the raised stat's label in BG_PAL_NATURE_UP, the lowered one's in BG_PAL_NATURE_DOWN;
; nothing for a neutral nature, an egg, nor for Sp. Def under the GEN 1 rules (not shown).
StatusScreenNatureColorsOn::
	ld c, 1
	jr StatusScreenNatureColors

StatusScreenNatureColorsOff::
	ld c, 0
StatusScreenNatureColors:
	ld a, [wCurPartySpecies] ; species-lo ok (EGG test)
	cp EGG
	ret z
	ld e, 0
.resetLoop
	ld d, 1
	push bc
	push de
	call .paintLabel
	pop de
	pop bc
	inc e
	ld a, e
	cp NUM_NATURE_STATS
	jr c, .resetLoop
	ld a, c
	and a
	ret z
	call .loadPalettes
	call GetLoadedMonNature
	ld e, a
	ld d, 0
	ld hl, NatureStatEffects
	add hl, de
	ld a, BANK(NatureStatEffects)
	call GetFarByte ; (raised << 4) | lowered
	ld b, a
	and $f
	ld e, a ; lowered
	ld a, b
	swap a
	and $f
	ld d, a ; raised
	cp e
	ret z ; neutral
	ld c, NUM_NATURE_STATS ; the stats shown
	ld a, [wOptions2]
	bit BIT_GEN1_BATTLE_RULES, a
	jr z, .stats
	dec c ; no Sp. Def
.stats
	ld a, d
	cp c
	jr nc, .noRaised
	push bc
	push de
	ld e, d
	ld d, BG_PAL_NATURE_UP
	call .paintLabel
	pop de
	pop bc
.noRaised
	ld a, e
	cp c
	ret nc
	ld d, BG_PAL_NATURE_DOWN
	; e = the lowered stat

; e = stat (0-4, the row is 10 + e), d = palette: the four label tiles of its row, columns 1-4
.paintLabel
	ld hl, W2_TilesetPaletteMap + 10 * SCREEN_WIDTH + 1
	ld a, e
	ld bc, SCREEN_WIDTH
	jr .rowTest
.rowLoop
	add hl, bc
	dec a
.rowTest
	and a
	jr nz, .rowLoop
	ldh a, [rWBK]
	ld b, a
	ld a, 2 ; no stack until the bank is back
	ldh [rWBK], a
	ld a, d
	ld [hli], a
	ld [hli], a
	ld [hli], a
	ld [hl], a
	ld a, 3
	ld [W2_StaticPaletteMapChanged], a
	ld a, b
	ldh [rWBK], a
	ret

; BG_PAL_NATURE_UP / DOWN: the palette of the page (1) with its text colour (3) replaced
.loadPalettes
	ldh a, [rWBK]
	ld b, a
	ld a, 2 ; no stack until the bank is back
	ldh [rWBK], a
	ld hl, W2_BgPaletteData + 1 * PAL_SIZE
	ld de, W2_BgPaletteData + BG_PAL_NATURE_UP * PAL_SIZE
	ld c, PAL_SIZE
.copyUp
	ld a, [hli]
	ld [de], a
	inc de
	dec c
	jr nz, .copyUp
	ld hl, W2_BgPaletteData + 1 * PAL_SIZE
	ld c, PAL_SIZE
.copyDown
	ld a, [hli]
	ld [de], a
	inc de
	dec c
	jr nz, .copyDown
	ld hl, W2_BgPaletteData + BG_PAL_NATURE_UP * PAL_SIZE + 3 * COLOR_SIZE
	ld a, LOW(NATURE_UP_COLOR)
	ld [hli], a
	ld a, HIGH(NATURE_UP_COLOR)
	ld [hl], a
	ld hl, W2_BgPaletteData + BG_PAL_NATURE_DOWN * PAL_SIZE + 3 * COLOR_SIZE
	ld a, LOW(NATURE_DOWN_COLOR)
	ld [hli], a
	ld a, HIGH(NATURE_DOWN_COLOR)
	ld [hl], a
	ld a, 1
	ld [W2_ForceBGPUpdate], a
	ld a, b
	ldh [rWBK], a
	ret
