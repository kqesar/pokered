; Debug map B of the Johto events (Lot 12.3), region 1, debug ROM only: a Pokemon Center in miniature (the house blocks and
; tileset): the nurse (std script), a clerk (pokemart), the PC and a bookshelf as bg events. tests/johto/b123_std.py.
	johto_map_header GxjTestB, GXJ_TEST_B, HOUSE
	end_map_header

GxjTestB_Object:
	db 0 ; border block

	def_warp_events
	warp_event  6,  7, GXJ_TEST_A, 1
	warp_event  7,  7, GXJ_TEST_A, 1

	def_bg_events ; region 1: always 0

	def_object_events
	johto_object_event  8,  2, SPRITE_NURSE, SPRITEMOVEDATA_STANDING_DOWN, 0, 0, -1, -1, 0, OBJECTTYPE_SCRIPT, 0, GxjNurseScript, -1
	johto_object_event  4,  2, SPRITE_CLERK, SPRITEMOVEDATA_STANDING_DOWN, 0, 0, -1, -1, 0, OBJECTTYPE_SCRIPT, 0, GxjClerkScript, -1

	def_warps_to GXJ_TEST_B

GxjTestB_Events:
	johto_scene_slot NO_SCENES
	def_object_extensions

	def_scene_scripts

	def_callbacks

	def_coord_events

	def_johto_bg_events
	johto_bg_event  9,  0, BGEVENT_UP, GxjPCScript
	johto_bg_event  6,  0, BGEVENT_UP, GxjShelfScript

GxjNurseScript:
	jumpstd PokecenterNurseScript

GxjClerkScript:
	faceplayer
	opentext
	pokemart MARTTYPE_STANDARD, GXJ_MART
	closetext
	end

GxjPCScript:
	jumpstd PCScript

GxjShelfScript:
	jumpstd PictureBookshelfScript

GxjTestB_Blocks: INCBIN "maps/johto/PlayersHouse1F.blk"
