; GX 12.5 (docs/johto-town-map.md, "Trainer card"), debug ROM only until Lot 14. Included in the "Region" section by main.asm.
;
; The trainer card has two pages: the Kanto badges (GX's own, DrawBadges) and the eight Johto badges in Crystal's art, drawn by Crystal's
; own sheets: the leader's face (3x2 tiles) under each badge number, replaced by the badge (2x2 tiles) once it is won (wJohtoBadges).
; LEFT and RIGHT turn the page, A and B close the card. The top half (name, money, time, the player) is the same on both pages: a page is a
; full redraw of the card behind a white fade, like the card itself.

DEF CARD_FACE_TILE   EQU $40 ; 8 faces of 6 tiles
DEF CARD_BADGE_TILE  EQU $20 ; 8 badges of 4 tiles
DEF CARD_NUMBER_TILE EQU $d8 ; the badge numbers, already loaded by DrawTrainerInfo (BadgeNumbersTileGraphics, VRAM bank 1 tile $58)

; farcall'ed by StartMenu_TrainerInfo (engine/menus/start_sub_menus.asm) once the screen is cleared: draws the card and runs it until A or B.
TrainerCardPages::
	xor a ; the page: 0 = Kanto's badges, 1 = Johto's
.draw
	push af
	call ClearScreen ; (page 2 puts tiles where page 1 has none: a page is drawn on a clean screen)
	callfar DrawTrainerInfo
	pop af
	push af
	and a
	jr nz, .johto
	predef DrawBadges
	jr .palette
.johto
	call TrainerCardJohtoBadges
.palette
	ld b, SET_PAL_TRAINER_CARD
	call RunPaletteCommand
	pop af
	push af
	and a
	call nz, TrainerCardJohtoPalettes
	call GBPalNormal
.wait
	call DelayFrame
	call JoypadLowSensitivity
	ldh a, [hJoy5]
	and PAD_A | PAD_B | PAD_LEFT | PAD_RIGHT
	jr z, .wait
	and PAD_LEFT | PAD_RIGHT
	jr z, .close
	ld a, SFX_TINK
	call PlaySound
	call GBPalWhiteOut
	pop af
	xor 1
	jr .draw
.close
	pop af
	ret

; Page 2: the graphics, the title, the eight cells (a badge number, then the face or the badge).
TrainerCardJohtoBadges:
	ld de, JohtoCardBadgeTiles
	ld hl, vChars2 tile CARD_BADGE_TILE
	lb bc, BANK(JohtoCardBadgeTiles), 8 * 4
	call CopyVideoData
	ld de, JohtoCardFaceTiles
	ld hl, vChars2 tile CARD_FACE_TILE
	lb bc, BANK(JohtoCardFaceTiles), 8 * 6
	call CopyVideoData
	hlcoord 6, 9
	ld de, .title
	call PlaceString
	ld a, [wJohtoBadges]
	ld c, a
	ld b, 0 ; the cell
	hlcoord 2, 11
.cell
	push hl
	ld a, b
	add CARD_NUMBER_TILE
	ld [hl], a
	ld de, SCREEN_WIDTH + 1
	add hl, de ; one row down, one column right of the number
	srl c
	jr c, .owned
	ld a, b ; the face: tiles $40 + 6 * cell, three on each of two rows
	add a
	ld e, a
	add a
	add e
	add CARD_FACE_TILE
	ld [hli], a
	inc a
	ld [hli], a
	inc a
	ld [hl], a
	inc a
	ld de, SCREEN_WIDTH - 2
	add hl, de
	ld [hli], a
	inc a
	ld [hli], a
	inc a
	ld [hl], a
	jr .next
.owned
	ld a, b ; the badge: tiles $20 + 4 * cell, two on each of two rows; the third column stays blank
	add a
	add a
	add CARD_BADGE_TILE
	ld [hli], a
	inc a
	ld [hli], a
	ld [hl], ' '
	ld de, SCREEN_WIDTH - 2
	add hl, de
	inc a
	ld [hli], a
	inc a
	ld [hli], a
	ld [hl], ' '
.next
	pop hl
	ld de, 4
	add hl, de
	inc b
	ld a, b
	cp 4
	jr nz, .notSecondRow
	hlcoord 2, 14
.notSecondRow
	ld a, b
	cp 8
	jr nz, .cell
	ret

.title
	db " ", $76, "JOHTO", $76, "@" ; $76 is the circle tile of the card's titles

; After SET_PAL_TRAINER_CARD: palettes 0, 1, 2, 3, 6 and 7 (the card's own use 0-5, but its lower box only 0-3) for the faces and the badges,
; and their tiles in the tile-based palette map. No stack use while WRAM bank 2 is mapped.
TrainerCardJohtoPalettes:
	ld a, 2
	ldh [rWBK], a
	ld hl, JohtoCardPalettes
	ld de, W2_BgPaletteData
	ld c, 4 * 8 ; palettes 0-3
.pal
	ld a, [hli]
	ld [de], a
	inc de
	dec c
	jr nz, .pal
	ld de, W2_BgPaletteData + 6 * 8
	ld c, 2 * 8 ; palettes 6 and 7
.pal67
	ld a, [hli]
	ld [de], a
	inc de
	dec c
	jr nz, .pal67
	ld hl, JohtoCardTilePals
	ld de, W2_TilesetPaletteMap + CARD_BADGE_TILE
	ld c, 8 * 4 + 8 * 6
.tilePal
	ld a, [hli]
	ld [de], a
	inc de
	dec c
	jr nz, .tilePal
	ld a, 1
	ld [W2_ForceBGPUpdate], a
	xor a
	ldh [rWBK], a
	ret

; faces (skin), gold, blue, purple, then grey and red for palettes 6 and 7
JohtoCardPalettes:
	RGB 31,31,31, 31,24,18, 20,10,06, 00,00,00 ; 0: the faces
	RGB 31,31,31, 31,26,02, 20,12,00, 00,00,00 ; 1: gold (Hive, Plain)
	RGB 31,31,31, 14,22,31, 02,08,22, 00,00,00 ; 2: blue (Zephyr, Storm, Glacier)
	RGB 31,31,31, 26,16,31, 12,04,20, 00,00,00 ; 3: purple (Fog)
	RGB 31,31,31, 22,22,24, 11,11,14, 00,00,00 ; 6: grey (Mineral)
	RGB 31,31,31, 31,14,08, 18,02,02, 00,00,00 ; 7: red (Rising)

; the palette of tiles $20-$6f: the 8 badges (4 tiles each), then the 8 faces (6 tiles each)
JohtoCardTilePals:
	REPT 4
		db 2 ; Zephyr
	ENDR
	REPT 4
		db 1 ; Hive
	ENDR
	REPT 4
		db 1 ; Plain
	ENDR
	REPT 4
		db 3 ; Fog
	ENDR
	REPT 4
		db 6 ; Mineral
	ENDR
	REPT 4
		db 2 ; Storm
	ENDR
	REPT 4
		db 2 ; Glacier
	ENDR
	REPT 4
		db 7 ; Rising
	ENDR
	REPT 8 * 6
		db 0 ; the faces
	ENDR

JohtoCardBadgeTiles:
	INCBIN "gfx/trainer_card/johto_badges.2bpp"
JohtoCardFaceTiles:
	INCBIN "gfx/trainer_card/johto_faces.2bpp"
