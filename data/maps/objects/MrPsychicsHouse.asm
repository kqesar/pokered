	object_const_def
	const_export MRPSYCHICSHOUSE_MR_PSYCHIC
	const_export MRPSYCHICSHOUSE_MOVE_TUTOR
	const_export MRPSYCHICSHOUSE_MOVE_REMINDER
	const_export MRPSYCHICSHOUSE_MOVE_DELETER

MrPsychicsHouse_Object:
	db $a ; border block

	def_warp_events
	warp_event  2,  7, LAST_MAP, 8
	warp_event  3,  7, LAST_MAP, 8

	def_bg_events

	def_object_events
	object_event  5,  3, SPRITE_FISHING_GURU, STAY, LEFT, TEXT_MRPSYCHICSHOUSE_MR_PSYCHIC
	object_event  2,  1, SPRITE_GENTLEMAN, STAY, DOWN, TEXT_MRPSYCHICSHOUSE_MOVE_TUTOR
	object_event  0,  4, SPRITE_SUPER_NERD, STAY, RIGHT, TEXT_MRPSYCHICSHOUSE_MOVE_REMINDER
	object_event  7,  5, SPRITE_GRAMPS, STAY, LEFT, TEXT_MRPSYCHICSHOUSE_MOVE_DELETER

	def_warps_to MR_PSYCHICS_HOUSE
