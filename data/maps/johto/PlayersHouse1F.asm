; The player's house, ground floor, region 1 (Lot 10.5b). Debug ROM only: the exit mats and the stairs.
	johto_map_header PlayersHouse1F, PLAYERS_HOUSE_1F, HOUSE
	end_map_header

PlayersHouse1F_Object:
	db 0 ; border block

	def_warp_events
	warp_event  6,  7, NEW_BARK_TOWN, 2
	warp_event  7,  7, NEW_BARK_TOWN, 2
	warp_event  9,  0, PLAYERS_HOUSE_2F, 1

	def_bg_events ; region 1: always 0

	def_object_events

	def_warps_to PLAYERS_HOUSE_1F

; 12.3: the header v2 (docs/johto-map-header-v2.md): nothing to say yet
PlayersHouse1F_Events:
	johto_scene_slot NO_SCENES
	def_object_extensions

	def_scene_scripts

	def_callbacks

	def_coord_events

	def_johto_bg_events

PlayersHouse1F_Blocks: INCBIN "maps/johto/PlayersHouse1F.blk"
