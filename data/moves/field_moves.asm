FieldMoveDisplayData:
	; move id, FieldMoveNames index, leftmost tile
	; (leftmost tile = -1 + tile column in which the first
	;  letter of the move's name should be displayed)
	db CUT,        1, $0C
	db FLY,        2, $0C
	db ANIM_B4,    3, $0C ; unused
	db SURF,       4, $0C
	db STRENGTH,   5, $0C
	db FLASH,      6, $0C
	db DIG,        7, $0C
	db TELEPORT,   8, $0A
	db SOFTBOILED, 9, $0B
	db -1 ; end

; GX 12.2b: the field moves of region 1 only (WATERFALL is a plain attack in Kanto), in the same layout plus the ninth bit of the
; move (WHIRLPOOL is 9-bit): low byte, ninth bit, FieldMoveNames index, leftmost tile. Read by GetMonFieldMoves (text_box.asm).
JohtoFieldMoveData:
	db LOW(WATERFALL), HIGH(WATERFALL) & 1, 10, $0B
	db LOW(WHIRLPOOL), HIGH(WHIRLPOOL) & 1, 11, $0C
	db LOW(HEADBUTT), HIGH(HEADBUTT) & 1, 12, $0A ; Lot 14w
	db LOW(ROCK_SMASH), HIGH(ROCK_SMASH) & 1, 13, $0A
	db -1
