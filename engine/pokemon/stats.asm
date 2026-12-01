; Stat calculation (moved out of the home bank by Batch 7, step B7.2: no behaviour change; the
; home bank keeps two stubs, CalcStats and CalcStat in home/move_mon.asm).
; Everything here only reads and writes WRAM / HRAM and calls Multiply and Divide, so it runs
; from any ROM bank.

; calculates all 5 stats of current mon and writes them to [de]
_CalcStats::
	ld c, $0
.statsLoop
	inc c
	call _CalcStat
	ldh a, [hMultiplicand+1]
	ld [de], a
	inc de
	ldh a, [hMultiplicand+2]
	ld [de], a
	inc de
	ld a, c
	cp NUM_STATS
	jr nz, .statsLoop
	ret

; calculates stat c of current mon
; c: stat to calc (HP=1,Atk=2,Def=3,Spd=4,Spc=5, Sp. Def=6: base stat and DV of the Special,
;    its own EV; CalcSpDef swaps the base Sp. Def into wMonHBaseSpecial)
; b: 0: the enemy battle mon (no EVs, the nature is [wEnemyMonNature]); else the party / box struct
;    (the EVs and the nature byte of the struct)
; hl: base ptr to the EVs ([hl + c] is the EV of stat c, hl = struct + MON_EVS - 1);
;     the DVs are at hl + MON_DVS - (MON_EVS - 1), the nature at hl + MON_NATURE - (MON_EVS - 1)
; The nature (docs/natures.md): a raised stat is floor(s * 11 / 10), a lowered one floor(s * 9 / 10), after
; the +5 and before the 999 cap; HP is never changed; a byte that is not a nature is a neutral one.
; out: hMultiplicand + 1 and + 2 (bc, de and hl are kept)
_CalcStat::
	push hl
	push de
	push bc
	ld a, b
	ld b, 0
	and a
	jr nz, .structMon
	ld d, a             ; d = 0: no EVs
	ld a, [wEnemyMonNature]
	jr .gotNature
.structMon
	push hl
	ld de, MON_NATURE - (MON_EVS - 1)
	add hl, de
	ld e, [hl]          ; e = the nature byte
	pop hl
	push hl
	add hl, bc          ; b = 0: skip to the EV of stat c
	ld a, [hl]
	pop hl
	srl a
	srl a
	ld d, a             ; d = floor(EV / 4), 0-63 (an EV above 252 is never written)
	ld a, e
.gotNature
	push hl
	call NatureEffectOnStat
	pop hl
	push af             ; the nature's effect on this stat: 0 none, 1 raised, 2 lowered
	ld b, 0
	ld a, c
	cp STAT_SP_DEF
	jr c, .gotStat
	ld c, STAT_SPECIAL  ; Sp. Def: the Special base stat and DV (the pushed bc keeps the 6)
.gotStat
	push hl
	ld hl, wMonHeader
	add hl, bc          ; b = 0: read base value of stat
	ld a, [hl]
	ld e, a
	pop hl
	ld b, d             ; b = floor(EV / 4)
	push bc
	ld bc, MON_DVS - (MON_EVS - 1)
	add hl, bc
	pop bc
	ld a, c
	cp $2
	jr z, .getAttackIV
	cp $3
	jr z, .getDefenseIV
	cp $4
	jr z, .getSpeedIV
	cp $5
	jr z, .getSpecialIV
; get HP IV
	push bc
	ld a, [hl]  ; Atk IV
	swap a
	and $1
	sla a
	sla a
	sla a
	ld b, a
	ld a, [hli] ; Def IV
	and $1
	sla a
	sla a
	add b
	ld b, a
	ld a, [hl] ; Spd IV
	swap a
	and $1
	sla a
	add b
	ld b, a
	ld a, [hl] ; Spc IV
	and $1
	add b      ; HP IV: LSB of the other 4 IVs
	pop bc
	jr .calcStatFromIV
.getAttackIV
	ld a, [hl]
	swap a
	and $f
	jr .calcStatFromIV
.getDefenseIV
	ld a, [hl]
	and $f
	jr .calcStatFromIV
.getSpeedIV
	inc hl
	ld a, [hl]
	swap a
	and $f
	jr .calcStatFromIV
.getSpecialIV
	inc hl
	ld a, [hl]
	and $f
.calcStatFromIV
	ld d, $0
	add e
	ld e, a
	jr nc, .noCarry
	inc d                     ; de = Base + IV
.noCarry
	sla e
	rl d                      ; de = (Base + IV) * 2
	ld a, b                   ; b = floor(EV / 4)
	add e
	jr nc, .noCarry2
	inc d                     ; de = (Base + IV) * 2 + floor(EV / 4)
