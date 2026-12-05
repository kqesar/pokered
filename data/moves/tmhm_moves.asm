; The add_hm and add_tm macros in constants/item_constants.asm simultaneously
; define constants for the item IDs and for the corresponding move values.

TechnicalMachines:
	table_width 1

FOR n, 1, NUM_TMS + 1
	db TM{02d:n}_MOVE
ENDR
	assert_table_length NUM_TMS

FOR n, 1, NUM_HMS + 1
	db HM{02d:n}_MOVE
ENDR
	assert_table_length NUM_TM_HM

; Lot 15d: the machines 56-90 (TM51-TM83, HM06-HM07) teach moves that can be 256 and above: a word each, low byte first
TechnicalMachines2:
	table_width 2
FOR n, 51, NUM_TMS + NUM_TMS_2 + 1
	dw TM{02d:n}_MOVE
ENDR
FOR n, 6, NUM_HMS + NUM_HMS_2 + 1
	dw HM{02d:n}_MOVE
ENDR
	assert_table_length NUM_MACHINES - NUM_TM_HM
