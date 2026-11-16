; Options menu, split in pages that share the same layout:
;   page 1: TEXT SPEED / BATTLE ANIMATION / BATTLE STYLE (as in the original game)
;   page 2: BIKE MUSIC / SURF MUSIC / POKéMON SPRITES
;   page 3: COLOR PALETTE / BATTLE RULES (MODERN / GEN 1) / EXP. SHARE
;   page 4: OVERWORLD FPS (30 / 60) / FOLLOWER POKéMON (ON / OFF), two rows
; The bottom row holds CANCEL and NEXT (pages 1-3) or BACK (page 4, back to page 1).
; The pages reuse the same four cursor bytes (wOptionsTextSpeedCursorX...),
; so they are recomputed from the options every time a page is drawn.

; cursor Y coordinates of the rows
DEF OPTIONS_ROW1_Y   EQU 3
DEF OPTIONS_ROW2_Y   EQU 8
DEF OPTIONS_ROW3_Y   EQU 13
DEF OPTIONS_BOTTOM_Y EQU 16
; cursor X coordinates of the choices
DEF OPTIONS_LEFT_X  EQU 1  ; first choice, and CANCEL
DEF OPTIONS_MID_X   EQU 7  ; second choice of a 3-way row
DEF OPTIONS_RIGHT_X EQU 14 ; third choice of a 3-way row
DEF OPTIONS_ALT_X   EQU 10 ; second choice of a 2-way row
DEF OPTIONS_NEXT_X  EQU 11 ; NEXT/BACK

DEF NUM_OPTIONS_PAGES EQU 4
DEF SHORT_OPTIONS_PAGE EQU 3 ; page 4 has two rows

DisplayOptionMenu:
	xor a
	ld [wOptionsPage], a
.drawPage
	xor a
	ldh [hAutoBGTransferEnabled], a ; (a page with fewer rows clears the others)
	hlcoord 0, 0
	ld b, 3
	ld c, 18
	call TextBoxBorder
	hlcoord 0, 5
	ld b, 3
	ld c, 18
	call TextBoxBorder
	hlcoord 0, 10
	ld b, 3
	ld c, 18
	call TextBoxBorder
	hlcoord 0, OPTIONS_BOTTOM_Y
	ld bc, SCREEN_WIDTH
	ld a, " "
	call FillMemory
	ld a, [wOptionsPage]
	and a
	jr z, .page1Text
	dec a
	jr z, .page2Text
	dec a
	jr z, .page3Text
; page 4: two rows
	hlcoord 0, 10
	ld bc, SCREEN_WIDTH * (OPTIONS_BOTTOM_Y - 10)
	ld a, " "
	call FillMemory
	hlcoord 1, 1
	ld de, OverworldFpsOptionText
	call PlaceString
	hlcoord 1, 6
	ld de, FollowerOptionText
	call PlaceString
	ld de, OptionMenuBackText
	jr .bottomRowText
.page3Text
	hlcoord 1, 1
	ld de, ColorPaletteOptionText
	call PlaceString
	hlcoord 1, 6
	ld de, BattleRulesOptionText
	call PlaceString
	hlcoord 1, 11
	ld de, ExpShareOptionText
	call PlaceString
	ld de, OptionMenuNextText
	jr .bottomRowText
.page1Text
	hlcoord 1, 1
	ld de, TextSpeedOptionText
	call PlaceString
	hlcoord 1, 6
	ld de, BattleAnimationOptionText
	call PlaceString
	hlcoord 1, 11
	ld de, BattleStyleOptionText
	call PlaceString
	ld de, OptionMenuNextText
	jr .bottomRowText
.page2Text
	hlcoord 1, 1
	ld de, BikeMusicOptionText
	call PlaceString
	hlcoord 1, 6
	ld de, SurfMusicOptionText
	call PlaceString
	hlcoord 1, 11
	ld de, SpriteStyleOptionText
	call PlaceString
	ld de, OptionMenuNextText
