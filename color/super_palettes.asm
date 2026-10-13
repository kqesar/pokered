; Note: after calling this, you may need to set W2_ForceBGPUpdate/ForceOBPUpdate to nonzero.
; d = palette to load (see constants/palette_constants.), e = palette index
LoadSGBPalette:
	ld bc, W2_BgPaletteData
	jr LoadSGBPaletteInto

LoadSGBPalette_Sprite:
	ld bc, W2_BgPaletteData + $40

; bc = palette data in wram bank 2
; The stack is in switchable wram ($dfff): it must only be used while the bank
; that was mapped when pushing is mapped again.
LoadSGBPaletteInto:
	; wOptions2 is in wram bank 1, but callers may already be in bank 2
	ldh a, [rWBK]
	ld h, a
	ld a, 1
	ldh [rWBK], a
	ld a, [wOptions2]
	ld l, a
	ld a, h
	ldh [rWBK], a
	ld a, l
	and PALETTE_STYLE_MASK
	push bc
	call GetSuperPalettePointer
	pop bc

	; de = bc + e * 8
	ld a, e
	add a
	add a
	add a
	add c
	ld e, a
	ld a, b
	adc 0
	ld d, a

	ldh a, [rWBK]
	ld b, a
	ld a, 2
	ldh [rWBK], a
	push bc
	ld b, 8
.palLoop
	ld a, [hli]
	ld [de], a
	inc de
	dec b
	jr nz, .palLoop

	pop af
	ldh [rWBK], a
	ret

; hl = colors of palette d, for the COLOR PALETTE option a (PALETTE_STYLE_*)
GetSuperPalettePointer:
	ld l, d
	ld h, 0
	add hl, hl
	add hl, hl
	add hl, hl
	ld bc, SuperPalettes
	and a ; PALETTE_STYLE_GBC?
	jr z, .gotTable
	ld b, a
	ld a, d
	cp NUM_CLASSIC_PALS ; pokered-gbc only palette: same for every style
	ld a, b
	ld bc, SuperPalettes
	jr nc, .gotTable
	ld bc, SuperPalettesRed
	cp PALETTE_STYLE_RED
	jr z, .gotTable
	cp PALETTE_STYLE_YELLOW
	ld bc, SuperPalettesYellow
	jr z, .gotTable
	ld bc, SuperPalettes ; unused value: same as PALETTE_STYLE_GBC
.gotTable
	add hl, bc
	ret

INCLUDE "data/sgb/sgb_palettes.asm"
INCLUDE "data/sgb/sgb_palettes_classic.asm"
