; GX script VM constants (Lot 10, step 10.5c, docs/script-vm.md): opcodes, readvar and special ids, Crystal names,
; and the spike's test ids. Included after the constants it names (EXCLAMATION_BUBBLE).

DEF PLAYER EQU 0

; EmotionBubble ids (constants/script_constants.asm) under Crystal's names
DEF EMOTE_SHOCK    EQU EXCLAMATION_BUBBLE
DEF EMOTE_QUESTION EQU QUESTION_BUBBLE
DEF EMOTE_HAPPY    EQU SMILE_BUBBLE

; readvar ids (the spike's set; Crystal's VAR_* names)
	const_def
	const VAR_PARTYCOUNT ; wPartyCount
	const VAR_FACING     ; the player's facing, as a direction (0-3)
	const VAR_XCOORD     ; wXCoord
	const VAR_YCOORD     ; wYCoord
	const VAR_MAP        ; wCurMap

; special ids (the table GXScriptSpecials in engine/gx/script_vm.asm)
	const_def
	const SPECIAL_NOP
	const SPECIAL_RESTART_MAP_MUSIC ; Crystal's RestartMapMusic
	const SPECIAL_HEAL_PARTY        ; Crystal's HealParty
	const SPECIAL_FADE_BLACK        ; Crystal's FadeBlackQuickly (a plain fade here)
	const NUM_GX_SPECIALS

; opcodes
	const_def
	const gxs_end                  ; $00
	const gxs_sjump                ; $01
	const gxs_scall                ; $02
	const gxs_farsjump             ; $03
	const gxs_farscall             ; $04
	const gxs_iffalse              ; $05
	const gxs_iftrue               ; $06
	const gxs_ifequal              ; $07
	const gxs_ifnotequal           ; $08
	const gxs_ifgreater            ; $09
	const gxs_ifless               ; $0a
	const gxs_setval               ; $0b
	const gxs_addval               ; $0c
	const gxs_readvar              ; $0d
	const gxs_checkevent           ; $0e
	const gxs_setevent             ; $0f
	const gxs_clearevent           ; $10
	const gxs_checkscene           ; $11
	const gxs_setscene             ; $12
	const gxs_special              ; $13
	const gxs_callasm              ; $14
	const gxs_opentext             ; $15
	const gxs_closetext            ; $16
	const gxs_writetext            ; $17
	const gxs_farwritetext         ; $18
	const gxs_waitbutton           ; $19
	const gxs_promptbutton         ; $1a
	const gxs_yesorno              ; $1b
	const gxs_jumptext             ; $1c
	const gxs_jumptextfaceplayer   ; $1d
	const gxs_faceplayer           ; $1e
	const gxs_turnobject           ; $1f
	const gxs_applymovement        ; $20
	const gxs_showemote            ; $21
	const gxs_appear               ; $22
	const gxs_disappear            ; $23
	const gxs_playmusic            ; $24
	const gxs_playsound            ; $25
	const gxs_waitsfx              ; $26
	const gxs_pause                ; $27
	const gxs_giveitem             ; $28
	const gxs_verbosegiveitem      ; $29
	const gxs_checkitem            ; $2a
	const gxs_givepoke             ; $2b
	const gxs_warp                 ; $2c
	const gxs_loadtrainer          ; $2d
	const gxs_startbattle          ; $2e
	const gxs_reloadmapafterbattle ; $2f
DEF NUM_GXS_COMMANDS EQU const_value

; ---------------------------------------------------------------------------------------------- VM state
; wGXScriptFlags
DEF GXS_ACTIVE EQU 0 ; a script is running (or waiting)
DEF GXS_TEXT   EQU 1 ; a text box is open (opentext without closetext)
DEF GXS_CLOSE  EQU 2 ; the box is closed for the script but still on screen: a talk, where DisplayTextID closes it
DEF GXS_TALK   EQU 6 ; the script runs inside DisplayTextID (the box is open at the start and closes at the end)
DEF GXS_WAIT_SHIFT EQU 3 ; bits 3-5: what the script waits for
DEF GXS_WAIT_MASK  EQU %00111000
	const_def
	const GXS_WAIT_NONE_  ; 0
	const GXS_WAIT_NPC    ; an NPC movement (BIT_SCRIPTED_NPC_MOVEMENT)
	const GXS_WAIT_PLAYER ; the player's simulated joypad states
	const GXS_WAIT_BATTLE ; a battle started by startbattle
DEF GXS_MAX_DEPTH EQU 4 ; scall frames

IF DEF(_DEBUG) ; the debug content only: the release has no event, scene or object of the spike
; ---------------------------------------------------------------------------------------------- spike test ids
; Event ids for the debug content (engine/gx/script_vm_test.asm): the last 16 bits of wEventFlags, past anything the
; allocator of the Johto converter hands out (it fills upward from the first free bit and avoids every reset window).
DEF EVENT_GXVM_0 EQU NUM_EVENTS - 16
DEF EVENT_GXVM_1 EQU NUM_EVENTS - 15
DEF EVENT_GXVM_2 EQU NUM_EVENTS - 14
DEF EVENT_GXVM_3 EQU NUM_EVENTS - 13
DEF EVENT_GXVM_4 EQU NUM_EVENTS - 12
DEF EVENT_GXVM_5 EQU NUM_EVENTS - 11
DEF EVENT_GXVM_6 EQU NUM_EVENTS - 10
DEF EVENT_GXVM_7 EQU NUM_EVENTS - 9
; Crystal's event names of the ported scripts, mapped onto them (the converter's allocator does this for the whole corpus)
DEF EVENT_TALKED_TO_MOM_AFTER_MYSTERY_EGG_QUEST EQU EVENT_GXVM_0
DEF EVENT_GAVE_MYSTERY_EGG_TO_ELM               EQU EVENT_GXVM_1
DEF EVENT_GOT_A_POKEMON_FROM_ELM                EQU EVENT_GXVM_2
DEF EVENT_DUDE_TALKED_TO_YOU                    EQU EVENT_GXVM_3
DEF EVENT_LEARNED_TO_CATCH_POKEMON              EQU EVENT_GXVM_4
; scenes of the Route 29 coord event
DEF SCENE_ROUTE29_NOOP           EQU 0
DEF SCENE_ROUTE29_CATCH_TUTORIAL EQU 1
DEF SCENE_ELMSLAB_MEET_ELM       EQU 2
DEF SCENE_ELMSLAB_CANT_LEAVE     EQU 3
; the objects of the ported scripts, on the sprites of PALLET_TOWN (1 = Prof. Oak, hidden at first, stands in for Elm; 2 = the girl; 3 = the fisher)
DEF NEWBARKTOWN_TEACHER      EQU 2
DEF NEWBARKTOWN_FISHER       EQU 3
DEF ROUTE29_COOLTRAINER_M1   EQU 3
DEF ELMSLAB_ELM              EQU 1
DEF MUSIC_MOM                EQU MUSIC_MEET_FEMALE_TRAINER ; Crystal's songs have no id in GX yet: the converter will allocate them
DEF SFX_GLASS_TING           EQU SFX_TINK
DEF SFX_TACKLE               EQU SFX_COLLISION
ENDC
