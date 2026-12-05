; Wild data (GX: grass depends on the time of day, docs/day-night.md > Encounters).
; WildDataPointers (bank 3) points to one record per map in section "Wild Data":
;	grass: 3 encounter rates (morning, day, night); if they are all 0 that is the whole
;	       grass block, else 3 tables of NUM_WILDMONS "level, species" follow;
;	water: 1 rate, then one table if it is not 0 (not time-based, as in Crystal).
; wGrassRate / wGrassMons keep their Gen 1 layout (rate + one table, saved with the
; game): they hold the rate and the table of the CURRENT period, loaded here when a map
; loads and again by UpdateTime when wTimeOfDay changes.
; A row is "level, species" in 2 bytes; bit 7 of the level byte is the high byte of the
; species (GX 11.4 f, the wild_mon macro). The RAM tables keep the Gen 1 rows (the clean level,
; the low byte) and the high bytes go to wGrassMonsHi / wWaterMonsHi, one per slot.

LoadWildData::
	call GetMapWildData
	call LoadGrassWildData
	call ReadWildByte
	ld [wWaterRate], a
	and a
	ret z        ; if no water data, we're done
	ld de, wWaterMons  ; otherwise, load surfing data
	ld bc, wWaterMonsHi
	jr CopyWildTable

; The period of the day changed (called by UpdateTime): load the grass rate and table
; of the new period. Maps with no grass are left alone, so what lives in wGrassRate
; there (a link trainer name, the Old Man's name) is not overwritten.
ReloadGrassWildData::
	call GetMapWildData
	push hl
	call ReadWildByte
	ld b, a
	call ReadWildByte
	or b
	ld b, a
	call ReadWildByte
	or b
	pop hl
	ret z
	; fall through

; hl = grass block of the map. Loads the rate and the table of wTimeOfDay.
; out: hl = water block
LoadGrassWildData:
	call ReadWildByte
	ld b, a ; morning rate
	call ReadWildByte
	ld c, a ; day rate
	call ReadWildByte
	ld d, a ; night rate
	ld a, [wTimeOfDay]
	and a
	ld a, b
	jr z, .gotRate
	ld a, [wTimeOfDay]
	dec a
	ld a, c
	jr z, .gotRate
	ld a, d
.gotRate
	ld [wGrassRate], a
	ld a, b
	or c
	or d
	ret z        ; no grass on this map: hl is the water block
	push hl ; morning table
	ld a, [wTimeOfDay]
.nextTable
	and a
	jr z, .gotTable
	ld bc, NUM_WILDMONS * 2
	add hl, bc
	dec a
	jr .nextTable
.gotTable
	ld de, wGrassMons
	ld bc, wGrassMonsHi
	call CopyWildTable
	pop hl
	ld bc, 3 * NUM_WILDMONS * 2
	add hl, bc
	ret

GetMapWildData:
; hl = wild data of the current map (bank of NothingWildMons)
	ld a, [wCurRegion] ; GX Lot 14w: region 1 has its own table, in the same bank as the Kanto data
	dec a
	jr nz, .kanto
	farcall JohtoMapWildData
	ret
.kanto
	ld hl, WildDataPointers
	ld a, [wCurMap] ; region: aware, region 1 returned above
	ld c, a
	ld b, 0
	add hl, bc
	add hl, bc
	ld a, [hli]
	ld h, [hl]
	ld l, a
	ret

CopyWildTable:
; copy a table of NUM_WILDMONS rows from the wild data at hl: the rows (level, low byte) go to de and the high
; bytes (bit 7 of each level byte) to bc. hl moves on to the end of the table.
	ld a, NUM_WILDMONS
.row
	push af
	call ReadWildByte ; level | high byte << 7
	push af
	and $7f
	ld [de], a
	inc de
	pop af
	rlca
	and 1
	ld [bc], a
	inc bc
	call ReadWildByte ; low byte of the species
	ld [de], a
	inc de
	pop af
	dec a
	jr nz, .row
	ret

ReadWildByte:
; a = the wild data byte at hl, hl moves on. Preserves bc and de.
	ld a, BANK(NothingWildMons)
	call GetFarByte
	inc hl
	ret

INCLUDE "data/wild/grass_water.asm"
