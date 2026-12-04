; The names of the moves $101 and above, entry (low byte of the id) = 1..NUM_NEW_MOVES (GetMoveName, list NEW_MOVE_NAME)
NewMoveNames::
	list_start MOVE_NAME_LENGTH - 1
IF DEF(_DEBUG)
	FOR i, 1, NUM_NEW_MOVES + 1
		li "ESSAI{02d:i}"
	ENDR
ENDC
	assert_list_length NUM_NEW_MOVES
