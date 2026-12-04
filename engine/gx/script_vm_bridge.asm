; The debug bridge of the script VM (10.5c): how a talk and a coord event reach a script. In the VM's own section
; (included at the end of script_vm.asm): plain calls into the VM, no bank switch.

; HOOK_GX_SCRIPT_TALK (DisplayTextID): hl = the address of the text of the object the player talks to. A script entry
; for (map, hTextID) runs it and gives back an empty text; anything else leaves hl alone.
GXScriptTalkHook:
	ld a, [wCurRegion]
	and a
	ret nz ; the debug tables are Kanto map ids: region 1 reuses them (NEW_BARK_TOWN is $00 like PALLET_TOWN)
	ld a, [wCurMap]
	ld b, a
	ld a, [wSpriteIndex]
	ld c, a
	push hl
	ld hl, GXDebugObjects
.loop
	ld a, [hli]
	cp -1
	jr z, .none
	cp b
	jr nz, .skip
	ld a, [hli]
	cp c
	jr nz, .skip2
	ld a, [hli] ; the script: address, bank
	ld e, a
	ld a, [hli]
	ld d, a
	ld a, [hl]
	ld h, d
	ld l, e
	pop de ; the text address is not needed: the object's script replaces it
	call GXScriptBegin ; clears the talked-to sprite: set after it
	ld a, c
	ld [wGXScriptTalked], a
	ld hl, wGXScriptFlags
	set GXS_TEXT, [hl] ; DisplayTextID has drawn the box already, and closes it when this returns
	set GXS_TALK, [hl]
	call GXScriptRun
	ld hl, wGXScriptFlags
	res GXS_TEXT, [hl] ; a script that goes on after the talk (a walk, a battle) is no longer in it
	res GXS_TALK, [hl]
	res GXS_CLOSE, [hl]
	ld a, 1
	ld [wDoNotWaitForButtonPressAfterDisplayingText], a
	ld hl, TextScriptEndingText
	ret
.skip
	inc hl
.skip2
	inc hl
	inc hl
	inc hl
	jr .loop
.none
	pop hl
	ret

; map, text id (the sprite index of an NPC, or the id of a sign), script
MACRO debug_object
	db \1, \2
	dw \3
	db BANK(\3)
ENDM

GXDebugObjects:
	debug_object PALLET_TOWN, 2, NewBarkTownTeacherScript
	debug_object PALLET_TOWN, 3, NewBarkTownFisherScript
	debug_object PALLET_TOWN, 4, NewBarkTownSign
	debug_object PALLET_TOWN, 5, GXTestFarScript
	debug_object PALLET_TOWN, 6, NewBarkTownElmsLabSign
	db -1

; No script is running: the coord event under the player, if the scene matches (Crystal's coord_event). Crystal looks
; them up when a step ends, once: here when the walk is over and the cell is not the one looked up last.
GXScriptCoordEvents:
	ld a, [wJoyIgnore]
	and a
	ret nz ; a map load, a text, a cutscene of the map's own
	ld a, [wWalkCounter]
	and a
	ret nz ; mid-step
	ld a, [wCurRegion]
	and a
	ret nz ; the debug table is Kanto's
	ld a, [wCurMap]
	ld b, a
	ld a, [wYCoord]
	ld d, a
	ld a, [wXCoord]
	ld e, a
	ld hl, wGXScriptCoordMap
	ld a, [hl]
	cp b
	jr nz, .changed
	ld a, [wGXScriptCoordX]
	cp e
	jr nz, .changed
	ld a, [wGXScriptCoordY]
	cp d
	ret z ; standing on a cell already looked up
.changed
	ld a, b
	ld [wGXScriptCoordMap], a
	ld a, e
	ld [wGXScriptCoordX], a
	ld a, d
	ld [wGXScriptCoordY], a
	ld a, [wGXScriptScene]
	ld c, a
	ld hl, GXDebugCoordEvents
.loop
	ld a, [hli]
	cp -1
	ret z
	cp b
	jr nz, .skip
	ld a, [hli]
	cp c
	jr nz, .skip5
	ld a, [hli]
	cp d
	jr nz, .skip4
	ld a, [hli]
	cp e
	jr nz, .skip3
	ld a, [hli] ; the script: address, bank
	ld e, a
	ld a, [hli]
	ld d, a
	ld a, [hl]
	ld h, d
	ld l, e
	call GXScriptBegin
	jp GXScriptRun
.skip
	inc hl
.skip5
	inc hl
.skip4
	inc hl
.skip3
	inc hl
	inc hl
	inc hl
	jr .loop

; map, scene, y, x, script
MACRO debug_coord_event
	db \1, \2, \3, \4
	dw \5
	db BANK(\5)
ENDM

GXDebugCoordEvents:
	debug_coord_event PALLET_TOWN, SCENE_ROUTE29_CATCH_TUTORIAL, 12, 10, Route29Tutorial1
	debug_coord_event PALLET_TOWN, SCENE_ELMSLAB_MEET_ELM,       12,  9, ElmsLabWalkUpToElmScript
	db -1

