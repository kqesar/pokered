; The GX script VM, mini set (Lot 10, step 10.5c; docs/script-vm.md). Debug build only in the spike.
;
; A script is bytecode in any ROM bank (macros/scripts/gx_script.asm). The VM reads it through GetFarByte, runs commands
; until one yields (applymovement, pause, startbattle) or the script ends, and is resumed from RunMapScript every
; frame through HOOK_GX_SCRIPT_TICK. A talk with an object that has a script runs the first slice inside DisplayTextID
; (HOOK_GX_SCRIPT_TALK); the VM state (wGXScript*) is transient WRAM, so a battle in the middle of a script is fine.
;
; Handler contract: a command handler is entered with the script position just after its opcode and returns with
; carry clear to go on with the next command, carry set to stop this slice. It may clobber every register.

SECTION "GX Script VM", ROMX

; ---------------------------------------------------------------------------------------------- fetch

; a = the next script byte (bank wGXScriptBank, address wGXScriptPos); the position moves past it. Keeps bc, de, hl.
GXScriptByte:
	push hl
	ld hl, wGXScriptPos
	ld a, [hli]
	ld h, [hl]
	ld l, a
	ld a, [wGXScriptBank]
	call GetFarByte
	inc hl
	push af
	ld a, l
	ld [wGXScriptPos], a
	ld a, h
	ld [wGXScriptPos + 1], a
	pop af
	pop hl
	ret

; de = the next two script bytes, little endian. Keeps bc, hl.
GXScriptWord:
	call GXScriptByte
	ld e, a
	call GXScriptByte
	ld d, a
	ret

; a = the byte at hl in the script's bank. Keeps bc, de, hl.
GXScriptFarRead:
	ld a, [wGXScriptBank]
	jp GetFarByte

; ---------------------------------------------------------------------------------------------- the loop

