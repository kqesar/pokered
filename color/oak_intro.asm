; Helper functions for oak intro

GetNidorinoPalID:
	call ClearScreen
IF GEN_2_GRAPHICS
	ld a, [wOptions2]
	and SPRITE_STYLE_MASK
	ld a, PAL_PURPLEMON
	jr nz, GotPalID
	ld a, PAL_MON ; GBC sprite style: Nidorino's colors (GX 11.3, MonColors) over the base
	call GotPalID
	ld d, NIDORINO
	ld e, 0 ; palette 0, high byte 0 (Nidorino)
	jpfar LoadMonColors
ELSE
	ld a, PAL_PURPLEMON
	jr GotPalID
ENDC

GetRedPalID:
	call ClearScreen
IF GEN_2_GRAPHICS
	ld a, PAL_HERO
ELSE
	ld a, PAL_REDMON
ENDC
	jr GotPalID

GetRivalPalID:
	call ClearScreen
IF GEN_2_GRAPHICS
	ld a, PAL_GARY1
ELSE
	ld a, PAL_MEWMON
ENDC
	jr GotPalID

GotPalID:
	ld e, 0
	ld d, a

	ld a, 2
	ldh [rWBK], a
	CALL_INDIRECT LoadSGBPalette
	xor a
	ldh [rWBK], a
	ret

