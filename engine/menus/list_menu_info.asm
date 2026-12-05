; Move info box under list menus (GX), see docs/move-info-box.md. In item lists
; (bag, PC, marts) on a TM / HM, and in move lists (tutor, reminder), a text box
; under the list shows the move: name, type, power / accuracy, PP / category.
; The rows under the list are saved in WRAM bank 3 once the list box is drawn,
; and put back when the cursor leaves a machine or the list closes, so callers
; find the screen as they left it.

DEF LIST_INFO_TOP EQU 12 ; the list box ends on row 12; the box is drawn like the mart's
DEF LIST_INFO_SIZE EQU (SCREEN_HEIGHT - LIST_INFO_TOP) * SCREEN_WIDTH

; scratch in wNameBuffer once the move name is placed (not wBuffer: the tutor's
; lists live there)
DEF wListInfoPower EQUS "wNameBuffer"
DEF wListInfoNumber EQUS "(wNameBuffer + 1)"
DEF wListInfoType EQUS "(wNameBuffer + 2)" ; (not wTempByteValue: it is wNamedObjectIndex)
DEF wListInfoTypeName EQUS "(wNameBuffer + 3)"

; DisplayListMenuID, right after the list box is drawn.
ListMenuSaveBottom::
	call ListMenuHasInfoBox
	ret z
	hlcoord 0, LIST_INFO_TOP
	ld de, W3_ListMenuBottomTiles
	jr ListMenuCopyBottom

ListMenuRestoreBottom:
	ld hl, W3_ListMenuBottomTiles
	decoord 0, LIST_INFO_TOP
; copy LIST_INFO_SIZE bytes from hl to de with WRAM bank 3 mapped (wTileMap is in
; WRAM0). Nothing is pushed while bank 3 is mapped: the stack lives in switchable
; WRAM (the interrupt wrapper saves and restores the bank).
ListMenuCopyBottom:
	ld bc, LIST_INFO_SIZE
	ld a, 3
	ldh [rWBK], a
.loop
	ld a, [hli]
	ld [de], a
	inc de
	dec bc
	ld a, b
	or c
	jr nz, .loop
	ld a, 1
	ldh [rWBK], a
	ret

; nz for the lists that can show the box: items and moves
ListMenuHasInfoBox:
	ld a, [wListMenuID]
	cp ITEMLISTMENU
	jr z, .yes
	cp PRICEDITEMLISTMENU
	jr z, .yes
	cp MACHINELISTMENU
	jr z, .yes
	cp MOVESLISTMENU
	jr z, .yes
	xor a
	ret
.yes
	or 1
	ret

; Replaces HandleMenuInput in the list menu loop: the box follows every cursor
; move, and the call returns for the keys the list handles (A, B, SELECT, up /
; down past the shown entries) with the pressed keys in e. A and B close the
; list: the rows under it are restored first.
ListMenuHandleInput::
	call ListMenuUpdateInfoBox ; new entries after a scroll or a swap
.loop
	ld a, [wCurrentMenuItem]
	push af
	call HandleMenuInput
	call PlaceMenuCursor
	pop bc
	ld a, [wCurrentMenuItem]
	cp b
	jr z, .notMoved
	call ListMenuUpdateInfoBox
	jr .loop
.notMoved
	ldh a, [hJoy5]
	ld e, a
	and PAD_A | PAD_B
	ret z
	call ListMenuHasInfoBox
	ret z
	push de
	call ListMenuRestoreBottom
	call UpdateSprites
	pop de
	ret

ListMenuUpdateInfoBox:
	call ListMenuHasInfoBox
	ret z
	call ListMenuMoveUnderCursor
	and a
	jr z, .restore
	call DrawListMenuInfoBox
	jp UpdateSprites ; overworld sprites under the box are hidden
.restore
	call ListMenuRestoreBottom
	jp UpdateSprites

; a = move of the entry under the cursor (0: not a move, or CANCEL)
ListMenuMoveUnderCursor:
	ld a, [wListScrollOffset]
	ld c, a
	ld a, [wCurrentMenuItem]
	add c
	ld c, a
	ld a, [wListCount]
	cp c
	jr z, .none ; CANCEL
	jr c, .none
	ld b, 0
	ld a, [wListMenuID]
	cp ITEMLISTMENU
	jr nz, .oneByte
	sla c ; (item, quantity) pairs
