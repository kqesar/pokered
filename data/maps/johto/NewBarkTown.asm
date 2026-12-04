; New Bark Town, region 1 (Lot 10.5b, docs/regions.md). Debug ROM only. The blocks and the tileset are the converter's
; (maps/johto/, gfx/tilesets/johto/). The warps are Crystal's two doors (Elm's lab, the player's house) plus two debug
; gateway warps on the west edge, standing in for the Route 29 connection, that lead back to the Route 22 hub.
; Texts are the official French ones of pokecrystal-mobile-fra.
	johto_map_header NewBarkTown, NEW_BARK_TOWN, OVERWORLD
	end_map_header

NewBarkTown_TeacherScript:
	jumptextfaceplayer NewBarkTownTeacherText

NewBarkTown_SignScript:
	jumptext NewBarkTownSignText

NewBarkTown_ElmsLabSignScript:
	jumptext NewBarkTownElmsLabSignText

NewBarkTownTeacherText:
	text "Oh! Ton #MATOS"
	line "est balèze!"

	para "C'est ta mère qui"
	line "l'a acheté?"
	done

NewBarkTownSignText:
	text "BOURG GEON"

	para "La ville où"
	line "souffle le vent"
	cont "d'une nouvelle vie"
	done

NewBarkTownElmsLabSignText:
	text "LABO #MON du"
	line "PROF.ORME"
	done

NewBarkTown_Object:
	db 3 ; border block

	def_warp_events
	warp_event  6,  3, ELMS_LAB, 1
	warp_event 13,  5, PLAYERS_HOUSE_1F, 1
	gateway_warp  0,  8, GATEWAY_TO_HUB ; debug: the way back to the Route 22 hub
	gateway_warp  0,  9, GATEWAY_TO_HUB

	def_bg_events ; region 1: always 0 (the bg events are in the events block)

	def_object_events
	johto_object_event  6,  8, SPRITE_GIRL, SPRITEMOVEDATA_STANDING_DOWN, 0, 0, -1, -1, 0, OBJECTTYPE_SCRIPT, 0, NewBarkTown_TeacherScript, -1

	def_warps_to NEW_BARK_TOWN

; 12.3: the header v2 (docs/johto-map-header-v2.md): the objects and signs are scripts of the events block
NewBarkTown_Events:
	johto_scene_slot NO_SCENES
	def_object_extensions

	def_scene_scripts

	def_callbacks

	def_coord_events

	def_johto_bg_events
	johto_bg_event  8,  8, BGEVENT_READ, NewBarkTown_SignScript
	johto_bg_event  3,  3, BGEVENT_READ, NewBarkTown_ElmsLabSignScript

NewBarkTown_Blocks: INCBIN "maps/johto/NewBarkTown.blk"
