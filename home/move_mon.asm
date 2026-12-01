; Copies [hl, bc) to [de, de + bc - hl).
; In other words, the source data is from hl up to but not including bc,
; and the destination is de.
CopyDataUntil::
	ld a, [hli]
	ld [de], a
	inc de
	ld a, h
	cp b
	jr nz, CopyDataUntil
	ld a, l
	cp c
	jr nz, CopyDataUntil
	ret

; Function to remove a pokemon from the party or the current box.
; wWhichPokemon determines the pokemon.
; [wRemoveMonFromBox] == 0 specifies the party.
; [wRemoveMonFromBox] != 0 specifies the current box.
RemovePokemon::
	jpfar _RemovePokemon

AddPartyMon::
	push hl
	push de
	push bc
	farcall _AddPartyMon
	pop bc
	pop de
	pop hl
	ret

; GX: CalcStats and CalcStat live in bank "Stats" (engine/pokemon/stats.asm), behind these
; stubs; they keep every register the routines keep (only a and the flags are the caller's
; again, which no caller reads).
; calculates all 5 stats of current mon and writes them to [de] (see _CalcStats)
CalcStats::
	homecall _CalcStats
	ret

; calculates stat c of current mon (see _CalcStat)
CalcStat::
	homecall _CalcStat
	ret

AddEnemyMonToPlayerParty::
	homecall_sf _AddEnemyMonToPlayerParty
	ret

MoveMon::
	homecall_sf _MoveMon
	ret
