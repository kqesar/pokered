; Elm's lab, region 1 (Lot 10.5b). Debug ROM only: the two exit mats, one aide and the machine's sign.
; Texts: official French, pokecrystal-mobile-fra.
	johto_map_header ElmsLab, ELMS_LAB, LAB
	end_map_header

ElmsLab_AideScript:
	jumptextfaceplayer ElmsLabAideText

ElmsLab_MachineScript:
	jumptext ElmsLabMachineText

ElmsLabAideText:
	text "On est seulement"
	line "deux, alors"
	cont "on est toujours"
	cont "occupé."
	done

ElmsLabMachineText:
	text "Je me demande à"
	line "quoi ça sert..."
	done

ElmsLab_Object:
	db 0 ; border block

	def_warp_events
	warp_event  4, 11, NEW_BARK_TOWN, 1
	warp_event  5, 11, NEW_BARK_TOWN, 1

	def_bg_events ; region 1: always 0

	def_object_events
	johto_object_event  2,  9, SPRITE_SCIENTIST, SPRITEMOVEDATA_STANDING_RIGHT, 0, 0, -1, -1, 0, OBJECTTYPE_SCRIPT, 0, ElmsLab_AideScript, -1

	def_warps_to ELMS_LAB

; 12.3: the header v2 (docs/johto-map-header-v2.md)
ElmsLab_Events:
	johto_scene_slot NO_SCENES
	def_object_extensions

	def_scene_scripts

	def_callbacks

	def_coord_events

	def_johto_bg_events
	johto_bg_event  2,  1, BGEVENT_READ, ElmsLab_MachineScript

ElmsLab_Blocks: INCBIN "maps/johto/ElmsLab.blk"