.oneByte
	ld a, [wListPointer]
	ld l, a
	ld a, [wListPointer + 1]
	ld h, a
	inc hl ; skip the count
	add hl, bc
	ld a, [wListMenuID]
	cp MOVESLISTMENU
	ld a, [hl]
	ret z
	ld c, a
	ld a, [wListMenuID]
	cp MACHINELISTMENU
	jr nz, .none
; a machine (Lot 15d): its number to its move (a move of 256 and above: the high bit in wMoveArgHi, as a Reminder entry)
	ld a, c
	ld [wTempTMHM], a
	predef TMToMove
	ld a, [wMoveNumHi]
	ld [wMoveArgHi], a
	ld a, [wTempTMHM]
	ret
.none
	xor a
	ret

; a = move
DrawListMenuInfoBox:
	call RemindEntryToMove ; GX 11.5: an entry of the Reminder's list for a move of 256 and above: a = its low byte, wMoveArgHi = 1
	ld [wNamedObjectIndex], a
	push af
	ld a, [wMoveArgHi]
	ld [wMoveSpare], a ; the high bit, for the lookups below (cleared at the end)
	hlcoord 0, LIST_INFO_TOP
	lb bc, 4, SCREEN_WIDTH - 2
	call TextBoxBorder
; the list box stays on top, as over the mart's text box
	hlcoord 4, LIST_INFO_TOP
	ld a, '└'
	ld [hli], a
	ld a, '─'
	ld c, 14
	call TextBoxBorder.PlaceChars
	ld [hl], '┘'
	call GetMoveName ; move-lo ok (wMoveArgHi comes from RemindEntryToMove)
	hlcoord 1, LIST_INFO_TOP + 1
	ld de, wNameBuffer
	call PlaceString ; wNameBuffer is scratch from here (the list renames on exit)
	hlcoord 1, LIST_INFO_TOP + 2
	ld de, .TypeText
	call PlaceString
	hlcoord 1, LIST_INFO_TOP + 3
	ld de, .PowerText
	call PlaceString
	hlcoord 10, LIST_INFO_TOP + 3
	ld de, .AccuracyText
	call PlaceString
	hlcoord 1, LIST_INFO_TOP + 4
	ld de, .PPText
	call PlaceString
; move data
	ld a, [wMoveSpare]
	ld [wMoveArgHi], a
	pop af
	call MoveRowPointer
	push hl
	ld bc, MOVE_TYPE
	add hl, bc
	ld a, BANK(Moves)
	call GetFarByte
	ld [wListInfoType], a ; for the category
	hlcoord 6, LIST_INFO_TOP + 2
	ld a, [wNamedObjectIndex]
	cp HIDDEN_POWER
	jr z, .variableType ; its type depends on the DVs of the mon that uses it
	ld a, [wListInfoType]
	call PlaceTypeName
	jr .typeDone
.variableType
	ld de, ListInfoVariableText
	call PlaceString
.typeDone
; power: "---" for status and fixed-damage moves (1 in the data)
	pop hl
	push hl
	ld bc, MOVE_POWER
	add hl, bc
	ld a, BANK(Moves)
	call GetFarByte
	ld [wListInfoPower], a
	cp 2
	jr nc, .power
	hlcoord 5, LIST_INFO_TOP + 3
	ld de, .NoPowerText
	call PlaceString
	jr .accuracy
.power
	hlcoord 5, LIST_INFO_TOP + 3
	ld de, wListInfoPower
	lb bc, 1, 3
	call PrintNumber
.accuracy
	pop hl
	push hl
	ld bc, MOVE_ACC
	add hl, bc
	ld a, BANK(Moves)
	call GetFarByte
	call AccuracyToPercent
	ld [wListInfoNumber], a
	hlcoord 14, LIST_INFO_TOP + 3
	ld de, wListInfoNumber
	lb bc, 1, 3
	call PrintNumber
	ld a, '%'
	ldcoord_a 17, LIST_INFO_TOP + 3
; PP
	pop hl
	push hl
	ld bc, MOVE_PP
	add hl, bc
	ld a, BANK(Moves)
	call GetFarByte
	ld [wListInfoNumber], a
	hlcoord 6, LIST_INFO_TOP + 4
	ld de, wListInfoNumber
	lb bc, 1, 2
	call PrintNumber
