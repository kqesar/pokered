; The night screen of the evolution and the hatching scenes (B8.7), see docs/evolution.md.
;
; As in the Gen 3 games, the background turns night blue while sparkles spiral into the
; Pokémon (or the egg), a white flash hides the swap of the pictures, then the new species
; fades in with its real colors, shiny ones included, as the sparkles burst out. The code is
; shared by two scenes, so it is included in their section (engine/movie/evolution.asm,
; engine/pokemon/hatch.asm): plain calls, no bank switching.
;
; Palette slots of wram bank 2 (W2_BgPaletteData + 8 * slot). The whole-screen command
; leaves the tile map on slot 0, so the picture, the background and the text box all
; follow it. A fade moves slot 0 half way to slot 2 each step; slot 1 is free for the
; scene (the hatching scene's text box, whose tile map rows point at it).
; Object palette 1 is the sparkles'.
DEF NIGHT_FADE_STEPS EQU 6
DEF NIGHT_FADE_FRAMES EQU 3 ; per step
DEF NIGHT_PATH_LENGTH EQU 48 ; frames a sparkle takes from the Pokémon to the rim
DEF NIGHT_RING_GAP EQU 8 ; frames between two pairs of sparkles
DEF NIGHT_RINGS EQU NIGHT_PATH_LENGTH / NIGHT_RING_GAP
DEF NIGHT_TILE_BIG EQU 5 ; the sparkle tiles follow the 4 of the egg shell in vSprites
DEF NIGHT_TILE_SMALL EQU 6
DEF NIGHT_OAM EQU 12 ; the sparkles are OAM entries 12-23 (0-11: the scene's own sprites)
DEF NIGHT_BOTTOM EQU 104 ; OAM y below which a sparkle is hidden: the text box of the egg scene

; a = species, [wWholeScreenPaletteMonSpeciesHi] its high byte: its real colors on the whole screen (slot 0), shiny ones for the party mon
; [wWhichPokemon]
NightSetSpeciesPalette:
	ld [wWholeScreenPaletteMonSpecies], a
	ld [wCurPartySpecies], a
	ld a, [wWholeScreenPaletteMonSpeciesHi] ; GX 11.4: set by the caller with the species
	ld [wCurPartySpeciesHi], a
	ld c, 0
	ld b, SET_PAL_POKEMON_WHOLE_SCREEN
	call RunPaletteCommand
	callfar ApplyHatchShinyColors
	ret

; c frames, the sparkles moving
NightWait:
	call NightFrame
	dec c
	jr nz, NightWait
	ret

; hl = 8 bytes of colors, b steps of c frames: the screen fades to them
NightFade:
	ld de, W2_BgPaletteData + 8 * 2
	push bc
	call NightCopyPalette
	pop bc
.step
	push bc
	call NightFadeStep
	pop bc
	push bc
	call NightWait
	pop bc
	dec b
	jr nz, .step
	ret

; the screen goes white in 3 frames
NightFlash:
	ld hl, NightWhitePalette
	lb bc, 3, 1
	call NightFade
	ld hl, NightWhitePalette
	jr NightSetColors

; the colors in slot 0 (set by NightSetSpeciesPalette) are where the screen fades to from
; white, the sparkles bursting out; their palette is put back, the command reset it
NightFadeIn:
	call NightLoadSparklePalette
	ld hl, W2_BgPaletteData
	ld de, W2_BgPaletteData + 8 * 2
	call NightCopyPalette
	ld hl, NightWhitePalette
	call NightSetColors
	ld hl, W2_BgPaletteData + 8 * 2
	lb bc, NIGHT_FADE_STEPS, NIGHT_FADE_FRAMES
	jr NightFade

; hl = 8 bytes of colors: the whole screen has them at once
NightSetColors:
	ld de, W2_BgPaletteData
	; fallthrough

; hl = 8 bytes (rom or palette ram), de = 8 bytes of palette ram
NightCopyPalette:
	ld c, 8
	; fallthrough

; hl = c bytes (rom or palette ram), de = palette ram
NightCopyColors:
	ld a, 2
	ldh [rWBK], a
.copy
	ld a, [hli]
	ld [de], a
	inc de
	dec c
	jr nz, .copy
	ld a, 1
	ld [W2_ForceBGPUpdate], a
	ld [W2_ForceOBPUpdate], a
	xor a
	ldh [rWBK], a
	ret

; Slot 0 = the average of slot 0 and slot 2, channel by channel, rounded down. A packed
; color is 0bbbbbgg gggrrrrr: a + b = (a & b) + ((a ^ b) >> 1) with the bits shifted out of
; one channel into the next one masked ($3def). The stack is in the switchable wram: nothing
; is pushed with bank 2 mapped.
NightFadeStep:
	ld a, 2
	ldh [rWBK], a
	ld hl, W2_BgPaletteData
.color
	ld c, [hl]
	inc hl
	ld b, [hl]
	ld de, 8 * 2 - 1
	add hl, de
	ld e, [hl]
	inc hl
	ld d, [hl]
	ld a, l
	sub 8 * 2 + 1
	ld l, a ; back on the low byte of the color
	ld a, c
	and e
	ld [hli], a
	ld a, b
	and d
	ld [hld], a
	ld a, c
	xor e
	ld c, a
	ld a, b
	xor d
	srl a
	ld b, a
	rr c
	ld a, b
	and $3d
	ld b, a
	ld a, c
	and $ef
	ld c, a
	ld a, [hl]
	add c
	ld [hli], a
	ld a, [hl]
	adc b
	ld [hli], a
	ld a, l
	cp 8
	jr nz, .color
	ld a, 1
	ld [W2_ForceBGPUpdate], a
	xor a
	ldh [rWBK], a
	ret

; ---------------------------------------------------------------- the sparkles

; the tiles of the shiny sparkle (not resident outside battle), their palette
NightLoadSparkles:
	ld de, ShinySparkleGFX
	ld hl, vSprites + 4 tiles
	lb bc, BANK(ShinySparkleGFX), 3
	call CopyVideoData
	ld a, 2
	ldh [rWBK], a
	ld a, 9 ; colored by the OAM flags
	ld [W2_SpritePaletteMap + NIGHT_TILE_BIG], a
	ld [W2_SpritePaletteMap + NIGHT_TILE_SMALL], a
	xor a
	ldh [rWBK], a
NightLoadSparklePalette:
	ld hl, NightSparklePalette
	ld de, W2_SprPaletteData + 8
	jr NightCopyPalette

; a = 0: the sparkles gather into the Pokémon, 1: they burst out of it; b, c = the x, y
; of their center, as an OAM position of an 8x8 sprite. Clobbers a, b, c, hl.
NightStartSparkles:
	ld [wEvoSparkleOut], a
	ld hl, wEvoCenterX
	ld a, b
	ld [hli], a
	ld [hl], c
	xor a
	ld [wEvoFrame], a
	inc a
	ld [wEvoRings], a
	; fallthrough

; a clear OAM past the scene's own sprites
NightClearSparkles:
	ld hl, wShadowOAM + NIGHT_OAM * 4
	ld b, wShadowOAMEnd - wShadowOAM - NIGHT_OAM * 4
	xor a
.clear
	ld [hli], a
	dec b
	jr nz, .clear
	ret

; no sparkles: NightFrame is a plain DelayFrame
NightStopSparkles:
	xor a
	ld [wEvoRings], a
	jr NightClearSparkles

; one frame, with the sparkles moving
NightFrame:
	call NightMoveSparkles
	jp DelayFrame

; the sparkles of the next frame, in OAM
NightMoveSparkles:
	push bc
	push de
	push hl
	call NightDrawSparkles
	pop hl
	pop de
	pop bc
	ret

; Two arms of sparkles, point-symmetric, follow one spiral (NightSparklePath): a ring
; is a pair of sparkles, NIGHT_RING_GAP frames behind the previous one, so they stream along
; the spiral. Written to OAM entries 12-23 around the center.
NightDrawSparkles:
	ld a, [wEvoRings]
	and a
	ret z
	ld c, a
	ld de, wShadowOAM + NIGHT_OAM * 4
	ld a, [wEvoFrame]
	ld b, a ; where the first ring is on the path
.ring
	push bc
	ld a, [wEvoSparkleOut]
	and a
	ld a, b
	jr nz, .gotIndex
	cpl
	add NIGHT_PATH_LENGTH ; 47 - b: the same path, from the rim in
.gotIndex
	push af
	add a
	ld c, a
	ld b, 0
	ld hl, NightSparklePath
	add hl, bc
	ld a, [hli]
	ld b, a ; dx
	ld c, [hl] ; dy
	pop af
	sub 10
	cp NIGHT_PATH_LENGTH - 20
	ld a, NIGHT_TILE_BIG
	jr c, .gotTile
	ld a, NIGHT_TILE_SMALL ; at the two ends of the path
.gotTile
	ld l, a
	ld a, [wEvoCenterY]
	add c
	call .put
	ld a, [wEvoCenterX]
	add b
	ld [de], a
	inc de
	ld a, l
	ld [de], a
	inc de
	ld a, 1 ; object palette 1
	ld [de], a
	inc de
	ld a, [wEvoCenterY]
	sub c
	call .put
	ld a, [wEvoCenterX]
	sub b
	ld [de], a
	inc de
	ld a, l
	ld [de], a
	inc de
	ld a, 1
	ld [de], a
	inc de
	pop bc
	ld a, b
	add NIGHT_RING_GAP
	cp NIGHT_PATH_LENGTH
	jr c, .gotNext
	sub NIGHT_PATH_LENGTH
.gotNext
	ld b, a
	dec c
	jr nz, .ring
; the next frame, and one more ring every NIGHT_RING_GAP frames
	ld a, [wEvoFrame]
	inc a
	cp NIGHT_PATH_LENGTH
	jr c, .gotFrame
	xor a
.gotFrame
	ld [wEvoFrame], a
	and NIGHT_RING_GAP - 1
	ret nz
	ld a, [wEvoRings]
	cp NIGHT_RINGS
	ret nc
	inc a
	ld [wEvoRings], a
	ret

; a = y: written to OAM, or 0 (hidden) below the text box
.put
	cp NIGHT_BOTTOM + 1
	jr c, .visible
	xor a
.visible
	ld [de], a
	inc de
	ret

; (dx, dy) per frame: a spiral, one turn from radius 14 to 40, wider than high
NightSparklePath:
FOR i, NIGHT_PATH_LENGTH
	DEF ANGLE = i * 65536 / NIGHT_PATH_LENGTH
	DEF RADIUS = 14 + 26 * i / (NIGHT_PATH_LENGTH - 1)
	db MUL(cos(ANGLE), (RADIUS * 3 / 2) << 16) / 65536, MUL(sin(ANGLE), RADIUS << 16) / 65536
ENDR

; the screen at night, a white flash, the sparkles (object palette 1)
NightPalette:
	RGB  3,  4, 11, 31, 31, 31, 29, 30, 31, 27, 28, 31
NightWhitePalette:
	RGB 31, 31, 31, 31, 31, 31, 31, 31, 31, 31, 31, 31
NightSparklePalette:
	RGB  0,  0,  0, 31, 30, 17, 31, 22,  4, 31, 31, 31
