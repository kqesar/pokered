; The player's room, region 1 (Lot 10.5b). Debug ROM only: the stairs. The new game's bed and town map poster are in
; the blocks.
	johto_map_header PlayersHouse2F, PLAYERS_HOUSE_2F, REDS_HOUSE_2
	end_map_header

PlayersHouse2F_Object:
	db 0 ; border block

	def_warp_events
	warp_event  7,  0, PLAYERS_HOUSE_1F, 3

	def_bg_events ; region 1: always 0

	def_object_events

	def_warps_to PLAYERS_HOUSE_2F

; 12.3: the header v2 (docs/johto-map-header-v2.md): nothing to say yet
PlayersHouse2F_Events:
	johto_scene_slot NO_SCENES
	def_object_extensions

	def_scene_scripts

	def_callbacks

	def_coord_events

	def_johto_bg_events

PlayersHouse2F_Blocks: INCBIN "maps/johto/PlayersHouse2F.blk"
