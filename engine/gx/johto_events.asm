; The events of a Johto (region 1) map (Lot 12.3, docs/script-vm.md "Lot 12.3", docs/johto-map-header-v2.md sections 6-9): what the
; engine does with the events block that the header's text-pointer field points to. In the VM's section (engine/gx/script_vm.asm):
; plain calls into the VM, no bank switch. Everything here is reached through `rst $30` hooks of HOME (docs/hooks.md) and is a
; no-op unless wCurRegion = 1.
;
;   HOOK_GX_MAP_LOADED   LoadMapHeader, after the object data is parsed: scene cache, "until map reload" bits, the NEWMAP and
;                        OBJECTS callbacks, the object pass (the 8-byte extensions into the saved sprite state)
;   HOOK_GX_TILES        end of LoadTileBlockMap: the TILES callback
;   HOOK_GX_CONNECTION   after a connection loaded its map: coord events fire on the cell it arrives on
;   HOOK_GX_HIDDEN       IsObjectHidden: the object's own hidden bit
;   HOOK_GX_BGEVENT      the A press found no object: bg events (and an object found does not turn to the player)
;   HOOK_GX_SCRIPT_TALK  (10.5c's hook) a talk with an object: its script, item ball or trainer
;   HOOK_GX_SCRIPT_TICK  (10.5c's hook) waiting scripts, coord events, scene script, trainer sight
; Layout of the block: docs/johto-map-header-v2.md section 6. The bank of everything it names is the map's bank (Region1MapBanks).

; ---------------------------------------------------------------------------------------------- reading the block

; a = wCurRegion. (12.2's T1 debug maps had a Kanto-style header and no events block: this used to return REGION_NO_EVENTS for them,
; by their script pointer. 12.4 converted them, so every region-1 map is a v2 map and the test is gone.) Keeps all but a and the flags.
DEF REGION_NO_EVENTS EQU 2 ; (Lot 12.4: every region-1 map has an events block now, the converted ones included; kept for the tests' constants)
GXRegion:
	ld a, [wCurRegion]
	ret

; a = the bank of the current map (region 1). Keeps de. Clobbers bc, hl.
GXMapBank:
	ld a, [wCurMap] ; region: aware, region 1 only, the map id indexes Region1MapBanks
	ld c, a
	ld b, 0
	ld hl, Region1MapBanks
	add hl, bc
	ld a, BANK(Region1MapBanks)
	jp GetFarByte

; hl = the events block of the current map, a = b = its bank. Clobbers c.
GXEvBaseBank:
	call GXMapBank
	ld b, a
	ld hl, wCurMapTextPtr
	ld a, [hli]
	ld h, [hl]
	ld l, a
	ld a, b
	ret

; a = a section of the block (0 scene scripts, 1 callbacks, 2 coord events, 3 bg events): hl = its count byte, b = the bank.
; Clobbers a, c, de.
GXEvLocate:
	push af
	call GXEvBaseBank
	pop af
	inc a
	ld e, a ; the sections to read past: the objects, then the ones before the target
	inc hl ; +1: the object count
	ld c, 0
.skip
	ld a, c
	cp e
	ret z
	ld a, b
	call GetFarByte ; the count of section c
	inc hl
	and a
	jr z, .next
	push af
	ld a, c
	ld d, 8 ; the bytes of an entry: object extension 8, scene script 2, callback 3, coord event 5
	and a
	jr z, .size
	ld d, 2
	dec a
	jr z, .size
	ld d, 3
	dec a
	jr z, .size
	ld d, 5
.size
	pop af
.add
	push de
	ld e, d
	ld d, 0
	add hl, de
	pop de
	dec a
	jr nz, .add
.next
	inc c
	jr .skip

; Out: hl = the 8 bytes of the extension of object a (1-15) of the current map, b = the bank. Clobbers c, de.
GXExtAddr:
	push af
	call GXEvBaseBank
	pop af
	dec a
	add a
	add a
	add a
	ld e, a
	ld d, 0
	add hl, de
	inc hl
	inc hl
	ret

; Copies the extension of object a (1-15) to wNameBuffer: 0-1 script, 2-3 event flag, 4 palette and type, 5 radius, 6 time mask
; or sight range, 7 movement kind. Clobbers everything.
DEF GXEXT EQUS "wNameBuffer"
GXExtCopy:
	call GXExtAddr
	ld a, b
	ld de, wNameBuffer
	ld bc, 8
	jp FarCopyData

; a word of the block at hl (map bank b) -> de; hl moves past it. Clobbers a.
GXEvWord:
	ld a, b
	call GetFarByte
	ld e, a
	inc hl
	ld a, b
	call GetFarByte
	ld d, a
	inc hl
	ret

; ---------------------------------------------------------------------------------------------- scenes

; The current map's scene slot and byte: wGXScriptSlot (slot + 1, the offset in the Johto block; 0 = none) and wGXScriptScene
; (the byte; $ff = none). Then whether its scene script has something to run.
GXLoadSceneCache:
	call GXEvBaseBank
	call GetFarByte ; +0: the scene slot
	cp NO_SCENES
	jr z, .none
	inc a
	ld [wGXScriptSlot], a
	call GXJohtoRead
	ld [wGXScriptScene], a
	jr GXSceneScriptUpdate
.none
	xor a
	ld [wGXScriptSlot], a
	dec a
	ld [wGXScriptScene], a
	; fall through

; GXS2_SCENE is set when the scene has a script to run each frame: the pointer of the scene is non-zero (89 of Crystal's 113
; scene scripts are a bare `end`: they cost nothing)
GXSceneScriptUpdate:
	ld hl, wGXScriptFlags2
	res GXS2_SCENE, [hl]
	call GXRegion
	cp REGION_JOHTO
	ret nz
	xor a
	call GXEvLocate
	ld a, b
	call GetFarByte
	ld c, a
	ld a, [wGXScriptScene]
	cp c
	ret nc ; a scene past the list (also $ff)
	ld e, a
	ld d, 0
	inc hl
	add hl, de
	add hl, de
	call GXEvWord
	ld a, d
	or e
	ret z
	ld hl, wGXScriptFlags2
	set GXS2_SCENE, [hl]
	ret

; ---------------------------------------------------------------------------------------------- running scripts at a map load

; a = bank, hl = script: runs it to its end without yielding (a callback). The state of a script that waits (one that started a
; battle and comes back to a map being reloaded) is kept on the stack and restored.
GXScriptRunSync:
	push af
	push hl
	ld hl, wGXScriptState + 22
	ld b, 11
.save
	dec hl
	ld d, [hl]
	dec hl
	ld e, [hl]
	push de
	dec b
	jr nz, .save
	ld hl, sp + 22
	ld a, [hli]
	ld e, a
	ld a, [hli]
	ld d, a
	inc hl
	ld a, [hl]
	ld h, d
	ld l, e
	call GXScriptBegin
	ld hl, wGXScriptFlags2
	set GXS2_SYNC, [hl]
	call GXScriptRun
	ld hl, wGXScriptFlags2
	res GXS2_SYNC, [hl]
	ld hl, wGXScriptState
	ld b, 11
.restore
	pop de
	ld [hl], e
	inc hl
	ld [hl], d
	inc hl
	dec b
	jr nz, .restore
	pop hl
	pop af
	ret

; a = a MAPCALLBACK_* type: runs the callback of the map, if it has one
GXRunCallback:
	push af
	ld a, 1
	call GXEvLocate
	pop af
	ld d, a
	ld a, b
	call GetFarByte
	and a
	ret z
	ld c, a
	inc hl
.find
	ld a, b
	call GetFarByte
	cp d
	jr z, .found
	inc hl
	inc hl
	inc hl
	dec c
	jr nz, .find
	ret
.found
	inc hl
	call GXEvWord
	ld h, d
	ld l, e
	ld a, b
	jp GXScriptRunSync

; ---------------------------------------------------------------------------------------------- the map-loaded hook

; Crystal's InitializeEventsScript, the Johto part: set once per save, at the first map setup in Johto (whatever the save's age)
GXJohtoInitEvents:
	ld de, EVENT_JOHTO_EVENTS_INIT
	call GXEventAddress
	and [hl]
	ret nz
	ld hl, JohtoInitialEvents
.loop
	ld a, [hli]
	ld e, a
	ld a, [hli]
	ld d, a
	and e
	inc a
	jr z, .done ; $ffff ends the list
	push hl
	call GXEventAddress
	ld c, a
	ld a, [hl]
	or c
	ld [hl], a
	pop hl
	jr .loop
.done
	ld de, EVENT_JOHTO_EVENTS_INIT
	call GXEventAddress
	ld c, a
	ld a, [hl]
	or c
	ld [hl], a
	ret

; The tick of the field moves (JohtoFieldTick, 12.2b) has work only on the two tilesets with ice (Kanto's ids are all below them) or while a
; climb is on: wJohtoTickNeeded says so, at every map load. Clobbers a, e.
GXSetFieldTickFlag:
	ld a, [wJohtoFieldFlags]
	ld e, a
	ld a, [wCurMapTileset]
	cp TILESET_R1_ICE_PATH
	jr z, .on
	cp TILESET_R1_ELITE_FOUR_ROOM ; Mahogany's gym
	ld a, e
	jr nz, .store
.on
	ld a, 1
.store
	ld [wJohtoTickNeeded], a
	ret

; HOOK_GX_MAP_LOADED (LoadMapHeader .finishUp, hl = the def_warps_to table: kept). Region 1 only. Crystal's setup order:
; the scene cache, the "until map reload" events and the NEWMAP callback (a new map, not CONTINUE, not after a battle), the OBJECTS
; callback, the object pass.
GXMapLoadedHook:
	call GXSetFieldTickFlag
	call GXRegion
	cp REGION_JOHTO
	jr z, .johto
	push hl
	ld hl, wFollowerFlags ; GX 14s: only a Johto map with fruit trees moves the follower to object palette 7
	res BIT_FOLLOWER_PAL7, [hl]
	pop hl
	ret
.johto
	push hl
	ld hl, wFollowerFlags
	res BIT_FOLLOWER_PAL7, [hl]
	ld c, 0
	call GetR1MapAttr
	bit R1_FOLLOWER_PAL7, a ; bit 7 of the map's attributes: its fruit trees need palette 6
	jr z, .noPal7
	set BIT_FOLLOWER_PAL7, [hl]
.noPal7
	ld a, [wCurMap] ; region: aware, region 1 only (the region was tested above), the id of the loaded map
	ld [wGXScriptCoordMap], a ; the tick of a region-1 map waits until this says the header of wCurMap is the one loaded
	ld hl, wGXScriptFlags2
	set GXS2_ARRIVED, [hl] ; no coord event fires on the cell the player arrives on, by a warp, a load or after a battle
	ld a, [wStatusFlags4]
	bit BIT_BATTLE_OVER_OR_BLACKOUT, a
	jr nz, .done ; a battle does not destroy the objects: nothing to set up
	call GXJohtoInitEvents
	call GXLoadSceneCache
	ld a, [wGXLoadW]
	and a
	jr nz, .continue ; CONTINUE: its saved events, no NEWMAP
	xor a
	ld [wEventFlags + GXEVENT_TEMP_BYTE], a
	farcall JohtoUpdateRoamMons ; Lot 15d: a new map, and the roaming beasts take a step (Crystal's UpdateRoamMons in the map setup)
	ld a, MAPCALLBACK_NEWMAP
	call GXRunCallback
.continue
	ld a, MAPCALLBACK_OBJECTS
	call GXRunCallback
	xor a ; Lot 15d: the map's stone table (Crystal's CMDQUEUE callback), none until the callback writes one
	ld hl, JOHTO_STONE_TABLE
	call GXWriteByte
	ld a, MAPCALLBACK_CMDQUEUE
	call GXRunCallback
	call GXObjectPass
	call GXSceneScriptUpdate ; (a callback may have changed the scene)
.done
	pop hl
	ret

; HOOK_GX_CONNECTION: a connection loaded the map the player is walking into: its first cell may hold a coord event
GXConnectionHook:
	call GXRegion
	cp REGION_JOHTO
	ret nz
	ld hl, wGXScriptFlags2
	res GXS2_ARRIVED, [hl]
	ld a, -1
	ld [wGXScriptCoordX], a ; a cell no map has: the next look-up is a change
	ret

; HOOK_GX_TILES (end of LoadTileBlockMap): the TILES callback rebuilds what a script changed in the blocks
GXTilesHook:
	call GXRegion
	cp REGION_JOHTO
	ret nz
	push hl
	push de
	push bc
	ld a, MAPCALLBACK_TILES
	call GXRunCallback
	pop bc
	pop de
	pop hl
	ret

; ---------------------------------------------------------------------------------------------- the object pass

; The extension of every object into its sprite state (docs/johto-map-header-v2.md 7.7): radius, the hidden bit, type and palette,
; the movement kind; a trainer's class and party number into wMapSpriteExtraData (11.2's format, the sight check and the battle
; read them there).
GXObjectPass:
	ld a, [wNumSprites]
	and a
	ret z
	ld b, a
	ld c, 1
.next
	push bc
	ld a, c
	call GXObjectInit
	pop bc
	inc c
	dec b
	jr nz, .next
	ret

; a = the object (1-15)
GXObjectInit:
	ldh [hLoadSpriteTemp1], a
	call GXExtCopy
; b = the flags byte: bit 7 hidden, the type in bits 4-5, the palette nibble in bits 0-3
	ld a, [wNameBuffer + 4]
	swap a
	and $0f
	ld c, a
	ld a, [wNameBuffer + 4]
	and $0f
	swap a
	or c
	ld b, a
; hidden when its event flag is set
	ld a, [wNameBuffer + 2]
	ld e, a
	ld a, [wNameBuffer + 3]
	ld d, a
	and e
	inc a
	jr z, .noFlag ; $ffff: always shown
	call GXEventAddress
	and [hl]
	jr z, .noFlag
	set OBJ_HIDDEN_F, b
.noFlag
; or when the time of day is not in its mask (a trainer has a sight range there instead)
	ld a, [wNameBuffer + 4]
	and $0f
	cp OBJECTTYPE_TRAINER
	jr z, .noTime
	ld a, [wNameBuffer + 6]
	and a
	jr z, .noTime
	ld e, a
	ld a, [wTimeOfDay]
	inc a
	ld d, a
	xor a
	scf
.shift
	rla
	dec d
	jr nz, .shift ; a = 1 << period
	and e
	jr nz, .noTime
	set OBJ_HIDDEN_F, b
.noTime
	ldh a, [hLoadSpriteTemp1]
	swap a
	ld l, a
	ld h, HIGH(wSpriteStateData2)
	add SPRITESTATEDATA2_FLAGS
	ld e, a
	ld d, h
	ld a, b
	ld [de], a
	ld a, l
	add SPRITESTATEDATA2_RADIUS
	ld e, a
	ld a, [wNameBuffer + 5]
	ld [de], a
	ld a, l
	add SPRITESTATEDATA2_KIND
	ld e, a
	ld a, [wNameBuffer + 7]
	ld [de], a
; a trainer: class and party number from its header (the script pointer), where 11.2's engine reads them
	ld a, [wNameBuffer + 4]
	and $0f
	cp OBJECTTYPE_TRAINER
	ret nz
	call GXMapBank
	ld b, a
	ld a, [wNameBuffer]
	ld l, a
	ld a, [wNameBuffer + 1]
	ld h, a
	inc hl
	inc hl ; header +2: the class
	ld a, b
	call GetFarByte
	ld c, a
	inc hl
	ld a, b
	call GetFarByte
	and $7f ; bit 7 of the party byte says "a Pokemon object" in 11.2's format: never in region 1
	ld d, a
	ldh a, [hLoadSpriteTemp1]
	dec a
	add a
	ld e, a
	ld hl, wMapSpriteExtraData
	ld a, l
	add e
	ld l, a
	jr nc, .nc
	inc h
.nc
	ld a, c
	ld [hli], a
	ld [hl], d
	ret

; ---------------------------------------------------------------------------------------------- visibility

; HOOK_GX_HIDDEN (IsObjectHidden): in region 1 the object's own hidden bit, set at the load and changed by appear / disappear,
; never tested live (docs/johto-map-header-v2.md 7.3). Carry = answered (hIsToggleableObjectOff is set).
GXHiddenHook:
	call GXRegion
	dec a
	jr z, .region1
	and a
	ret
.region1
	ldh a, [hCurrentSpriteOffset]
	add SPRITESTATEDATA2_FLAGS
	ld l, a
	ld h, HIGH(wSpriteStateData2)
	ld a, [hl]
	rlca ; bit 7 (hidden) to the carry
	sbc a
	ldh [hIsToggleableObjectOff], a
	scf
	ret

GXObjectSetHiddenNoCarry:
	call GXObjectSetHidden
	and a
	ret

; b = an object (1-15), c = 0 to show it, 1 to hide it: its event flag (set = hidden) and its hidden bit change together
GXObjectSetHidden:
	ld a, b
	ldh [hLoadSpriteTemp1], a
	ld a, c
	ldh [hLoadSpriteTemp2], a
	ld a, b
	call GXExtCopy
	ld a, [wNameBuffer + 2]
	ld e, a
	ld a, [wNameBuffer + 3]
	ld d, a
	and e
	inc a
	jr z, .noFlag ; $ffff: the object has no event flag
	call GXEventAddress
	ld c, a
	ldh a, [hLoadSpriteTemp2]
	and a
	jr z, .clearFlag
	ld a, [hl]
	or c
	jr .store
.clearFlag
	ld a, c
	cpl
	and [hl]
.store
	ld [hl], a
.noFlag
	ldh a, [hLoadSpriteTemp1]
	swap a
	add SPRITESTATEDATA2_FLAGS
	ld l, a
	ld h, HIGH(wSpriteStateData2)
	ldh a, [hLoadSpriteTemp2]
	and a
	jr z, .show
	set OBJ_HIDDEN_F, [hl]
	ret
.show
	res OBJ_HIDDEN_F, [hl]
	jp UpdateSprites

; de = an event index: nz when it is set. Keeps bc, de, hl.
GXEventTest:
	push hl
	push bc
	call GXEventAddress
	and [hl]
	pop bc
	pop hl
	ret

; ---------------------------------------------------------------------------------------------- bg events (the A press)

; HOOK_GX_BGEVENT (after IsSpriteOrSignInFrontOfPlayer, hTextID = the object found, 0 if none). Region 1: an object found does not
; turn to the player (Crystal's objects turn on faceplayer only); with none found, the bg events of the map (Crystal's order:
; object, then bg event, then the field moves). Carry = a script ran: nothing else answers this A press.
GXBgEventHook:
	call GXRegion
	dec a
	jr z, .region1
	and a
	ret
.region1
	ldh a, [hTextID]
	and a
	jr z, .noObject
	swap a
	inc a ; x#SPRITESTATEDATA1_MOVEMENTSTATUS
	ld l, a
	ld h, HIGH(wSpriteStateData1)
	res BIT_FACE_PLAYER, [hl]
	and a
	ret
.noObject
; the cell in front of the player
	ld a, [wYCoord]
	ld d, a
	ld a, [wXCoord]
	ld e, a
	ld a, [wSpritePlayerStateData1FacingDirection]
	and a ; SPRITE_FACING_DOWN
	jr nz, .notDown
	inc d
	jr .have
.notDown
	cp SPRITE_FACING_UP
	jr nz, .notUp
	dec d
	jr .have
.notUp
	cp SPRITE_FACING_LEFT
	jr nz, .right
	dec e
	jr .have
.right
	inc e
.have
	push de
	ld a, 3
	call GXEvLocate
	pop de
	ld a, b
	call GetFarByte
	and a
	ret z ; no bg events (the carry is clear)
	ld c, a
	inc hl
.loop
	ld a, b
	call GetFarByte
	inc hl
	cp d
	jr nz, .skip4
	ld a, b
	call GetFarByte
	inc hl
	cp e
	jr nz, .skip3
	ld a, b
	call GetFarByte ; the kind
	inc hl
	push af
	push de
	call GXEvWord ; de = the script or the data; hl is past the entry
	ld a, e
	ld [wGXScriptTrainerHdr], a ; (also where the data of a hidden item is looked up)
	ld a, d
	ld [wGXScriptTrainerHdr + 1], a
	pop de
	pop af
	call GXBgEventKind
	ret c
	jr .next
.skip4
	inc hl
.skip3
	inc hl
	inc hl
	inc hl
.next
	dec c
	jr nz, .loop
	and a
	ret

; a = the kind, wGXScriptTrainerHdr = the script or the data of the entry (map bank b): carry = a script started. Keeps b, c, hl.
GXBgEventKind:
	push hl
	call .kind
	pop hl
	ret
.kind
	and a ; BGEVENT_READ
	jr z, .read
	cp BGEVENT_IFSET
	jr nc, .conditional
; UP, DOWN, RIGHT, LEFT: the player must face that way
	ld hl, GXBgFacing - 1
	ld e, a
	ld d, 0
	add hl, de
	ld a, [hl]
	ld hl, wSpritePlayerStateData1FacingDirection
	cp [hl]
	jr nz, .no
.read
	ld hl, wGXScriptTrainerHdr
	ld a, [hli]
	ld h, [hl]
	ld l, a
	jr GXBgRun
.conditional
	cp BGEVENT_ITEM
	jr z, .item
	cp BGEVENT_IFNOTSET + 1
	jr nc, .no ; BGEVENT_COPY: not supported
	ld e, a ; IFSET, IFNOTSET: conditional_event flag, script (the map bank)
	ld hl, wGXScriptTrainerHdr
	ld a, [hli]
	ld h, [hl]
	ld l, a
	push de
	call GXEvWord ; de = the flag
	push de
	call GXEvWord ; de = the script
	ld h, d
	ld l, e
	pop de
	call GXEventTest
	pop de ; e = the kind
	jr z, .flagClear
	ld a, e
	cp BGEVENT_IFSET
	jr z, GXBgRun
	jr .no
.flagClear
	ld a, e
	cp BGEVENT_IFNOTSET
	jr z, GXBgRun
.no
	and a
	ret
.item ; hiddenitem flag, item: nothing once the flag is set (the A press falls through, as in Crystal)
	ld hl, wGXScriptTrainerHdr
	ld a, [hli]
	ld h, [hl]
	ld l, a
	call GXEvWord
	call GXEventTest
	jr nz, .no
	ld hl, GXStdHiddenItem
	ld a, BANK(GXStdHiddenItem)
	jr GXBgRunAB

; the player's facing for BGEVENT_UP, DOWN, RIGHT, LEFT
GXBgFacing:
	db SPRITE_FACING_UP, SPRITE_FACING_DOWN, SPRITE_FACING_RIGHT, SPRITE_FACING_LEFT

; hl = a script of the map: started
GXBgRun:
	ld a, b
GXBgRunAB:
	call GXScriptBegin
	call GXScriptRun
	scf
	ret

; Lot 14w (engine/overworld/johto_wild.asm): de = a script of the section "Johto Wild", started like a bg event's. For a far jump or
; call, which gives back no `a` and no `hl`: the bank is this assembly's, the address is de's.
GXRunJohtoScript::
	ld h, d
	ld l, e
	ld a, BANK(JWHeadbuttAskScript)
	jr GXBgRunAB

; The same, armed but not run: the party menu cannot run a script (its text boxes would nest in the menu's DisplayTextID); the script
; tick of the next overworld frame goes on with it, once the menu is closed.
GXBeginJohtoScript::
	ld h, d
	ld l, e
	ld a, BANK(JWHeadbuttAskScript)
	jp GXScriptBegin
