
; Prepare stuff to be done during vblank
; This is called from the lcd interrupt, at line $70
GbcPrepareVBlank::
	ld a, 2
	ldh [rWBK], a
	call RefreshWindowPalettesPreVBlank
	call RefreshPalettesPreVBlank
	xor a
	ldh [rWBK], a
	ret

; Refresh palettes based on BGP and OBP registers
; Assumes wram bank 2 is loaded
RefreshPalettesPreVBlank:
	ld a, [W2_ForceBGPUpdate]
	or a
	jr nz, .updatebgp

	ldh a, [rBGP]
	ld b, a
	ld a, [W2_LastBGP]
	cp b
	jr z, .checkSprPalettes

.updatebgp:
	ld a, 1
	ld [W2_BgPaletteDataModified], a

	ld b, $00
	ld hl, W2_BgPaletteDataBuffer

	ldh a, [rBGP]
	and a
	jr nz, .bgpNotWhite
	call SetWhiteColor
	jr .checkSprPalettes
.bgpNotWhite
	cp $ff
	jr nz, .bgpNotBlack
	call SetBlackColor
	jr .checkSprPalettes
.bgpNotBlack

.doNextBgPal:
	ld e, 4

	ldh a, [rBGP]
	ld d, a

.doNextBgColor:
	ld a, d
	call SetColor
	srl d
	srl d

	dec e
	jr nz, .doNextBgColor
	inc b
	bit 3, b ; b >= 8?
	jr z, .doNextBgPal

.checkSprPalettes
	ld a, [W2_ForceOBPUpdate]
	or a
	jr nz, .updateobjp
	ldh a, [rOBP0]
	ld b, a
	ld a, [W2_LastOBP0]
	cp b
	jr nz, .updateobjp
	ldh a, [rOBP1]
	ld b, a
	ld a, [W2_LastOBP1]
	cp b
	jr z, .end

.updateobjp
	ld a, 1
	ld [W2_SprPaletteDataModified], a

	ld b, $08
	ld hl, W2_SprPaletteDataBuffer

	ldh a, [rOBP0]
	and a
	jr nz, .obpNotWhite
	call SetWhiteColor
	jr .end
.obpNotWhite
	cp $ff
	jr nz, .obpNotBlack
	call SetBlackColor
	jr .end
.obpNotBlack

.doNextSprPal
	ld e, 4

	ld a, [W2_UseOBP1]
	and a
	jr z, .obp0
	ld a, 11
	cp b
	jr nc, .obp0
.obp1
	ldh a, [rOBP1]
	ld d, a
	jr .doNextSprColor
.obp0
	ldh a, [rOBP0]
	ld d, a

.doNextSprColor
	ld a, d
	call SetColor
	srl d
	srl d
	dec e
	jr nz, .doNextSprColor

	inc b
	bit 4, b ; b >= 16?
	jr z, .doNextSprPal

.end
	ldh a, [rBGP]
	ld [W2_LastBGP], a
	ldh a, [rOBP0]
	ld [W2_LastOBP0], a
	ldh a, [rOBP1]
	ld [W2_LastOBP1], a
	xor a
	ld [W2_ForceBGPUpdate], a
	ld [W2_ForceOBPUpdate], a
	ret


; Draw window palettes; this is done before vblank so it can be efficiently DMA'd.
RefreshWindowPalettesPreVBlank:
	ldh a, [hAutoBGTransferEnabled]
	and a
	ret z

	ldh a, [rWBK]
	ld b, a
	ld a, $02
	ldh [rWBK], a
	push bc ; Push last wram bank

	; Check that vblank has updated the window from last frame (if not, let it catch up)
	ld hl, W2_UpdatedWindowPortion
	ld a, [hl]
	and a
	jp nz, .palettesDone
	ld [hl], 1

	ldh a, [hAutoBGTransferPortion]
	and a
	jr z, .firstThird
	dec a
	jr z, .secondThird
.thirdThird
	ld de, wTileMap + 6 * 20 * 2
	jr .startCopy
.firstThird:
	ld de, wTileMap
	jr .startCopy
.secondThird:
	ld de, wTileMap + 6 * 20

; de now points to map data in wram
.startCopy:

; BEGIN loading palettes

	ld hl, W2_ScreenPalettesBuffer

	ld b, 6

	ld a, [W2_TileBasedPalettes]
	and a
	jr nz, .tileBasedPalettes

.staticMapPalettes: ; Palettes are loaded from a 20x18 grid of palettes
	; If the window transfer destination changed, we'll need to rewrite everything
	ld a, [W2_LastAutoCopyDest]
	ld b, a
	ldh a, [hAutoBGTransferDest + 1]
	cp b
	jr z, .noDestChange
	ld [W2_LastAutoCopyDest], a
	ld a, 3
	ld [W2_StaticPaletteMapChanged], a