.bottomRowText
	hlcoord OPTIONS_NEXT_X + 1, OPTIONS_BOTTOM_Y
	call PlaceString
	hlcoord OPTIONS_LEFT_X + 1, OPTIONS_BOTTOM_Y
	ld de, OptionMenuCancelText
	call PlaceString
	xor a
	ld [wCurrentMenuItem], a
	ld [wLastMenuItem], a
	assert BIT_FAST_TEXT_DELAY == 0
	inc a ; 1 << BIT_FAST_TEXT_DELAY
	ld [wLetterPrintingDelayFlags], a
	assert OPTIONS_LEFT_X == 1
	ld [wOptionsCancelCursorX], a
	ld a, OPTIONS_ROW1_Y
	ld [wTopMenuItemY], a
	call SetCursorPositionsFromOptions
	ld a, [wOptionsTextSpeedCursorX] ; first row cursor X coordinate
	ld [wTopMenuItemX], a
	ld a, $01
	ldh [hAutoBGTransferEnabled], a ; enable auto background transfer
	call Delay3
.loop
	call PlaceMenuCursor
	call SetOptionsFromCursorPositions
.getJoypadStateLoop
	call JoypadLowSensitivity
	ldh a, [hJoy5]
	ld b, a
	and PAD_A | PAD_B | PAD_START | PAD_RIGHT | PAD_LEFT | PAD_UP | PAD_DOWN ; any key besides select pressed?
	jr z, .getJoypadStateLoop
	bit B_PAD_B, b
	jr nz, .exitMenu
	bit B_PAD_START, b
	jr nz, .exitMenu
	bit B_PAD_A, b
	jr z, .checkDirectionKeys
	ld a, [wTopMenuItemY]
	cp OPTIONS_BOTTOM_Y ; is the cursor on the bottom row?
	jr nz, .loop
	ld a, [wTopMenuItemX]
	cp OPTIONS_LEFT_X ; is the cursor on Cancel?
	jr z, .exitMenu
; the cursor is on Next/Back: show the next page (the last one goes back to the first)
	ld a, SFX_PRESS_AB
	call PlaySound
	ld a, [wOptionsPage]
	inc a
	cp NUM_OPTIONS_PAGES
	jr c, .gotPage
	xor a
.gotPage
	ld [wOptionsPage], a
	jp .drawPage
.exitMenu
	ld a, SFX_PRESS_AB
	call PlaySound
	ret
.checkDirectionKeys
	ld a, [wOptionsPage]
	cp SHORT_OPTIONS_PAGE
	ld a, [wTopMenuItemY]
	jr nz, .threeRows
; two rows: down from the second one and up from the bottom row skip the third
	bit B_PAD_DOWN, b
	jr z, .notDownOnShortPage
	cp OPTIONS_ROW2_Y
	jr nz, .threeRows
	ld hl, wOptionsCancelCursorX
	ld b, OPTIONS_BOTTOM_Y - OPTIONS_ROW2_Y
	jp .updateMenuVariables
.notDownOnShortPage
	bit B_PAD_UP, b
	jr z, .threeRows
	cp OPTIONS_BOTTOM_Y
	jr nz, .threeRows
	ld hl, wOptionsFollowerCursorX
	ld b, OPTIONS_ROW2_Y - OPTIONS_BOTTOM_Y
	jp .updateMenuVariables
.threeRows
	bit B_PAD_DOWN, b
	jr nz, .downPressed
	bit B_PAD_UP, b
	jp nz, .upPressed
	cp OPTIONS_BOTTOM_Y
	jr z, .cursorInBottomRow
	ld c, a
	ld hl, wOptionsTextSpeedCursorX ; first row
	cp OPTIONS_ROW1_Y
	jr z, .gotRowCursor
	inc hl ; second row
	cp OPTIONS_ROW2_Y
	jr z, .gotRowCursor
	inc hl ; third row
.gotRowCursor
; the 3-way row is the third one on page 2, none on page 4, the first one on the
; other pages
	ld a, [wOptionsPage]
	dec a
	ld a, OPTIONS_ROW3_Y
	jr z, .gotThreeWayRow
	ld a, [wOptionsPage]
	cp SHORT_OPTIONS_PAGE
	ld a, OPTIONS_ROW1_Y
	jr nz, .gotThreeWayRow
	xor a ; no row
