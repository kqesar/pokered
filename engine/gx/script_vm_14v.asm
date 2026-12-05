; Lot 14v: the commands of Crystal that 12.3 left as no-op stubs (docs/script-vm.md "Lot 14v"). Same section as the VM: the command
; table points here. A handler is entered with the script position after its opcode; carry clear goes on, carry set stops the slice.

; ---------------------------------------------------------------------------------------------- follow

; follow LEADER, FOLLOWER: an object each, one of them the player (the only shape of the Johto maps, but Lance's Room: two NPCs have no
; second NPC list in pokered: that follow does nothing). The next applymovement of the leader makes the other one walk behind
; (GXSApplyMovement). wGXFollow: bit 7 on, bit 6 the NPC leads, bits 0-5 the NPC.
GXSFollow:
	call GXScriptObjArg
	ld b, a
	call GXScriptObjArg
	ld c, a
	ld a, b
	and a
	jr z, .playerLeads
	ld a, c
	and a
	jr nz, .none
	ld a, b
	or $c0
	jr .set
.playerLeads
	ld a, c
	or $80
	jr .set
.none
	xor a
.set
	ld [wGXFollow], a
	and a
	ret

GXSStopFollow:
	xor a
	ld [wGXFollow], a
	ret

; ---------------------------------------------------------------------------------------------- menus (Crystal's menu headers)
; loadmenu HEADER; verticalmenu (the var = the chosen item, 1-based, 0 for B); closewindow. The header is Crystal's (macros/scripts/gx_script.asm
; menu_coords): flags, x1, y1, x2, y2, a pointer to the data, the default item. The data of the vertical menu: flags, the number of
; items, the items as strings ending in "@"; of the 2D menu (_2dmenu): flags, rows and columns (a nibble each), the spacing between
; columns, the far pointer of the strings and the one of a display routine (not used). Read from the script's bank every time, nothing
; is copied but the item being drawn. The pointer waits in the text stub (wGXScriptTextFar + 1: address, bank), where no writetext
; comes between loadmenu and the menu.
DEF wGXMenu EQUS "wNPCMovementDirections + 130" ; scratch: the header, 8 bytes, then the work
DEF MENU_FLAGS  EQU 0
DEF MENU_X1     EQU 1
DEF MENU_Y1     EQU 2
DEF MENU_X2     EQU 3
DEF MENU_Y2     EQU 4
DEF MENU_DATA   EQU 5 ; word
DEF MENU_DEFAULT EQU 7
DEF MENU_COUNT  EQU 8 ; the data flags, then the items (or the rows, columns)
DEF MENU_DFLAGS EQU 9
DEF MENU_ROWS   EQU 10
DEF MENU_COLS   EQU 11
DEF MENU_SPACING EQU 12
DEF MENU_PTR    EQU 13 ; word: the string being read
DEF MENU_BANK   EQU 15 ; the bank of the header, the data and the strings
DEF MENU_ITEM   EQU 16

GXSLoadMenu:
	call GXScriptWord
	ld hl, wGXScriptTextFar + 1
	ld a, e
	ld [hli], a
	ld a, d
	ld [hli], a
	ld a, [wGXScriptBank]
	ld [hl], a
	and a
	ret

; hl = the header of loadmenu, copied to wGXMenu; the data header too (count, or rows, columns and spacing)
GXMenuRead:
	ld hl, wGXScriptTextFar + 1
	ld a, [hli]
	ld e, a
	ld a, [hli]
	ld d, a
	ld a, [hl]
	ld [wGXMenu + MENU_BANK], a
	ld b, a
	ld hl, wGXMenu
	ld c, 8
.header
	push hl
	ld h, d
	ld l, e
	ld a, b
	call GetFarByte
	inc de
	pop hl
	ld [hli], a
	dec c
	jr nz, .header
	ld a, [wGXMenu + MENU_DATA]
	ld e, a
	ld a, [wGXMenu + MENU_DATA + 1]
	ld d, a
	ld hl, wGXMenu + MENU_DFLAGS
	ld a, [wGXMenu + MENU_BANK]
	ld b, a
	push hl
	ld h, d
	ld l, e
	ld a, b
	call GetFarByte
	inc de
	pop hl
	ld [hl], a ; the data flags
	push hl
	ld h, d
	ld l, e
	ld a, b
	call GetFarByte ; the item count, or the rows and columns
	inc de
	pop hl
	ld [wGXMenu + MENU_COUNT], a
	ld a, e
	ld [wGXMenu + MENU_PTR], a
	ld a, d
	ld [wGXMenu + MENU_PTR + 1], a
	ret

