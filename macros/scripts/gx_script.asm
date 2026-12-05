; GX script VM (Lot 10, step 10.5c, docs/script-vm.md): the bytecode and the macros that write it.
;
; The macros keep pokecrystal's names and arguments (macros/scripts/events.asm there), so a converted Crystal script
; assembles as it is. Only the opcode numbers are ours: the 48 commands of the spike are numbered 0..47 in the order
; of GXScriptCommands (engine/gx/script_vm.asm), so the dispatch table has no holes.
;
; Argument conventions (all pointers are little endian):
;   ptr   2 bytes, an address in the bank the script runs in (the script's own bank; far forms carry the bank)
;   dba   a ptr, then its bank (3 bytes)
;   event 2 bytes, the event index (wEventFlags bit), as in Crystal
;   obj   1 byte: PLAYER = 0, otherwise the map's sprite index (1-based, pokered's hSpriteIndex)
;   dir   1 byte: DOWN 0, UP 1, LEFT 2, RIGHT 3 (pokered's DOWN..RIGHT constants minus DOWN: the same order as Crystal's)
; Nothing here assembles into the release ROM unless a script is written with it: the macros emit no byte by themselves.
; The opcode numbers, readvar and special ids, and the Crystal names the scripts use: constants/gx_script_constants.asm

; ---------------------------------------------------------------------------------------------- flow

; `end` returns from a scall'ed sub-script, or stops the script when it is the outermost one (as in Crystal)
MACRO end
	db gxs_end
ENDM

MACRO sjump
	db gxs_sjump
	dw \1
ENDM

; Crystal has no `jump`; the task's name for the same thing
MACRO jump
	sjump \1
ENDM

MACRO scall
	db gxs_scall
	dw \1
ENDM

MACRO farsjump
	db gxs_farsjump
	dw \1
	db BANK(\1)
ENDM

MACRO farscall
	db gxs_farscall
	dw \1
	db BANK(\1)
ENDM

MACRO iffalse
	db gxs_iffalse
	dw \1
ENDM

MACRO iftrue
	db gxs_iftrue
	dw \1
ENDM

MACRO ifequal
	db gxs_ifequal
	db \1
	dw \2
ENDM

MACRO ifnotequal
	db gxs_ifnotequal
	db \1
	dw \2
ENDM

MACRO ifgreater
	db gxs_ifgreater
	db \1
	dw \2
ENDM

MACRO ifless
	db gxs_ifless
	db \1
	dw \2
ENDM

MACRO setval
	db gxs_setval
	db \1
ENDM

MACRO addval
	db gxs_addval
	db \1
ENDM

MACRO readvar
	db gxs_readvar
	db \1
ENDM

MACRO checkevent
	db gxs_checkevent
	dw \1
ENDM

MACRO setevent
	db gxs_setevent
	dw \1
ENDM

MACRO clearevent
	db gxs_clearevent
	dw \1
ENDM

MACRO checkscene
	db gxs_checkscene
ENDM

MACRO setscene
	db gxs_setscene
	db \1
ENDM

MACRO special
	db gxs_special
	db \1
ENDM

MACRO callasm
	db gxs_callasm
	dw \1
	db BANK(\1)
ENDM

; ---------------------------------------------------------------------------------------------- text

MACRO opentext
	db gxs_opentext
ENDM

MACRO closetext
	db gxs_closetext
ENDM

MACRO writetext
	db gxs_writetext
	dw \1
ENDM

MACRO farwritetext
	db gxs_farwritetext
	dw \1
	db BANK(\1)
ENDM

MACRO waitbutton
	db gxs_waitbutton
ENDM

MACRO promptbutton
	db gxs_promptbutton
ENDM

MACRO yesorno
	db gxs_yesorno
ENDM

; opentext, writetext, waitbutton, closetext, end
MACRO jumptext
	db gxs_jumptext
	dw \1
ENDM

; faceplayer, then the same
MACRO jumptextfaceplayer
	db gxs_jumptextfaceplayer
	dw \1
ENDM

; ---------------------------------------------------------------------------------------------- objects

MACRO faceplayer
	db gxs_faceplayer
ENDM

MACRO turnobject
	db gxs_turnobject
	db \1
	db (\2) - DOWN
ENDM

MACRO applymovement
	db gxs_applymovement
	db \1
	dw \2
ENDM

; The frames argument is kept for Crystal's sake: EmotionBubble shows the bubble for a fixed 60 frames.
MACRO showemote
	db gxs_showemote
	db \1
	db \2
	db \3
