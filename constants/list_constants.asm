; list menu IDs
	const_def
	const PCPOKEMONLISTMENU  ; $00 ; PC pokemon withdraw/deposit lists
	const MOVESLISTMENU      ; $01 ; Move Tutor / Move Reminder
	const PRICEDITEMLISTMENU ; $02 ; Pokemart buy menu / Pokemart buy/sell choose quantity menu
	const ITEMLISTMENU       ; $03 ; Start menu Item menu / Pokemart sell menu
	const SPECIALLISTMENU    ; $04 ; list of special "items" e.g. list of badges
	const ELEVATORLISTMENU   ; $05 ; the floors of an elevator (11.5, I1): FLOOR_* indexes, named by GetFloorName
	const MACHINELISTMENU    ; $06 ; the TM case, a machine mart, the prize window's TMs (Lot 15d): entries are machine NUMBERS, one byte each, no quantity

; NamePointers indexes (see home/names2.asm)
	const_def 1
	const MONSTER_NAME  ; 1
	const MOVE_NAME     ; 2
	const NEW_MOVE_NAME ; 3 (11.5: the names of the moves $101 and above, NewMoveNames)
	const ITEM_NAME     ; 4
	const PLAYEROT_NAME ; 5
	const ENEMYOT_NAME  ; 6
	const TRAINER_NAME  ; 7
	const FLOOR_NAME    ; 8 (11.5, I1: FloorNames)

	const_def 1
	const INIT_ENEMYOT_LIST    ; 1
	const INIT_BAG_ITEM_LIST   ; 2
	const INIT_OTHER_ITEM_LIST ; 3
	const INIT_PLAYEROT_LIST   ; 4
	const INIT_MON_LIST        ; 5