.gotThreeWayRow
	cp c
	jr z, .threeWayRow
; 2-way row: toggle between the two choices
	ld a, [hl]
	xor OPTIONS_LEFT_X ^ OPTIONS_ALT_X
	jr .updateCursorX
.threeWayRow
	ld a, [hl]
	bit B_PAD_LEFT, b
	jr nz, .threeWayLeft
; right: left -> mid -> right (stays on right)
	cp OPTIONS_RIGHT_X
	jr z, .updateCursorX
	cp OPTIONS_MID_X
	ld a, OPTIONS_RIGHT_X
	jr z, .updateCursorX
	ld a, OPTIONS_MID_X
	jr .updateCursorX
.threeWayLeft
; left: right -> mid -> left (stays on left)
	cp OPTIONS_LEFT_X
	jr z, .updateCursorX
	cp OPTIONS_RIGHT_X
	ld a, OPTIONS_MID_X
	jr z, .updateCursorX
	ld a, OPTIONS_LEFT_X
	jr .updateCursorX
.cursorInBottomRow
	ld hl, wOptionsCancelCursorX
	ld a, [hl]
	xor OPTIONS_LEFT_X ^ OPTIONS_NEXT_X
.updateCursorX
	ld [hl], a
	ld [wTopMenuItemX], a
	call EraseMenuCursor
	jp .loop
.downPressed
	cp OPTIONS_BOTTOM_Y
	ld b, OPTIONS_ROW1_Y - OPTIONS_BOTTOM_Y
	ld hl, wOptionsTextSpeedCursorX
	jr z, .updateMenuVariables
	ld b, OPTIONS_ROW2_Y - OPTIONS_ROW1_Y
	cp OPTIONS_ROW1_Y
	inc hl
	jr z, .updateMenuVariables
	cp OPTIONS_ROW2_Y
	inc hl
	jr z, .updateMenuVariables
	ld b, OPTIONS_BOTTOM_Y - OPTIONS_ROW3_Y
	inc hl
	jr .updateMenuVariables
.upPressed
	cp OPTIONS_ROW2_Y
	ld b, OPTIONS_ROW1_Y - OPTIONS_ROW2_Y
	ld hl, wOptionsTextSpeedCursorX
	jr z, .updateMenuVariables
	cp OPTIONS_ROW3_Y
	inc hl
	jr z, .updateMenuVariables
	cp OPTIONS_BOTTOM_Y
	ld b, OPTIONS_ROW3_Y - OPTIONS_BOTTOM_Y
	inc hl
	jr z, .updateMenuVariables
	ld b, OPTIONS_BOTTOM_Y - OPTIONS_ROW1_Y
	inc hl
.updateMenuVariables
	add b
	ld [wTopMenuItemY], a
	ld a, [hl]
	ld [wTopMenuItemX], a
	call PlaceUnfilledArrowMenuCursor
	jp .loop

; Choices line up with the cursor X coordinates (the leading space is the arrow's
; column): 3-way rows at 1, 7 and 14, 2-way rows at 1 and 10.
TextSpeedOptionText:
	db   "VIT. TEXTE"
	next " 3     2      1   @"

BattleAnimationOptionText:
	db   "ANIMATION COMBAT"
	next " OUI      NON@"

BattleStyleOptionText:
	db   "STYLE COMBAT"
	next " CHOIX    DEFINI@"

BikeMusicOptionText:
	db   "MUSIQUE VELO"
	next " OUI      NON@"

SurfMusicOptionText:
	db   "MUSIQUE SURF"
	next " OUI      NON@"

SpriteStyleOptionText:
	db   "SPRITES #MON"
	next " ROUGE JAUNE  GBC@"

ColorPaletteOptionText:
	db   "PALETTE COULEURS"
	next " ROUGE JAUNE  GBC@"