.noDestChange

	ld a, [W2_StaticPaletteMapChanged]
	and a
	jp z, .palettesDone

	ld [W2_StaticPaletteMapChanged_vbl], a ; Only this will signal vblank to refresh the window palettes

	dec a
	ld [W2_StaticPaletteMapChanged], a

	push hl
	ld h, d
	ld l, e
	ld de, W2_TilesetPaletteMap - wTileMap
	add hl, de
	ld d, h
	ld e, l ; de now points to the appropriate location in the palette grid @ W2_TilesetPaletteMap
	pop hl

	ld b, 6
.drawRow_Pal
	ld c, 20
.palLoop
	ld a, [de]
	inc de
	ld [hli], a
	dec c
	jr nz, .palLoop

	ld a, 32 - 20
	add l
	ld l, a
	jr nc, .noCarry
	inc h
.noCarry
	dec b
	jr nz, .drawRow_Pal

	jr .palettesDone

.tileBasedPalettes: ; Palettes are loaded based on the tile at that location
	ld a, [W2_T1Active]
	and a
	jp nz, .t1Palettes
	push hl
	ld h, d
	ld l, e
	pop de
.drawRow
	push bc
	ld b, W2_TilesetPaletteMap >> 8
REPT 20
	ld a, [hli]
	ld c, a
	ld a, [bc]
	ld [de], a
	inc e
ENDR

	ld a, 32 - 20
	add e
	ld e, a
	jr nc, .noCarry2
	inc d
.noCarry2
	pop bc
	dec b
	jr nz, .drawRow

.palettesDone:
	pop af
	ldh [rWBK], a
	ret

; Lot 10.5e T1 spike (docs/t1-spike.md): the third's map attributes from W2_T1AttrMap, then the text
; palette (7) over the cells whose tile is $60 or more. de = the third in wTileMap, hl = the buffer.
.t1Palettes
	push de
	push hl
	ld a, e
	sub LOW(wTileMap)
	ld c, a
	ld a, d
	sbc HIGH(wTileMap)
	ld b, a
	ld hl, W2_T1AttrMap
	add hl, bc
	pop de
	push de
	ld b, SCREEN_HEIGHT / 3
.t1AttrRow
REPT SCREEN_WIDTH
	ld a, [hli]
	ld [de], a
	inc e
ENDR
	ld a, 32 - SCREEN_WIDTH
	add e
	ld e, a
	dec b
	jr nz, .t1AttrRow
	pop hl
	pop de
	ld b, SCREEN_HEIGHT / 3
.t1TextRow
REPT SCREEN_WIDTH
	ld a, [de]
	inc de
	cp $60
	jr c, @ + 4
	ld [hl], 7
	inc l
ENDR
	ld a, 32 - SCREEN_WIDTH
	add l
	ld l, a
	dec b
	jp nz, .t1TextRow
	jp .palettesDone


; This is the last vblank-timing-sensitive thing that's called
GbcVBlankHook::
	ldh a, [hTileAnimations] ; GX 12.2: a Johto tileset has its own program of animated tiles
	cp TILEANIM_T1
	jr z, .t1Animation
	call UpdateMovingBgTiles ; Removed from caller to make space
	jr .animated
.t1Animation
	call JohtoT1AnimateStep
.animated

	; Use the hblank interrupt to get a head-start with vblank stuff
	ldh a, [rIE]
	or 2
	ldh [rIE], a
	ld a, $6e
	ldh [rLYC], a
	ldh a, [rSTAT]
	or $40
	ldh [rSTAT], a

	ld a, 2
	ldh [rWBK], a

	ld a, [W2_FlipWindowMap]
	and a
	jr z, .noFlip
	xor a
	ld [W2_FlipWindowMap], a
	ldh a, [rLCDC]
	xor LCDC_WIN_9C00
	ldh [rLCDC], a
.noFlip

	; Don't try to refresh palette if a row or column was drawn this frame.
	; This isn't really necessary, but it prevents a 1-frame artifact that occurs when
	; transitioning between screens, where all sprites are white.
	ld hl, W2_DrewRowOrColumn
	ld a, [hl]
	and a
	jr nz, .end

	call RefreshPalettesVBlank

.end
	xor a
	ld [W2_DrewRowOrColumn], a
	ldh [rWBK], a
	ret

