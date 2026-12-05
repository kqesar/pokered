; The per-frame part of a Johto map's events (Lot 12.3): coord events at the end of a step, the scene script, trainer sight; and the
; routines the standard item-ball and hidden-item scripts call. In the VM's section (after script_vm_bridge.asm).

; ---------------------------------------------------------------------------------------------- the tick

; GXScriptCoordEvents' region-1 branch (no script running, the pad free, no step in progress). Crystal's order inside a frame: the
; trainers that see the player, a coord event of the cell a step just ended on, then the scene script.
GXR1Events:
	ld a, [wCurMap] ; region: aware, GXR1Events runs in region 1 only
	ld hl, wGXScriptCoordMap
	cp [hl]
	ret nz ; wCurMap is set at the start of a warp, before the header of the new map is loaded: its events are not here yet
	ld hl, wGXScriptFlags2
	bit GXS2_ARRIVED, [hl]
	jr z, .normal
	res GXS2_ARRIVED, [hl]
	call GXRecordCell ; the player stands where a warp, a load or a battle put him: events are off for that cell
	jr .scene
.normal
	call GXStoneCheck
	ret c
	call GXTrainerSight
	ret c
	call GXCellChanged
	jr z, .scene
	call GXRecordCell
	call GXCoordEvents
	ret c
.scene
	ld a, [wGXScriptFlags2]
	bit GXS2_SCENE, a
	ret z
	xor a
	call GXEvLocate
	ld a, [wGXScriptScene]
	ld e, a
	ld d, 0
	inc hl
	add hl, de
	add hl, de
	call GXEvWord
	ld h, d
	ld l, e
	ld a, b
	call GXScriptBegin
	jp GXScriptRun

; Crystal's CMDQUEUE_STONETABLE (Lot 15d): the map's stone table is a list of rows (warp, object, script); an object that is not hidden and
; stands on the cell of the warp runs its script (a Strength boulder pushed into a hole: Ice Path B1F, Blackthorn's gym). Looked at once per
; frame, while the player stands still. Carry = a script started.
GXStoneCheck:
	ld hl, JOHTO_STONE_TABLE
	call GXReadByte
	and a
	ret z ; no stone table on this map
	ld b, a
	inc hl
	call GXReadByte
	ld e, a
	inc hl
	call GXReadByte
	ld h, a
	ld l, e
.row
	ld a, b
	call GetFarByte
	inc a
	ret z ; the end of the table (db -1): no carry
	dec a
	ld c, a ; the warp, from 1
	inc hl
	ld a, b
	call GetFarByte
	inc hl
	push hl ; the row's script word
	swap a ; the object's sprite state: 16 bytes each
	ld e, a
	ld d, 0
	ld hl, wSpriteStateData2
	add hl, de
	push hl
	ld de, SPRITESTATEDATA2_MAPY
	add hl, de
	ld a, [hli] ; its map Y and X, 4 more than the cell's
	sub 4
	ld d, a
	ld a, [hl]
	sub 4
	ld e, a
	pop hl
	push de
	ld de, $0a
	add hl, de
	pop de
	bit 7, [hl] ; hidden
	jr nz, .next
	ld a, c
	dec a
	add a
	add a
	ld hl, wWarpEntries
	add l
	ld l, a
	jr nc, .nc
	inc h
.nc
	ld a, [hli] ; the warp's Y and X
	cp d
	jr nz, .next
	ld a, [hl]
	cp e
	jr nz, .next
	pop hl ; the script
	ld a, b
	call GetFarByte
	ld e, a
	inc hl
	ld a, b
	call GetFarByte
	ld h, a
	ld l, e
	ld a, b
	call GXScriptBegin
	call GXScriptRun
	scf
	ret
.next
	pop hl
	inc hl
	inc hl
	jr .row

GXRecordCell:
	ld a, [wCurMap] ; region: aware, region 1 only, the id of the loaded map
	ld [wGXScriptCoordMap], a
	ld a, [wXCoord]
	ld [wGXScriptCoordX], a
	ld a, [wYCoord]
	ld [wGXScriptCoordY], a
	ret

; z when the player's cell is the one recorded last
GXCellChanged:
	ld a, [wCurMap] ; region: aware, region 1 only, compared with the recorded id of the same region
	ld hl, wGXScriptCoordMap
	cp [hl]
	ret nz
	ld a, [wXCoord]
	ld hl, wGXScriptCoordX
	cp [hl]
	ret nz
	ld a, [wYCoord]
	ld hl, wGXScriptCoordY
	cp [hl]
	ret

; the coord event of the cell, if its scene is the map's scene (a scene of $ff in the table fits every scene: Crystal's
; SCENE_ALWAYS). Carry = its script started.
GXCoordEvents:
	ld a, 2
	call GXEvLocate
	ld a, b
	call GetFarByte
	and a
	ret z
	ld c, a
	inc hl
	ld a, [wGXScriptScene]
	ld e, a
.loop
	ld a, b
	call GetFarByte
	inc hl
	cp e
	jr z, .sceneOk
	cp -1
	jr nz, .skip4
.sceneOk
	ld a, b
	call GetFarByte
	inc hl
	ld d, a
	ld a, [wYCoord]
	cp d
	jr nz, .skip3
	ld a, b
	call GetFarByte
	inc hl
	ld d, a
	ld a, [wXCoord]
	cp d
	jr nz, .skip2
	call GXEvWord
	ld h, d
	ld l, e
	ld a, b
	call GXScriptBegin
	call GXScriptRun
	scf
	ret
.skip4
	inc hl
