; The player's room, region 1 (Lot 10.5b). Debug ROM only: the stairs. The new game's bed and town map poster are in
; the blocks.
	map_header PlayersHouse2F, PLAYERS_HOUSE_2F, REDS_HOUSE_2
	end_map_header

PlayersHouse2F_Script:
	jp EnableAutoTextBoxDrawing

PlayersHouse2F_TextPointers:
	def_text_pointers

PlayersHouse2F_Object:
	db 0 ; border block

	def_warp_events
	warp_event  7,  0, PLAYERS_HOUSE_1F, 3

	def_bg_events

	def_object_events

	def_warps_to PLAYERS_HOUSE_2F

PlayersHouse2F_Blocks: INCBIN "maps/johto/PlayersHouse2F.blk"
