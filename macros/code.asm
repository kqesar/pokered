; Syntactic sugar macros

MACRO? lb ; r, hi, lo
	ld \1, ((\2) & $ff) << 8 + ((\3) & $ff)
ENDM

MACRO? ldpal
	ld \1, \2 << 6 | \3 << 4 | \4 << 2 | \5
ENDM

; Design patterns

MACRO ld_hli_a_string
	FOR n, CHARLEN(\1) - 1
		ld a, CHARVAL(STRCHAR(\1, n))
		ld [hli], a
	ENDR
	ld [hl], CHARVAL(STRCHAR(\1, CHARLEN(\1) - 1))
ENDM

MACRO dict
	IF \1 == 0
		and a
	ELSE
		cp \1
	ENDC
	jp z, \2
ENDM

; Requests a trainer battle of the class \1: the overworld loop starts it as soon as wCurOpponent is not 0. The class
; is in wTrainerClass (Lot 11.2), wCurOpponent only says "a trainer"; set wTrainerNo before or after.
MACRO set_opponent_trainer
	ld a, \1
	ld [wTrainerClass], a
	ld a, OPPONENT_TRAINER
	ld [wCurOpponent], a ; species-lo ok: the marker, not a species
ENDM

; Lot 12.1 (docs/regions.md, "The wCurMap audit"): a read of wCurMap that compares it with a KANTO map id (a list of
; Kanto's maps, a `cp CINNABAR_GYM`, a Kanto-only table). A region-1 map id aliases a Kanto one (NEW_BARK_TOWN and
; PALLET_TOWN are both 0), so in region 1 the macro gives NO_KANTO_MAP instead, an id no Kanto list holds and no
; list ends with. In the release ROM it is the plain load. Clobbers only a and the flags, in the debug ROM.
MACRO ld_kanto_map
	call GetKantoMap
ENDM

; The badge byte the field moves (Cut, Fly, Surf, Strength, Flash) ask for. Kanto: wObtainedBadges. Region 1 (debug ROM): Crystal's rules, the
; Johto badges translated into the bit positions the checks read (GetFieldBadges, engine/overworld/field_badges.asm). Clobbers a and the
; flags, in the debug ROM (only a in the release).
MACRO ld_field_badges
	call GetFieldBadges
ENDM

; 9-bit moves (11.5, docs/moves16.md): `ld_move_for_cp lo, hi` loads a with the low byte of the move at [lo] for a `cp MOVE` that
; means a Kanto move: a move of 256 and above (its high bit at [hi] is set) loads NO_MOVE, which no constant matches, so a new move
; whose low byte is COUNTER's is not taken for COUNTER. Clobbers the flags. A constant above LAST_NEW_MOVE_LOW needs no macro.
MACRO ld_move_for_cp
	ld a, [\2]
	and a
	ld a, [\1]
	jr z, .moveForCp\@
	xor a
.moveForCp\@
ENDM

; `set_move_arg HiVariable`: hands the high bit of a move to the lookup routine called next (GetMoveName, MoveRowPointer, PlayMoveAnimation,
; IsSpecialAttack...), which consumes wMoveArgHi. Clobbers a.
MACRO set_move_arg
	ld a, [\1]
	ld [wMoveArgHi], a
ENDM