ENDM

MACRO appear
	db gxs_appear
	db \1
ENDM

MACRO disappear
	db gxs_disappear
	db \1
ENDM

; ---------------------------------------------------------------------------------------------- sound, time

; The ids are one byte (the song and sound ids of GX are below 256).
MACRO playmusic
	db gxs_playmusic
	db \1
ENDM

MACRO playsound
	db gxs_playsound
	db \1
ENDM

MACRO waitsfx
	db gxs_waitsfx
ENDM

MACRO pause
	db gxs_pause
	db \1
ENDM

; ---------------------------------------------------------------------------------------------- items, Pokemon, battles, warps

; GX (Lot 15d): the (item, quantity) operands of the give and take commands. A machine (TM_* / HM_*, MACHINE_BASE + its number) is the pair
; ITEM_MACHINE, number in their place, which is what GiveItem takes (b = ITEM_MACHINE, c = the number), so Crystal's lines are unchanged
MACRO item_qty ; \1 item, \2 quantity (1 when absent)
IF (\1) >= MACHINE_BASE
	db ITEM_MACHINE, LOW(\1)
ELIF _NARG > 1
	db \1, \2
ELSE
	db \1, 1
ENDC
ENDM

MACRO giveitem
	db gxs_giveitem
	item_qty \#
ENDM

MACRO verbosegiveitem
	db gxs_verbosegiveitem
	item_qty \#
ENDM

MACRO checkitem
	db gxs_checkitem
IF (\1) >= MACHINE_BASE
	db ITEM_MACHINE, LOW(\1) ; (GXSCheckItem reads the number after the marker)
ELSE
	db \1
ENDC
ENDM

; Crystal's extra arguments (held item, trainer data) are not supported: the converter reports them
MACRO givepoke ; Lot 14v: the species is a word (a Johto species is 256 and above), a held item or a nickname of Crystal's is not kept
	db gxs_givepoke16
	dw \1
	db \2
ENDM

; the species is a word (a species of 256 and above, GX 11.4 f)
MACRO givepoke16
	db gxs_givepoke16
	dw \1
	db \2
ENDM

; map, x, y of the player on arrival
MACRO warp
	db gxs_warp
	db \1
	db \2
	db \3
ENDM

MACRO loadtrainer
	db gxs_loadtrainer
	db \1
	db \2
ENDM

MACRO startbattle
	db gxs_startbattle
ENDM

MACRO reloadmapafterbattle
	db gxs_reloadmapafterbattle
ENDM

