; unique moves for gym leaders (the parties flagged PARTY_LONE)
; this is not automatic! you have to write the index you want to [wLoneAttackNo]
; first. e.g., erika's script writes 4 to [wLoneAttackNo] to get mega drain,
; the fourth entry in the list.
LoneMoves:
	; pokemon index, move to give nth pokemon
	db 1, BIDE
	db 1, BUBBLEBEAM
	db 2, THUNDERBOLT
	db 2, MEGA_DRAIN
	db 3, TOXIC
	db 3, PSYWAVE
	db 3, FIRE_BLAST
	db 4, FISSURE

; The Elite Four's and the Champion's moves (TeamMoves, and the Champion's Sky Attack and starter move that
; ReadTrainer hard-coded) are fields of their party records since Lot 11.2: data/trainers/parties.asm, PARTY_MOVES.
