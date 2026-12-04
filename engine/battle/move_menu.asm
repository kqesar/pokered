; B11.1 (P2): the FIGHT / Mimic / move-reminder menu out of the Battle Core (bank $0f), to give the Battle Core room
; for the wider species and move ids of 11.4 / 11.5. Nothing here is time-critical: the menu waits for the player's
; buttons. MainInBattleLoop and the callers in other banks reach MoveSelectionMenu with callfar (it returns its flags:
; callfar keeps them, and a is not read after the call). The three Battle Core routines it needs are reached with
; callfar as well: PrintMoveEffectivenessMarks, GetCurrentMove and IsSpecialAttackFar (docs/johto-engine-plan.md,
; "11.1 as built: P2 and R4").

MoveSelectionMenu:
	ld a, [wMoveMenuType]
	dec a
	jp z, .mimicmenu
	dec a
	jp z, .relearnmenu
	jr .regularmenu

.loadmoves
	ld de, wMoves ; move-lo ok (the list copy: wMovesHi was set by the caller)
	ld bc, NUM_MOVES
	call CopyData
	callfar FormatMovesString
	ret

.writemoves
	ld de, wMovesString
	ldh a, [hUILayoutFlags]
	set BIT_SINGLE_SPACED_LINES, a
	ldh [hUILayoutFlags], a
	call PlaceString
	ldh a, [hUILayoutFlags]
	res BIT_SINGLE_SPACED_LINES, a
	ldh [hUILayoutFlags], a
	ret

.regularmenu
	call AnyMoveToSelect
	ret z
	ld a, [wBattleMonMovesHi] ; GX 11.5: the names of FormatMovesString take the high bits from wMovesHi
	ld [wMovesHi], a
	ld hl, wBattleMonMoves
	call .loadmoves
	; GX (B8.2): the box starts one column to the left (3, not 4) so that a 13-letter move
	; name (columns 5-17) clears the effectiveness mark of column 18
	hlcoord 3, 12
	ld b, 4
	ld c, 15
	di ; out of pure coincidence, it is possible for vblank to occur between the di and ei
	   ; so it is necessary to put the di ei block to not cause tearing
	call TextBoxBorder
	hlcoord 3, 12
	ld [hl], '─'
	hlcoord 10, 12
	ld [hl], '┘'
	ei
	hlcoord 5, 13
	call .writemoves
	callfar PrintMoveEffectivenessMarks ; stays in the Battle Core: it needs TypeEffects' bank
	ld b, $4
	ld a, $c
	jr .menuset
.mimicmenu
	ld a, [wEnemyMonMovesHi]
	ld [wMovesHi], a
	ld hl, wEnemyMonMoves
	call .loadmoves
	hlcoord 0, 7
	ld b, 4
	ld c, 14
	call TextBoxBorder
	hlcoord 2, 8
	call .writemoves
	ld b, $1
	ld a, $7
	jr .menuset
.relearnmenu
	ld a, [wWhichPokemon]
	ld hl, wPartyMon1Moves
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	push hl
	ld bc, MON_BALL - MON_MOVES
	add hl, bc
	ld a, [hl]
	ld [wMovesHi], a
	pop hl
	call .loadmoves
	hlcoord 4, 7
	ld b, 4
	ld c, 14
	call TextBoxBorder
	hlcoord 6, 8
	call .writemoves
	ld b, $5
	ld a, $7
.menuset
	ld hl, wTopMenuItemY
	ld [hli], a ; wTopMenuItemY
	ld a, b
	ld [hli], a ; wTopMenuItemX
	ld a, [wMoveMenuType]
	cp $1
	jr z, .selectedmoveknown
	ld a, $1
	jr nc, .selectedmoveknown
	ld a, [wPlayerMoveListIndex]
	inc a
.selectedmoveknown
	ld [hli], a ; wCurrentMenuItem
	inc hl ; wTileBehindCursor untouched
	ld a, [wNumMovesMinusOne]
	inc a
	inc a
	ld [hli], a ; wMaxMenuItem
	ld a, [wMoveMenuType]
	dec a
	ld b, PAD_UP | PAD_DOWN | PAD_A
	jr z, .matchedkeyspicked
	dec a
	ld b, PAD_UP | PAD_DOWN | PAD_A | PAD_B
	jr z, .matchedkeyspicked
	ld a, [wLinkState]
	cp LINK_STATE_BATTLING
	jr z, .matchedkeyspicked
	; Disable left, right, and START buttons in regular battles.
	ld a, [wStatusFlags7]
	bit BIT_TEST_BATTLE, a
	ld b, ~(PAD_LEFT | PAD_RIGHT) ; GX: START = Mega Evolution
	jr z, .matchedkeyspicked
	ld b, PAD_CTRL_PAD | PAD_BUTTONS
