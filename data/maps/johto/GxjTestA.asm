; Debug map A of the Johto events (Lot 12.3), region 1, debug ROM only. Elm's lab blocks, the lab tileset. It holds one of each
; thing the events block can say (docs/johto-map-header-v2.md 6-9) so that tests/johto/b123_events.py can check each: a talk, an
; object hidden by an event flag, an item ball, a trainer, an object that only shows at night, an object with a palette and a
; radius, a coord event in a scene, bg events of every kind, the three callbacks, a scene script that defers.
; Not Crystal's: its own events (EVENT_GXJ_*, constants/gx_script_constants.asm). The 12.4 converter replaces the debug maps.
DEF GXJ_SCENE_START EQU 0
DEF GXJ_SCENE_COORD EQU 1
DEF GXJ_SCENE_DEFER EQU 2

	johto_map_header GxjTestA, GXJ_TEST_A, LAB
	end_map_header

GxjTestA_Object:
	db 0 ; border block

	def_warp_events
	warp_event  4, 11, GXJ_TEST_B, 1
	warp_event  5, 11, GXJ_TEST_B, 1

	def_bg_events ; region 1: always 0

	def_object_events
	johto_object_event  2,  9, SPRITE_GRAMPS, SPRITEMOVEDATA_STANDING_DOWN, 0, 0, -1, -1, 0, OBJECTTYPE_SCRIPT, 0, GxjGrampsScript, -1
	johto_object_event  5,  9, SPRITE_BLUE, SPRITEMOVEDATA_STANDING_DOWN, 0, 0, -1, -1, 0, OBJECTTYPE_SCRIPT, 0, GxjRivalScript, EVENT_GXJ_0
	johto_object_event  8,  9, SPRITE_POKE_BALL, SPRITEMOVEDATA_STILL, 0, 0, -1, -1, 0, OBJECTTYPE_ITEMBALL, 0, GxjItemBall, EVENT_GXJ_1
	johto_object_event  1,  4, SPRITE_YOUNGSTER, SPRITEMOVEDATA_STANDING_RIGHT, 0, 0, -1, -1, 0, OBJECTTYPE_TRAINER, 3, GxjTrainerHeader, -1
	johto_object_event  9, 11, SPRITE_GIRL, SPRITEMOVEDATA_STANDING_LEFT, 0, 0, -1, NITE, 0, OBJECTTYPE_SCRIPT, 0, GxjNightScript, -1
	johto_object_event  0, 10, SPRITE_SCIENTIST, SPRITEMOVEDATA_WALK_UP_DOWN, 0, 1, -1, -1, PAL_NPC_GREEN, OBJECTTYPE_SCRIPT, 0, GxjGrampsScript, -1

	def_warps_to GXJ_TEST_A

GxjTestA_Events:
	johto_scene_slot 0
	def_object_extensions

	def_scene_scripts
	scene_script 0, GXJ_SCENE_START ; a bare `end`
	scene_script 0, GXJ_SCENE_COORD
	scene_script GxjSceneScript, GXJ_SCENE_DEFER ; runs each frame: sdefer

	def_callbacks
	callback MAPCALLBACK_NEWMAP, GxjNewMapCallback
	callback MAPCALLBACK_OBJECTS, GxjObjectsCallback
	callback MAPCALLBACK_TILES, GxjTilesCallback

	def_coord_events
	coord_event  4, 11, GXJ_SCENE_START, GxjCoordArrival ; the arrival cell of warp 1: arriving there must not fire it
	coord_event  5,  5, GXJ_SCENE_START, GxjCoordScript
	coord_event  6,  5, GXJ_SCENE_COORD, GxjCoordScript2
	coord_event  7,  5, -1, GxjCoordAlways ; SCENE_ALWAYS

	def_johto_bg_events
	johto_bg_event  4,  0, BGEVENT_READ, GxjSignScript
	johto_bg_event  5,  0, BGEVENT_UP, GxjUpSignScript
	johto_bg_event  9,  5, BGEVENT_ITEM, GxjHiddenItemData
	johto_bg_event  1,  5, BGEVENT_IFSET, GxjIfSetData
	johto_bg_event  1,  3, BGEVENT_RIGHT, GxjRightSignScript

GxjGrampsScript:
	jumptextfaceplayer GxjHelloText

GxjRivalScript:
	jumptext GxjRivalText

GxjItemBall:
	itemball POTION, 2

GxjTrainerHeader:
	johto_trainer EVENT_GXJ_2, YOUNGSTER, 1, GxjSeenText, GxjWinText, GxjLossText, GxjTrainerAfter

GxjTrainerAfter:
	endifjustbattled
	jumptextfaceplayer GxjAfterText

GxjNightScript:
	jumptext GxjNightText

GxjCoordScript:
	setevent EVENT_GXJ_3
	setscene GXJ_SCENE_COORD
	end

GxjCoordScript2:
	setevent EVENT_GXJ_4
	end

GxjCoordArrival:
	setevent EVENT_GXJ_14
	end

GxjCoordAlways:
	setevent EVENT_GXJ_13
	end

GxjSignScript:
	jumptext GxjSignText

GxjUpSignScript:
	jumptext GxjUpSignText

GxjRightSignScript:
	jumptext GxjRightSignText

GxjHiddenItemData:
	hiddenitem POTION, EVENT_GXJ_5

GxjIfSetData:
	conditional_event EVENT_GXJ_6, GxjIfSetScript

GxjIfSetScript:
	setevent EVENT_GXJ_7
	end

GxjNewMapCallback:
	setevent EVENT_GXJ_8
	endcallback

GxjObjectsCallback:
	checkevent EVENT_GXJ_9
	iffalse .done
	setevent EVENT_GXJ_0 ; hides the rival
.done
	endcallback

GxjTilesCallback:
	setevent EVENT_GXJ_10
	endcallback

GxjSceneScript:
	sdefer GxjDeferred
	end

GxjDeferred:
	setevent EVENT_GXJ_12
	setscene GXJ_SCENE_START
	end

GxjHelloText:
	text "Bonjour!"
	done

GxjRivalText:
	text "Je suis le rival."
	done

GxjNightText:
	text "Il fait nuit."
	done

GxjSignText:
	text "PANNEAU"
	done

GxjUpSignText:
	text "PANNEAU HAUT"
	done

GxjRightSignText:
	text "PANNEAU DROIT"
	done

GxjSeenText:
	text "Je t'ai vu!"
	done

GxjWinText:
	text "Perdu!"
	done

GxjLossText:
	text "Gagne!"
	done

GxjAfterText:
	text "Bien joue."
	done

GxjTestA_Blocks: INCBIN "maps/johto/ElmsLab.blk"
