; The script VM, Lot 12.3: trainers (Crystal's johto_trainer header: docs/johto-map-header-v2.md 7.2) and wild Pokemon, objects that
; look at each other. Included in the VM's section (engine/gx/script_vm.asm). Same handler contract as the core.

; ---------------------------------------------------------------------------------------------- the trainer header

; wGXScriptTrainerHdr points, in the map's bank, at a johto_trainer header: +0 beaten flag (word), +2 class, +3 party number,
; +4 seen text, +6 win text, +8 loss text, +10 the script after the battle.

; a = an offset in the header -> a = the byte. Clobbers bc, hl.
GXHdrRead:
	ld c, a
	ld b, 0
	ld hl, wGXScriptTrainerHdr
	ld a, [hli]
	ld h, [hl]
	ld l, a
	add hl, bc
	push hl
	call GXMapBank
	pop hl
	jp GetFarByte

; a = an offset -> de = the word there. Clobbers a, bc, hl.
GXHdrWord:
	push af
	call GXHdrRead
	ld e, a
	pop af
	inc a
	call GXHdrRead
	ld d, a
	ret

; de = the win text (0 = none): the battle prints it after the fight when the bit is set
GXSetEndBattlePrint:
	ld hl, wStatusFlags3
	res BIT_PRINT_END_BATTLE_TEXT, [hl]
	ld a, d
	or e
	ret z
	set BIT_PRINT_END_BATTLE_TEXT, [hl]
	ret

; the trainer of the header: its class and party for startbattle, its win and loss texts for the battle
GXSLoadTempTrainer:
	ld a, 2
	call GXHdrRead
	inc a
	ld [wGXScriptTrainer], a
	ld a, 3
	call GXHdrRead
	ld [wTrainerNo], a
	ld a, 8
	call GXHdrWord
	ld a, d
	ld [wEndBattleLoseTextPointer], a
	ld a, e
	ld [wEndBattleLoseTextPointer + 1], a
	ld a, 6
	call GXHdrWord
	ld a, d
	ld [wEndBattleWinTextPointer], a
	ld a, e
	ld [wEndBattleWinTextPointer + 1], a
	call GXMapBank
	ld [wEndBattleTextRomBank], a
	call GXSetEndBattlePrint
	and a
	ret

; winlosstext win, loss: texts of the script's bank (the fights a script starts itself: the rival, a leader)
GXSWinLossText:
	call GXScriptWord
	ld a, d
	ld [wEndBattleWinTextPointer], a
	ld a, e
	ld [wEndBattleWinTextPointer + 1], a
	push de
	call GXScriptWord
	ld a, d
	ld [wEndBattleLoseTextPointer], a
	ld a, e
	ld [wEndBattleLoseTextPointer + 1], a
	ld a, [wGXScriptBank]
	ld [wEndBattleTextRomBank], a
	pop de
	call GXSetEndBattlePrint
	and a
	ret

; trainertext 0 seen, 1 win, 2 loss: the header's text in the open box
GXSTrainerText:
	call GXScriptByte
	add a
	add 4
	call GXHdrWord
	call GXMapBank
	jp GXScriptPrint

; trainerflagaction 0 reset, 1 set, 2 check the header's beaten flag (the var is 1 when set). Setting it marks "just battled".
GXSTrainerFlagAction:
	call GXScriptByte
	ldh [hLoadSpriteTemp1], a
	xor a
	call GXHdrWord
	call GXEventAddress
	ld c, a
	ldh a, [hLoadSpriteTemp1]
	cp CHECK_FLAG
	jr z, .check
	and a ; RESET_FLAG
	jr z, .reset
	ld a, [hl]
	or c
	ld [hl], a
	ld hl, wGXScriptFlags2
	set GXS2_BATTLED, [hl]
	and a
	ret
.reset
	ld a, c
	cpl
	and [hl]
	ld [hl], a
	and a
	ret
.check
	ld a, [hl]
	and c
	jr z, .clear
	ld a, 1
.clear
	jp GXScriptSetVar

; the script the header names, in the map's bank (a header without one ends here)
GXSScriptTalkAfter:
	ld a, 10
	call GXHdrWord
	ld a, d
	or e
	jp z, GXSEnd
	call GXMapBank
	jp GXScriptJumpFar

GXSEndIfJustBattled:
	ld a, [wGXScriptFlags2]
	bit GXS2_BATTLED, a
	jr z, .no
	jp GXSEnd
.no
	and a
	ret

GXSCheckJustBattled:
	ld a, [wGXScriptFlags2]
	bit GXS2_BATTLED, a
	ld a, 0
	jp z, GXScriptSetVar
	inc a
	jp GXScriptSetVar

; loadwildmon species (word), level: the battle starts at the next overworld iteration; startbattle then waits for it
GXSLoadWildMon:
	call GXScriptWord
	call GXScriptByte
	ld [wCurEnemyLevel], a
	ld a, d
	ld [wCurOpponentHi], a
	ld a, e
	ld [wCurOpponent], a ; species-lo ok
	and a
	ret

; ---------------------------------------------------------------------------------------------- objects that look at each other

GXSSetLastTalked:
	call GXScriptByte
	ld [wGXScriptTalked], a
	and a
	ret

; a = an object (0 = the player): d = its y, e = its x. Keeps bc.
GXObjCell:
	and a
	jr nz, .npc
	ld a, [wYCoord]
	ld d, a
	ld a, [wXCoord]
	ld e, a
	ret
.npc
	swap a
	add SPRITESTATEDATA2_MAPY
	ld l, a
	ld h, HIGH(wSpriteStateData2)
	ld a, [hli]
	sub 4
	ld d, a
	ld a, [hl]
	sub 4
	ld e, a
	ret

; a = |a|
GXAbs:
	bit 7, a
	ret z
	cpl
	inc a
	ret

; faceobject a, b: the object a turns towards the object b, the larger axis deciding (ties: vertical)
GXSFaceObject:
	call GXScriptObjArg
	ld b, a
	call GXScriptObjArg
	call GXObjCell
	push de ; the target's cell
	ld a, b
	call GXObjCell
	pop hl
	ld a, h
	sub d
	ld h, a ; dy
	ld a, l
	sub e
	ld l, a ; dx
	ld a, h
	call GXAbs
	ld d, a
	ld a, l
	call GXAbs
	cp d
	jr c, .vertical
	jr z, .vertical
	bit 7, l
	ld c, RIGHT - DOWN
	jr z, .turn
	dec c ; LEFT
	jr .turn
.vertical
	bit 7, h
	ld c, UP - DOWN
	jr nz, .turn
	dec c ; DOWN
.turn
	ld a, b
	call GXTurnObject
	and a
	ret

; trainerwalk: the trainer that saw the player (the last talked-to object) walks up to him, as far as the cell next to him
GXSTrainerWalk:
	call GXScriptFlush
	ld a, [wGXScriptTalked]
	and a
	ret z
	ld b, a
	call GXObjCell
	ld a, [wYCoord]
	sub d
	ld d, a ; dy
	ld a, [wXCoord]
	sub e
	ld e, a ; dx
	jr z, .vertical
; along the row
	bit 7, e
	ld c, RIGHT - DOWN
	jr z, .count
	dec c ; LEFT
	ld a, e
	call GXAbs
	jr .have
.vertical
	bit 7, d
	ld c, UP - DOWN
	jr nz, .up
	dec c ; DOWN
.up
	ld a, d
	call GXAbs
	jr .have
.count
	ld a, e
.have
	dec a ; the cell next to the player
	ret z
	ret c
	push bc
	ld c, a
	ld hl, wNPCMovementDirections
	pop de ; d = the object, e = the direction (c of the push)
	ld a, e
	rrca
	rrca ; NPC_MOVEMENT_DOWN..RIGHT = direction << 6
	ld e, a
.fill
	ld [hl], e
	inc hl
	dec c
	jr nz, .fill
	ld [hl], -1
	ld a, d
	ldh [hSpriteIndex], a
	ld de, wNPCMovementDirections
	call MoveSprite
	ld a, GXS_WAIT_NPC << GXS_WAIT_SHIFT
	jp GXScriptYield