BattleRulesOptionText:
	db   "REGLES COMBAT"
	next " MODERNE  GEN 1@"

ExpShareOptionText:
	db   "MULTI EXP."
	next " OUI      NON@"

OverworldFpsOptionText:
	db   "FPS EXPLORATION"
	next " 30       60@"

FollowerOptionText:
	db   "#MON SUIVEUR"
	next " OUI      NON@"

OptionMenuCancelText:
	db "RETOUR@"

OptionMenuNextText:
	db "SUIVANT@"

OptionMenuBackText:
	db "PAGE 1@"

; sets the options variables according to the current placement of the menu cursors in the options menu
SetOptionsFromCursorPositions:
	ld a, [wOptionsPage]
	dec a
	jr z, SetOptions2FromCursorPositions
	dec a
	jp z, SetOptions3FromCursorPositions
	dec a
	jp z, SetOptions4FromCursorPositions
	ld hl, TextSpeedOptionData
	ld a, [wOptionsTextSpeedCursorX] ; text speed cursor X coordinate
	ld c, a
.loop
	ld a, [hli]
	cp c
	jr z, .textSpeedMatchFound
	inc hl
	jr .loop
.textSpeedMatchFound
	ld a, [hl]
	ld d, a
	ld a, [wOptionsBattleAnimCursorX] ; battle animation cursor X coordinate
	dec a
	jr z, .battleAnimationOn
.battleAnimationOff
	set BIT_BATTLE_ANIMATION, d
	jr .checkBattleStyle
.battleAnimationOn
	res BIT_BATTLE_ANIMATION, d
.checkBattleStyle
	ld a, [wOptionsBattleStyleCursorX] ; battle style cursor X coordinate
	dec a
	jr z, .battleStyleShift
.battleStyleSet
	set BIT_BATTLE_SHIFT, d
	jr .storeOptions
.battleStyleShift
	res BIT_BATTLE_SHIFT, d
.storeOptions
	ld a, d
	ld [wOptions], a
	ret

SetOptions2FromCursorPositions:
; keep the bits that page 2 doesn't handle (free for future options)
	ld a, [wOptions2]
	and $ff ^ ((1 << BIT_BIKE_MUSIC) | (1 << BIT_SURF_MUSIC) | SPRITE_STYLE_MASK)
	ld d, a
	ld a, [wOptionsBikeMusicCursorX]
	cp OPTIONS_LEFT_X ; ON?
	jr nz, .bikeMusicOff
	set BIT_BIKE_MUSIC, d
.bikeMusicOff
	ld a, [wOptionsSurfMusicCursorX]
	cp OPTIONS_LEFT_X ; ON?
	jr nz, .surfMusicOff
	set BIT_SURF_MUSIC, d
.surfMusicOff
	ld a, [wOptionsSpriteStyleCursorX]
	ld e, SPRITE_STYLE_RED
	cp OPTIONS_LEFT_X
	jr z, .gotSpriteStyle
	ld e, SPRITE_STYLE_YELLOW
	cp OPTIONS_MID_X
	jr z, .gotSpriteStyle
	ld e, SPRITE_STYLE_GBC
.gotSpriteStyle
	ld a, d
	or e
	ld [wOptions2], a
	ret

SetOptions3FromCursorPositions:
; keep the bits that page 3 doesn't handle
	ld a, [wOptions2]
	and $ff ^ (PALETTE_STYLE_MASK | (1 << BIT_GEN1_BATTLE_RULES) | (1 << BIT_EXP_SHARE))
	ld d, a
	ld a, [wOptionsBattleRulesCursorX]
	cp OPTIONS_LEFT_X ; MODERN?
	jr z, .modernBattleRules
	set BIT_GEN1_BATTLE_RULES, d
.modernBattleRules
	ld a, [wOptionsExpShareCursorX]
	cp OPTIONS_LEFT_X ; ON?
	jr nz, .expShareOff
	set BIT_EXP_SHARE, d
