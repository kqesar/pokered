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

MACRO giveitem
	db gxs_giveitem
	db \1
IF _NARG > 1
	db \2
ELSE
	db 1
ENDC
ENDM

MACRO verbosegiveitem
	db gxs_verbosegiveitem
	db \1
IF _NARG > 1
	db \2
ELSE
	db 1
ENDC
ENDM

MACRO checkitem
	db gxs_checkitem
	db \1
ENDM

; Crystal's extra arguments (held item, trainer data) are not supported: the converter reports them
MACRO givepoke
	db gxs_givepoke
	db \1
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