; Starts a script: a = bank, hl = address. Nothing runs yet.
GXScriptBegin:
	ld [wGXScriptBank], a
	ld a, l
	ld [wGXScriptPos], a
	ld a, h
	ld [wGXScriptPos + 1], a
	xor a
	ld [wGXScriptDepth], a
	ld [wGXScriptWait], a
	ld [wGXScriptTalked], a
	ld a, [wCurMap] ; region: Kanto-only, the script VM spike keys a run to a map (12.3's VM replaces it)
	ld [wGXScriptMap], a
	ld a, 1 << GXS_ACTIVE
	ld [wGXScriptFlags], a
	ret

; Runs commands until one yields or the script ends. While the script lives and between slices the player is locked
; (wJoyIgnore); during a slice the joypad is free, because the text and the yes/no box read it.
GXScriptRun:
	xor a
	ld [wJoyIgnore], a
.next
	call GXScriptByte
	cp NUM_GXS_COMMANDS
	jr nc, .bad
	add a
	ld l, a
	ld h, 0
	ld de, GXScriptCommands
	add hl, de
	ld a, [hli]
	ld h, [hl]
	ld l, a
	ld de, .return
	push de
	jp hl
.return
	jr nc, .next
	ld a, [wGXScriptFlags]
	bit GXS_ACTIVE, a
	ret z
	and GXS_WAIT_MASK
	cp GXS_WAIT_BATTLE << GXS_WAIT_SHIFT
	ret z ; the battle that starts reads the joypad: no lock
	ld a, PAD_BUTTONS | PAD_CTRL_PAD
	ld [wJoyIgnore], a
	ret
.bad ; an opcode that is not a command: the script is broken, stop it
	call GXSEnd.stop
	ret

; HOOK_GX_SCRIPT_TICK (RunMapScript, every overworld frame): a script that waits goes on when its wait is over; with no
; script running, the coord event under the player (debug table) starts one.
GXScriptTick:
	ld a, [wGXScriptFlags]
	bit GXS_ACTIVE, a
	jp z, GXScriptCoordEvents
	ld a, [wCurMap] ; region: Kanto-only, the script VM spike keys a run to a map (12.3's VM replaces it)
	ld hl, wGXScriptMap
	cp [hl]
	jp nz, GXSEnd.stop ; the map changed under the script (not by its own warp): it does not go on
	ld a, [wGXScriptFlags]
	and GXS_WAIT_MASK
	jr z, .go
	cp GXS_WAIT_NPC << GXS_WAIT_SHIFT
	jr z, .npc
	cp GXS_WAIT_PLAYER << GXS_WAIT_SHIFT
	jr z, .player
	cp GXS_WAIT_BOTH << GXS_WAIT_SHIFT
	jr z, .both
; the battle
	ld a, [wIsInBattle]
	inc a ; LOST_BATTLE = -1: the player blacked out, the script is over
	jp z, GXSEnd.stop
	ld a, [wCurOpponent] ; species-lo ok (tests for 'a battle is about to start': no species has a low byte of 0)
	and a
	ret nz ; the battle is about to start
	ld hl, wStatusFlags3
	res BIT_PRINT_END_BATTLE_TEXT, [hl] ; the win text of a trainer is the battle's, once
	ld a, [wBattleResult] ; fought, and the map is back: Crystal's var holds the result
	ld [wGXScriptVar], a
	jr .done
.keep
	ld a, PAD_BUTTONS | PAD_CTRL_PAD
	ld [wJoyIgnore], a
	ret
.both ; a follower walks with the leader: both movements must be over
	ld a, [wStatusFlags5]
	and 1 << BIT_SCRIPTED_NPC_MOVEMENT | 1 << BIT_SCRIPTED_MOVEMENT_STATE
	jr nz, .keep
	jr .turn
.npc
	ld a, [wStatusFlags5]
	bit BIT_SCRIPTED_NPC_MOVEMENT, a
	jr nz, .keep
	jr .turn
.player
	ld a, [wStatusFlags5]
	bit BIT_SCRIPTED_MOVEMENT_STATE, a
	jr nz, .keep
.turn ; the turn_head that ended the movement
	ld a, [wGXScriptWait]
	bit 7, a
	jr z, .done
	push af
	and $0f
	ld b, a
	pop af
	swap a
	and 3
	ld c, a
	ld a, b
	call GXTurnObject
	xor a
	ld [wGXScriptWait], a
	jr .done
.done
	ld hl, wGXScriptFlags
	ld a, [hl]
	and ~GXS_WAIT_MASK
	ld [hl], a
.go
	jp GXScriptRun

; ---------------------------------------------------------------------------------------------- calls and jumps

; hl = the frame of the scall at depth a (3 bytes: bank, address)
GXScriptFrame:
	ld c, a
	add a
	add c
	ld c, a
	ld b, 0
	ld hl, wGXScriptStack
	add hl, bc
	ret

; Pushes the position and bank (a call frame). Stops the script when the stack is full. Keeps de.
GXScriptPush:
	ld a, [wGXScriptDepth]
	cp GXS_MAX_DEPTH
	jr nc, .full
	call GXScriptFrame
	ld a, [wGXScriptBank]
	ld [hli], a
	ld a, [wGXScriptPos]
	ld [hli], a
	ld a, [wGXScriptPos + 1]
	ld [hl], a
	ld hl, wGXScriptDepth
	inc [hl]
	and a
	ret
.full ; scall nested too deep: the script is broken, stop it (carry set: the caller returns at once)
	jp GXSEnd.stop

; the frame of the call that ends: bank and position
GXScriptPop:
	ld hl, wGXScriptDepth
	dec [hl]
	ld a, [hl]
	call GXScriptFrame
	ld a, [hli]
	ld [wGXScriptBank], a
	ld a, [hli]
	ld [wGXScriptPos], a
	ld a, [hl]
	ld [wGXScriptPos + 1], a
	ret

GXSEnd:
	ld a, [wGXScriptDepth]
	and a
	jr nz, GXScriptPop
	call GXScriptRunDeferred ; sdefer: the deferred script takes over
	ret nc
.stop ; the end of the outermost script: a box left open is closed, the player is free
	ld a, [wGXScriptFlags]
	bit GXS_TEXT, a
	call nz, GXScriptCloseBox
	xor a
	ld [wGXScriptFlags], a
	ld [wGXScriptDepth], a
	ld [wJoyIgnore], a
	ld [wGXFollow], a ; a script that ends mid-follow leaves nobody following
	scf
	ret

; de = the new position
GXScriptSetPos:
	ld hl, wGXScriptPos
	ld a, e
	ld [hli], a
	ld [hl], d
	and a
	ret

GXSJump:
	call GXScriptWord
	jr GXScriptSetPos

GXSCall:
	call GXScriptWord
	call GXScriptPush
	ret c
	jr GXScriptSetPos

GXSFarSJump:
	call GXScriptWord
	call GXScriptByte
	ld [wGXScriptBank], a
	jr GXScriptSetPos

GXSFarSCall:
	call GXScriptWord
	call GXScriptByte
	push af
	call GXScriptPush
	pop hl ; h = the bank (pop leaves the carry of the push)
	ret c
	ld a, h
	ld [wGXScriptBank], a
	jr GXScriptSetPos

GXSIfFalse:
	call GXScriptWord
	ld a, [wGXScriptVar]
	and a
	jr z, GXScriptSetPos
	ret

GXSIfTrue:
	call GXScriptWord
	ld a, [wGXScriptVar]
	and a
	jr nz, GXScriptSetPos
	and a
	ret

GXSIfEqual:
	call GXScriptByte
	ld b, a
	call GXScriptWord
	ld a, [wGXScriptVar]
	cp b
	jr z, GXScriptSetPos
	and a ; cp can leave carry set (var < value), and carry set stops the script
	ret

GXSIfNotEqual:
	call GXScriptByte
	ld b, a
	call GXScriptWord
	ld a, [wGXScriptVar]
	cp b
	jr nz, GXScriptSetPos
	and a
	ret

GXSIfGreater: ; var > value
	call GXScriptByte
	ld b, a
	call GXScriptWord
	ld a, [wGXScriptVar]
	cp b
	jr z, .no
	jr nc, GXScriptSetPos
.no
	and a
	ret

GXSIfLess: ; var < value
	call GXScriptByte
	ld b, a
	call GXScriptWord
	ld a, [wGXScriptVar]
	cp b
	jp c, GXScriptSetPos
	and a
	ret

; ---------------------------------------------------------------------------------------------- variable, events, scene

GXSSetVal:
	call GXScriptByte
GXScriptSetVar:
	ld [wGXScriptVar], a
	and a
	ret

GXSAddVal:
	call GXScriptByte
	ld hl, wGXScriptVar
	add [hl]
	jr GXScriptSetVar

GXSReadVar:
	call GXScriptByte
	ld c, a
	cp VAR_FACING
	jr z, .facing
	cp NUM_GX_VARS
	jr nc, .zero
	add a
	ld e, a
	ld d, 0
	ld hl, GXScriptVarAddresses
	add hl, de
	ld a, [hli]
	ld h, [hl]
	ld l, a
	or h
	jr z, .computed ; a variable with no address: the routines below
	ld a, [hl]
	jp GXScriptSetVar
.zero
	xor a
	jp GXScriptSetVar
.facing ; pokered's facing byte is 0, 4, 8, $c: the direction times 4
	ld a, [wSpritePlayerStateData1FacingDirection]
	srl a
	srl a
	jp GXScriptSetVar
.computed ; (a read of VAR_FACING never gets here; the others are told apart by the id again)
	ld a, c ; the id
	cp VAR_WEEKDAY
	jr z, .weekday
	cp VAR_BADGES
	jr z, .badges
	cp VAR_DEXCAUGHT
	jr z, .dexCaught
	cp VAR_DEXSEEN
	jr z, .dexSeen
	cp VAR_BOXSPACE
	jr z, .boxSpace
	jr .zero ; VAR_UNOWNCOUNT, VAR_BATTLETYPE
.weekday ; wCurDay mod 7
	ld a, [wCurDay]
.mod7
	sub 7
	jr nc, .mod7
	add 7
	jp GXScriptSetVar
.badges
	ld hl, wJohtoBadges ; Lot 14a: the Johto badges only. Crystal's gym scripts act on the 6th and the 7th (`ifequal 6` / `ifequal 7`, the
	ld b, 1             ; Rockets of Goldenrod and of the Radio Tower), and a champion of Kanto has eight more on top
	call CountSetBits
	ld a, c
	jp GXScriptSetVar
.dexCaught
	ld hl, wPokedexOwned
	jr .countDex
.dexSeen
	ld hl, wPokedexSeen
.countDex
	ld b, wPokedexOwnedEnd - wPokedexOwned
	call CountSetBits
	ld a, c
	jp GXScriptSetVar
.boxSpace
	ld a, [wBoxCount]
	ld b, a
	ld a, MONS_PER_BOX
	sub b
	jp GXScriptSetVar

GXScriptVarAddresses:
	table_width 2
	dw wPartyCount     ; VAR_PARTYCOUNT
	dw 0               ; VAR_FACING (computed)
	dw wXCoord         ; VAR_XCOORD
	dw wYCoord         ; VAR_YCOORD
	dw wCurMap         ; VAR_MAP ; region: Kanto-only, the script VM spike variable
	dw wBattleResult   ; VAR_BATTLERESULT
	dw wTimeOfDay      ; VAR_TIMEOFDAY
	dw hHours          ; VAR_HOUR
	dw 0               ; VAR_WEEKDAY (computed)
	dw 0               ; VAR_BADGES
	dw 0               ; VAR_DEXCAUGHT
	dw 0               ; VAR_DEXSEEN
	dw 0               ; VAR_BOXSPACE
	dw 0               ; VAR_UNOWNCOUNT
	dw 0               ; VAR_BATTLETYPE
	assert_table_length NUM_GX_VARS

; Reads an event index from the script: hl = its byte of wEventFlags, a = its bit mask. Keeps nothing else.
GXScriptEventAddress:
	call GXScriptWord
; de = an event index: hl = its byte of wEventFlags, a = its bit mask
GXEventAddress:
	ld a, e
	and 7
	ld c, a
	srl d
	rr e
	srl d
	rr e
	srl d
	rr e
	ld hl, wEventFlags
	add hl, de
	ld a, 1
	inc c
.shift
	dec c
	ret z
	add a
	jr .shift

GXSCheckEvent:
	call GXScriptEventAddress
	and [hl]
	jp z, GXScriptSetVar
	ld a, 1
	jp GXScriptSetVar

GXSSetEvent:
	call GXScriptEventAddress
	or [hl]
	ld [hl], a
	and a
	ret

GXSClearEvent:
	call GXScriptEventAddress
	cpl
	and [hl]
	ld [hl], a
	and a
	ret

GXSCheckScene:
	ld a, [wGXScriptScene]
	jp GXScriptSetVar

; ---------------------------------------------------------------------------------------------- engine calls

; Calls the routine at bank b, address hl, and goes on.
GXScriptCallFar:
	ld a, b
	and a
	jr nz, .far
	call .home ; a routine in ROM0: no bank to switch (Bankswitch with 0 would map bank 1)
	and a
	ret
.home
	jp hl
.far
	call Bankswitch
	and a
	ret

GXSSpecial:
	call GXScriptByte
	ld c, a
	add a
	add c
	ld e, a
	ld d, 0
	ld hl, GXScriptSpecials
	add hl, de
	ld a, [hli]
	ld b, a
	ld a, [hli]
	ld h, [hl]
	ld l, a
	jr GXScriptCallFar

GXSCallAsm:
	call GXScriptWord
	call GXScriptByte
	ld b, a
	ld h, d
	ld l, e
	jr GXScriptCallFar

MACRO special_entry
	db BANK(\1)
	dw \1
ENDM

GXScriptSpecials:
	table_width 3
	special_entry GXSpecialNop       ; SPECIAL_NOP
	special_entry GXSpecialRestartMapMusic ; SPECIAL_RESTART_MAP_MUSIC
	special_entry HealParty          ; SPECIAL_HEAL_PARTY
	special_entry GBFadeOutToBlack   ; SPECIAL_FADE_BLACK
	special_entry AnimateHealingMachine ; SPECIAL_HEAL_MACHINE_ANIM
	special_entry ActivatePC         ; SPECIAL_POKECENTER_PC
	special_entry GXSpecialSetBlackoutPoint ; SPECIAL_SET_BLACKOUT_POINT
	special_entry GXSpecialFadeOutMusic ; SPECIAL_FADE_OUT_MUSIC
	special_entry GBFadeOutToWhite   ; SPECIAL_FADE_OUT_TO_WHITE
	special_entry GBFadeInFromWhite  ; SPECIAL_FADE_IN_FROM_WHITE
	special_entry GBFadeInFromBlack  ; SPECIAL_FADE_IN_FROM_BLACK
	special_entry GBFadeOutToBlack   ; SPECIAL_FADE_OUT_TO_BLACK
	special_entry UpdateSprites      ; SPECIAL_RELOAD_SPRITES
	special_entry GXSpecialPlaceMoney ; SPECIAL_PLACE_MONEY_TOP_RIGHT
	special_entry PlayDefaultMusic   ; SPECIAL_PLAY_MAP_MUSIC
	special_entry GXSpecialPlayCurMonCry ; SPECIAL_PLAY_CUR_MON_CRY
	special_entry GXSpecialFindPartyMon ; SPECIAL_FIND_PARTY_MON_THAT_SPECIES_YOUR_TRAINER_ID
	special_entry GXSpecialPlaySlowCry ; SPECIAL_PLAY_SLOW_CRY
	special_entry GXSpecialCheckFirstMonIsEgg ; SPECIAL_CHECK_FIRST_MON_IS_EGG
	special_entry GXSpecialFirstMonHappiness ; SPECIAL_GET_FIRST_POKEMON_HAPPINESS
	special_entry GXSpecialDayCareMan ; SPECIAL_DAY_CARE_MAN
	special_entry GXSpecialDayCareLady ; SPECIAL_DAY_CARE_LADY
	special_entry GXSpecialGiveOddEgg ; SPECIAL_GIVE_ODD_EGG
	special_entry GXSpecialCoinCaseBalance ; SPECIAL_DISPLAY_COIN_CASE_BALANCE
	special_entry GXSpecialParked    ; SPECIAL_PARKED
	special_entry JohtoInitRoamMons  ; SPECIAL_INIT_ROAM_MONS (Lot 15d)
	special_entry JohtoMonCheck      ; SPECIAL_MON_CHECK
	special_entry JohtoBeastsCheck   ; SPECIAL_BEASTS_CHECK
	special_entry JohtoGiveDratini   ; SPECIAL_GIVE_DRATINI
	special_entry GXSpecialMoveDeletion ; SPECIAL_MOVE_DELETION
	assert_table_length NUM_GX_SPECIALS

GXSpecialNop:
	ret

; ---------------------------------------------------------------------------------------------- text

; Opens the dialogue box the way DisplayTextID does (its init), and closes it with the tail of DisplayTextID.
GXScriptOpenBox:
	ld hl, wGXScriptFlags
	bit GXS_TEXT, [hl]
	ret nz ; already open (a talk starts with the box open)
	bit GXS_CLOSE, [hl]
	jr z, .open
	res GXS_CLOSE, [hl] ; closed for the script, still on screen: reopen it as it is
	set GXS_TEXT, [hl]
	ret
.open
	set GXS_TEXT, [hl]
	xor a
	ld [wJoyIgnore], a
	ld [wAutoTextBoxDrawingControl], a
	inc a ; any text id but 0 (the start menu): the plain dialogue box
	ldh [hTextID], a
	farjp DisplayTextIDInit

GXScriptCloseBox:
	ld hl, wGXScriptFlags
	res GXS_TEXT, [hl]
	bit GXS_TALK, [hl]
	jr z, GXScriptCloseBoxNow
	set GXS_CLOSE, [hl] ; a talk: DisplayTextID closes the box when the script is over (once, not twice)
	ret

GXScriptCloseBoxNow:
	ldh a, [hLoadedROMBank]
	push af
	jp CloseTextDisplay ; pops the bank, and ends in UpdateSprites' ret: back to our caller

; A command that moves the world on (a walk, an emote, a pause) first closes a box that a talk's closetext left on screen.
GXScriptFlush:
	ld hl, wGXScriptFlags
	bit GXS_CLOSE, [hl]
	ret z
	res GXS_CLOSE, [hl]
	jr GXScriptCloseBoxNow

GXSOpenText:
	call GXScriptOpenBox
	and a
	ret

GXSCloseText:
	ld a, [wGXScriptFlags]
	bit GXS_TEXT, a
	call nz, GXScriptCloseBox
	and a
	ret

; a = bank, de = address of a text: prints it in the box, which is opened first if need be. The text engine reads
; it through a text_far in wGXScriptTextFar, so the text may be in any bank and the VM stays mapped.
GXScriptPrint:
	push af
	push de
	ld a, [wGXScriptFlags]
	bit GXS_TEXT, a
	call z, GXScriptOpenBox
	pop de
	pop af
	ld hl, wGXScriptTextFar
	ld [hl], TX_FAR
	inc hl
	ld [hl], e
	inc hl
	ld [hl], d
	inc hl
	ld [hli], a
	ld [hl], TX_END
	ld hl, wGXScriptTextFar
	call PrintText
	and a
	ret

GXSWriteText:
	call GXScriptWord
	ld a, [wGXScriptBank]
	jr GXScriptPrint

GXSFarWriteText:
	call GXScriptWord
	call GXScriptByte
	jr GXScriptPrint

GXSWaitButton:
	call WaitForTextScrollButtonPress
	and a
	ret

GXSPromptButton:
	call ManualTextScroll
	and a
	ret

GXSYesNo: ; the var is 1 for YES
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	xor 1
	jp GXScriptSetVar

GXSJumpTextFacePlayer:
	call GXFacePlayer
GXSJumpText:
	call GXScriptWord
	ld a, [wGXScriptBank]
	call GXScriptPrint
	call WaitForTextScrollButtonPress
	ld a, [wGXScriptFlags]
	bit GXS_TEXT, a
	call nz, GXScriptCloseBox
	jp GXSEnd ; Crystal's JumpTextScript ends with `end`: back to the caller of an scall

; ---------------------------------------------------------------------------------------------- objects

; a = the next script byte read as an object: PLAYER (0), LAST_TALKED (the sprite the player talked to), else a sprite
; index. Keeps bc, de, hl.
GXScriptObjArg:
	call GXScriptByte
	cp LAST_TALKED
	ret nz
	ld a, [wGXScriptTalked]
	ret

; a = the object (0 = the player), c = a direction (0-3): the object faces it, and keeps facing it when a text box
; closes (CloseTextDisplay puts every sprite's ORIGFACINGDIRECTION back).
GXTurnObject:
	swap a
	add SPRITESTATEDATA1_FACINGDIRECTION
	ld l, a
	ld h, HIGH(wSpriteStateData1)
	ld a, c
	add a
	add a
	ld [hl], a
	inc h ; wSpriteStateData2: the original facing sits at the same offset
	ld [hl], a
	jp UpdateSprites

GXSTurnObject:
	call GXScriptObjArg
	ld b, a
	call GXScriptByte
	ld c, a
	ld a, b
	call GXTurnObject
	and a
	ret

; The talked-to object turns toward the player, the larger axis deciding (ties: vertical).
GXFacePlayer:
	ld a, [wGXScriptTalked]
	and a
	ret z
	ld b, a
	call GXDirToPlayer
	ld a, b
	jp GXTurnObject

GXSFacePlayer:
	call GXFacePlayer
	and a
	ret

; hl = the destination list, c = 0 for NPC movement bytes, 1 for joypad masks. Converts the Crystal movement bytes at
; the script position (the caller points it at the data) up to step_end. Returns b = the number of steps, and the
; turn_head that ends the movement in wGXScriptWait (bit 7, direction << 4). Crystal's movements (macros/scripts/movement.asm
; there) map as: turn_head $00-$03 a turn (the last one is applied when the movement ends); turn_step, slow_step, step, big_step,
; the slides and the jumps ($04-$37) one step each (a jump has no arc, a slide no sliding); turn_away and turn_in ($20-$27)
; a turn; fix_facing, remove_fixed_facing, set_sliding, remove_sliding, show_object, hide_object ($38-$3d) and every step_sleep
; ($3e-$46, the last one with a length byte) nothing: an NPC list has no pause and the walk keeps its own pace.
GXMovementConvert:
	ld b, 0
.next
	call GXScriptByte
	cp $47 ; step_end
	ret z
	cp $46 ; step_sleep with a length byte after it
	jr nz, .notLong
	call GXScriptByte
	jr .next
.notLong
	cp $3e
	jr nc, .next ; step_sleep 1-8, and what is above step_end: not movements
	cp $38
	jr nc, .next ; remove_sliding .. hide_object
	cp $2c
	jr nc, .step ; the jumps
	cp $28
	jr nc, .next ; turn_waterfall
	cp $20
	jr nc, .turn ; turn_away, turn_in
	cp $04
	jr nc, .step ; turn_step .. the slides
.turn ; a turn: the direction is the low two bits
	and 3
	swap a
	or $80
	ld [wGXScriptWait], a
	jr .next
.step
	and 3
	bit 0, c
	jr nz, .pad
	rrca ; NPC_MOVEMENT_DOWN/UP/LEFT/RIGHT = direction << 6
	rrca
	jr .store
.pad
	ld e, a
	ld d, 0
	push hl
	ld hl, GXMovementPadMasks
	add hl, de
	ld a, [hl]
	pop hl
.store
	ld [hli], a
	inc b
	jr .next

GXMovementPadMasks:
	db PAD_DOWN, PAD_UP, PAD_LEFT, PAD_RIGHT

; Scratch of one applymovement, in the unused tail of the NPC list's union (the NPC list is a few dozen bytes, the joypad list starts
; 120 bytes in, the scratch 110 bytes in)
DEF wGXMvObject   EQUS "wNPCMovementDirections + 110" ; the object that moves
DEF wGXMvFollower EQUS "wNPCMovementDirections + 111" ; its follower ($ff: none)
DEF wGXMvData     EQUS "wNPCMovementDirections + 112" ; the movement data (word)
DEF wGXMvTrail    EQUS "wNPCMovementDirections + 114" ; 1: building a follower's list
DEF wGXMvDir      EQUS "wNPCMovementDirections + 115" ; the direction a follower's list starts with
DEF wGXMvWait     EQUS "wNPCMovementDirections + 116" ; the leader's final turn, kept while a follower's list is converted

