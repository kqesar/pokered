; Constants of the Johto objects and events block (Lot 12.3, docs/johto-map-header-v2.md sections 5-9). Crystal's own values where
; the extension keeps Crystal's byte (the movement kind, the object type, the bg event kind, the callback type).

; the object types of the extension's byte +4 (low nibble)
	const_def
	const OBJECTTYPE_SCRIPT   ; 0
	const OBJECTTYPE_ITEMBALL ; 1: the script pointer names `itemball ITEM, QUANTITY`
	const OBJECTTYPE_TRAINER  ; 2: it names a johto_trainer header

; the object palettes of the extension's byte +4 (high nibble): 0 = the picture's own, 8-15 = SPR_PAL_* + 8 (color/sprites.asm)
	const_def 8
	const PAL_NPC_RED   ; 8: SPR_PAL_ORANGE
	const PAL_NPC_BLUE  ; 9
	const PAL_NPC_GREEN ; a
	const PAL_NPC_BROWN ; b
	const PAL_NPC_PINK  ; c: SPR_PAL_PURPLE
	const PAL_NPC_EMOTE ; d
	const PAL_NPC_TREE  ; e
	const PAL_NPC_ROCK  ; f

; bg event kinds (Crystal's order)
	const_def
	const BGEVENT_READ
	const BGEVENT_UP    ; the player must face up
	const BGEVENT_DOWN
	const BGEVENT_RIGHT
	const BGEVENT_LEFT
	const BGEVENT_IFSET
	const BGEVENT_IFNOTSET
	const BGEVENT_ITEM
	const BGEVENT_COPY  ; not supported
DEF NUM_BGEVENTS EQU const_value

; callback types (Crystal's values)
	const_def 1
	const MAPCALLBACK_TILES
	const MAPCALLBACK_OBJECTS
	const MAPCALLBACK_CMDQUEUE
	const MAPCALLBACK_SPRITES
	const MAPCALLBACK_NEWMAP
DEF NUM_MAPCALLBACK_TYPES EQU const_value - 1

DEF NO_SCENES EQU $ff ; a map with no scene byte: the scene slot of its events block

; Crystal's movement functions (the extension's byte +7); the macro johto_object_event maps each to pokered's two bytes
	const_def
	const SPRITEMOVEDATA_00                   ; 00
	const SPRITEMOVEDATA_STILL                ; 01
	const SPRITEMOVEDATA_WANDER               ; 02
	const SPRITEMOVEDATA_SPINRANDOM_SLOW      ; 03
	const SPRITEMOVEDATA_WALK_UP_DOWN         ; 04
	const SPRITEMOVEDATA_WALK_LEFT_RIGHT      ; 05
	const SPRITEMOVEDATA_STANDING_DOWN        ; 06
	const SPRITEMOVEDATA_STANDING_UP          ; 07
	const SPRITEMOVEDATA_STANDING_LEFT        ; 08
	const SPRITEMOVEDATA_STANDING_RIGHT       ; 09
	const SPRITEMOVEDATA_SPINRANDOM_FAST      ; 0a
	const SPRITEMOVEDATA_PLAYER               ; 0b
	const SPRITEMOVEDATA_INDEXED_1            ; 0c
	const SPRITEMOVEDATA_INDEXED_2            ; 0d
	const SPRITEMOVEDATA_0E                   ; 0e
	const SPRITEMOVEDATA_0F                   ; 0f
	const SPRITEMOVEDATA_10                   ; 10
	const SPRITEMOVEDATA_11                   ; 11
	const SPRITEMOVEDATA_12                   ; 12
	const SPRITEMOVEDATA_FOLLOWING            ; 13
	const SPRITEMOVEDATA_SCRIPTED             ; 14
	const SPRITEMOVEDATA_BIGDOLLSYM           ; 15
	const SPRITEMOVEDATA_POKEMON              ; 16
	const SPRITEMOVEDATA_SUDOWOODO            ; 17
	const SPRITEMOVEDATA_SMASHABLE_ROCK       ; 18
	const SPRITEMOVEDATA_STRENGTH_BOULDER     ; 19
	const SPRITEMOVEDATA_FOLLOWNOTEXACT       ; 1a
	const SPRITEMOVEDATA_SHADOW               ; 1b
	const SPRITEMOVEDATA_EMOTE                ; 1c
	const SPRITEMOVEDATA_SCREENSHAKE          ; 1d
	const SPRITEMOVEDATA_SPINCOUNTERCLOCKWISE ; 1e
	const SPRITEMOVEDATA_SPINCLOCKWISE        ; 1f
	const SPRITEMOVEDATA_BIGDOLLASYM          ; 20
	const SPRITEMOVEDATA_BIGDOLL              ; 21
	const SPRITEMOVEDATA_BOULDERDUST          ; 22
	const SPRITEMOVEDATA_GRASS                ; 23
	const SPRITEMOVEDATA_SWIM_WANDER          ; 24
DEF NUM_SPRITEMOVEDATA EQU const_value

; the spare bytes of the saved sprite state (macros/ram.asm: ds in spritestatedata2) that the object pass writes in region 1
DEF SPRITESTATEDATA2_RADIUS EQU $01 ; dn radius y, radius x
DEF SPRITESTATEDATA2_FLAGS  EQU $0a ; bit 7 hidden, bits 4-5 the object type, bits 0-3 the palette nibble
DEF SPRITESTATEDATA2_KIND   EQU $0b ; Crystal's SPRITEMOVEDATA_*
DEF SPRITESTATEDATA2_ATTR   EQU $0c ; Lot 14s: the OAM attribute of a Johto picture (palette 0-7, bit 3 = VRAM bank 1), set by the sprite loader
DEF OBJ_HIDDEN_F EQU 7

; Crystal's "until map reload" events (EVENT_TEMPORARY_UNTIL_MAP_RELOAD_1-8) share one whole free byte of wEventFlags, the last one
; (the allocation of docs/johto-map-header-v2.md 12.1: the converter's tool picks the same), so the NEWMAP point clears them with one store
DEF GXEVENT_TEMP_BYTE EQU 319
FOR i, 1, 9
	DEF EVENT_TEMPORARY_UNTIL_MAP_RELOAD_{d:i} EQU GXEVENT_TEMP_BYTE * 8 + (i) - 1
ENDR
