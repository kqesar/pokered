; Boss lookups (Batch 9, B9.1, docs/hooks.md): out of the Natures section, called through the rst $30 hook.
; They read their tables (data/trainers/boss_*.asm, same section) with plain loads.

; HOOK_FIND_BOSS_NATURE, from WriteNewMonNature. The hand-picked nature of the trainer Pokémon being added
; (data/trainers/boss_natures.asm): the record of the opponent's class and trainer number, entry
; (hNewPartyLength - 1), the party slot. Keeps de; clobbers bc and hl.
; Returns carry set and a = the nature when the party is in the table; carry clear otherwise.
FindBossNature::
	ld a, [wCurOpponent]
	sub OPP_ID_OFFSET
	ld b, a ; the trainer class
	ld a, [wTrainerNo]
	ld c, a
	ld hl, BossNatures
.loop
	ld a, [hl]
	and a
	ret z ; the end of the table: no carry
	cp b
	jr nz, .next
	inc hl
	ld a, [hld]
	cp c
	jr z, .found
.next
	ld a, BOSS_NATURE_RECORD_SIZE
	add l
	ld l, a
	jr nc, .loop
	inc h
	jr .loop
.found
	ldh a, [hNewPartyLength]
	dec a ; the slot
	add 2 ; after the class and the trainer number
	add l
	ld l, a
	jr nc, .read
	inc h
.read
	ld a, [hl]
	scf
	ret