.expShareOff
	ld a, [wOptionsPaletteStyleCursorX]
	ld e, PALETTE_STYLE_RED
	cp OPTIONS_LEFT_X
	jr z, .gotPaletteStyle
	ld e, PALETTE_STYLE_YELLOW
	cp OPTIONS_MID_X
	jr z, .gotPaletteStyle
	ld e, PALETTE_STYLE_GBC
.gotPaletteStyle
	ld a, d
	or e
	ld [wOptions2], a
	ret

SetOptions4FromCursorPositions:
	ld hl, wOptions3
	res BIT_OVERWORLD_60FPS, [hl]
	ld a, [wOptionsOverworldFpsCursorX]
	cp OPTIONS_LEFT_X ; 30?
	jr z, .gotFps
	set BIT_OVERWORLD_60FPS, [hl]
.gotFps
	res BIT_FOLLOWER_OFF, [hl]
	ld a, [wOptionsFollowerCursorX]
	cp OPTIONS_LEFT_X ; ON?
	ret z
	set BIT_FOLLOWER_OFF, [hl]
	ret

; reads the options variables and places menu cursors in the correct positions within the options menu
SetCursorPositionsFromOptions:
	ld a, [wOptionsPage]
	dec a
	jr z, SetCursorPositionsFromOptions2
	dec a
	jp z, SetCursorPositionsFromOptions3
	dec a
	jp z, SetCursorPositionsFromOptions4
	ld hl, TextSpeedOptionData + 1
	ld a, [wOptions]
	ld c, a
	and TEXT_DELAY_MASK
	push bc
	ld de, 2
	call IsInArray
	pop bc
	dec hl
	ld a, [hl]
	ld [wOptionsTextSpeedCursorX], a ; text speed cursor X coordinate
	hlcoord 0, OPTIONS_ROW1_Y
	call .placeUnfilledRightArrow
	sla c
	ld a, 1 ; On
	jr nc, .storeBattleAnimationCursorX
	ld a, 10 ; Off
.storeBattleAnimationCursorX
	ld [wOptionsBattleAnimCursorX], a ; battle animation cursor X coordinate
	hlcoord 0, OPTIONS_ROW2_Y
	call .placeUnfilledRightArrow
	sla c
	ld a, 1
	jr nc, .storeBattleStyleCursorX
	ld a, 10
.storeBattleStyleCursorX
	ld [wOptionsBattleStyleCursorX], a ; battle style cursor X coordinate
	hlcoord 0, OPTIONS_ROW3_Y
	call .placeUnfilledRightArrow
; cursor in front of Cancel
	hlcoord 0, OPTIONS_BOTTOM_Y
	ld a, OPTIONS_LEFT_X
.placeUnfilledRightArrow
	ld e, a
	ld d, 0
	add hl, de
	ld [hl], "▷"
	ret

SetCursorPositionsFromOptions2:
	ld a, [wOptions2]
	ld c, a
	bit BIT_BIKE_MUSIC, c
	ld a, OPTIONS_LEFT_X ; On
	jr nz, .storeBikeMusicCursorX
	ld a, OPTIONS_ALT_X ; Off
.storeBikeMusicCursorX
	ld [wOptionsBikeMusicCursorX], a
	hlcoord 0, OPTIONS_ROW1_Y
	call .placeUnfilledRightArrow
	bit BIT_SURF_MUSIC, c
	ld a, OPTIONS_LEFT_X ; On
	jr nz, .storeSurfMusicCursorX
	ld a, OPTIONS_ALT_X ; Off
.storeSurfMusicCursorX
	ld [wOptionsSurfMusicCursorX], a
	hlcoord 0, OPTIONS_ROW2_Y
	call .placeUnfilledRightArrow
	ld a, c
	and SPRITE_STYLE_MASK
	ld e, a
	ld d, 0
	ld hl, StyleCursorXs
	add hl, de
	ld a, [hl]
	ld [wOptionsSpriteStyleCursorX], a
	hlcoord 0, OPTIONS_ROW3_Y
	call .placeUnfilledRightArrow