GXSApplyMovement:
	call GXScriptFlush
	call GXScriptObjArg
	ld [wGXMvObject], a
	call GXScriptWord ; de = the movement data
	ld a, e
	ld [wGXMvData], a
	ld a, d
	ld [wGXMvData + 1], a
	ld hl, wGXScriptPos ; the position after the arguments goes to the stack, the data is read as if it were the script
	ld a, [hli]
	ld h, [hl]
	ld l, a
	push hl
	xor a
	ld [wGXScriptWait], a
	call GXFollowerOf
	ld [wGXMvFollower], a
	ld a, [wGXMvObject]
	and a
	jr nz, .npcLeads
; the player leads. His follower's list goes first (MoveSprite clears the first joypad state), then his own
	ld a, [wGXMvFollower]
	inc a
	jr z, .player
	dec a
	ld b, a
	call GXDirToPlayer ; c = the follower's direction to the player
	ld d, c
	ld bc, 1 << 8 ; trailing, NPC bytes
	call GXMvBuild
	ld a, b
	and a
	jr z, .player
	ld a, [wGXMvFollower]
	call GXMvStartNPC
.player
	ld bc, 1 ; the whole movement, joypad masks
	call GXMvBuild
	call GXMvStartPlayer
	ld a, [wGXMvFollower]
	inc a
	ld a, GXS_WAIT_PLAYER << GXS_WAIT_SHIFT
	jr z, .waits
	ld a, GXS_WAIT_BOTH << GXS_WAIT_SHIFT
	jr .waits