.noCarry2
	ldh [hMultiplicand+2], a
	ld a, d
	ldh [hMultiplicand+1], a
	xor a
	ldh [hMultiplicand], a
	ld a, [wCurEnemyLevel]
	ldh [hMultiplier], a
	call Multiply            ; ((Base + IV) * 2 + floor(EV / 4)) * Level
	ld a, 100
	call .divide            ; (((Base + IV) * 2 + floor(EV / 4)) * Level) / 100
	ld a, c
	cp $1
	ld a, 5 ; + 5 for non-HP stat
	jr nz, .notHPStat
	ld a, [wCurEnemyLevel]
	ld b, a
	ldh a, [hMultiplicand+2]
	add b
	ldh [hMultiplicand+2], a
	jr nc, .noCarry3
	ldh a, [hMultiplicand+1]
	inc a
	ldh [hMultiplicand+1], a ; HP: (((Base + IV) * 2 + floor(EV / 4)) * Level) / 100 + Level
.noCarry3
	ld a, 10 ; +10 for HP stat
.notHPStat
	ld b, a
	ldh a, [hMultiplicand+2]
	add b
	ldh [hMultiplicand+2], a
	jr nc, .noCarry4
	ldh a, [hMultiplicand+1]
	inc a                    ; non-HP: (((Base + IV) * 2 + floor(EV / 4)) * Level) / 100 + 5
	ldh [hMultiplicand+1], a ; HP: (((Base + IV) * 2 + floor(EV / 4)) * Level) / 100 + Level + 10
.noCarry4
	pop af                   ; the nature's effect on this stat
	and a
	jr z, .noNature
	ld b, 11                 ; raised: * 11 / 10
	dec a
	jr z, .applyNature
	ld b, 9                  ; lowered: * 9 / 10
.applyNature
	ld a, b
	ldh [hMultiplier], a
	xor a
	ldh [hMultiplicand], a
	call Multiply
	ld a, 10
	call .divide             ; floor(stat * 11 / 10) or floor(stat * 9 / 10)
.noNature
	ldh a, [hMultiplicand+1] ; check for overflow (>999)
	cp HIGH(MAX_STAT_VALUE) + 1
	jr nc, .overflow
	cp HIGH(MAX_STAT_VALUE)
	jr c, .noOverflow
	ldh a, [hMultiplicand+2]
	cp LOW(MAX_STAT_VALUE) + 1
	jr c, .noOverflow
.overflow
	ld a, HIGH(MAX_STAT_VALUE) ; overflow: cap at 999
	ldh [hMultiplicand+1], a
	ld a, LOW(MAX_STAT_VALUE)
	ldh [hMultiplicand+2], a
.noOverflow
	pop bc
	pop de
	pop hl
	ret

; hMultiplicand (3 bytes) / a: the quotient is in hMultiplicand + 1 and + 2. Keeps c, de, hl; b = 3 on return.
.divide
	ldh [hDivisor], a
	ldh a, [hMultiplicand]
	ldh [hDividend], a
	ldh a, [hMultiplicand+1]
	ldh [hDividend+1], a
	ldh a, [hMultiplicand+2]
	ldh [hDividend+2], a
	ld a, $3
	ld b, a
	jp Divide

; a = a nature byte, c = the stat number (STAT_HEALTH .. STAT_SP_DEF).
; Returns a = 0 if the nature leaves the stat alone, 1 if it raises it, 2 if it lowers it. HP is never
; changed, and a byte that is not a nature (no v4 marker, or 25 and above) is a neutral nature: a
; nature byte comes from a trade, an old build or a corrupted file, never trusted to index a table.
; Keeps c, d. Clobbers b, e, hl.
NatureEffectOnStat:
	ld e, a
	ld a, c
	sub STAT_ATTACK
	jr c, .none ; HP
	ld b, a ; b = the stat in the NATURE_STAT_* order
	ld a, e
	bit BIT_NATURE_V4, a
	jr z, .none
	and NATURE_MASK
	cp NUM_NATURES
	jr nc, .none
	ld hl, NatureStatEffects
	add l
	ld l, a
	jr nc, .read
	inc h
.read
	ld a, [hl]
	ld e, a ; raised in the high nibble, lowered in the low one
	swap a
	and $f
	ld h, a ; h = raised
	ld a, e
	and $f ; a = lowered
	cp h
	jr z, .none ; the same stat twice: a neutral nature
	cp b
	jr z, .lowered
	ld a, h
	cp b
	jr nz, .none
	ld a, 1
	ret
.lowered
	ld a, 2
	ret
.none
	xor a
	ret
