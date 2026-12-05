; GX script VM constants (Lot 10, step 10.5c, docs/script-vm.md): opcodes, readvar and special ids, Crystal names,
; and the spike's test ids. Included after the constants it names (EXCLAMATION_BUBBLE).

DEF PLAYER EQU 0
DEF SPRITE_VARS EQU $f0 ; the variable sprites of Crystal (SPRITE_CONSOLE .. SPRITE_BIG_DOLL ...): picture ids from here up are not GX's
DEF MARTTYPE_STANDARD EQU 0 ; Crystal's dialog types; every kind opens GX's own clerk menu
DEF MARTTYPE_BARGAIN  EQU 1
DEF MARTTYPE_PHARMACY EQU 2
DEF MARTTYPE_ROOFTOP  EQU 3
; the marts of data/johto/marts.asm (Crystal's MART_* ids: the converter appends them)
INCLUDE "constants/johto_mart_constants.asm" ; GXJ_MART (the debug mart of data/maps/johto/GxjTestB.asm), then Crystal's (Lot 12.4)
; Crystal's menu constants (the header of loadmenu, docs/script-vm.md "Lot 14v"): the VM's own values
DEF TEXTBOX_Y EQU 12
DEF MENU_BACKUP_TILES EQU 1
DEF STATICMENU_CURSOR EQU 1
DEF STATICMENU_DISABLE_B EQU 2
DEF LAST_TALKED EQU $fe ; Crystal's -2: the object the player last talked to (an object argument only)
DEF MUSIC_NONE EQU 0 ; playmusic MUSIC_NONE stops the music
DEF YOUR_MONEY EQU 0
DEF MOMS_MONEY EQU 1 ; parked: Mom's savings do not exist in GX (the commands answer "not enough")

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
; 12.3 (appended: the ids above are the 10.5c tests')
	const VAR_BATTLERESULT ; wBattleResult
	const VAR_TIMEOFDAY    ; 0 morning, 1 day, 2 night
	const VAR_HOUR         ; the in-game hour
	const VAR_WEEKDAY      ; 0 = Sunday
	const VAR_BADGES       ; the Johto badges the player has
	const VAR_DEXCAUGHT    ; Pokemon owned
	const VAR_DEXSEEN      ; Pokemon seen
	const VAR_BOXSPACE     ; free slots in the current box
	const VAR_UNOWNCOUNT   ; Unown caught (0: Unown are the open part of D3)
	const VAR_BATTLETYPE   ; write only: bit 0 = the battle can be lost (Crystal's BATTLETYPE_CANLOSE)
	const NUM_GX_VARS
DEF BATTLETYPE_CANLOSE EQU 1
; Crystal's other battle types (trap, force item, suicune, force shiny) change nothing in GX
DEF BATTLETYPE_TRAP      EQU 0
DEF BATTLETYPE_FORCEITEM EQU 0
DEF BATTLETYPE_SUICUNE   EQU 0
DEF BATTLETYPE_FORCESHINY EQU 0

; the Johto block of the save (11.6, docs/save-v6-plan.md): the play copy in SRAM bank 1. An address whose high byte is in
; GXSRAM_START..GXSRAM_END - 1 is read and written through SRAM (engine flags, the scene bytes).
DEF GXJOHTO_PLAY EQU $b6fe
DEF GXSRAM_START EQU $a0
DEF GXSRAM_END   EQU $c0
DEF ENGINE_FLAG_PARKED EQU 0 ; an engine flag entry's address: reads clear, writes ignored
DEF ENGINE_FLAG_SET    EQU 1 ; reads set, writes ignored
MACRO engine_flag ; address, bit: one entry of JohtoEngineFlags (data/johto/engine_flags.asm)
	dw (\1) + (\2) / 8
	db 1 << ((\2) % 8)
ENDM
; Crystal's string buffer numbers; its texts say text_ram wStringBuffer3, and GX has two: the odd numbers share
DEF STRING_BUFFER_1 EQU 0
DEF STRING_BUFFER_2 EQU 1
DEF STRING_BUFFER_3 EQU 2
DEF STRING_BUFFER_4 EQU 3
DEF STRING_BUFFER_5 EQU 4
DEF wStringBuffer1 EQUS "wStringBuffer"
DEF wStringBuffer2 EQUS "(wBuffer + 1)" ; +1: FarCopyData keeps its bank in wBuffer + 0 (12.0 review I2)
DEF wStringBuffer3 EQUS "wStringBuffer"
DEF wStringBuffer4 EQUS "(wBuffer + 1)"
DEF wStringBuffer5 EQUS "wStringBuffer"

; special ids (the table GXScriptSpecials in engine/gx/script_vm.asm)
	const_def
	const SPECIAL_NOP
	const SPECIAL_RESTART_MAP_MUSIC ; Crystal's RestartMapMusic
	const SPECIAL_HEAL_PARTY        ; Crystal's HealParty
	const SPECIAL_FADE_BLACK        ; Crystal's FadeBlackQuickly (a plain fade here)
; 12.3 (Crystal's names in snake case; the specials of Crystal's features that GX has not got are not here: the converter
; reports a `special` it cannot name, instead of a script that silently does nothing)
	const SPECIAL_HEAL_MACHINE_ANIM ; the Pokemon Center's machine (the setval of Crystal's HEALMACHINE_* is ignored)
	const SPECIAL_POKECENTER_PC     ; the PC of a Pokemon Center
	const SPECIAL_SET_BLACKOUT_POINT ; the nurse: where a blackout brings the player back (Kanto only until 12.1)
	const SPECIAL_FADE_OUT_MUSIC
	const SPECIAL_FADE_OUT_TO_WHITE
	const SPECIAL_FADE_IN_FROM_WHITE
	const SPECIAL_FADE_IN_FROM_BLACK
	const SPECIAL_FADE_OUT_TO_BLACK
	const SPECIAL_RELOAD_SPRITES    ; ReloadSpritesNoPalettes: the sprites of the map again
	const SPECIAL_PLACE_MONEY_TOP_RIGHT ; the money box
	const SPECIAL_PLAY_MAP_MUSIC
	const SPECIAL_PLAY_CUR_MON_CRY  ; the species in wCurPartySpecies
; Lot 14v: the specials of the Johto maps that GX can do (Crystal's names in snake case), and the parked ones
	const SPECIAL_FIND_PARTY_MON_THAT_SPECIES_YOUR_TRAINER_ID ; the var is 1 when the party has the species (setspecies); the OT is not looked at
	const SPECIAL_PLAY_SLOW_CRY     ; the cry of the species of setspecies (at the normal speed)
	const SPECIAL_CHECK_FIRST_MON_IS_EGG ; the var is 1 when the first party member is an egg
	const SPECIAL_GET_FIRST_POKEMON_HAPPINESS ; the var is the happiness of the first Pokemon that is not an egg, its name goes to string buffer 3
	const SPECIAL_DAY_CARE_MAN      ; GX's Day Care keeper, the Gentleman's dialogue (scripts/Daycare.asm)
	const SPECIAL_DAY_CARE_LADY     ; and the Granny's
	const SPECIAL_GIVE_ODD_EGG      ; an egg of one of the seven baby Pokemon at random
	const SPECIAL_DISPLAY_COIN_CASE_BALANCE ; the coins box at the top right
	const SPECIAL_PARKED            ; a feature GX has not got (Bug-Catching Contest, Slot Machine, Unown, the phone ...): nothing, the var is 0
	const SPECIAL_INIT_ROAM_MONS    ; Lot 15d: Raikou and Entei start to roam (engine/overworld/johto_roam.asm)
	const SPECIAL_MON_CHECK         ; the var is 1 when the player owns the species of setspecies
	const SPECIAL_BEASTS_CHECK      ; the var is 1 when Raikou, Entei and Suicune are all owned
	const SPECIAL_GIVE_DRATINI      ; the var 0: the last Dratini of the party gets EXTREMESPEED, 1: its normal moves
	const SPECIAL_MOVE_DELETION     ; GX's Move Deleter (engine/events/move_tutor.asm), the one of Mr. Psychic's house: Blackthorn's Move Deleter
	const NUM_GX_SPECIALS
; the same routine under other names of Crystal's
DEF SPECIAL_RELOAD_SPRITES_NO_PALETTES EQU SPECIAL_RELOAD_SPRITES
DEF SPECIAL_LOAD_USED_SPRITES_GFX      EQU SPECIAL_RELOAD_SPRITES
DEF SPECIAL_REFRESH_SPRITES            EQU SPECIAL_RELOAD_SPRITES
DEF SPECIAL_UPDATE_SPRITES             EQU SPECIAL_RELOAD_SPRITES
DEF SPECIAL_PLAYERS_HOUSE_PC           EQU SPECIAL_POKECENTER_PC
; the ones GX has nothing to do for (the clock is the console's, a bedroom has no decorations, there are no trainer rankings)
DEF SPECIAL_STUBBED_TRAINER_RANKINGS_HEALINGS EQU SPECIAL_NOP
DEF SPECIAL_SET_DAY_OF_WEEK                   EQU SPECIAL_NOP
DEF SPECIAL_INITIAL_SET_DST_FLAG              EQU SPECIAL_NOP
DEF SPECIAL_INITIAL_CLEAR_DST_FLAG            EQU SPECIAL_NOP
DEF SPECIAL_TOGGLE_DECORATIONS_VISIBILITY     EQU SPECIAL_NOP
DEF SPECIAL_TOGGLE_MAPTILE_DECORATIONS        EQU SPECIAL_NOP

; opcodes
	const_def
	const gxs_end                       ; $00
	const gxs_sjump                     ; $01
	const gxs_scall                     ; $02
	const gxs_farsjump                  ; $03
	const gxs_farscall                  ; $04
	const gxs_iffalse                   ; $05
	const gxs_iftrue                    ; $06
	const gxs_ifequal                   ; $07
	const gxs_ifnotequal                ; $08
	const gxs_ifgreater                 ; $09
	const gxs_ifless                    ; $0a
	const gxs_setval                    ; $0b
	const gxs_addval                    ; $0c
	const gxs_readvar                   ; $0d
	const gxs_checkevent                ; $0e
	const gxs_setevent                  ; $0f
	const gxs_clearevent                ; $10
	const gxs_checkscene                ; $11
	const gxs_setscene                  ; $12
	const gxs_special                   ; $13
	const gxs_callasm                   ; $14
	const gxs_opentext                  ; $15
	const gxs_closetext                 ; $16
	const gxs_writetext                 ; $17
	const gxs_farwritetext              ; $18
	const gxs_waitbutton                ; $19
	const gxs_promptbutton              ; $1a
	const gxs_yesorno                   ; $1b
	const gxs_jumptext                  ; $1c
	const gxs_jumptextfaceplayer        ; $1d
	const gxs_faceplayer                ; $1e
	const gxs_turnobject                ; $1f
	const gxs_applymovement             ; $20
	const gxs_showemote                 ; $21
	const gxs_appear                    ; $22
	const gxs_disappear                 ; $23
	const gxs_playmusic                 ; $24
	const gxs_playsound                 ; $25
	const gxs_waitsfx                   ; $26
	const gxs_pause                     ; $27
	const gxs_giveitem                  ; $28
	const gxs_verbosegiveitem           ; $29
	const gxs_checkitem                 ; $2a
	const gxs_givepoke                  ; $2b
	const gxs_warp                      ; $2c
	const gxs_loadtrainer               ; $2d
	const gxs_startbattle               ; $2e
	const gxs_reloadmapafterbattle      ; $2f
	const gxs_givepoke16                ; $30 (GX 11.4 f: the species is a word)
; ---- Lot 12.3: the full set (appended after $30; the order is the table's). Crystal's names and argument orders.
	const gxs_jumpstd                   ; $31 id (a byte: Crystal's is a word, there are 55 std scripts)
	const gxs_callstd                   ; $32
	const gxs_endcallback               ; $33 ends a callback or scene script (the same as end here: they run synchronously)
	const gxs_sdefer                    ; $34
	const gxs_setmapscene               ; $35 scene slot, scene
	const gxs_checkmapscene             ; $36 scene slot
	const gxs_random                    ; $37
	const gxs_readmem                   ; $38
	const gxs_writemem                  ; $39
	const gxs_loadmem                   ; $3a
	const gxs_writevar                  ; $3b
	const gxs_checkflag                 ; $3c
	const gxs_setflag                   ; $3d
	const gxs_clearflag                 ; $3e
	const gxs_checktime                 ; $3f
	const gxs_takeitem                  ; $40
	const gxs_givemoney                 ; $41
	const gxs_takemoney                 ; $42
	const gxs_checkmoney                ; $43
	const gxs_givecoins                 ; $44
	const gxs_takecoins                 ; $45
	const gxs_checkcoins                ; $46
	const gxs_getnum                    ; $47
	const gxs_getmonname                ; $48
	const gxs_getitemname               ; $49
	const gxs_gettrainername            ; $4a
	const gxs_getstring                 ; $4b
	const gxs_itemnotify                ; $4c
	const gxs_pocketisfull              ; $4d
	const gxs_loadwildmon               ; $4e species (word), level
	const gxs_winlosstext               ; $4f win text, loss text
	const gxs_loadtemptrainer           ; $50 the trainer of wGXScriptTrainerHdr (a johto_trainer header)
	const gxs_trainertext               ; $51 0 seen, 1 win, 2 loss text of the header
	const gxs_trainerflagaction         ; $52 0 reset, 1 set, 2 check the header's beaten flag
	const gxs_scripttalkafter           ; $53 the header's script after the battle
	const gxs_endifjustbattled          ; $54
	const gxs_checkjustbattled          ; $55
	const gxs_trainerwalk               ; $56 GX: the trainer who saw the player walks up to him (Crystal's TrainerWalkToPlayer)
	const gxs_setlasttalked             ; $57
	const gxs_faceobject                ; $58
	const gxs_pokemart                  ; $59 dialog type (unused), mart id (a word: an index into JohtoMarts)
	const gxs_cry                       ; $5a species (a word)
	const gxs_musicfadeout              ; $5b song, time
	const gxs_playmapmusic              ; $5c
	const gxs_dontrestartmapmusic       ; $5d the next RestartMapMusic does nothing
	const gxs_wait                      ; $5e frames
	const gxs_moveobject                ; $5f object, x, y
	const gxs_changeblock               ; $60 x, y, block
	const gxs_refreshmap                ; $61 draws the map again (also reloadmap, newloadmap)
	const gxs_earthquake                ; $62 n
	const gxs_variablesprite            ; $63 variable, picture
	const gxs_fruittree                 ; $64 tree
	const gxs_warpfacing                ; $65 facing, map, x, y
	const gxs_warpcheck                 ; $66 ends the script (the engine checks for a warp at every step)
	const gxs_nop0                      ; $67 Crystal's reanchormap, reloadmap, blackoutmod (region 1), warpsound, specialsound, encountermusic: nothing here
	const gxs_nop1                      ; $68 writeobjectxy, loademote, deactivatefacing, newloadmap: one operand byte, nothing here
	const gxs_phone0                    ; $69 hangup: the phone is parked (docs/johto-map-header-v2.md 12.2)
	const gxs_phone1                    ; $6a addcellnum, delcellnum, describedecoration, battletowertext
	const gxs_phone2                    ; $6b phonecall, givepokemail
	const gxs_phonevar0                 ; $6c checkphonecall, checkver: the var is 0
	const gxs_phonevar1                 ; $6d checkcellnum: one byte, the var is 0
	const gxs_phonevar2                 ; $6e checkpokemail: a word, the var is 0
	const gxs_askforphonenumber         ; $6f one byte, the var is 1 (refused)
; Lot 14v: the commands that were no-op stubs (docs/script-vm.md "Lot 14v")
	const gxs_follow                    ; $70 leader, follower (an object each; one of them is the player)
	const gxs_stopfollow                ; $71
	const gxs_loadmenu                  ; $72 header (a word)
	const gxs_verticalmenu              ; $73
	const gxs_closewindow               ; $74
	const gxs_checkpoke                 ; $75 species (a word)
	const gxs_pokepic                   ; $76 species (a word; 0: the var)
	const gxs_closepokepic              ; $77
	const gxs_catchtutorial             ; $78 battle type (ignored)
	const gxs_verbosegiveitemvar        ; $79 item, variable
	const gxs_giveegg                   ; $7a species (a word), level
	const gxs_trade                     ; $7b trade (0-6)
	const gxs_elevator                  ; $7c table (a word)
	const gxs_setspecies                ; $7d species (a word): the var gets its low byte, wCurPartySpeciesHi its high byte (the specials that read a species from the var)
	const gxs_2dmenu                    ; $7e the grid menu of a loadmenu header
	const gxs_writecmdqueue             ; $7f a command queue (a word): Crystal's CMDQUEUE_STONETABLE is kept for the map's tick (Lot 15d, docs/johto-story-d.md)
DEF NUM_GXS_COMMANDS EQU const_value
DEF CMDQUEUE_STONETABLE EQU 2 ; (Crystal's value) the one command queue type of Crystal's maps that GX runs: boulders on the warps of the map (Ice Path, Blackthorn's gym)
DEF JOHTO_STONE_TABLE   EQU GXJOHTO_PLAY + 252 ; the stone table of the loaded map: bank, address (0 = none). Written by writecmdqueue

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
	const GXS_WAIT_BOTH   ; 14v: both an NPC movement and the player's (follow)
DEF GXS_MAX_DEPTH EQU 4 ; scall frames
; wGXScriptFlags2 (12.3)
DEF GXS2_BATTLED     EQU 0 ; Crystal's wRunningTrainerBattleScript: this script is the one after a trainer battle
DEF GXS2_NO_RESTART  EQU 1 ; dontrestartmapmusic: the next RestartMapMusic does nothing
DEF GXS2_CANLOSE     EQU 2 ; the battle that starts can be lost (VAR_BATTLETYPE = BATTLETYPE_CANLOSE)
DEF GXS2_SYNC        EQU 3 ; running a callback or a scene script: synchronous, no yield, no text
DEF GXS2_DEFERRED    EQU 4 ; sdefer set: the script runs when this one has ended
DEF GXS2_ENGAGED     EQU 5 ; a trainer's sight started this script (not a talk): the trainer walks up first
DEF TRAINERTEXT_SEEN EQU 0
DEF TRAINERTEXT_WIN  EQU 1
DEF TRAINERTEXT_LOSS EQU 2
DEF RESET_FLAG EQU 0
DEF SET_FLAG   EQU 1
DEF CHECK_FLAG EQU 2
DEF GXS2_SCENE       EQU 6 ; the current scene has a script to run every frame (a non-zero pointer in the events block)
DEF GXS2_ARRIVED     EQU 7 ; a map was just set up: the first look at the player's cell only records it (no coord event fires)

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
; The Johto debug maps' own events (data/maps/johto/GxjTest*.asm): two whole free bytes, 308 and 309 (the highest the allocator of
; tools/gx/crystal_import/header_v2.py finds free once Yellow's 7 events and the Johto ones were appended: bytes 316 and 317, where
; 12.3 had put them, overlap EVENT_YELLOW_* and EVENT_JOHTO_EVENTS_INIT, so a map load set GXJ_4)
FOR i, 16
	DEF EVENT_GXJ_{d:i} EQU 308 * 8 + i
ENDR
; Crystal's event names of the ported scripts, mapped onto them (the converter's allocator does this for the whole corpus)
DEF GXVMT_EVENT_TALKED_TO_MOM_AFTER_MYSTERY_EGG_QUEST EQU EVENT_GXVM_0
DEF GXVMT_EVENT_GAVE_MYSTERY_EGG_TO_ELM               EQU EVENT_GXVM_1
DEF GXVMT_EVENT_GOT_A_POKEMON_FROM_ELM                EQU EVENT_GXVM_2
DEF GXVMT_EVENT_DUDE_TALKED_TO_YOU                    EQU EVENT_GXVM_3
DEF GXVMT_EVENT_LEARNED_TO_CATCH_POKEMON              EQU EVENT_GXVM_4
; scenes of the Route 29 coord event
DEF GXVMT_SCENE_ROUTE29_NOOP           EQU 0
DEF GXVMT_SCENE_ROUTE29_CATCH_TUTORIAL EQU 1
DEF GXVMT_SCENE_ELMSLAB_MEET_ELM       EQU 2
DEF GXVMT_SCENE_ELMSLAB_CANT_LEAVE     EQU 3
; the objects of the ported scripts, on the sprites of PALLET_TOWN (1 = Prof. Oak, hidden at first, stands in for Elm; 2 = the girl; 3 = the fisher)
DEF GXVMT_NEWBARKTOWN_TEACHER      EQU 2
DEF GXVMT_NEWBARKTOWN_FISHER       EQU 3
DEF GXVMT_ROUTE29_COOLTRAINER_M1   EQU 3
DEF GXVMT_ELMSLAB_ELM              EQU 1
DEF MUSIC_MOM                EQU MUSIC_MEET_FEMALE_TRAINER ; Crystal's songs have no id in GX yet: the converter will allocate them
DEF SFX_GLASS_TING           EQU SFX_TINK
DEF SFX_TACKLE               EQU SFX_COLLISION
ENDC