; cursor in front of Cancel
	hlcoord 0, OPTIONS_BOTTOM_Y
	ld a, OPTIONS_LEFT_X
.placeUnfilledRightArrow
	ld e, a
	ld d, 0
	add hl, de
	ld [hl], "▷"
	ret

SetCursorPositionsFromOptions3:
	ld a, [wOptions2]
	and PALETTE_STYLE_MASK
	rrca
	rrca
	ld e, a
	ld d, 0
	ld hl, StyleCursorXs
	add hl, de
	ld a, [hl]
	ld [wOptionsPaletteStyleCursorX], a
	hlcoord 0, OPTIONS_ROW1_Y
	call .placeUnfilledRightArrow
	ld a, [wOptions2]
	bit BIT_GEN1_BATTLE_RULES, a
	ld a, OPTIONS_LEFT_X ; MODERN
	jr z, .storeBattleRulesCursorX
	ld a, OPTIONS_ALT_X ; GEN 1
.storeBattleRulesCursorX
	ld [wOptionsBattleRulesCursorX], a
	hlcoord 0, OPTIONS_ROW2_Y
	call .placeUnfilledRightArrow
	ld a, [wOptions2]
	bit BIT_EXP_SHARE, a
	ld a, OPTIONS_LEFT_X ; ON
	jr nz, .storeExpShareCursorX
	ld a, OPTIONS_ALT_X ; OFF
.storeExpShareCursorX
	ld [wOptionsExpShareCursorX], a
	hlcoord 0, OPTIONS_ROW3_Y
	call .placeUnfilledRightArrow
; cursor in front of Cancel
	hlcoord 0, OPTIONS_BOTTOM_Y
	ld a, OPTIONS_LEFT_X
.placeUnfilledRightArrow
	ld e, a
	ld d, 0
	add hl, de
	ld [hl], "▷"
	ret

SetCursorPositionsFromOptions4:
	ld a, [wOptions3]
	bit BIT_OVERWORLD_60FPS, a
	ld a, OPTIONS_LEFT_X ; 30
	jr z, .storeOverworldFpsCursorX
	ld a, OPTIONS_ALT_X ; 60
.storeOverworldFpsCursorX
	ld [wOptionsOverworldFpsCursorX], a
	hlcoord 0, OPTIONS_ROW1_Y
	call .placeUnfilledRightArrow
	ld a, [wOptions3]
	bit BIT_FOLLOWER_OFF, a
	ld a, OPTIONS_LEFT_X ; ON
	jr z, .storeFollowerCursorX
	ld a, OPTIONS_ALT_X ; OFF
.storeFollowerCursorX
	ld [wOptionsFollowerCursorX], a
	hlcoord 0, OPTIONS_ROW2_Y
	call .placeUnfilledRightArrow
; cursor in front of Cancel
	hlcoord 0, OPTIONS_BOTTOM_Y
	ld a, OPTIONS_LEFT_X
.placeUnfilledRightArrow
	ld e, a
	ld d, 0
	add hl, de
	ld [hl], "▷"
	ret

; cursor X coordinate for each SPRITE_STYLE_* value,
; and each PALETTE_STYLE_* value shifted right twice
	assert PALETTE_STYLE_RED >> 2 == SPRITE_STYLE_RED && PALETTE_STYLE_YELLOW >> 2 == SPRITE_STYLE_YELLOW
StyleCursorXs:
	db OPTIONS_RIGHT_X ; SPRITE_STYLE_GBC
	db OPTIONS_LEFT_X  ; SPRITE_STYLE_RED
	db OPTIONS_MID_X   ; SPRITE_STYLE_YELLOW
	db OPTIONS_RIGHT_X ; unused value: shown as GBC

; table that indicates how the 3 text speed options affect frame delays
; Format:
; 00: X coordinate of menu cursor
; 01: delay after printing a letter (in frames)
TextSpeedOptionData:
	db 14, TEXT_DELAY_SLOW
	db  7, TEXT_DELAY_MEDIUM
	db  1, TEXT_DELAY_FAST
	db  7, -1 ; end (default X coordinate)
