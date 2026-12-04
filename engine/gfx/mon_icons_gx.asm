; Per-species party menu icons (GX). Each party slot (0-5) owns 4 tiles at
; vSprites tile slot*4 (frame 1) and 4 tiles at ICONOFFSET + slot*4 (frame 2),
; the same VRAM the Gen 1 icon families used. See docs/new-pokemon.md.

; d = species, e = party slot (0-5)
LoadMonIconIntoSlot::
	push de
	ld a, d
	call GetMonIconPointer
	pop de
	ld a, e ; slot
	ld d, h
	ld e, l ; de = icon gfx
	ld l, a
	ld h, 0
REPT 6 ; slot * 4 tiles * TILE_SIZE
	add hl, hl
ENDR
	push bc
	ld bc, vSprites
	add hl, bc
	pop bc
; frame 1
	push hl
	push de
	push bc
	ld c, 4
	call .copy
	pop bc
	pop de
	pop hl
; frame 2
	ld a, e
	add 4 * TILE_SIZE
	ld e, a
	jr nc, .noCarry
	inc d
.noCarry
	push bc
	ld bc, ICONOFFSET * TILE_SIZE
	add hl, bc
	pop bc
	ld c, 4

; copy c tiles from b:de to hl, during VBlank if the LCD is on
.copy
	ldh a, [rLCDC]
	bit B_LCDC_ENABLE, a
	jp nz, CopyVideoData
	ld a, c
	swap a ; tiles * TILE_SIZE
	ld c, a
	ld a, b
	ld b, 0
	push hl
	ld h, d
	ld l, e
	pop de
	jp FarCopyData

; a = species ([wCurSpeciesHi] = its high byte, consumed) -> b = bank, hl = its icon (frame 1, then frame 2); keeps wPokedexNum
GetMonIconPointer::
	ld hl, MonIconPointers
	jr GetMonPointer

; a = species -> b = bank, hl = its follower views: front, back and side, 128 bytes each
GetFollowerViewPointer::
	ld hl, FollowerViewPointers
; hl = a 3-byte table in Pokédex order (bank, pointer)
GetMonPointer:
	cp EGG ; the egg has its own icon
	jr nz, .species
	xor a
	ld [wCurSpeciesHi], a ; (consumed on every path)
	ld b, BANK(EggIcon)
	ld hl, EggIcon
	ret
.species
	push hl
	ld b, a
	ld a, [wPokedexNum]
	push af
	ld a, [wPokedexNumHi]
	push af
	ld hl, wCurSpeciesHi ; GX 11.4: the species argument is 16 bits (consumed)
	ld a, [hl]
	ld [hl], 0
	ld [wPokedexNumHi], a
	ld a, b
	ld [wPokedexNum], a
	predef IndexToPokedex
	ld a, [wPokedexNum]
	ld e, a
	ld a, [wPokedexNumHi]
	ld d, a
	pop af
	ld [wPokedexNumHi], a
	pop af
	ld [wPokedexNum], a
	pop hl
	ld bc, 3
	call GetTableEntry16 ; a Pokédex number is its own slot
	ld a, [hli]
	ld b, a ; bank
	ld a, [hli]
	ld h, [hl]
	ld l, a ; graphics
	ret

INCLUDE "data/pokemon/mon_icon_pointers.asm"
INCLUDE "data/pokemon/follower_view_pointers.asm"
