Route22Gate_Script:
	call EnableAutoTextBoxDrawing
	call Route22GateEastGuardSteps ; GX 14a: the east door opens once Giovanni has left his gym (docs/johto-story-a.md)
	ld hl, Route22Gate_ScriptPointers
	ld a, [wRoute22GateCurScript]
	call CallFunctionInTable
	ld a, [wYCoord]
	cp 9 ; the north half of the gate (y < 9) belongs to Route 23
	ld a, ROUTE_23
	jr c, .set_last_map
	ld a, ROUTE_22
.set_last_map
	ld [wLastMap], a
	ret

Route22GateEastGuardSteps:
	CheckEvent EVENT_GOT_CHEN_LETTER ; Prof. Oak's letter for Prof. Elm, given once Giovanni has left his gym
	jr z, Route22GateWestGuardSteps
	ld a, [wToggleableObjectFlags + TOGGLE_ROUTE_22_GATE_GUARD_EAST / 8]
	bit TOGGLE_ROUTE_22_GATE_GUARD_EAST % 8, a
	jr nz, Route22GateWestGuardSteps ; already hidden
	ld a, TOGGLE_ROUTE_22_GATE_GUARD_EAST
	ld [wToggleableObjectIndex], a
	predef HideObject
; GX 16b: the west door (Route 28, Mt. Silver) opens with the sixteen badges and the Johto League (Crystal's gate asks for the badges;
; the League is the roadmap's addition, docs/johto-postgame.md)
Route22GateWestGuardSteps:
	ld a, [wObtainedBadges]
	ld b, a
	ld a, [wJohtoBadges]
	and b ; $FF only when every bit of both bytes is set
	inc a
	ret nz
	CheckEvent EVENT_JOHTO_BEAT_ELITE_FOUR
	ret z
	ld a, [wToggleableObjectFlags + TOGGLE_ROUTE_22_GATE_GUARD_WEST / 8]
	bit TOGGLE_ROUTE_22_GATE_GUARD_WEST % 8, a
	ret nz ; already hidden
	ld a, TOGGLE_ROUTE_22_GATE_GUARD_WEST
	ld [wToggleableObjectIndex], a
	predef_jump HideObject

Route22Gate_ScriptPointers:
	def_script_pointers
	dw_const Route22GateDefaultScript,      SCRIPT_ROUTE22GATE_DEFAULT
	dw_const Route22GatePlayerMovingScript, SCRIPT_ROUTE22GATE_PLAYER_MOVING
	dw_const Route22GateNoopScript,         SCRIPT_ROUTE22GATE_NOOP

Route22GateDefaultScript:
	ld hl, Route22GateScriptCoords
	call ArePlayerCoordsInArray
	ret nc
	xor a
	ldh [hJoyHeld], a
	ld a, TEXT_ROUTE22GATE_GUARD
	ldh [hTextID], a
	jp DisplayTextID

Route22GateScriptCoords:
	dbmapcoord  8,  2
	dbmapcoord  9,  2
	dbmapcoord 10,  2
	db -1 ; end

Route22GateMovePlayerDownScript:
	ld a, $1
	ld [wSimulatedJoypadStatesIndex], a
	ld a, PAD_DOWN
	ld [wSimulatedJoypadStatesEnd], a
	ld [wSpritePlayerStateData1FacingDirection], a
	ld [wJoyIgnore], a
	jp StartSimulatingJoypadStates

Route22GatePlayerMovingScript:
	ld a, [wSimulatedJoypadStatesIndex]
	and a
	ret nz
	xor a
	ld [wJoyIgnore], a
	call Delay3
	ld a, SCRIPT_ROUTE22GATE_DEFAULT
	ld [wRoute22GateCurScript], a
Route22GateNoopScript:
	ret

Route22Gate_TextPointers:
	def_text_pointers
	dw_const Route22GateGuardText, TEXT_ROUTE22GATE_GUARD
	dw_const Route22GateGuardEastText, TEXT_ROUTE22GATE_GUARD_EAST
	dw_const Route22GateGuardWestText, TEXT_ROUTE22GATE_GUARD_WEST

Route22GateGuardText:
	text_asm
	ld a, [wObtainedBadges]
	bit BIT_BOULDERBADGE, a
	jr nz, .has_boulderbadge
	ld hl, Route22GateGuardNoBoulderbadgeText
	call PrintText
	call Route22GateMovePlayerDownScript
	ld a, SCRIPT_ROUTE22GATE_PLAYER_MOVING
	jr .set_current_script
.has_boulderbadge
	ld hl, Route22GateGuardGoRightAheadText
	call PrintText
	ld a, SCRIPT_ROUTE22GATE_NOOP
.set_current_script
	ld [wRoute22GateCurScript], a
	jp TextScriptEnd

Route22GateGuardNoBoulderbadgeText:
	text_far _Route22GateGuardNoBoulderbadgeText
	text_asm
	ld a, SFX_DENIED
	call PlaySoundWaitForCurrent
	call WaitForSoundToFinish
	ld hl, Route22GateGuardICantLetYouPassText
	ret

Route22GateGuardICantLetYouPassText:
	text_far _Route22GateGuardICantLetYouPassText
	text_end

Route22GateGuardGoRightAheadText:
	text_far _Route22GateGuardGoRightAheadText
	sound_get_item_1
	text_end

; The side guards only talk: each stands in the mouth of a two-cell-high aisle with a
; pillar block below him, so the two of them are the whole barrier (no push-back script,
; nothing to walk around).
Route22GateGuardEastText:
	text_asm
	farcall ChenLetterGuardPick ; GX Lot 16: before the League, after it (Giovanni's gym first), then Prof. Oak's letter (docs/johto-chen-letter.md)
	ld hl, .BeforeLeagueText
	ld a, e
	and a
	jr z, .print
	ld hl, .GiovanniFirstText
	dec a
	jr z, .print
	ld hl, .OakFirstText
.print
	call PrintText
	jp TextScriptEnd

.BeforeLeagueText:
	text_far _Route22GateGuardEastText
	text_end

.GiovanniFirstText:
	text_far _ChenLetterGuardGiovanniText
	text_end

.OakFirstText:
	text_far _ChenLetterGuardChenText
	text_end

Route22GateGuardWestText:
	text_far _Route22GateGuardWestText
	text_end
