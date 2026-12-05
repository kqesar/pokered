; The script VM, Lot 12.3: the commands about the world: marts, items on the ground, the map, sound, the screen. Included in the VM's
; section (engine/gx/script_vm.asm). Same handler contract as the core.

; pokemart type, mart: GX's clerk menu (buy, sell, quit) for the mart's list, with the greeting; the script closes the box
GXSPokeMart:
	call GXScriptByte ; the dialog type: every kind opens the same menu
	call GXScriptWord
	ld hl, JohtoMarts
	add hl, de
	add hl, de
	ld a, [hli]
	ld h, [hl]
	ld l, a
	push hl
	ld hl, PokemartGreetingText
	call PrintText
	pop hl
	call LoadItemList
	ld a, PRICEDITEMLISTMENU
	ld [wListMenuID], a
	farcall DisplayPokemartDialogue_
	and a
	ret

; ---------------------------------------------------------------------------------------------- nothing, and the parked phone

GXSNop0:
	and a
	ret

; one operand byte, ignored (Crystal's loademote, writeobjectxy, deactivatefacing, newloadmap: GX does their job by itself)
GXSNop1:
	call GXScriptByte
	and a
	ret

GXSPhone2: ; a word, ignored
	call GXScriptWord
	and a
	ret

GXSPhoneVar0: ; nothing to read, the var is 0
	xor a
	jp GXScriptSetVar

GXSPhoneVar1:
	call GXScriptByte
	xor a
	jp GXScriptSetVar

GXSPhoneVar2:
	call GXScriptWord
	xor a
	jp GXScriptSetVar

GXSAskForPhoneNumber: ; the contact is refused: Crystal's PHONE_CONTACT_REFUSED
	call GXScriptByte
	ld a, 1
	jp GXScriptSetVar

; ---------------------------------------------------------------------------------------------- sound and time

GXSCry:
	call GXScriptWord
	ld a, d
	ld [wCurSpeciesHi], a
	ld a, e
	call PlayCry
	and a
	ret

; musicfadeout song, time: the song that follows once the music faded (the time is the fade's speed)
GXSMusicFadeOut:
	call GXScriptByte
	ld [wMusicFadeID], a
	call GXScriptByte
	and a
	jr nz, .store
	inc a
.store
	ld [wMusicFade], a
	and a
	ret

GXSPlayMapMusic:
	call PlayDefaultMusic
	and a
	ret

GXSDontRestartMapMusic:
	ld hl, wGXScriptFlags2
	set GXS2_NO_RESTART, [hl]
	and a
	ret

; special RestartMapMusic: a dontrestartmapmusic before it makes it do nothing, once
GXSpecialRestartMapMusic:
	ld hl, wGXScriptFlags2
	bit GXS2_NO_RESTART, [hl]
	jr z, .restart
	res GXS2_NO_RESTART, [hl]
	ret
.restart
	jp PlayDefaultMusic

GXSWait:
	call GXScriptFlush
	call GXScriptByte
	and a
	ret z
	ld c, a
	call DelayFrames
	and a
	ret

; ---------------------------------------------------------------------------------------------- the map

; moveobject object, x, y: the object is on that cell now (its walk, if any, goes on from there)
GXSMoveObject:
	call GXScriptFlush
	call GXScriptObjArg
	ld b, a
	call GXScriptByte
	add 4
	ld d, a ; x + 4
	call GXScriptByte
	add 4
	ld e, a ; y + 4
	ld a, b
	swap a
	ldh [hCurrentSpriteOffset], a
	add SPRITESTATEDATA2_MAPY
	ld l, a
	ld h, HIGH(wSpriteStateData2)
	ld [hl], e
	inc l
	ld [hl], d
	callfar InitializeSpriteScreenPosition
	call UpdateSprites
	and a
	ret

; changeblock x, y, block: a block of the map in memory (the cell's x and y: even numbers); refreshmap draws it
GXSChangeBlock:
	call GXScriptByte
	srl a
	add 3
	ld d, a ; the block column, past the 3-block border
	call GXScriptByte
	srl a
	add 3
	ld e, a ; the block row
	call GXScriptByte
	ldh [hLoadSpriteTemp1], a
	ld a, [wCurMapWidth]
	add 6
	ld c, a
	ld b, 0
	ld hl, wOverworldMap
	ld a, e
.row
	and a
	jr z, .col
	add hl, bc
	dec a
	jr .row
.col
	ld e, d
	ld d, 0
	add hl, de
	ldh a, [hLoadSpriteTemp1]
	ld [hl], a
	and a
	ret

GXSRefreshMap:
	call GXScriptFlush
	callfar RedrawMapView
	and a
	ret

; earthquake n: the screen shakes for n beats
GXSEarthquake:
	call GXScriptFlush
	call GXScriptByte
	and a
	ret z
	ld b, a
.shake
	ld a, 2
	ldh [hSCY], a
	ld c, 2
	call DelayFrames
	ld a, -2
	ldh [hSCY], a
	ld c, 2
	call DelayFrames
	dec b
	jr nz, .shake
	xor a
	ldh [hSCY], a
	and a
	ret

; variablesprite var, picture: the objects of the map whose picture is the variable's id get the picture (legal in an OBJECTS callback)
GXSVariableSprite:
	call GXScriptByte
	add SPRITE_VARS
	ld c, a
	call GXScriptByte
	ld b, a
	ld a, [wNumSprites]
	and a
	jr z, .done
	ld d, a
	ld e, 1
.next
	ld a, e
	swap a
	ld l, a
	ld h, HIGH(wSpriteStateData1)
	ld a, [hl] ; its picture
	cp c
	jr nz, .skip
	ld [hl], b
	inc h ; wSpriteStateData2: the picture is kept there too
	ld a, l
	add SPRITESTATEDATA2_PICTUREID
	ld l, a
	ld [hl], b
.skip
	inc e
	dec d
	jr nz, .next
.done
	and a
	ret

; warpfacing facing, map, x, y: the facing after the warp is not kept (the player arrives as a warp makes him arrive)
GXSWarpFacing:
	call GXScriptByte
	jp GXSWarp

; ---------------------------------------------------------------------------------------------- fruit trees

; fruittree n: Crystal's FruitTreeScript (engine/gx/std_scripts.asm GXStdFruitTree) with the tree n (1-based)
GXSFruitTree:
	call GXScriptByte
	ld [wGXScriptFruit], a
	ld hl, GXStdFruitTree
	ld a, BANK(GXStdFruitTree)
	ld d, h
	ld e, l
	jp GXScriptJumpFar

; callasm routines of GXStdFruitTree
; the tree's fruit: its item name in string buffer 3
GXFruitTreeItem:
	call GXFruitTreeFlag ; a = item (also locates the flag)
	ld [wNamedObjectIndex], a ; species-lo ok (an item id)
	call GetItemName
	ld hl, wNameBuffer
	ld de, wStringBuffer
	ld bc, ITEM_NAME_LENGTH ; (12.0 review M7)
	jp CopyData

; the var is 1 when the tree was picked already
GXFruitTreeCheck:
	call GXFruitTreeFlag
	call GXFruitFlagTest
	ld a, 0
	jr z, .store
	inc a
.store
	ld [wGXScriptVar], a
	ret

; gives the fruit: the var is 1 and the tree marked picked when it went into the bag
GXFruitTreeGive:
	call GXFruitTreeFlag
	ld b, a
	ld c, 1
	call GiveItem
	ld a, 0
	rla
	ld [wGXScriptVar], a
	and a
	ret z
	call GXFruitTreeFlag
	call GXFruitFlagSet
	ret

; -> a = the tree's item; b = the Johto block offset of its flag, c = its mask. The flags are the 32 bits after the 20 of the daily
; flags (offset 85 + (20 + tree - 1) / 8), set when picked, cleared by the daily reset (11.6 wires it with the other daily flags).
GXFruitTreeFlag:
	ld a, [wGXScriptFruit]
	dec a
	ld e, a
	ld d, 0
	ld hl, JohtoFruitTrees
	add hl, de
	ld a, [hl]
	push af
	ld a, e
	add 20
	ld c, a
	srl a
	srl a
	srl a
	add 85
	ld b, a
	ld a, c
	and 7
	ld c, 1
	jr z, .mask
.shift
	sla c
	dec a
	jr nz, .shift
.mask
	pop af
	ret

GXFruitFlagTest: ; b = offset, c = mask -> nz when set
	ld a, b
	call GXJohtoRead
	and c
	ret

GXFruitFlagSet:
	ld a, b
	call GXJohtoRead
	or c
	jp GXJohtoWrite