.npcLeads
	ld bc, 0 ; the whole movement, NPC bytes
	call GXMvBuild
	ld a, [wGXMvObject]
	call GXMvStartNPC
	ld a, GXS_WAIT_NPC << GXS_WAIT_SHIFT
	ld hl, wGXMvFollower
	inc [hl]
	jr z, .waits ; nobody follows
	dec [hl]
	ld a, [wGXMvObject]
	ld b, a
	call GXDirToPlayer
	ld a, c
	xor 1 ; the player's direction to him
	ld d, a
	ld bc, 1 << 8 | 1 ; trailing, joypad masks
	call GXMvBuild
	call GXMvStartPlayer
	ld a, GXS_WAIT_BOTH << GXS_WAIT_SHIFT
.waits
	ld c, a
	pop hl
	ld a, l ; the script goes on after its arguments
	ld [wGXScriptPos], a
	ld a, h
	ld [wGXScriptPos + 1], a
	ld a, [wGXScriptWait] ; the turn that ends the leader's movement: bit 7, direction << 4, object
	and a
	jr z, .noTurn
	ld hl, wGXMvObject
	or [hl]
	ld [wGXScriptWait], a
.noTurn
	ld a, c
	jp GXScriptYield

; a = the follower of the object in wGXMvObject: the one `follow` set (wGXFollow), $ff when the object leads nobody
GXFollowerOf:
	ld a, [wGXFollow]
	bit 7, a
	jr z, .none
	ld c, a
	and $3f
	ld b, a ; the NPC of the pair
	ld a, [wGXMvObject]
	bit 6, c
	jr z, .playerLeads
	cp b ; the NPC leads: the player follows
	jr nz, .none
	xor a
	ret