.matchedkeyspicked
	ld a, b
	ld [hli], a ; wMenuWatchedKeys
	ld a, [wMoveMenuType]
	cp $1
	jr z, .movelistindex1
	ld a, [wPlayerMoveListIndex]
	inc a
.movelistindex1
	ld [hl], a
; fallthrough

SelectMenuItem:
	ld a, [wMoveMenuType]
	and a
	jr z, .battleselect
	dec a
	jr nz, .select
	hlcoord 1, 14
	ld de, WhichTechniqueString
	call PlaceString
	jr .select
.battleselect
	; Hide move swap cursor in TestBattle.
	ld a, [wStatusFlags7]
	bit BIT_TEST_BATTLE, a
	; This causes PrintMenuItem to not run in TestBattle.
	; MoveSelectionMenu still draws part of its window, an issue
	; which did not seem to exist in the Japanese versions.
	jr nz, .select
	call PrintMenuItem
	ld a, [wMenuItemToSwap]
	and a
	jr z, .select
	hlcoord 4, 13
	dec a
	ld bc, SCREEN_WIDTH
	call AddNTimes
	ld [hl], '▷'
.select
	ld hl, hUILayoutFlags
	set BIT_DOUBLE_SPACED_MENU, [hl]
	call HandleMenuInput
	ld hl, hUILayoutFlags
	res BIT_DOUBLE_SPACED_MENU, [hl]
	bit B_PAD_UP, a
	jp nz, SelectMenuItem_CursorUp
	bit B_PAD_DOWN, a
	jp nz, SelectMenuItem_CursorDown
	bit B_PAD_SELECT, a
	jp nz, SwapMovesInMenu
	bit B_PAD_START, a ; GX: Mega Evolution on / off
	jr nz, .megaToggle
	bit B_PAD_B, a
	push af
	xor a
	ld [wMenuItemToSwap], a
	ld a, [wCurrentMenuItem]
	dec a
	ld [wCurrentMenuItem], a
	ld b, a
	ld a, [wMoveMenuType]
	dec a ; if not mimic
	jr nz, .notB
	pop af
	ret
.notB
	dec a
	ld a, b
	ld [wPlayerMoveListIndex], a
	jr nz, .moveselected
	pop af
	ret
.moveselected
	pop af
	ret nz
	ld hl, wBattleMonPP
	ld a, [wCurrentMenuItem]
	ld c, a
	ld b, $0
	add hl, bc
	ld a, [hl]
	and PP_MASK
	jr z, .noPP
	ld a, [wPlayerDisabledMove]
	swap a
	and $f
	dec a
	cp c
	jr z, .disabled
	ld a, [wPlayerBattleStatus3]
	bit TRANSFORMED, a
	jr nz, .transformedMoveSelected
.transformedMoveSelected ; pointless
	; Allow moves copied by Transform to be used.
	ld a, [wCurrentMenuItem]
	ld c, a
	call SetPlayerSelectedMove9
	xor a
	ret
.megaToggle
	callfar CyclePlayerMegaChoice
	jp SelectMenuItem
.disabled
	ld hl, MoveDisabledText
	jr .print
.noPP
	ld hl, MoveNoPPText
.print
	call PrintText
	call LoadScreenTilesFromBuffer1
	jp MoveSelectionMenu

MoveNoPPText:
	text_far _MoveNoPPText
	text_end

MoveDisabledText:
	text_far _MoveDisabledText
	text_end

WhichTechniqueString:
	db "Quelle technique?"
	next "                 @"

SelectMenuItem_CursorUp:
	ld a, [wCurrentMenuItem]
	and a
	jp nz, SelectMenuItem
	call EraseMenuCursor
	ld a, [wNumMovesMinusOne]
	inc a
	ld [wCurrentMenuItem], a
	jp SelectMenuItem

