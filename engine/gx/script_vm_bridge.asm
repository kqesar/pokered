; The debug bridge of the script VM (10.5c): how a talk and a coord event reach a script. In the VM's own section
; (included at the end of script_vm.asm): plain calls into the VM, no bank switch.

; HOOK_GX_SCRIPT_TALK (DisplayTextID): hl = the address of the text of the object the player talks to. A script entry
; for (map, hTextID) runs it and gives back an empty text; anything else leaves hl alone.
GXScriptTalkHook:
	call GXRegion
	cp REGION_JOHTO
	jp z, GXTalkRegion1
	and a
	ret nz ; the debug tables are Kanto map ids: another region reuses them (NEW_BARK_TOWN is $00 like PALLET_TOWN)
	ld a, [wCurMap] ; region: aware, wCurRegion is tested above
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
	jr GXTalkRun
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

; a = bank, hl = script, c = the object: runs the first slice inside DisplayTextID, which has drawn the box already and closes
; it when this returns an empty text
GXTalkRun:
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
GXTalkEmpty:
	ld a, 1
	ld [wDoNotWaitForButtonPressAfterDisplayingText], a
	ld hl, TextScriptEndingText
	ret

; Region 1: the object the player talks to (wSpriteIndex = its number, 1-15) is in the events block: a script object runs its
; script, an item ball the standard item-ball script, a trainer the standard trainer talk. An object with no script says nothing.
GXTalkRegion1:
	ld a, [wCurMapTextPtr + 1]
	cp $40
	ret c ; a predef text (PrintPredefTextID swapped the field for its table, in ROM0): not an object
	ld a, [wSpriteIndex]
	ldh [hLoadSpriteTemp1], a
	call GXExtCopy
	ldh a, [hLoadSpriteTemp1]
	ld c, a
	ld a, [wNameBuffer + 4]
	and $0f
	cp OBJECTTYPE_TRAINER
	jr z, .trainer
	cp OBJECTTYPE_ITEMBALL
	jr z, .item
	call GXMapBank
	ld d, a
	ldh a, [hLoadSpriteTemp1] ; (GXMapBank clobbered bc)
	ld c, a
	ld a, [wNameBuffer]
	ld l, a
	ld a, [wNameBuffer + 1]
	ld h, a
	or l
	jr z, GXTalkEmpty
	ld a, d
	jr GXTalkRun
.item
	ld hl, GXStdItemBall
	ld a, BANK(GXStdItemBall)
	jr .data
.trainer
	ld hl, wGXScriptFlags2
	res GXS2_BATTLED, [hl] ; Crystal's LoadTrainer_continue: this talk has not just fought
	ld hl, GXStdTalkToTrainer
	ld a, BANK(GXStdTalkToTrainer)
.data ; the script reads the data (the trainer header, the item and quantity) at the extension's pointer
	ld d, a
	ld a, [wNameBuffer]
	ld [wGXScriptTrainerHdr], a
	ld a, [wNameBuffer + 1]
	ld [wGXScriptTrainerHdr + 1], a
	ld a, d
	jr GXTalkRun

; map, text id (the sprite index of an NPC, or the id of a sign), script
MACRO debug_object
	db \1, \2
	dw \3
	db BANK(\3)
ENDM

GXDebugObjects: ; the spike's talks on Pallet Town: the debug ROM only
IF DEF(_DEBUG)
	debug_object PALLET_TOWN, 2, VmtNewBarkTownTeacherScript
	debug_object PALLET_TOWN, 3, VmtNewBarkTownFisherScript
	debug_object PALLET_TOWN, 4, VmtNewBarkTownSign
	debug_object PALLET_TOWN, 5, GXTestFarScript
	debug_object PALLET_TOWN, 6, VmtNewBarkTownElmsLabSign
ENDC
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
	call GXRegion
	cp REGION_JOHTO
	jp z, GXR1Events
	and a
	ret nz ; the debug table is Kanto's
	ld a, [wCurMap] ; region: aware, wCurRegion is tested above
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

GXDebugCoordEvents: ; the spike's two tests on Pallet Town: the debug ROM only
IF DEF(_DEBUG)
	debug_coord_event PALLET_TOWN, GXVMT_SCENE_ROUTE29_CATCH_TUTORIAL, 12, 10, VmtRoute29Tutorial1
	debug_coord_event PALLET_TOWN, GXVMT_SCENE_ELMSLAB_MEET_ELM,       12,  9, VmtElmsLabWalkUpToElmScript
ENDC
	db -1


INCLUDE "engine/gx/johto_events_tick.asm"
