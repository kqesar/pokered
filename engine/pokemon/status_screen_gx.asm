; GX: page 1 of the status screen waits for A or B like WaitForTextScrollButtonPress
; did; SELECT shows a panel with the DVs and stat exp over the boxes below the
; picture, SELECT again brings the boxes back. See docs/status-screen.md.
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
	ret

.toggle
	ld a, c
	xor 1
	push af
	jr z, .closePanel
	call StatusScreenDVPanel
	jr .toggled
.closePanel
	hlcoord 10, 8
	lb bc, 10, 10
	call ClearScreenArea ; the panel's right half (the stats box clears its own)
	ld a, [wMonHIndex]
	ld [wCurSpecies], a
	callfar StatusScreenBottomBoxes
.toggled
	pop af
	ld c, a
	jr .loop

; rows: HP, ATK, DEF, SPE, SPC; DV (0-15) then stat exp (0-65535)
StatusScreenDVPanel:
	hlcoord 0, 8
	lb bc, 8, 18
	call TextBoxBorder
	hlcoord 6, 9
	ld de, .HeaderText
	call PlaceString
	ldh a, [hUILayoutFlags]
	push af
	set BIT_SINGLE_SPACED_LINES, a
	ldh [hUILayoutFlags], a
	hlcoord 1, 11
	ld de, .StatNamesText
	call PlaceString
	pop af
	ldh [hUILayoutFlags], a
; the five DVs in wBuffer: HP is made of the lowest bit of the four others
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
	hlcoord 6, 11
	ld de, wBuffer
	lb bc, 1, 2
	call .printColumn
	hlcoord 13, 11
	ld de, wLoadedMonHPExp
	lb bc, 2, 5
; prints NUM_STATS numbers of b bytes from de, one per row
.printColumn
	ld a, NUM_STATS
.printLoop
	push af
	push de ; (PrintNumber returns de - 1 for a 1-byte number)
	push hl
	call PrintNumber
	pop hl
	pop de
	push bc
	ld bc, SCREEN_WIDTH
	add hl, bc
	pop bc
	ld a, b
.nextNumber
	inc de
	dec a
	jr nz, .nextNumber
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
	db "DV  STAT EXP@"

.StatNamesText:
	db   "HP"
	next "ATK"
	next "DEF"
	next "SPE"
	next "SPC@"
