; function that displays the start menu
; GX: optional entries POKéDEX (once obtained) and PC BOX (see StartMenuHasPCBox);
; the box is 2 rows per entry, up to the full screen height with 8 entries.
DrawStartMenu::
	ld b, 6 ; POKéMON, ITEM, player, SAVE, OPTION, EXIT
	CheckEvent EVENT_GOT_POKEDEX
	jr z, .noPokedex
	inc b
.noPokedex
	call StartMenuHasPCBox
	jr z, .noPCBox
	inc b
.noPCBox
	ld a, b
	ld [wMaxMenuItem], a ; number of menu items (one past the last index)
	add a
	ld b, a
	hlcoord 10, 0
	ld c, $08
	call TextBoxBorder
	ld a, PAD_DOWN | PAD_UP | PAD_START | PAD_B | PAD_A
	ld [wMenuWatchedKeys], a
	ld a, $02
	ld [wTopMenuItemY], a ; Y position of first menu choice
	ld a, $0b
	ld [wTopMenuItemX], a ; X position of first menu choice
	ld a, [wBattleAndStartSavedMenuItem] ; remembered menu selection from last time
	ld [wCurrentMenuItem], a
	ld [wLastMenuItem], a
	xor a
	ld [wMenuWatchMovingOutOfBounds], a
	ld hl, wStatusFlags5
	set BIT_NO_TEXT_DELAY, [hl]
	hlcoord 12, 2
	CheckEvent EVENT_GOT_POKEDEX
	jr z, .printPokemon
	ld de, StartMenuPokedexText
	call PrintStartMenuItem
.printPokemon
	ld de, StartMenuPokemonText
	call PrintStartMenuItem
	call StartMenuHasPCBox
	jr z, .printItem
	ld de, StartMenuPCBoxText
	call PrintStartMenuItem
.printItem
	ld de, StartMenuItemText
	call PrintStartMenuItem
	ld de, wPlayerName ; player's name
	call PrintStartMenuItem
	ld a, [wStatusFlags4]
	bit BIT_LINK_CONNECTED, a
; case for not using link feature
	ld de, StartMenuSaveText
	jr z, .printSaveOrResetText
; case for using link feature
	ld de, StartMenuResetText
.printSaveOrResetText
	call PrintStartMenuItem
	ld de, StartMenuOptionText
	call PrintStartMenuItem
	ld de, StartMenuExitText
	call PlaceString
	ld hl, wStatusFlags5
	res BIT_NO_TEXT_DELAY, [hl]
	ret

; Returns nz if the START menu has the PC BOX entry: Bill linked his PC to it
; (after the S.S. Ticket), and the player is not in a Cable Club room.
StartMenuHasPCBox:
	ld a, [wStatusFlags4]
	bit BIT_LINK_CONNECTED, a
	jr nz, .no
	CheckEvent EVENT_GOT_BOX_LINK
	ret
.no
	xor a
	ret

; e = the chosen entry as in the original menu (0 POKéDEX, 1 POKéMON, 2 ITEM,
; 3 player, 4 SAVE, 5 OPTION, 6 EXIT), or $ff once the PC BOX was used.
StartMenuSelectedItem::
	ld a, [wCurrentMenuItem]
	ld e, a
	CheckEvent EVENT_GOT_POKEDEX
	jr nz, .gotPokedex
	inc e ; no POKéDEX entry
.gotPokedex
	ld a, e
	cp 2 ; POKéDEX, POKéMON: before PC BOX
	ret c
	call StartMenuHasPCBox
	ret z
	ld a, e
	cp 2
	jr z, StartMenuPCBox
	dec e ; entries after PC BOX
	ret

; Bill's PC over the map (not over the START menu), then back to the START menu.
StartMenuPCBox:
	call LoadCurrentMapView
	call UpdateSprites
	call SaveScreenTilesToBuffer2
	ld a, SFX_TURN_ON_PC
	call PlaySound
	call WaitForSoundToFinish
	ld hl, wMiscFlags
	set BIT_USING_GENERIC_PC, [hl] ; no "switched on the PC" text
	farcall BillsPC_
	ld hl, wMiscFlags
	res BIT_USING_GENERIC_PC, [hl]
	ld a, SFX_TURN_OFF_PC
	call PlaySound
	call WaitForSoundToFinish
	call LoadTextBoxTilePatterns ; Bill's PC loads HP bar and Poké Ball tiles there
	call LoadScreenTilesFromBuffer2
	call UpdateSprites
	ld e, $ff
	ret

StartMenuPokedexText:
	db "POKéDEX@"

StartMenuPokemonText:
	db "POKéMON@"

StartMenuPCBoxText:
	db "PC BOX@"

StartMenuItemText:
	db "ITEM@"

StartMenuSaveText:
	db "SAVE@"

StartMenuResetText:
	db "RESET@"

StartMenuExitText:
	db "EXIT@"

StartMenuOptionText:
	db "OPTION@"

PrintStartMenuItem:
	push hl
	call PlaceString
	pop hl
	ld de, SCREEN_WIDTH * 2
	add hl, de
	ret