.playerLeads
	and a
	jr nz, .none
	ld a, b
	ret
.none
	ld a, $ff
	ret

; c = 0 NPC bytes / 1 joypad masks, b = 0 the whole movement / 1 a follower's (the direction d first, then the movement without its last
; step: it ends on the cell the leader left). Writes the list where its engine reads it; returns b = the steps (0: none).
; The NPC list ends with -1.
GXMvBuild:
	ld a, b
	ld [wGXMvTrail], a
	ld a, d
	ld [wGXMvDir], a
	ld a, [wGXScriptWait]
	ld [wGXMvWait], a
	call GXMvBase
	ld a, [wGXMvTrail]
	and a
	jr z, .convert
	inc hl ; room for the first direction
.convert
	ld a, [wGXMvData]
	ld [wGXScriptPos], a
	ld a, [wGXMvData + 1]
	ld [wGXScriptPos + 1], a
	call GXMovementConvert ; b = steps, hl = after the last, c unchanged
	ld a, [wGXMvTrail]
	and a
	jr z, .whole
	ld a, [wGXMvWait]
	ld [wGXScriptWait], a ; the leader's turn, not the follower's
	ld a, b
	and a
	ret z
	dec hl ; the last step is the leader's alone
	bit 0, c
	jr nz, .prefix
	ld [hl], -1
