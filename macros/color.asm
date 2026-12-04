; Macros for color hack

; rst $18 = bankswitch
MACRO CALL_INDIRECT
	ld b, BANK(\1)
	ld hl, \1
	rst $18
ENDM

MACRO tilepal
; vram bank, pals
; without some code rewrites, only vram0 is usable for now
DEF x = \1 << 3
REPT _NARG +- 1
	db (x | PAL_BG_\2)
	SHIFT
ENDR
ENDM

; GX 11.4 g: e |= the high byte of a species ([a], 0-7) << MON_COLORS_HI_SHIFT, the way LoadMonColors takes it (a far call keeps
; only d and e): e already holds the palette and the flags, the high byte is OR-ed in, never moved over them. Clobbers a.
MACRO or_species_hi_into_e
	swap a
	rlca
	or e
	ld e, a
ENDM
