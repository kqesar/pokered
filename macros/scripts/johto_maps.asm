; The macros of a Johto (region 1) map in the header v2 layout (Lot 12.3, docs/johto-map-header-v2.md sections 4-8).
; The names that Crystal has (def_scene_scripts, scene_script, def_callbacks, callback, def_coord_events, coord_event, itemball,
; hiddenitem, conditional_event) are Crystal's and keep its arguments; the ones pokered already has for another meaning are
; johto_*: johto_map_header, johto_object_event, johto_bg_event, johto_trainer. The 12.4 converter writes these lines.

; A region-1 map's header: pokered's 10 bytes, but the text-pointer field points to the events block and the map script is the
; bank's `ret` stub (Region1NoScript, one per bank). The connections and end_map_header are pokered's.
;\1 map name, \2 map id, \3 tileset, \4 (optional) the script pointer
MACRO johto_map_header
	REDEF CURRENT_MAP_ID EQUS "\2"
	DEF CURRENT_MAP_WIDTH = \2_WIDTH
	DEF CURRENT_MAP_HEIGHT = \2_HEIGHT
	DEF CURRENT_MAP_OBJECT EQUS "\1_Object"
\1_h::
	db \3
	db CURRENT_MAP_HEIGHT, CURRENT_MAP_WIDTH
	dw \1_Blocks
	dw \1_Events
IF _NARG > 3
	dw \4 ; the map's own `ret` stub, in its own bank (Lot 12.4: a map is a section of its own)
ELSE
	dw Region1NoScript
ENDC
	db MAP_CONNECTIONS_\2
	DEF MAP_CONNECTIONS_\2 = 0
ENDM

; Crystal's movement function -> pokered's two movement bytes (docs/johto-map-header-v2.md 5.2); the rest keep the kind byte
MACRO johto_movement ; \1 SPRITEMOVEDATA_*: sets _JM1 and _JM2
	DEF _JM1 = STAY
	DEF _JM2 = NONE
	IF (\1) == SPRITEMOVEDATA_STANDING_DOWN
		DEF _JM2 = DOWN
	ELIF (\1) == SPRITEMOVEDATA_STANDING_UP
		DEF _JM2 = UP
	ELIF (\1) == SPRITEMOVEDATA_STANDING_LEFT
		DEF _JM2 = LEFT
	ELIF (\1) == SPRITEMOVEDATA_STANDING_RIGHT
		DEF _JM2 = RIGHT
	ELIF (\1) == SPRITEMOVEDATA_SPINRANDOM_SLOW || (\1) == SPRITEMOVEDATA_SPINRANDOM_FAST || (\1) == SPRITEMOVEDATA_SPINCLOCKWISE || (\1) == SPRITEMOVEDATA_SPINCOUNTERCLOCKWISE || (\1) == SPRITEMOVEDATA_POKEMON
		DEF _JM2 = ANY_DIR
	ELIF (\1) == SPRITEMOVEDATA_WANDER || (\1) == SPRITEMOVEDATA_SWIM_WANDER
		DEF _JM1 = WALK
		DEF _JM2 = ANY_DIR
	ELIF (\1) == SPRITEMOVEDATA_WALK_LEFT_RIGHT
		DEF _JM1 = WALK
		DEF _JM2 = LEFT_RIGHT
	ELIF (\1) == SPRITEMOVEDATA_WALK_UP_DOWN
		DEF _JM1 = WALK
		DEF _JM2 = UP_DOWN
	ELIF (\1) == SPRITEMOVEDATA_STRENGTH_BOULDER
		DEF _JM2 = BOULDER_MOVEMENT_BYTE_2
	ELIF (\1) == SPRITEMOVEDATA_STILL || (\1) == SPRITEMOVEDATA_SMASHABLE_ROCK || (\1) == SPRITEMOVEDATA_SUDOWOODO || (\1) == SPRITEMOVEDATA_BIGDOLL
		; STAY, NONE
	ELSE
		FAIL "johto_object_event: movement function {d:\1} has no mapping (docs/johto-map-header-v2.md 5.2)"
	ENDC
ENDM

