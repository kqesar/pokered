; The player's house, ground floor, region 1 (Lot 10.5b). Debug ROM only: the exit mats and the stairs.
	map_header PlayersHouse1F, PLAYERS_HOUSE_1F, HOUSE
	end_map_header

PlayersHouse1F_Script:
	jp EnableAutoTextBoxDrawing

PlayersHouse1F_TextPointers:
	def_text_pointers

PlayersHouse1F_Object:
	db 0 ; border block

	def_warp_events
	warp_event  6,  7, NEW_BARK_TOWN, 2
	warp_event  7,  7, NEW_BARK_TOWN, 2
	warp_event  9,  0, PLAYERS_HOUSE_2F, 1

	def_bg_events

	def_object_events

	def_warps_to PLAYERS_HOUSE_1F

PlayersHouse1F_Blocks: INCBIN "maps/johto/PlayersHouse1F.blk"