.prefix
	ld a, [wGXMvDir]
	bit 0, c
	jr nz, .padPrefix
	rrca
	rrca
	jr .storePrefix
.padPrefix
	push hl
	ld e, a
	ld d, 0
	ld hl, GXMovementPadMasks
	add hl, de
	ld a, [hl]
	pop hl
.storePrefix
	push af
	call GXMvBase
	pop af
	ld [hl], a
	ret
.whole
	bit 0, c
	ret nz
	ld [hl], -1
	ret

; hl = where the list of mode c starts
GXMvBase:
	ld hl, wNPCMovementDirections
	bit 0, c
	ret z
	ld hl, wSimulatedJoypadStatesEnd
	ret

; a = the sprite: it walks its list (wNPCMovementDirections)
GXMvStartNPC:
	ldh [hSpriteIndex], a
	ld de, wNPCMovementDirections
	jp MoveSprite

; b = the steps of the list at wSimulatedJoypadStatesEnd: the player walks it (it is read from the last state down: reversed here)
GXMvStartPlayer:
	ld a, b
	ld [wSimulatedJoypadStatesIndex], a
	srl a
	jr z, .go
	ld c, a
	ld hl, wSimulatedJoypadStatesEnd
	ld e, b
	ld d, 0
	add hl, de
	dec hl ; hl = the last state
	ld de, wSimulatedJoypadStatesEnd
.swap
	ld a, [de]
	ld b, [hl]
	ld [hl], a
	ld a, b
	ld [de], a
	inc de
	dec hl
	dec c
	jr nz, .swap
.go
	jp StartSimulatingJoypadStates