; An object: Crystal's 13 arguments in Crystal's order. Emits pokered's 6 bytes and records the rest for def_object_extensions.
;\1 x, \2 y, \3 sprite, \4 movement function, \5 radius x, \6 radius y, \7 \8 hours (-1, time-of-day mask or -1), \9 palette,
;\<10> type, \<11> sight range (trainers), \<12> script, \<13> event flag (-1 = always shown)
MACRO johto_object_event
	johto_movement \4
	db \3
	db \2 + 4
	db \1 + 4
	db _JM1
	db _JM2
	db {_NUM_OBJECT_EVENTS} + 1 ; the object number: pokered's "text id", 1-15; no TRAINER or ITEM bit in region 1
	REDEF _JO_{d:{_NUM_OBJECT_EVENTS}}_SCRIPT EQUS "\<12>"
	REDEF _JO_{d:{_NUM_OBJECT_EVENTS}}_FLAG EQUS "\<13>"
	DEF _JO_{d:{_NUM_OBJECT_EVENTS}}_PALTYPE = ((\9) << 4) | (\<10>)
	DEF _JO_{d:{_NUM_OBJECT_EVENTS}}_RADIUS = ((\6) << 4) | (\5)
	IF (\7) == -1
		IF (\8) == -1
			DEF _JO_{d:{_NUM_OBJECT_EVENTS}}_TIME = 0
		ELSE
			DEF _JO_{d:{_NUM_OBJECT_EVENTS}}_TIME = \8
		ENDC
	ELSE
		ASSERT (\7) == (\8), "johto_object_event: an hour window is not supported (docs/johto-map-header-v2.md 7.1)"
		DEF _JO_{d:{_NUM_OBJECT_EVENTS}}_TIME = 0
	ENDC
	IF (\<10>) == OBJECTTYPE_TRAINER
		DEF _JO_{d:{_NUM_OBJECT_EVENTS}}_TIME = \<11>
	ENDC
	DEF _JO_{d:{_NUM_OBJECT_EVENTS}}_KIND = \4
	DEF {_NUM_OBJECT_EVENTS} += 1
ENDM

; The events block (docs/johto-map-header-v2.md 6)
;\1 the index of the map's scene byte in the Johto block, or NO_SCENES
MACRO johto_scene_slot
	db \1
ENDM

; The object extensions, replayed from the johto_object_event lines of this map: count (asserted), then 8 bytes each
MACRO def_object_extensions
	db {_NUM_OBJECT_EVENTS}
	FOR n, {_NUM_OBJECT_EVENTS}
		dw {_JO_{d:n}_SCRIPT}
		dw {_JO_{d:n}_FLAG}
		db _JO_{d:n}_PALTYPE
		db _JO_{d:n}_RADIUS
		db _JO_{d:n}_TIME
		db _JO_{d:n}_KIND
	ENDR
ENDM

MACRO def_scene_scripts
	REDEF _NUM_SCENE_SCRIPTS EQUS "_NUM_SCENE_SCRIPTS_\@"
	db {_NUM_SCENE_SCRIPTS}
	DEF {_NUM_SCENE_SCRIPTS} = 0
ENDM

;\1 script pointer, 0 = a bare `end` (nothing to run); \2 the scene constant (documentation only)
MACRO scene_script
	dw \1
	DEF {_NUM_SCENE_SCRIPTS} += 1
ENDM

MACRO def_callbacks
	REDEF _NUM_CALLBACKS EQUS "_NUM_CALLBACKS_\@"
	db {_NUM_CALLBACKS}
	DEF {_NUM_CALLBACKS} = 0
ENDM

;\1 MAPCALLBACK_*, \2 script
MACRO callback
	db \1
	dw \2
	DEF {_NUM_CALLBACKS} += 1
ENDM

MACRO def_coord_events
	REDEF _NUM_COORD_EVENTS EQUS "_NUM_COORD_EVENTS_\@"
	db {_NUM_COORD_EVENTS}
	DEF {_NUM_COORD_EVENTS} = 0
ENDM

;\1 x, \2 y, \3 scene, \4 script
MACRO coord_event
	db \3, \2, \1
	dw \4
	DEF {_NUM_COORD_EVENTS} += 1
ENDM

MACRO def_johto_bg_events
	REDEF _NUM_JBG_EVENTS EQUS "_NUM_JBG_EVENTS_\@"
	db {_NUM_JBG_EVENTS}
	DEF {_NUM_JBG_EVENTS} = 0
ENDM

;\1 x, \2 y, \3 BGEVENT_*, \4 script (or the data of hiddenitem / conditional_event)
MACRO johto_bg_event
	db \2, \1, \3
	dw \4
	DEF {_NUM_JBG_EVENTS} += 1
ENDM

; data a bg event or an object points to
MACRO itemball ; \1 item, \2 quantity (a machine: item_qty, macros/scripts/gx_script.asm)
	item_qty \#
ENDM

MACRO hiddenitem ; \1 item, \2 event flag
	dw \2
	db \1
ENDM

MACRO conditional_event ; \1 event flag, \2 script
	dw \1, \2
ENDM

; Crystal's trainer header with GX's class format of 11.2: flag, class, party number (1-based), seen text, win text, loss text,
; the script after the battle
MACRO johto_trainer
	dw \1 ; beaten flag
	db \2 ; trainer class
	db \3 ; party number
	dw \4, \5, \6, \7
ENDM

; GX 14t: the first line of a Johto party in data/trainers/johto_parties.asm (written by tools/gx/crystal_import/r1_trainers.py).
; \1 = the party's constant (R1PARTY_*): a party's number is its position in its class's list, and the build checks it.
MACRO r1_party
	DEF __r1_party_no += 1
	ASSERT \1 == __r1_party_no, "\1 is not at its number in its class's party list"
ENDM