; ---------------------------------------------------------------------------------------------- Lot 12.3: the full set
; Crystal's names and argument order (macros/scripts/events.asm there). Differences, all argued in docs/script-vm.md:
;   jumpstd/callstd   a byte id (the std script's own name: constants of std_scripts.asm), not a word
;   setmapscene       the scene SLOT of the map (SCENE_SLOT_*, the converter's name for it), then the scene
;   money             `dt` amounts become 3 bytes of BCD (pokered's money format)

MACRO jumpstd
	db gxs_jumpstd
	db \1StdScript
ENDM

MACRO callstd
	db gxs_callstd
	db \1StdScript
ENDM

MACRO endcallback
	db gxs_endcallback
ENDM

MACRO sdefer
	db gxs_sdefer
	dw \1
ENDM

MACRO setmapscene
	db gxs_setmapscene
	db \1 ; the scene slot
	db \2
ENDM

MACRO checkmapscene
	db gxs_checkmapscene
	db \1 ; the scene slot
ENDM

MACRO random
	db gxs_random
	db \1
ENDM

MACRO readmem
	db gxs_readmem
	dw \1
ENDM

MACRO writemem
	db gxs_writemem
	dw \1
ENDM

MACRO loadmem
	db gxs_loadmem
	dw \1
	db \2
ENDM

MACRO writevar
	db gxs_writevar
	db \1
ENDM

; setval + writevar, as Crystal's macro
MACRO loadvar
	setval \2
	writevar \1
ENDM

MACRO checkflag
	db gxs_checkflag
	dw \1
ENDM

MACRO setflag
	db gxs_setflag
	dw \1
ENDM

MACRO clearflag
	db gxs_clearflag
	dw \1
ENDM

MACRO checktime ; MORN, DAY, NITE or a sum of them
	db gxs_checktime
	db \1
ENDM

MACRO takeitem
	db gxs_takeitem
	item_qty \#
ENDM

; 3 bytes of BCD of a decimal amount up to 999999
MACRO gx_bcd3
	db (((\1) / 100000) % 10) << 4 | (((\1) / 10000) % 10)
	db (((\1) / 1000) % 10) << 4 | (((\1) / 100) % 10)
	db (((\1) / 10) % 10) << 4 | ((\1) % 10)
ENDM

MACRO givemoney
	db gxs_givemoney
	db \1
	gx_bcd3 \2
ENDM

MACRO takemoney
	db gxs_takemoney
	db \1
	gx_bcd3 \2
ENDM

; the var: 0 = more than the amount, 1 = exactly, 2 = less (Crystal's HAVE_MORE, HAVE_AMOUNT, HAVE_LESS)
MACRO checkmoney
	db gxs_checkmoney
	db \1
	gx_bcd3 \2
ENDM

MACRO givecoins
	db gxs_givecoins
	dw \1
ENDM

MACRO takecoins
	db gxs_takecoins
	dw \1
ENDM

MACRO checkcoins
	db gxs_checkcoins
	dw \1
ENDM

MACRO getnum
	db gxs_getnum
	db \1 ; string buffer
ENDM

MACRO getmonname
	db gxs_getmonname
	dw \2 ; species (a word: 16 bits since 11.4)
	db \1
ENDM

MACRO getitemname
	db gxs_getitemname
IF (\2) >= MACHINE_BASE
	db ITEM_MACHINE, LOW(\2), \1 ; (GXSGetItemName reads the number after the marker)
ELSE
	db \2 ; item
	db \1
ENDC
ENDM

MACRO gettrainername
	db gxs_gettrainername
	db \2 ; trainer class
	db \3 ; trainer number (unused: a GX name belongs to the class)
	db \1
ENDM

MACRO getstring
	db gxs_getstring
	dw \2 ; text
	db \1
ENDM

MACRO itemnotify
	db gxs_itemnotify
ENDM

MACRO pocketisfull
	db gxs_pocketisfull
ENDM

MACRO loadwildmon
	db gxs_loadwildmon
	dw \1 ; species (a word)
	db \2
ENDM

MACRO winlosstext
	db gxs_winlosstext
	dw \1, \2
ENDM

MACRO loadtemptrainer
	db gxs_loadtemptrainer
ENDM

MACRO trainertext
	db gxs_trainertext
	db \1
ENDM

MACRO trainerflagaction
	db gxs_trainerflagaction
	db \1
ENDM

MACRO scripttalkafter
	db gxs_scripttalkafter
ENDM

MACRO endifjustbattled
	db gxs_endifjustbattled
ENDM

MACRO checkjustbattled
	db gxs_checkjustbattled
ENDM

MACRO trainerwalk
	db gxs_trainerwalk
ENDM

MACRO setlasttalked
	db gxs_setlasttalked
	db \1
ENDM

MACRO faceobject
	db gxs_faceobject
	db \1 ; the object that turns
	db \2 ; the object it turns towards
ENDM

MACRO applymovementlasttalked
	applymovement LAST_TALKED, \1
ENDM

MACRO pokemart
	db gxs_pokemart
	db \1 ; the dialog type
	dw \2 ; the mart
ENDM

MACRO cry
	db gxs_cry
	dw \1 ; species (a word)
ENDM

MACRO musicfadeout
	db gxs_musicfadeout
	db \1 ; the song that follows
	db \2 ; the time
ENDM

MACRO playmapmusic
	db gxs_playmapmusic
ENDM

MACRO dontrestartmapmusic
	db gxs_dontrestartmapmusic
ENDM

MACRO wait
	db gxs_wait
	db \1
ENDM

MACRO moveobject
	db gxs_moveobject
	db \1
	db \2 ; x
	db \3 ; y
ENDM

MACRO changeblock
	db gxs_changeblock
	db \1 ; x
	db \2 ; y
	db \3 ; block
ENDM

MACRO refreshmap
	db gxs_refreshmap
ENDM

MACRO reloadmap
	db gxs_refreshmap
ENDM

MACRO newloadmap
	db gxs_nop1
	db \1
ENDM

MACRO earthquake
	db gxs_earthquake
	db \1
ENDM

MACRO variablesprite
	db gxs_variablesprite
	db \1 - SPRITE_VARS
	db \2
ENDM

MACRO fruittree
	db gxs_fruittree
	db \1
ENDM

MACRO warpfacing
	db gxs_warpfacing
	db \1
	db \2
	db \3
	db \4
ENDM

MACRO warpcheck
	db gxs_warpcheck
ENDM

MACRO reanchormap
	db gxs_nop0
ENDM

MACRO blackoutmod
	db gxs_nop0
ENDM

MACRO warpsound
	db gxs_nop0
ENDM

MACRO specialsound
	db gxs_nop0
ENDM

MACRO encountermusic
	db gxs_nop0
ENDM

MACRO writeobjectxy
	db gxs_nop1
	db \1
ENDM

MACRO loademote
	db gxs_nop1
	db \1
ENDM

MACRO deactivatefacing
	db gxs_nop1
	db \1
ENDM

MACRO hangup
	db gxs_phone0
ENDM

MACRO addcellnum
	db gxs_phone1
	db \1
ENDM

MACRO delcellnum
	db gxs_phone1
	db \1
ENDM

MACRO describedecoration
	db gxs_phone1
	db \1
ENDM

MACRO battletowertext
	db gxs_phone1
	db \1
ENDM

MACRO phonecall
	db gxs_phone2
	dw \1
ENDM

MACRO givepokemail
	db gxs_phone2
	dw \1
ENDM

MACRO specialphonecall
	db gxs_phone2
	dw \1
ENDM

MACRO checkphonecall
	db gxs_phonevar0
ENDM

MACRO checkver
	db gxs_phonevar0
ENDM

MACRO checkcellnum
	db gxs_phonevar1
	db \1
ENDM

MACRO checkpokemail
	db gxs_phonevar2
	dw \1
ENDM

MACRO askforphonenumber
	db gxs_askforphonenumber
	db \1
ENDM

MACRO follow ; leader, follower (Lot 14v)
	db gxs_follow
	db \1
	db \2
ENDM

MACRO stopfollow
	db gxs_stopfollow
ENDM

MACRO loadmenu ; a menu header (menu_coords, below)
	db gxs_loadmenu
	dw \1
ENDM

MACRO verticalmenu
	db gxs_verticalmenu
ENDM

MACRO closewindow
	db gxs_closewindow
ENDM

MACRO checkpoke
	db gxs_checkpoke
	dw \1 ; species (a word)
ENDM

MACRO pokepic
	db gxs_pokepic
	dw \1 ; species (a word)
ENDM

MACRO closepokepic
	db gxs_closepokepic
ENDM

MACRO catchtutorial
	db gxs_catchtutorial
	db \1
ENDM

MACRO verbosegiveitemvar
	db gxs_verbosegiveitemvar
	db \1
	db \2
ENDM

MACRO giveegg
	db gxs_giveegg
	dw \1 ; species (a word)
	db \2
ENDM

MACRO trade
	db gxs_trade
	db \1
ENDM

MACRO elevator
	db gxs_elevator
	dw \1 ; the table: a count, then elevfloor FLOOR, warp, map
ENDM

MACRO setspecies ; setval of a species (a word)
	db gxs_setspecies
	dw \1
ENDM

MACRO elevfloor ; floor (FLOOR_*), the destination warp (GX's number), the destination map
	db \1, \2, \3
ENDM

MACRO _2dmenu
	db gxs_2dmenu
ENDM

MACRO menu_coords ; x1, y1, x2, y2 (data of a menu header)
	db \1, \2, \3, \4
ENDM

; Crystal's command queue (Lot 15d): `writecmdqueue .Queue` in a map's CMDQUEUE callback, `.Queue: cmdqueue CMDQUEUE_STONETABLE, .Table`, and the
; table's rows `stonetable WARP, OBJECT, .Script` (the warp's number from 1, the object's), ended by `db -1`: when the object stands on the warp's
; cell, the script runs once (a boulder falling through a hole)
MACRO writecmdqueue
	db gxs_writecmdqueue
	dw \1
ENDM

MACRO cmdqueue
	db \1
	dw \2
ENDM

MACRO stonetable
	db \1, \2
	dw \3
ENDM

; ---------------------------------------------------------------------------------------------- movement
; Crystal's movement bytes (macros/scripts/movement.asm there): a step is `opcode | direction`.
; applymovement reads them through the same far reader as the script and turns them into pokered's NPC movement
; list (wNPCMovementDirections) or the player's simulated joypad states. Only these five are supported.

MACRO turn_head ; ends the move: the object turns when its steps are done
	db $00 | ((\1) - DOWN)
ENDM

MACRO slow_step
	db $08 | ((\1) - DOWN)
ENDM

MACRO step
	db $0c | ((\1) - DOWN)
ENDM

MACRO big_step
	db $10 | ((\1) - DOWN)
ENDM

MACRO step_end
	db $47
ENDM