; hl = the tilemap address of cell (b, c) = (x, y)
GXMenuCell:
	ld hl, wTileMap
	ld a, c
	and a
	jr z, .row
	ld de, SCREEN_WIDTH
.up
	add hl, de
	dec a
	jr nz, .up
.row
	ld e, b
	ld d, 0
	add hl, de
	ret

; the string at MENU_PTR (the menu's bank) goes to wStringBuffer, MENU_PTR moves past its "@"
GXMenuString:
	ld a, [wGXMenu + MENU_PTR]
	ld l, a
	ld a, [wGXMenu + MENU_PTR + 1]
	ld h, a
	ld a, [wGXMenu + MENU_BANK]
	ld b, a
	ld de, wStringBuffer
.copy
	push hl
	ld a, b
	call GetFarByte
	pop hl
	inc hl
	ld [de], a
	inc de
	cp "@"
	jr nz, .copy
	ld a, l
	ld [wGXMenu + MENU_PTR], a
	ld a, h
	ld [wGXMenu + MENU_PTR + 1], a
	ret

GXSVerticalMenu:
	call GXScriptFlush
	call GXMenuRead
	call SaveScreenTilesToBuffer2
	ld a, [wGXMenu + MENU_X1]
	ld b, a
	ld a, [wGXMenu + MENU_Y1]
	ld c, a
	call GXMenuCell
	ld a, [wGXMenu + MENU_Y2]
	ld b, a
	ld a, [wGXMenu + MENU_Y1]
	ld c, a
	ld a, b
	sub c
	dec a
	ld b, a ; the inner height
	ld a, [wGXMenu + MENU_X2]
	ld c, a
	ld a, [wGXMenu + MENU_X1]
	ld d, a
	ld a, c
	sub d
	dec a
	ld c, a ; the inner width
	call TextBoxBorder
	xor a
	ld [wGXMenu + MENU_ITEM], a
.item
	ld a, [wGXMenu + MENU_ITEM]
	ld hl, wGXMenu + MENU_COUNT
	cp [hl]
	jr z, .drawn
	call GXMenuString
	ld a, [wGXMenu + MENU_X1]
	add 2
	ld b, a
	ld a, [wGXMenu + MENU_ITEM]
	add a
	ld c, a
	ld a, [wGXMenu + MENU_Y1]
	add c
	add 2
	ld c, a
	call GXMenuCell
	ld de, wStringBuffer
	call PlaceString
	ld hl, wGXMenu + MENU_ITEM
	inc [hl]
	jr .item
.drawn
	ld a, [wGXMenu + MENU_Y1]
	add 2
	ld [wTopMenuItemY], a
	ld a, [wGXMenu + MENU_X1]
	inc a
	ld [wTopMenuItemX], a
	ld a, [wGXMenu + MENU_COUNT]
	dec a
	ld [wMaxMenuItem], a
	ld a, [wGXMenu + MENU_DEFAULT]
	dec a
	ld [wCurrentMenuItem], a
	xor a
	ld [wLastMenuItem], a
	ld [wMenuWrappingEnabled], a
	ld a, PAD_A | PAD_B
	ld b, a
	ld a, [wGXMenu + MENU_DFLAGS]
	and STATICMENU_DISABLE_B
	jr z, .watch
	ld b, PAD_A
.watch
	ld a, b
	ld [wMenuWatchedKeys], a
	call UpdateSprites
	call HandleMenuInput
	bit B_PAD_B, a
	ld a, 0
	jr nz, .set
	ld a, [wCurrentMenuItem]
	inc a
.set
	jp GXScriptSetVar

GXSCloseWindow:
	call GXScriptFlush
	call LoadScreenTilesFromBuffer2
	call UpdateSprites
	and a
	ret

; ---------------------------------------------------------------------------------------------- the Pokémon of the party and of the screen

; checkpoke SPECIES (a word): the var is 1 when a party member (not an egg) is that species
GXSCheckPoke:
	call GXScriptWord ; de = the species
	call GXPartyHasSpecies
	jp GXScriptVarFromCarry

; de = a species word: carry set when a party member is that species (an egg is listed as EGG, so it never matches)
GXPartyHasSpecies:
	ld a, [wPartyCount]
	and a
	ret z
	ld b, a ; the members left
	ld c, 0
.loop
	push bc
	push de
	ld a, c
	call GetPartyMonSpecies16 ; de = the member's species word
	ld b, d
	ld c, e
	pop de
	ld a, b
	cp d
	jr nz, .next
	ld a, c
	cp e
	jr z, .found
.next
	pop bc
	inc c
	dec b
	jr nz, .loop
	and a
	ret
.found
	pop bc
	scf
	ret

; pokepic SPECIES (a word; 0: the var): Crystal's pop-up with the picture of a Pokémon (the box at (6, 4), as the Pokédex's pop-up of the
; museum and the binoculars have), until closepokepic. The screen under it waits in buffer 2.
GXSPokePic:
	call GXScriptFlush
	call GXScriptWord
	ld a, d
	or e
	jr nz, .species
	ld a, [wGXScriptVar]
	ld e, a
	ld d, 0