.skip3
	inc hl
.skip2
	inc hl
	inc hl
	dec c
	jr nz, .loop
	and a
	ret

; ---------------------------------------------------------------------------------------------- trainer sight

; Crystal's model (CheckTrainerBattle): each visible trainer object whose beaten flag is clear sees the player when it faces him
; on its row or column within its sight range (no line of sight test). Carry = a trainer's script started.
GXTrainerSight:
	ld a, [wNumSprites]
	and a
	ret z
	ld b, a
	ld c, 1
.next
	push bc
	call GXSightObject
	pop bc
	ret c
	inc c
	dec b
	jr nz, .next
	and a
	ret

; c = an object
GXSightObject:
	ld a, c
	swap a
	ld e, a ; the offset of the object's sprite state
	add SPRITESTATEDATA2_FLAGS
	ld l, a
	ld h, HIGH(wSpriteStateData2)
	ld a, [hl]
	bit OBJ_HIDDEN_F, a
	jp nz, .no
	and %00110000
	cp OBJECTTYPE_TRAINER << 4
	jp nz, .no
	ld a, e
	add SPRITESTATEDATA2_MAPY
	ld l, a
	ld a, [hli]
	sub 4
	ld b, a ; the trainer's y
	ld a, [hl]
	sub 4
	ld d, a ; its x
	ld a, e
	add SPRITESTATEDATA1_FACINGDIRECTION
	ld l, a
	ld h, HIGH(wSpriteStateData1)
	ld a, [hl]
	ld e, a ; its facing: 0 down, 4 up, 8 left, $c right
	ld a, [wXCoord]
	cp d
	jr z, .sameColumn
	ld a, [wYCoord]
	cp b
	jp nz, .no
	ld a, [wXCoord]
	sub d ; the player's side of the trainer
	jr c, .left
	ld h, a ; the distance
	ld a, e
	cp SPRITE_FACING_RIGHT
	jp nz, .no
	jr .seen
.left
	cpl
	inc a
	ld h, a
	ld a, e
	cp SPRITE_FACING_LEFT
	jp nz, .no
	jr .seen
.sameColumn
	ld a, [wYCoord]
	sub b
	jp z, .no
	jr c, .up
	ld h, a
	ld a, e
	and a ; SPRITE_FACING_DOWN
	jp nz, .no
	jr .seen
.up
	cpl
	inc a
	ld h, a
	ld a, e
	cp SPRITE_FACING_UP
	jp nz, .no
.seen
	ld a, h
	ldh [hLoadSpriteTemp2], a
	ld a, c
	ldh [hLoadSpriteTemp1], a
	call GXExtCopy
	ldh a, [hLoadSpriteTemp2]
	ld d, a
	ld a, [wNameBuffer + 6] ; the sight range
	cp d
	jr c, .no ; shorter than the distance
	call GXMapBank
	ld b, a
	ld a, [wNameBuffer]
	ld l, a
	ld a, [wNameBuffer + 1]
	ld h, a
	call GXEvWord ; de = the beaten flag, the header's first word
	call GXEventTest
	jp nz, .no
	ld a, [wNameBuffer]
	ld [wGXScriptTrainerHdr], a
	ld a, [wNameBuffer + 1]
	ld [wGXScriptTrainerHdr + 1], a
	ld hl, GXStdSeenByTrainer
	ld a, BANK(GXStdSeenByTrainer)
	call GXScriptBegin
	ldh a, [hLoadSpriteTemp1]
	ld [wGXScriptTalked], a
	ld hl, wGXScriptFlags2
	res GXS2_BATTLED, [hl]
	set GXS2_ENGAGED, [hl]
	call GXScriptRun
	scf
	ret
.no
	and a
	ret

; ---------------------------------------------------------------------------------------------- item balls and hidden items

; callasm of the standard scripts: wGXScriptTrainerHdr points (in the map's bank) at `item, quantity` of an item ball, or at
; `flag (word), item` of a hidden item. Both: the var is 1 when the item went into the bag, and string buffer 4 holds its name.
GXItemBallGive:
	call GXReadItemData
	call GXGiveItemData
	ret

GXHiddenItemGive:
	call GXMapBank
	ld b, a
	ld hl, wGXScriptTrainerHdr
	ld a, [hli]
	ld h, [hl]
	ld l, a
	call GXEvWord ; de = the flag
	ld a, b
	call GetFarByte ; the item
	push de
	ld b, a
	ld c, 1
	call GXGiveItemData
	pop de
	ret nc
	call GXEventAddress ; the item is in the bag: the flag says so
	ld c, a
	ld a, [hl]
	or c
	ld [hl], a
	ret

; -> b = the item, c = its quantity (an item ball's data)
GXReadItemData:
	call GXMapBank
	ld b, a
	ld hl, wGXScriptTrainerHdr
	ld a, [hli]
	ld h, [hl]
	ld l, a
	ld a, b
	call GetFarByte
	ld d, a
	inc hl
	ld a, b
	call GetFarByte
	ld c, a
	ld b, d
	ret

; b = item, c = quantity: carry and the var 1 when given; the name goes to buffer 4 (wBuffer + 1)
GXGiveItemData:
	call GiveItem
	ld a, 0
	rla
	ld [wGXScriptVar], a
	and a ; (rla cleared the carry)
	ret z
	ld hl, wStringBuffer
	ld de, wBuffer + 1
	ld bc, ITEM_NAME_LENGTH ; not NAME_LENGTH: "SUPER POTION" has 12 letters (12.0 review M7)
	call CopyData
	scf
	ret
