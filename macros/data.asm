; Value macros

DEF percent EQUS "* $ff / 100"

MACRO? bcd2
	dn ((\1) / 1000) % 10, ((\1) / 100) % 10
	dn ((\1) / 10) % 10, (\1) % 10
ENDM

MACRO? bcd3
	dn ((\1) / 100000) % 10, ((\1) / 10000) % 10
	dn ((\1) / 1000) % 10, ((\1) / 100) % 10
	dn ((\1) / 10) % 10, (\1) % 10
ENDM

; used in data/pokemon/base_stats/*.asm
MACRO? tmhm
	; initialize bytes to 0
	FOR n, (NUM_TM_HM + 7) / 8
		DEF _tm{d:n} = 0
	ENDR
	; set bits of bytes
	REPT _NARG
		ASSERT FATAL, STRFIND("\1", " ") == -1, "Invalid move: \1"
		IF DEF(\1_TMNUM)
			DEF n = (\1_TMNUM - 1) / 8
			DEF i = (\1_TMNUM - 1) % 8
			DEF _tm{d:n} |= 1 << i
		ELSE
			FAIL "\1 is not a TM or HM move"
		ENDC
		SHIFT
	ENDR
	; output bytes
	FOR n, (NUM_TM_HM + 7) / 8
		db _tm{d:n}
	ENDR
ENDM


; Constant data (db, dw, dl) macros

MACRO? dbw
	db \1
	dw \2
ENDM

MACRO? dwb
	dw \1
	db \2
ENDM

; The species an evolution entry leads to, as a word (GX 11.4 d): the low byte, then the high
; byte PLUS ONE. No byte of an entry is then 0 (the high byte of a Kanto species is 0), which
; keeps the rule that the learnset readers rely on: the evolutions end at the first 0 byte.
; The readers of the species (TryEvolvingMon, the Pokedex page) take the one back.
MACRO? evo_species
	db LOW(\1), HIGH(\1) + 1
ENDM

; One wild encounter row: the level and the species WORD, in the 2 bytes of Gen 1's "db level, species" (GX 11.4 f). A level is
; at most 100, so bit 7 of the level byte carries the high byte of the species (ids $0101-$01FF: the 300 slots of the ids never
; need more). A row that names a species below 256 is the plain `db level, SPECIES` it always was, byte for byte, so only a
; row of 256 and above uses this macro (a `db` with such a species does not assemble). LoadWildData and the fishing code
; split the byte; wGrassMonsHi / wWaterMonsHi hold the high bytes in RAM (docs/species16.md, 11.4 f).
MACRO? wild_mon ; level, species
	ASSERT (\1) >= 1 && (\1) < $80, "wild_mon: the level must be 1-127 (bit 7 holds the species' high byte)"
	ASSERT HIGH(\2) <= 1, "wild_mon: a species above $01FF does not fit bit 7 of the level byte"
	db (\1) | (HIGH(\2) << 7), LOW(\2)
ENDM

; Lot 14w (docs/johto-wild-engine.md): the rows of Johto's fishing and tree tables, 3 bytes like a wild_mon row with a leading byte
; (the level byte carries the species' high byte). fish_time: the level byte $ff says "read Region1TimeFishGroups[group]".
MACRO? fish_mon ; chance, level, species
	ASSERT (\2) >= 1 && (\2) < $80 && HIGH(\3) <= 1, "fish_mon: level 1-127, species below $0200"
	db \1, (\2) | (HIGH(\3) << 7), LOW(\3)
ENDM

MACRO? fish_time ; chance, time group
	db \1, $ff, \2
ENDM

MACRO? fish_time_row ; day species, level, night species, level
	db LOW(\1), (\2) | (HIGH(\1) << 7), LOW(\3), (\4) | (HIGH(\3) << 7)
ENDM

MACRO? tree_mon ; percent, species, level
	ASSERT (\3) >= 1 && (\3) < $80 && HIGH(\2) <= 1, "tree_mon: level 1-127, species below $0200"
	db \1, (\3) | (HIGH(\2) << 7), LOW(\2)
ENDM

MACRO? dn ; nybbles
	REPT _NARG / 2
		db ((\1) << 4) | (\2)
		SHIFT 2
	ENDR
ENDM

MACRO? dc ; "crumbs"
	REPT _NARG / 4
		db ((\1) << 6) | ((\2) << 4) | ((\3) << 2) | (\4)
		SHIFT 4
	ENDR
ENDM

MACRO? bigdw ; big-endian word
	db HIGH(\1), LOW(\1)
ENDM

MACRO? dba ; dbw bank, address
	REPT _NARG
		dbw BANK(\1), \1
		SHIFT
	ENDR
ENDM

MACRO? dab ; dwb address, bank
	REPT _NARG
		dwb \1, BANK(\1)
		SHIFT
	ENDR
ENDM

MACRO? dname
	IF _NARG == 2
		DEF n = \2
	ELSE
		DEF n = NAME_LENGTH - 1
	ENDC
	ASSERT STRFIND(\1, "@") == -1, "String terminator \"@\" in name: \1"
	ASSERT CHARLEN(\1) <= n, "Name longer than {d:n} characters: \1"
	db \1
	ds n - CHARLEN(\1), '@'
ENDM


; Trainer parties (Lot 11.2, data/trainers/parties.asm, docs/trainers.md).
;   trainer_party FLAGS: the flags byte of a party (PARTY_*), the macros below read it
;   party_mon LEVEL, SPECIES[, ITEM][, NATURE][, MOVE1, MOVE2, MOVE3, MOVE4]: one Pokémon; the species is a word (the
;     high byte is 0 until 11.4), the optional fields follow in the order of the flag bits
;   end_party: a 0 level ends the party
;   party_flat LEVEL, SPECIES...: a party without flags whose Pokémon share one level
MACRO trainer_party
	DEF _party_flags = \1
	ASSERT !((\1) & PARTY_MOVES_HI) || ((\1) & PARTY_MOVES), "trainer_party: PARTY_MOVES_HI needs PARTY_MOVES"
	db \1
ENDM

MACRO party_mon
	db \1
	dw \2
	DEF _party_args = _NARG - 2
	SHIFT 2
	IF _party_flags & PARTY_ITEM
		db \1
		SHIFT
		DEF _party_args -= 1
	ENDC
	IF _party_flags & PARTY_NATURE
		db \1
		SHIFT
		DEF _party_args -= 1
	ENDC
	IF _party_flags & PARTY_MOVES
		IF _party_flags & PARTY_MOVES_HI
			; GX 14t: moves of 256 and above (the Johto parties): the low bytes, then the high bits, bit j for move j
			db LOW(\1), LOW(\2), LOW(\3), LOW(\4)
			db ((\1) >> 8) | (((\2) >> 8) << 1) | (((\3) >> 8) << 2) | (((\4) >> 8) << 3)
		ELSE
			ASSERT (\1) < 256 && (\2) < 256 && (\3) < 256 && (\4) < 256, "party_mon: a move of 256 and above needs PARTY_MOVES_HI"
			db \1, \2, \3, \4
		ENDC
		DEF _party_args -= NUM_MOVES
	ENDC
	ASSERT _party_args == 0, "party_mon: the fields do not match the flags of trainer_party"
ENDM

MACRO end_party
	db 0
ENDM

MACRO party_flat
	db 0
	DEF _party_level = \1
	DEF _party_count = _NARG - 1
	SHIFT
	REPT _party_count
		db _party_level
		dw \1
		SHIFT
	ENDR
	db 0
ENDM

; One learnset entry of a move of 256 and above (GX 11.5): the level byte carries the high bit of the move in bit 7 (a level is at most
; 100), then the low byte. A move below 256 is the plain `db level, MOVE` it always was (a `db` with a move above 255 does not assemble).
; Every reader of a learnset masks the level with $7f and keeps bit 7 as the high bit: WriteMonMoves, LearnMoveFromLevelUp,
; MoveReminderBuildList, the egg-move check (docs/moves16.md).
MACRO? learn_move_hi ; level, move
	ASSERT (\1) >= 1 && (\1) <= MAX_LEVEL, "learn_move_hi: the level must be 1-100"
	ASSERT (\2) >= FIRST_NEW_MOVE && (\2) <= LAST_NEW_MOVE, "learn_move_hi: a move $101-$146 (below 256 it is `db level, MOVE`)"
	db (\1) | $80, LOW(\2)
ENDM

; One egg move of 256 and above in an egg-move list (GX 13c): a 0 before the low byte (0 is no move) marks the high bit; a move below 256
; is the plain `db MOVE` it always was. GetEggMove (engine/pokemon/breeding.asm) is the reader; the list still ends with `db -1`.
MACRO? egg_move_hi ; move
	ASSERT (\1) >= FIRST_NEW_MOVE && (\1) <= LAST_NEW_MOVE, "egg_move_hi: a move $101-$146 (below 256 it is a plain `db MOVE`)"
	db 0, LOW(\1)
ENDM