.species
	ld a, d
	ld [wCurPartySpeciesHi], a
	ld a, e
	ld [wCurPartySpecies], a ; species-lo ok (the word is in wCurPartySpeciesHi)
	ld a, 1
	ldh [hAutoBGTransferEnabled], a
	call Delay3
	xor a
	ldh [hWY], a
	call SaveScreenTilesToBuffer2
	ld a, MON_SPRITE_POPUP
	ld [wTextBoxID], a
	call DisplayTextBoxID
	call UpdateSprites
	call CurPartyToCurSpecies
	call GetMonHeader
	ld de, vChars1 tile $31
	call LoadMonFrontSprite
	ld a, $80
	ldh [hStartTileID], a
	hlcoord 10, 11
	predef AnimateSendingOutMon
	and a
	ret

GXSClosePokePic:
	call LoadScreenTilesFromBuffer2
	call Delay3
	ld a, $90
	ldh [hWY], a
	and a
	ret

; catchtutorial: the wild Pokémon that loadwildmon set is fought as Viridian's old man's: the dude throws the balls (wBattleType)
GXSCatchTutorial:
	call GXScriptByte
	ld a, BATTLE_TYPE_OLD_MAN
	ld [wBattleType], a
	jp GXSStartBattle

; giveegg SPECIES (a word), LEVEL (EGG_LEVEL: Crystal's egg level is the egg's): the var is 0 when the party has no room, 2 when the egg
; was given (Crystal's values)
GXSGiveEgg:
	call GXScriptWord
	call GXScriptByte ; (the level is the egg's)
	ld a, d
	ld [wCurPartySpeciesHi], a
	ld a, e
	ld [wCurPartySpecies], a ; species-lo ok (the word is in wCurPartySpeciesHi)
	farcall GiveEggMon
	ld a, 0
	jr c, .set
	ld a, 2
.set
	jp GXScriptSetVar

; verbosegiveitemvar ITEM, VAR: verbosegiveitem with the number of items in a variable (at least one: Kurt's Apricorn balls are parked)
GXSVerboseGiveItemVar:
	call GXScriptByte
	push af
	call GXSReadVar
	ld a, [wGXScriptVar]
	and a
	jr nz, .count
	inc a
.count
	ld c, a
	pop af
	ld b, a
	call GiveItem
	call GXScriptVarFromCarry
	jp GXVerboseGiven

; trade NPC_TRADE (0-6, Crystal's order): the dialogue, the choice of the Pokémon and the trade of GX's in-game trades, on the row
; TRADE_JOHTO + n of data/events/trades.asm (debug ROM); the done flags are wGXJohtoTrades
GXSTrade:
	call GXScriptByte
	push af
	swap a ; the row: n * 16
	ld c, a
	ld b, 0
	ld hl, JohtoTradeMons
	add hl, bc
	ld de, wStringBuffer ; where DoInGameTradeDialogue reads a row of Crystal's
	ld bc, TRADE_ENTRY_SIZE
	call CopyData
	pop af
	add TRADE_JOHTO
	ld [wWhichTrade], a
	call GXScriptFlush
	farcall DoInGameTradeDialogue
	and a
	ret

; elevator FLOORS: the table (a count, then floor, warp, map per floor, as the elevfloor macro writes it) is the list of the menu of Kanto's
; elevators (wItemList, wElevatorWarpMaps); the var is 1 when a floor was chosen, and the warps of the elevator now lead there
GXSElevator:
	call GXScriptWord
	ld h, d
	ld l, e
	call GXScriptFarRead ; the count
	inc hl
	ld [wItemList], a
	ld [wGXMenu], a ; the floors left
	ld bc, wItemList + 1 ; the floors
	ld de, wElevatorWarpMaps ; the (warp, map) of each
.floor
	ld a, [wGXMenu]
	and a
	jr z, .done
	dec a
	ld [wGXMenu], a
	call GXScriptFarRead
	inc hl
	ld [bc], a
	inc bc
	call GXScriptFarRead ; the destination warp (GX's number: the converter renumbers Crystal's)
	inc hl
	ld [de], a
	inc de
	call GXScriptFarRead ; the destination map
	inc hl
	ld [de], a
	inc de
	jr .floor
.done
	ld a, -1
	ld [bc], a
	call GXScriptFlush
	farcall DisplayElevatorFloorMenu
	ld a, 1
	jr nc, .set
	xor a
.set
	jp GXScriptSetVar

; Crystal's seven NPC trades (data/events/npc_trades.asm there), in the order of NPC_TRADE_*: the species and the French nicknames are
; Crystal's; the dialogue sets are GX's three (Crystal's COLLECTOR and NEWBIE say the casual thing, HAPPY and GIRL the happy one).
; Crystal's gender request, held item and OT data are not kept. The format is TradeMons' (data/events/trades.asm).
JohtoTradeMons:
	table_width TRADE_ENTRY_SIZE
	npctrade ABRA,       MACHOP,     TRADE_DIALOGSET_CASUAL, "MUSCLE"
	npctrade BELLSPROUT, ONIX,       TRADE_DIALOGSET_CASUAL, "ROCKY"
	npctrade KRABBY,     VOLTORB,    TRADE_DIALOGSET_HAPPY,  "VOLTY"
	npctrade DRAGONAIR,  DODRIO,     TRADE_DIALOGSET_HAPPY,  "DODODO"
	npctrade HAUNTER,    XATU,       TRADE_DIALOGSET_CASUAL, "QUETZACOA"
	npctrade CHANSEY,    AERODACTYL, TRADE_DIALOGSET_HAPPY,  "AERO"
	npctrade DUGTRIO,    MAGNETON,   TRADE_DIALOGSET_CASUAL, "TRIPHASE"
	assert_table_length 7

; writecmdqueue QUEUE (a word; Lot 15d): the queue is `cmdqueue TYPE, TABLE` (macros/scripts/gx_script.asm). A stone table is kept, as its bank and
; address in the Johto block's spare bytes, for GXStoneCheck; any other type is ignored. Carry clear: the script goes on.
GXSWriteCmdQueue:
	call GXScriptWord
	ld h, d
	ld l, e
	call GXScriptFarRead
	cp CMDQUEUE_STONETABLE
	jr z, .stone
	and a
	ret
.stone
	inc hl
	call GXScriptFarRead
	ld e, a
	inc hl
	call GXScriptFarRead
	ld d, a
	ld hl, JOHTO_STONE_TABLE
	ld a, [wGXScriptBank]
	call GXWriteByte
	inc hl
	ld a, e
	call GXWriteByte
	inc hl
	ld a, d
	call GXWriteByte
	and a
	ret

; ---------------------------------------------------------------------------------------------- specials (Lot 14v)

; setspecies SPECIES (a word): `setval` of a species (a Johto one does not fit a byte): the var gets its low byte, wCurPartySpeciesHi the
; high one, for the specials below that read a species from the var
GXSSetSpecies:
	call GXScriptWord
	ld a, d
	ld [wCurPartySpeciesHi], a
	ld a, e
	jp GXScriptSetVar

; the species word of setspecies: de
GXSpeciesOfVar:
	ld a, [wCurPartySpeciesHi]
	ld d, a
	ld a, [wGXScriptVar]
	ld e, a
	ret

GXSpecialFindPartyMon:
	call GXSpeciesOfVar
	call GXPartyHasSpecies
	jp GXScriptVarFromCarry

GXSpecialPlaySlowCry:
	call GXSpeciesOfVar
	ld a, d
	ld [wCurSpeciesHi], a
	ld a, e
	jp PlayCry

GXSpecialCheckFirstMonIsEgg:
	ld a, [wPartySpecies] ; species-lo ok (the list says EGG for an egg: $C5, a value no species of GX has as its low byte)
	cp EGG ; species-lo ok
	ld a, 1
	jr z, .set
	xor a
.set
	jp GXScriptSetVar

; the happiness of the first party member that is not an egg; its name in string buffer 3
GXSpecialFirstMonHappiness:
	ld c, 0
.find
	ld a, c
	call GetPartyMonSpecies16
	ld a, e
	cp EGG ; species-lo ok (an egg is EGG in the list and in GetPartyMonSpecies16)
	jr nz, .found
	inc c
	ld a, [wPartyCount]
	cp c
	jr nz, .find
	ret ; only eggs: the var stays
.found
	push bc
	ld a, d
	ld [wNamedObjectIndexHi], a
	ld a, e
	ld [wNamedObjectIndex], a
	call GetMonName
	ld hl, wNameBuffer
	ld de, wStringBuffer
	ld bc, NAME_LENGTH
	call CopyData
	pop bc
	ld a, c
	ld hl, wPartyMon1Happiness
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld a, [hl]
	jp GXScriptSetVar

; GX's Day Care keepers (scripts/Daycare.asm): the Gentleman for Crystal's man, the Granny for the lady
GXSpecialDayCareMan:
	ld de, DaycareGentlemanText
	ld a, BANK(DaycareGentlemanText)
	jp GXScriptPrint

GXSpecialDayCareLady:
	ld de, DaycareGrannyText
	ld a, BANK(DaycareGrannyText)
	jp GXScriptPrint

; the Odd Egg: one of the baby Pokemon of Johto, at random
GXSpecialGiveOddEgg:
	call Random
	and 7
	cp 7
	jr c, .pick
	xor a
.pick
	add a
	ld e, a
	ld d, 0
	ld hl, GXOddEggSpecies
	add hl, de
	ld a, [hli]
	ld [wCurPartySpecies], a
	ld a, [hl]
	ld [wCurPartySpeciesHi], a
	farcall GiveEggMon
	ld a, 0
	jr c, .set
	inc a
.set
	jp GXScriptSetVar

GXOddEggSpecies:
	dw PICHU, CLEFFA, IGGLYBUFF, SMOOCHUM, MAGBY, ELEKID, TYROGUE

; Crystal's MoveDeletion (Lot 15d): GX's Move Deleter, the party menu and the move list of Mr. Psychic's house, run as a text_asm through the VM's
; text stub like the Day Care keepers
GXSpecialMoveDeletion:
	ld de, JohtoMoveDeleterText
	ld a, BANK(JohtoMoveDeleterText)
	jp GXScriptPrint

JohtoMoveDeleterText:
	text_asm
	farcall MoveDeleter
	jp TextScriptEnd

; the coins box (Kanto's game corner's, at the top right)
GXSpecialCoinCaseBalance:
	farjp PrintPrizePrice

; a feature GX has not got: nothing happens and the script's var says "no"
GXSpecialParked:
	xor a
	jp GXScriptSetVar

; _2dmenu: the grid menu of Crystal's (Earl's Pokemon Academy: three rows of two). The data: flags, rows and columns (a nibble each), the
; spacing between columns, the far pointer of the strings (row by row). The D-pad moves the cursor over the grid, A answers the item
; (1-based, row by row), B answers 0.
GXS2DMenu:
	call GXScriptFlush
	call GXMenuRead
	ld a, [wGXMenu + MENU_COUNT]
	ld b, a
	swap a
	and $0f
	ld [wGXMenu + MENU_ROWS], a
	ld a, b
	and $0f
	ld [wGXMenu + MENU_COLS], a
	ld hl, wGXMenu + MENU_PTR ; the spacing, then the strings' far pointer (bank first)
	ld a, [hli]
	ld e, a
	ld d, [hl]
	ld h, d
	ld l, e
	ld a, [wGXMenu + MENU_BANK]
	ld b, a ; the header's bank, for the four bytes
	call GetFarByte
	inc hl
	ld [wGXMenu + MENU_SPACING], a
	ld a, b
	call GetFarByte
	inc hl
	ld [wGXMenu + MENU_BANK], a ; the strings' bank
	ld a, b
	call GetFarByte
	inc hl
	ld e, a
	ld a, b
	call GetFarByte
	ld d, a
	ld a, e
	ld [wGXMenu + MENU_PTR], a
	ld a, d
	ld [wGXMenu + MENU_PTR + 1], a
	call SaveScreenTilesToBuffer2
	ld a, [wGXMenu + MENU_X1]
	ld b, a
	ld a, [wGXMenu + MENU_Y1]
	ld c, a
	call GXMenuCell
	ld a, [wGXMenu + MENU_Y2]
	ld b, a
	ld a, [wGXMenu + MENU_Y1]
	ld c, a
	ld a, b
	sub c
	dec a
	ld b, a
	ld a, [wGXMenu + MENU_X2]
	ld c, a
	ld a, [wGXMenu + MENU_X1]
	ld d, a
	ld a, c
	sub d
	dec a
	ld c, a
	call TextBoxBorder
	ld a, [wGXMenu + MENU_ROWS] ; the items: rows * columns
	ld b, a
	ld a, [wGXMenu + MENU_COLS]
	ld c, a
	xor a
.mul
	add c
	dec b
	jr nz, .mul
	ld [wGXMenu + MENU_COUNT], a
	xor a
	ld [wGXMenu + MENU_ITEM], a
.draw
	ld a, [wGXMenu + MENU_ITEM]
	ld hl, wGXMenu + MENU_COUNT
	cp [hl]
	jr z, .drawn
	call GXMenuString
	ld a, [wGXMenu + MENU_ITEM]
	call GX2DCell ; b = x, c = y of the item's cursor cell
	inc b
	call GXMenuCell
	ld de, wStringBuffer
	call PlaceString
	ld hl, wGXMenu + MENU_ITEM
	inc [hl]
	jr .draw
.drawn
	ld a, [wGXMenu + MENU_DEFAULT]
	dec a
	ld [wGXMenu + MENU_ITEM], a
	call UpdateSprites
.cursor
	ld a, [wGXMenu + MENU_ITEM]
	call GX2DCell
	call GXMenuCell
	ld [hl], "▶"
	call DelayFrame
.input
	call DelayFrame
	call JoypadLowSensitivity
	ldh a, [hJoy5]
	bit B_PAD_A, a
	jr nz, .chosen
	bit B_PAD_B, a
	jr nz, .cancel
	ld b, a
	ld a, [wGXMenu + MENU_ITEM]
	ld c, a ; the item the cursor leaves
	bit B_PAD_RIGHT, b
	jr z, .notRight
	call GX2DColumn ; a = the column of c
	inc a
	ld hl, wGXMenu + MENU_COLS
	cp [hl]
	jr nc, .input
	inc c
	jr .move
.notRight
	bit B_PAD_LEFT, b
	jr z, .notLeft
	call GX2DColumn
	and a
	jr z, .input
	dec c
	jr .move
.notLeft
	bit B_PAD_DOWN, b
	jr z, .notDown
	ld a, [wGXMenu + MENU_COLS]
	add c
	ld c, a
	ld hl, wGXMenu + MENU_COUNT
	cp [hl]
	jr nc, .input
	jr .move
.notDown
	bit B_PAD_UP, b
	jr z, .input
	ld a, [wGXMenu + MENU_COLS]
	ld d, a
	ld a, c
	sub d
	jr c, .input
	ld c, a
.move
	push bc
	ld a, [wGXMenu + MENU_ITEM] ; erase the old cursor
	call GX2DCell
	call GXMenuCell
	ld [hl], " "
	pop bc
	ld a, c
	ld [wGXMenu + MENU_ITEM], a
	jr .cursor
.chosen
	ld a, [wGXMenu + MENU_ITEM]
	inc a
	jr .set
.cancel
	xor a
.set
	jp GXScriptSetVar

; a = a grid item -> b, c = the cell of its cursor (its string starts one cell right of it)
GX2DCell:
	call GX2DRowColumn ; d = row, e = column
	ld a, [wGXMenu + MENU_SPACING]
	ld b, a
	xor a
	inc e
.col
	dec e
	jr z, .colDone
	add b
	jr .col
.colDone
	ld b, a
	ld a, [wGXMenu + MENU_X1]
	add b
	inc a
	ld b, a ; x1 + 1 + column * spacing
	ld a, d
	add a
	ld c, a
	ld a, [wGXMenu + MENU_Y1]
	add c
	add 2
	ld c, a
	ret

; a = a grid item -> d = its row, e = its column
GX2DRowColumn:
	ld d, 0
	ld hl, wGXMenu + MENU_COLS
.sub
	cp [hl]
	jr c, .done
	sub [hl]
	inc d
	jr .sub
.done
	ld e, a
	ret

; c = a grid item: a = its column
GX2DColumn:
	ld a, c
	push de
	call GX2DRowColumn
	ld a, e
	pop de
	ret
