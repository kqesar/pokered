; Per-species colours (GX 11.3, docs/mon-colors.md).
;
; A species has no PAL_* in the GBC sprite style: its picture is drawn with PAL_MON (white, two shades,
; black) and these two shades come from MonColors, 8 bytes per species, by internal species id:
; light and dark shade of a normal mon, then the same two of a shiny one. The id is 16 bits from the start
; (d = low byte, the high byte rides in e): high byte 0 is MonColors (ids $01-NUM_POKEMON_INDEXES), high byte 1 is
; MonColorsJohto (ids $0101 and above, 11.4); anything else has no colours and keeps its base palette.

; d = the low byte of the species, e = palette 0-7 | 1 << BIT_MON_COLORS_OBJECT | 1 << BIT_MON_COLORS_SHINY
; | the high byte of the species << MON_COLORS_HI_SHIFT: writes colours 1-2 of that palette (wram bank 2
; buffer, whatever bank is mapped; nothing is pushed while bank 2 is). d and e are all a far call keeps.
; The normal pair only applies in the GBC sprite style (the RED and YELLOW sprite styles keep their
; classic PAL_*); the shiny pair always does, as it always has. Clobbers a, bc, de, hl.
LoadMonColors::
	ld b, e
	bit BIT_MON_COLORS_SHINY, b
	jr nz, .ready
	ldh a, [rWBK]
	ld h, a
	ld a, 1
	ldh [rWBK], a
	ld a, [wOptions2]
	ld l, a
	ld a, h
	ldh [rWBK], a
	ld a, l
	and SPRITE_STYLE_MASK
	ret nz
.ready
	ld a, b
	swap a
	rrca
	and 7 ; the high byte
	ld hl, MonColors
	ld c, NUM_POKEMON_INDEXES
	jr z, .gotBlock
	dec a
	ret nz ; a high byte above 1: no colours
	ld hl, MonColorsJohto
	ld c, NUM_MON_COLORS_JOHTO
.gotBlock
	ld a, d
	and a
	ret z
	dec a
	cp c
	ret nc ; id 0, or past the block
	ld e, a
	ld d, 0
	sla e
	rl d
	sla e
	rl d
	sla e
	rl d
	add hl, de
	bit BIT_MON_COLORS_SHINY, b
	jr z, .gotPair
	inc hl
	inc hl
	inc hl
	inc hl
.gotPair
	ld a, b
	and %111
	add a
	add a
	add a
	bit BIT_MON_COLORS_OBJECT, b
	ld d, HIGH(W2_BgPaletteData)
	jr nz, .object
	add LOW(W2_BgPaletteData + 2)
	jr .gotDest
.object
	add LOW(W2_SprPaletteData + 2)
.gotDest
	ld e, a
	ldh a, [rWBK]
	ld c, a
	ld a, 2
	ldh [rWBK], a
	ld b, 2 * 2
.copy
	ld a, [hli]
	ld [de], a
	inc de
	dec b
	jr nz, .copy
	ld a, 1
	ld [W2_ForceBGPUpdate], a
	ld [W2_ForceOBPUpdate], a
	ld a, c
	ldh [rWBK], a
	ret

INCLUDE "data/pokemon/mon_colors.asm"

MonColorsJohto:
	table_width 2 * 4, MonColorsJohto
	assert NUM_JOHTO_SPECIES == NUM_JOHTO_STAGED_COLORS, "the generated rows (tools/gx/gen_mon_colors_johto.py) are the Johto species'"
	INCLUDE "data/pokemon/mon_colors_johto.asm" ; the real species, in the order of their ids
IF DEF(_DEBUG) ; the test species of the debug ROM (11.4), clones of existing rows
	RGB 12, 31, 11, 31, 10,  6, 20, 28, 11, 31, 10,  6 ; TEST_MON_1 (clone of BULBASAUR)
	RGB 31, 11,  0,  6,  9, 15, 20, 15, 21,  8, 21, 14 ; TEST_MON_2 (clone of CHARIZARD)
	RGB 22, 20, 25, 16,  5, 20, 19, 21, 22, 15, 15,  0 ; TEST_MON_3 (clone of MEWTWO)
ENDC
	assert_table_length NUM_MON_COLORS_JOHTO