SelectMenuItem_CursorDown:
	ld a, [wCurrentMenuItem]
	ld b, a
	ld a, [wNumMovesMinusOne]
	inc a
	inc a
	cp b
	jp nz, SelectMenuItem
	call EraseMenuCursor
	ld a, $1
	ld [wCurrentMenuItem], a
	jp SelectMenuItem

AnyMoveToSelect:
; return z and Struggle as the selected move if all moves have 0 PP and/or are disabled
	ld a, STRUGGLE
	ld [wPlayerSelectedMove], a
	xor a
	ld [wPlayerSelectedMoveHi], a
	ld a, [wPlayerDisabledMove]
	and a
	ld hl, wBattleMonPP
	jr nz, .handleDisabledMove
	ld a, [hli]
	or [hl]
	inc hl
	or [hl]
	inc hl
	or [hl]
	and PP_MASK
	ret nz
	jr .noMovesLeft
.handleDisabledMove
	swap a
	and $f ; get disabled move
	ld b, a
	ld d, NUM_MOVES + 1
	xor a
.handleDisabledMovePPLoop
	dec d
	jr z, .allMovesChecked
	ld c, [hl] ; get move PP
	inc hl
	dec b ; is this the disabled move?
	jr z, .handleDisabledMovePPLoop ; if so, ignore its PP value
	or c
	jr .handleDisabledMovePPLoop
.allMovesChecked
	and a ; any PP left?
	ret nz ; return if a move has PP left
.noMovesLeft
	ld hl, NoMovesLeftText
	call PrintText
	ld c, 60
	call DelayFrames
	xor a
	ret

NoMovesLeftText:
	text_far _NoMovesLeftText
	text_end

SwapMovesInMenu:
	ld a, [wMenuItemToSwap]
	and a
	jp z, .noMenuItemSelected
	ld hl, wBattleMonMoves
	call .swapBytes ; swap moves
	ld hl, wBattleMonMovesHi
	call .swapHiBits ; GX 11.5: and their high bits
	ld hl, wBattleMonPP
	call .swapBytes ; swap move PP
; update the index of the disabled move if necessary
	ld hl, wPlayerDisabledMove
	ld a, [hl]
	swap a
	and $f
	ld b, a
	ld a, [wCurrentMenuItem]
	cp b
	jr nz, .next
	ld a, [hl]
	and $f
	ld b, a
	ld a, [wMenuItemToSwap]
	swap a
	add b
	ld [hl], a
	jr .swapMovesInPartyMon
.next
	ld a, [wMenuItemToSwap]
	cp b
	jr nz, .swapMovesInPartyMon
	ld a, [hl]
	and $f
	ld b, a
	ld a, [wCurrentMenuItem]
	swap a
	add b
	ld [hl], a
.swapMovesInPartyMon
	ld hl, wPartyMon1Moves ; move-lo ok (the high bits are read from byte 25 below)
	ld a, [wPlayerMonNumber]
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	push hl
	call .swapBytes ; swap moves
	pop hl
	push hl
	ld bc, MON_BALL - MON_MOVES
	add hl, bc
	call .swapHiBits
	pop hl
	ld bc, MON_PP - MON_MOVES
	add hl, bc
	call .swapBytes ; swap move PP
	xor a
	ld [wMenuItemToSwap], a ; deselect the item
	jp MoveSelectionMenu
.swapHiBits
	; hl -> a packed byte of move high bits (byte MON_BALL or wBattleMonMovesHi): swap the bits of the two slots
	ld a, [wMenuItemToSwap]
	dec a
	ld b, a
	ld a, [wCurrentMenuItem]
	dec a
	ld c, a
	jp SwapMoveHiBits
.swapBytes
	push hl
	ld a, [wMenuItemToSwap]
	dec a
	ld c, a
	ld b, 0
	add hl, bc
	ld d, h
	ld e, l
	pop hl
	ld a, [wCurrentMenuItem]
	dec a
	ld c, a
	ld b, 0
	add hl, bc
	ld a, [de]
	ld b, [hl]
	ld [hl], a
	ld a, b
	ld [de], a
	ret
.noMenuItemSelected
	ld a, [wCurrentMenuItem]
	ld [wMenuItemToSwap], a ; select the current menu item for swapping
	jp MoveSelectionMenu