; category with the current battle rules
	pop hl
	ld bc, MOVE_EFFECT
	add hl, bc
	ld a, BANK(Moves)
	call GetFarByte
	call MoveCategoryText
	xor a
	ld [wMoveSpare], a
	hlcoord 10, LIST_INFO_TOP + 4
	jp PlaceString

.TypeText:
	db "TYPE/@"
.PowerText:
	db "PUI/@"
.AccuracyText:
	db "PRE/@"
.PPText:
	db "PP/@"
.NoPowerText:
	db "---@"

; a = move effect, [wListInfoPower] = power, [wListInfoType] = type,
; [wNamedObjectIndex] = move -> de = "PHYSIQUE", "SPECIAL" or "STATUT".
; Same split as IsSpecialAttack: by type with GEN 1 rules, by move with MODERN.
MoveCategoryText:
	ld b, a
	ld a, [wListInfoPower]
	and a
	jr nz, .damaging
	ld a, b
	cp SPECIAL_DAMAGE_EFFECT ; Night Shade has no power but deals damage
	jr z, .damaging
	cp BIDE_EFFECT
	jr z, .damaging
	ld de, .StatusText
	ret
.damaging
	call ModernRulesActive
	jr nz, .byMove
	ld a, [wNamedObjectIndex]
	cp HIDDEN_POWER
	ld de, ListInfoVariableText ; by type with GEN 1, and its type is not known here
	ret z
	ld a, [wListInfoType]
	cp SPECIAL
	jr nc, .special
	jr .physical
.byMove
	ld a, [wNamedObjectIndex]
	dec a
	ld c, a
	srl a
	srl a
	srl a
	ld e, a
	ld d, 0
	ld a, [wMoveSpare]
	ld [wMoveArgHi], a
	call SpecialMoveFlagsPointer ; GX 11.5: the table of the new moves for a move of 256 and above
	add hl, de
	ld a, BANK(SpecialMoveFlags)
	call GetFarByte
	ld b, a
	ld a, c
	and 7
	inc a
.shift
	rrc b ; carry = bit (move - 1) % 8
	dec a
	jr nz, .shift
	jr c, .special
.physical
	ld de, .PhysicalText
	ret
.special
	ld de, .SpecialText
	ret

.PhysicalText:
	db "PHYSIQUE@"
.SpecialText:
	db "SPECIAL@"
.StatusText:
	db "STATUT@"

ListInfoVariableText:
	db "VARIABLE@" ; Hidden Power's type (and its category with GEN 1)

; a = accuracy (0-255, as in the move data) -> a = percent, rounded: the data
; stores percent * 255 / 100 truncated, so rounding gives the percent back
AccuracyToPercent::
	ld c, a
	ld b, 0
	ld hl, 255 / 2
	ld a, 100
.multiply
	add hl, bc
	dec a
	jr nz, .multiply
	ld bc, -255
	ld e, 0
.divide
	add hl, bc
	jr nc, .done
	inc e
	jr .divide
.done
	ld a, e
	ret

; Battle move box (PrintMoveAccuracy): [wNameBuffer] = accuracy of the player's
; move in percent, rounded. (wNameBuffer is free while the FIGHT menu waits.)
StorePlayerMoveAccuracyPercent::
	callfar DrawMegaIndicator ; GX: FIGHT menu, Mega Evolution chosen (START)
	ld a, [wPlayerMoveAccuracy]
	call AccuracyToPercent
	ld [wNameBuffer], a
	ret

; a = type, hl = where to print its name (TypeNames is in another bank)
PlaceTypeName:
	push hl
	add a
	ld c, a
	ld b, 0
	ld hl, TypeNames
	add hl, bc
	ld a, BANK(TypeNames)
	call GetFarByte
	ld e, a
	inc hl
	ld a, BANK(TypeNames)
	call GetFarByte
	ld h, a
	ld l, e
	ld de, wListInfoTypeName
.copy
	ld a, BANK(TypeNames)
	call GetFarByte
	ld [de], a
	inc hl
	inc de
	cp '@'
	jr nz, .copy
	pop hl
	ld de, wListInfoTypeName
	jp PlaceString