; GX 12.2: one VBlank of the animated tiles of a Johto tileset. The program is in W2_T1Anim*: the frame of the cycle
; (hMovingBGTilesCounter1) picks the entry that runs now, if any: a 16-byte frame, picked by the timer, goes to its tile in
; VRAM bank 0 through JohtoT1CopyFrame (ROM0: the frames are in another bank). The timer ticks at its frame of the cycle.
; About 55 M-cycles when nothing is due. Leaves WRAM bank 1 mapped. Clobbers all.
JohtoT1AnimateStep:
	ld a, 2
	ldh [rWBK], a
	ld a, [W2_T1AnimCycle]
	and a
	jr z, .out
	ldh a, [hMovingBGTilesCounter1]
	ld b, a ; the frame of the cycle
	add LOW(W2_T1AnimSched)
	ld l, a
	ld h, HIGH(W2_T1AnimSched)
	ld a, [hl]
	and a
	jr z, .noEntry
	ld c, a
	ldh a, [rLY] ; a frame that already spent most of VBlank (a text box's rows) skips the tile: the next cycle redraws it,
	cp 152 ; every frame being the absolute one of the timer; 660 T-cycles must still fit in the last two lines
	jr nc, .noEntry
	ld a, c
	dec a
	ld e, a
	add a
	add e ; * 3
	add LOW(W2_T1AnimEntries)
	ld l, a
	ld a, [hli]
	ld d, a ; the tile number
	ld a, [hli]
	ld e, a
	ld h, [hl]
	ld l, a ; hl = the frames
	ld a, [W2_T1AnimTimer]
	and 7
	swap a ; * 16
	add l
	ld l, a
	jr nc, .noCarry
	inc h
.noCarry
	ld a, d ; de = vTileset + number * 16
	swap a
	ld e, a
	and $0f
	or HIGH(vTileset)
	ld d, a
	ld a, e
	and $f0
	ld e, a
	call JohtoT1CopyFrame
.noEntry
	ld a, [W2_T1AnimTick]
	cp b
	jr nz, .noTick
	ld hl, W2_T1AnimTimer
	ld a, [hl]
	inc a
	and 7
	ld [hl], a
.noTick
	ld a, [W2_T1AnimCycle]
	ld c, a
	ld a, b
	inc a
	cp c
	jr c, .store
	xor a
.store
	ldh [hMovingBGTilesCounter1], a
.out
	xor a
	ldh [rWBK], a
	ret

; If necessary, copy palettes which were generated in the pre-vblank routines.
; It takes ~1024 cycles (1.1 scanlines) to write 8 palettes.
; So for each operation, it checks that it's not further than line $97. It'll have lines
; $98 and $00 to work with.
RefreshPalettesVBlank:

.checkBgPalettes
	ld a, [W2_BgPaletteDataModified]
	and a
	jr z, .checkSpritePalettes

	; Check there's enough time in vblank
	call .checkScanline
	jr nc, .end

	ld a, $80
	ldh [rBGPI], a
	ld c, rBGPD & $ff
	ld hl, W2_BgPaletteDataBuffer
	call .load8

	xor a
	ld [W2_BgPaletteDataModified], a

.checkSpritePalettes
	ld a, [W2_SprPaletteDataModified]
	and a
	jr z, .end

	; Check there's enough time in vblank
	call .checkScanline
	jr nc, .end

	ld a, $80
	ldh [rOBPI], a
	ld c, rOBPD & $ff
	ld hl, W2_SprPaletteDataBuffer
	call .load8

	xor a
	ld [W2_SprPaletteDataModified], a

.end
	ret

; Loads 8 palettes. Parameters:
; c = data register (ie. rBGPD)
; hl = source
.load8:
rept 64
	ld a, [hli]
	ld [$ff00+c], a
endr
	ret

; Sets carry flag if there's enough time to load another 8 palettes
.checkScanline
	ldh a, [rLY]
	cp $97
	ret nc
	cp $90
	ccf
	ret

; Sets a palette color from palette #b to the index of last 2 bits of a.
; hl points to a buffer to store the palettes at.
; Used in pre-vblank routines.
SetColor:
	push de
	and 3
	add a
	ld d, a
	ld a, b
	add a
	add a
	add a
	add d
	ld d, W2_BgPaletteData >> 8
	ld e, a ; de points to W2_BgPaletteData (or SprPaletteData)

; GX: time-of-day colours (color/time_of_day.asm): only the palettes that W2_TintPalMask names
; run through the tint tables (never the text palette, BG 7).
	ld a, [W2_TintOn]
	and a
	jr z, .plain
	push de
	ld d, HIGH(W2_TintPalMask)
	ld a, b
	add LOW(W2_TintPalMask)
	ld e, a
	ld a, [de]
	pop de
	and a
	jr z, .plain
	call TintColor
	pop de
	ret
.plain
	ld a, [de]
	inc de
	ld [hli], a
	ld a, [de]
	ld [hli], a

	pop de
	ret

SetBlackColor:
	xor a
	ld c, 8 * 8
.loop
	ld [hli], a
	dec c
	jr nz, .loop
	ret

SetWhiteColor:
	ld a, $ff
	ld c, 8 * 8
.loop
	ld [hli], a
	dec c
	jr nz, .loop
	ret