PrintMenuItem:
	xor a
	ldh [hAutoBGTransferEnabled], a
	hlcoord 0, 8
	ld b, 3
	ld c, 9
	call TextBoxBorder
	ld a, [wPlayerDisabledMove]
	and a
	jr z, .notDisabled
	swap a
	and $f
	ld b, a
	ld a, [wCurrentMenuItem]
	cp b
	jr nz, .notDisabled
	hlcoord 1, 10
	ld de, DisabledText
	call PlaceString
	jp .moveDisabled
.notDisabled
	ld hl, wCurrentMenuItem
	dec [hl]
	xor a
	ldh [hWhoseTurn], a
	ld a, [wCurrentMenuItem]
	ld c, a ; which item in the menu is the cursor pointing to? (0-3)
	call SetPlayerSelectedMove9 ; update wPlayerSelectedMove even if the move
	                            ; isn't actually selected (just pointed to by the cursor)
	ld a, [wPlayerMonNumber]
	ld [wWhichPokemon], a
	ld a, BATTLE_MON_DATA
	ld [wMonDataLocation], a
	callfar GetMaxPP
	ld hl, wCurrentMenuItem
	ld c, [hl]
	inc [hl]
	ld b, $0
	ld hl, wBattleMonPP
	add hl, bc
	ld a, [hl]
	and PP_MASK
	ld [wBattleMenuCurrentPP], a
; print TYPE/<type> and <curPP>/<maxPP>
	hlcoord 1, 9
	;ld de, TypeText
	;call PlaceString
	hlcoord 1, 11
	ld de, PPText
    call PlaceString
	hlcoord 7, 11
	ld [hl], '/'

	hlcoord 9, 10
	ld de, PercentText
	call PlaceString

	hlcoord 5, 11
	ld de, wBattleMenuCurrentPP
	lb bc, 1, 2
	call PrintNumber

	hlcoord 8, 11
	ld de, wMaxPP
	lb bc, 1, 2
	call PrintNumber

	callfar GetCurrentMove

	hlcoord 1, 9
	predef PrintMoveType

	hlcoord 1, 10
	call PrintMoveCategory ; GX: P / S / - before the power

	hlcoord 2, 10
	call PrintMovePower

	hlcoord 6, 10
	call PrintMoveAccuracy
.moveDisabled
	ld a, $1
	ldh [hAutoBGTransferEnabled], a
	jp Delay3

DisabledText:
	db "NON DISP.@"

TypeText:
	db "TYPE@"

PPText:
	db "PP:@"

PercentText:
	db "%@"

; GX: category of the move under the cursor, with the current battle rules
; (by type with GEN 1, by move with MODERN): P physical, S special, - status.
; Night Shade and Bide have no power but deal damage (as in the list info box).
PrintMoveCategory:
	ld a, [wPlayerMovePower]
	and a
	jr nz, .damaging
	ld a, [wPlayerMoveEffect]
	cp SPECIAL_DAMAGE_EFFECT
	jr z, .damaging
	cp BIDE_EFFECT
	ld a, "-"
	jr nz, .gotLetter
.damaging
	push hl
	callfar IsSpecialAttackFar ; (callfar loses hl: the wrapper loads the move's type and number itself)
	pop hl
	ld a, "P"
	jr nc, .gotLetter
	ld a, "S"
.gotLetter
	ld [hl], a
	ret

; GX: "---" for fixed-damage moves (power 1, Night Shade, Bide) as in the list box;
; nothing for status moves: their "-" category says it ("----" would read badly)
PrintMovePower:
	ld a, [wPlayerMovePower]
	cp 2
	jr nc, .number
	and a
	jr nz, .noPower
	ld a, [wPlayerMoveEffect]
	cp SPECIAL_DAMAGE_EFFECT
	jr z, .noPower
	cp BIDE_EFFECT
	ret nz
.noPower
	ld de, NoMovePowerText
	jp PlaceString
.number
	ld de, wPlayerMovePower
	lb bc, 1, 3
	jp PrintNumber

NoMovePowerText:
	db "---@"

PrintMoveAccuracy:
	push hl
	callfar StorePlayerMoveAccuracyPercent ; GX: rounded (the data truncates: 70 % read 69 %)
	pop hl
	ld de, wNameBuffer ; (it used to write over the byte before wPlayerMovePower)
	lb bc, 1, 3
	jp PrintNumber