; b = the sprite: c = the direction (0-3, Crystal's order) from it to the player, the larger axis deciding (ties: vertical)
GXDirToPlayer:
	ld a, b
	swap a
	add SPRITESTATEDATA2_MAPY ; offset 4; wSpriteStateData2 holds map y + 4, x + 4
	ld l, a
	ld h, HIGH(wSpriteStateData2)
	ld a, [hli]
	sub 4
	ld c, a ; npc y
	ld a, [hl]
	sub 4
	ld d, a ; npc x
	ld a, [wYCoord]
	sub c
	ld c, a ; dy, signed
	ld a, [wXCoord]
	sub d
	ld d, a ; dx, signed
	ld a, c
	call .abs
	ld e, a
	ld a, d
	call .abs
	cp e
	jr c, .vertical ; |dx| < |dy|
	jr z, .vertical
	bit 7, d
	ld c, RIGHT - DOWN
	ret z
	dec c ; LEFT
	ret
.vertical
	bit 7, c
	ld c, UP - DOWN
	ret nz
	dec c ; DOWN
	ret
.abs
	bit 7, a
	ret z
	cpl
	inc a
	ret

; a = the wait bits: stop this slice, the tick goes on when the wait is over
GXScriptYield:
	push af
	call GXScriptFlush
	pop af
	ld hl, wGXScriptFlags
	or [hl]
	ld [hl], a
	scf
	ret

GXSShowEmote:
	call GXScriptFlush
	call GXScriptByte
	ld [wWhichEmotionBubble], a
	call GXScriptObjArg
	ld [wEmotionBubbleSpriteIndex], a
	call GXScriptByte ; the frames: EmotionBubble keeps the bubble 60 frames
	predef EmotionBubble
	and a
	ret

; a = the object: its toggle index in wToggleableObjectIndex, carry when it has one
GXFindToggle:
	ld b, a ; the list holds the sprite index and the toggle index of each toggleable object of the map
	ld hl, wToggleableObjectList
.loop
	ld a, [hli]
	cp -1
	jr z, .none
	cp b
	ld a, [hli]
	jr nz, .loop
	ld [wToggleableObjectIndex], a
	scf
	ret
.none
	and a
	ret

GXSAppear:
	call GXScriptFlush
	call GXScriptObjArg
	ld b, a
	ld c, 0
	ld a, [wCurRegion]
	cp REGION_JOHTO
	jp z, GXObjectSetHiddenNoCarry ; region 1: the object's event flag and hidden bit (no toggles)
	ld a, b
	call GXFindToggle
	jr nc, .done
	predef ShowObject
.done
	and a
	ret

GXSDisappear:
	call GXScriptFlush
	call GXScriptObjArg
	ld b, a
	ld c, 1
	ld a, [wCurRegion]
	cp REGION_JOHTO
	jp z, GXObjectSetHiddenNoCarry
	ld a, b
	call GXFindToggle
	jr nc, .done
	predef HideObject
.done
	and a
	ret

; ---------------------------------------------------------------------------------------------- sound, time

GXSPlayMusic:
	ld a, SFX_STOP_ALL_MUSIC
	call PlaySound
	call GXScriptByte
	and a ; MUSIC_NONE: Crystal's way to stop the music
	ret z
	call PlayMusic
	and a
	ret

GXSPlaySound:
	call GXScriptByte
	call PlaySound
	and a
	ret

GXSWaitSfx:
	call WaitForSoundToFinish
	and a
	ret

GXSPause: ; Crystal's Script_pause: 2 frames per unit (`ld c, 2 / call DelayFrames`), synchronous: the world stands still
	call GXScriptFlush
	call GXScriptByte
	and a
	ret z
	ld b, a
.loop
	push bc
	ld c, 2
	call DelayFrames
	pop bc
	dec b
	jr nz, .loop
	and a
	ret

; ---------------------------------------------------------------------------------------------- items, Pokemon, battles, warps

; The var is 1 when it went in. Calls with hl and the carry of the routine.
GXSGiveItem:
	call GXScriptByte
	ld b, a
	call GXScriptByte
	ld c, a
	call GiveItem
GXScriptVarFromCarry:
	ld a, 0
	rla
	jp GXScriptSetVar

GXSVerboseGiveItem:
	call GXSGiveItem
GXVerboseGiven:
	ret z ; GXScriptSetVar leaves z when nothing went in
	ld de, GXReceivedItemText
	ld a, BANK(GXReceivedItemText)
	call GXScriptPrint
	ld a, SFX_GET_ITEM_1
	call PlaySound
	call WaitForSoundToFinish
	ld a, 1
	jp GXScriptSetVar

GXReceivedItemText:
	text "<PLAYER> reçoit"
	line "@"
	text_ram wStringBuffer
	text "!@"
	text_end

GXSCheckItem:
	call GXScriptByte
	ld b, a
	cp ITEM_MACHINE ; GX (Lot 15d): the number follows the marker
	jr nz, .check
	call GXScriptByte
	ld [wMachineNum], a
	ld b, ITEM_MACHINE
.check
	call IsItemInBag
	ld a, 0
	jp z, GXScriptSetVar
	inc a
	jp GXScriptSetVar

GXSGivePoke:
	call GXScriptByte
	ld b, a
	call GXScriptByte
	ld c, a
	call GivePokemon
	jr GXScriptVarFromCarry

; species (word, low byte first), level: a gift of a species of 256 and above (givepoke is the byte form)
GXSGivePoke16:
	call GXScriptByte
	ld b, a
	call GXScriptByte
	ld d, a
	call GXScriptByte
	ld c, a
	call GivePokemon16
	jr GXScriptVarFromCarry

; map, x, y. The spike places the player by warp id only: with x = $ff, y is the destination warp id (Kanto's
; form); any other x is a position, which waits for the header v2 and SavedMapPlace (10.2): warp 0 then.
GXSWarp:
	call GXScriptByte
	ldh [hWarpDestinationMap], a
	call GXScriptByte
	ld b, a
	call GXScriptByte
	inc b
	jr z, .id
	xor a
.id
	ld [wDestinationWarpID], a
	ld hl, wStatusFlags3
	set BIT_WARP_FROM_CUR_SCRIPT, [hl]
	jp GXSEnd.stop

GXSLoadTrainer: ; only noted: wCurOpponent starts a battle at the next overworld loop, so startbattle sets it
	call GXScriptByte
	inc a
	ld [wGXScriptTrainer], a
	call GXScriptByte
	ld [wTrainerNo], a
	and a
	ret

GXSStartBattle:
	ld a, [wGXScriptTrainer]
	and a
	jr nz, .trainer
	ld a, [wCurOpponent] ; species-lo ok (a wild Pokemon loaded by loadwildmon: its battle starts at the next overworld iteration)
	and a
	ret z ; nothing to fight
	ld a, GXS_WAIT_BATTLE << GXS_WAIT_SHIFT
	jp GXScriptYield
.trainer
	dec a
	ld [wTrainerClass], a
	ld a, OPPONENT_TRAINER
	ld [wCurOpponent], a ; species-lo ok (the marker OPPONENT_TRAINER, not a species)
	xor a
	ld [wGXScriptTrainer], a
	ld a, GXS_WAIT_BATTLE << GXS_WAIT_SHIFT
	jp GXScriptYield

GXSReloadMapAfterBattle:
	and a
	ret

; ---------------------------------------------------------------------------------------------- the table

GXScriptCommands:
	table_width 2
	dw GXSEnd                 ; gxs_end
	dw GXSJump                ; gxs_sjump
	dw GXSCall                ; gxs_scall
	dw GXSFarSJump            ; gxs_farsjump
	dw GXSFarSCall            ; gxs_farscall
	dw GXSIfFalse             ; gxs_iffalse
	dw GXSIfTrue              ; gxs_iftrue
	dw GXSIfEqual             ; gxs_ifequal
	dw GXSIfNotEqual          ; gxs_ifnotequal
	dw GXSIfGreater           ; gxs_ifgreater
	dw GXSIfLess              ; gxs_ifless
	dw GXSSetVal              ; gxs_setval
	dw GXSAddVal              ; gxs_addval
	dw GXSReadVar             ; gxs_readvar
	dw GXSCheckEvent          ; gxs_checkevent
	dw GXSSetEvent            ; gxs_setevent
	dw GXSClearEvent          ; gxs_clearevent
	dw GXSCheckScene          ; gxs_checkscene
	dw GXSSetScene            ; gxs_setscene
	dw GXSSpecial             ; gxs_special
	dw GXSCallAsm             ; gxs_callasm
	dw GXSOpenText            ; gxs_opentext
	dw GXSCloseText           ; gxs_closetext
	dw GXSWriteText           ; gxs_writetext
	dw GXSFarWriteText        ; gxs_farwritetext
	dw GXSWaitButton          ; gxs_waitbutton
	dw GXSPromptButton        ; gxs_promptbutton
	dw GXSYesNo               ; gxs_yesorno
	dw GXSJumpText            ; gxs_jumptext
	dw GXSJumpTextFacePlayer  ; gxs_jumptextfaceplayer
	dw GXSFacePlayer          ; gxs_faceplayer
	dw GXSTurnObject          ; gxs_turnobject
	dw GXSApplyMovement       ; gxs_applymovement
	dw GXSShowEmote           ; gxs_showemote
	dw GXSAppear              ; gxs_appear
	dw GXSDisappear           ; gxs_disappear
	dw GXSPlayMusic           ; gxs_playmusic
	dw GXSPlaySound           ; gxs_playsound
	dw GXSWaitSfx             ; gxs_waitsfx
	dw GXSPause               ; gxs_pause
	dw GXSGiveItem            ; gxs_giveitem
	dw GXSVerboseGiveItem     ; gxs_verbosegiveitem
	dw GXSCheckItem           ; gxs_checkitem
	dw GXSGivePoke            ; gxs_givepoke
	dw GXSWarp                ; gxs_warp
	dw GXSLoadTrainer         ; gxs_loadtrainer
	dw GXSStartBattle         ; gxs_startbattle
	dw GXSReloadMapAfterBattle ; gxs_reloadmapafterbattle
	dw GXSGivePoke16          ; gxs_givepoke16
	dw GXSJumpStd             ; gxs_jumpstd
	dw GXSCallStd             ; gxs_callstd
	dw GXSEnd                 ; gxs_endcallback
	dw GXSSDefer              ; gxs_sdefer
	dw GXSSetMapScene         ; gxs_setmapscene
	dw GXSCheckMapScene       ; gxs_checkmapscene
	dw GXSRandom              ; gxs_random
	dw GXSReadMem             ; gxs_readmem
	dw GXSWriteMem            ; gxs_writemem
	dw GXSLoadMem             ; gxs_loadmem
	dw GXSWriteVar            ; gxs_writevar
	dw GXSCheckFlag           ; gxs_checkflag
	dw GXSSetFlag             ; gxs_setflag
	dw GXSClearFlag           ; gxs_clearflag
	dw GXSCheckTime           ; gxs_checktime
	dw GXSTakeItem            ; gxs_takeitem
	dw GXSGiveMoney           ; gxs_givemoney
	dw GXSTakeMoney           ; gxs_takemoney
	dw GXSCheckMoney          ; gxs_checkmoney
	dw GXSGiveCoins           ; gxs_givecoins
	dw GXSTakeCoins           ; gxs_takecoins
	dw GXSCheckCoins          ; gxs_checkcoins
	dw GXSGetNum              ; gxs_getnum
	dw GXSGetMonName          ; gxs_getmonname
	dw GXSGetItemName         ; gxs_getitemname
	dw GXSGetTrainerName      ; gxs_gettrainername
	dw GXSGetString           ; gxs_getstring
	dw GXSItemNotify          ; gxs_itemnotify
	dw GXSPocketIsFull        ; gxs_pocketisfull
	dw GXSLoadWildMon         ; gxs_loadwildmon
	dw GXSWinLossText         ; gxs_winlosstext
	dw GXSLoadTempTrainer     ; gxs_loadtemptrainer
	dw GXSTrainerText         ; gxs_trainertext
	dw GXSTrainerFlagAction   ; gxs_trainerflagaction
	dw GXSScriptTalkAfter     ; gxs_scripttalkafter
	dw GXSEndIfJustBattled    ; gxs_endifjustbattled
	dw GXSCheckJustBattled    ; gxs_checkjustbattled
	dw GXSTrainerWalk         ; gxs_trainerwalk
	dw GXSSetLastTalked       ; gxs_setlasttalked
	dw GXSFaceObject          ; gxs_faceobject
	dw GXSPokeMart            ; gxs_pokemart
	dw GXSCry                 ; gxs_cry
	dw GXSMusicFadeOut        ; gxs_musicfadeout
	dw GXSPlayMapMusic        ; gxs_playmapmusic
	dw GXSDontRestartMapMusic ; gxs_dontrestartmapmusic
	dw GXSWait                ; gxs_wait
	dw GXSMoveObject          ; gxs_moveobject
	dw GXSChangeBlock         ; gxs_changeblock
	dw GXSRefreshMap          ; gxs_refreshmap
	dw GXSEarthquake          ; gxs_earthquake
	dw GXSVariableSprite      ; gxs_variablesprite
	dw GXSFruitTree           ; gxs_fruittree
	dw GXSWarpFacing          ; gxs_warpfacing
	dw GXSEnd                 ; gxs_warpcheck
	dw GXSNop0                ; gxs_nop0
	dw GXSNop1                ; gxs_nop1
	dw GXSNop0                ; gxs_phone0
	dw GXSNop1                ; gxs_phone1
	dw GXSPhone2              ; gxs_phone2
	dw GXSPhoneVar0           ; gxs_phonevar0
	dw GXSPhoneVar1           ; gxs_phonevar1
	dw GXSPhoneVar2           ; gxs_phonevar2
	dw GXSAskForPhoneNumber   ; gxs_askforphonenumber
	dw GXSFollow              ; gxs_follow
	dw GXSStopFollow          ; gxs_stopfollow
	dw GXSLoadMenu            ; gxs_loadmenu
	dw GXSVerticalMenu        ; gxs_verticalmenu
	dw GXSCloseWindow         ; gxs_closewindow
	dw GXSCheckPoke           ; gxs_checkpoke
	dw GXSPokePic             ; gxs_pokepic
	dw GXSClosePokePic        ; gxs_closepokepic
	dw GXSCatchTutorial       ; gxs_catchtutorial
	dw GXSVerboseGiveItemVar  ; gxs_verbosegiveitemvar
	dw GXSGiveEgg             ; gxs_giveegg
	dw GXSTrade               ; gxs_trade
	dw GXSElevator            ; gxs_elevator
	dw GXSSetSpecies          ; gxs_setspecies
	dw GXS2DMenu              ; gxs_2dmenu
	dw GXSWriteCmdQueue       ; gxs_writecmdqueue
	assert_table_length NUM_GXS_COMMANDS


; ---------------------------------------------------------------------------------------------- the debug bridge

INCLUDE "engine/gx/script_vm_cmds.asm"
INCLUDE "engine/gx/script_vm_battle.asm"
INCLUDE "engine/gx/script_vm_world.asm"
INCLUDE "engine/gx/script_vm_14v.asm"
INCLUDE "data/johto/marts.asm"
INCLUDE "data/johto/fruit_trees.asm"
INCLUDE "engine/gx/johto_events.asm"
INCLUDE "data/johto/initial_events.asm"
INCLUDE "data/johto/engine_flags.asm"
INCLUDE "engine/gx/script_vm_bridge.asm"
INCLUDE "engine/gx/std_scripts.asm"
