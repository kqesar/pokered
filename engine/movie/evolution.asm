EvolveMon:
	push hl
	push de
	push bc
	ld a, [wCurPartySpeciesHi] ; GX 11.4: the species word of the caller's menu, kept
	push af
	ld a, [wCurPartySpecies]
	push af
	ld a, [wCurSpecies] ; species-lo ok (saved with its pair wCurPartySpeciesHi above (wCurSpeciesHi is 0 at rest))
	push af
	ldh a, [rOBP0] ; the sparkles' palette order, whatever the COLOR PALETTE option
	push af
	ld a, %11100100
	ldh [rOBP0], a
	xor a
	ld [wLowHealthAlarm], a
;	ld [wChannelSoundIDs + CHAN5], a
	dec a ; SFX_STOP_ALL_MUSIC
;	ld [wNewSoundID], a
	call PlaySound
	ld a, $1
	ldh [hAutoBGTransferEnabled], a
	ld a, SFX_TINK
	call PlaySound
	call Delay3
	xor a
	ldh [hAutoBGTransferEnabled], a
	ldh [hTileAnimations], a
	ld a, [wEvoOldSpeciesHi] ; (NightSetSpeciesPalette takes the high byte from wWholeScreenPaletteMonSpeciesHi)
	ld [wWholeScreenPaletteMonSpeciesHi], a
	ld a, [wEvoOldSpecies]
	call NightSetSpeciesPalette
	ld a, [wEvoNewSpecies]
	ld [wCurPartySpecies], a
	ld [wCurSpecies], a ; species-lo ok (Evolution_LoadPic sets wCurSpeciesHi from wCurPartySpeciesHi)
	ld a, [wEvoNewSpeciesHi]
	ld [wCurPartySpeciesHi], a
	call Evolution_LoadPic
	call Evolution_Silhouette
	ld de, sSpriteBuffer1 ; (the picture, as a silhouette, replaces the real one in the buffers)
	ld hl, vBackPic
	ld bc, PIC_SIZE
	call CopyVideoData
	ld a, [wEvoOldSpecies]
	ld [wCurPartySpecies], a
	ld [wCurSpecies], a ; species-lo ok (idem)
	ld a, [wEvoOldSpeciesHi]
	ld [wCurPartySpeciesHi], a
	call Evolution_LoadPic
	ld a, $1
	ldh [hAutoBGTransferEnabled], a
	ld a, [wEvoOldSpeciesHi] ; (PlayCry consumes it)
	ld [wCurSpeciesHi], a
	ld a, [wEvoOldSpecies]
	ld hl, Evolution_SaveBGMap
	call Evolution_CryAnd
	ld c, 0 ; BANK(Music_SafariZone)
	ld a, MUSIC_SAFARI_ZONE
	call PlayMusic
	call Evolution_NightFall
	lb bc, $1, EVO_FIRST_WAIT
.animLoop
	push bc
	call Evolution_CheckForCancel
	jr c, .evolutionCancelled
	call Evolution_BackAndForthAnim
	pop bc
	inc b
	dec c
	dec c
	jr nz, .animLoop
	xor a
	ld [wEvoCancelled], a
	call Evolution_Reveal ; the flash, the new species pic
	ld a, [wEvoNewSpeciesHi]
	ld [wWholeScreenPaletteMonSpeciesHi], a
	ld a, [wEvoNewSpecies]
.done
	ld [wWholeScreenPaletteMonSpecies], a
	call ClearSprites ; the sparkles
	ld a, SFX_STOP_ALL_MUSIC
;	ld [wNewSoundID], a
	call PlaySound
	ld a, [wWholeScreenPaletteMonSpecies]
	call NightSetSpeciesPalette ; the real colors, shiny included
	ld a, [wWholeScreenPaletteMonSpeciesHi]
	ld [wCurSpeciesHi], a
	ld a, [wWholeScreenPaletteMonSpecies]
	ld hl, Evolution_RestoreBGMap
	call Evolution_CryAnd
	pop af
	ldh [rOBP0], a
	pop af
	ld [wCurSpecies], a ; species-lo ok (restored with the pair)
	pop af
	ld [wCurPartySpecies], a
	pop af
	ld [wCurPartySpeciesHi], a
	pop bc
	pop de
	pop hl
	xor a
	ld [wWholeScreenPaletteMonSpeciesHi], a ; (GX 11.4 g: 0 at rest, the Hall of Fame sets its own)
	ld a, [wEvoCancelled]
	and a
	ret z
	scf
	ret
.evolutionCancelled
	pop bc
	ld a, 1
	ld [wEvoCancelled], a
	ld a, [wEvoOldSpecies]
	ld [wCurPartySpecies], a
	ld [wCurSpecies], a ; species-lo ok (Evolution_LoadPic sets wCurSpeciesHi from wCurPartySpeciesHi)
	ld a, [wEvoOldSpeciesHi]
	ld [wCurPartySpeciesHi], a
	call Evolution_ShowOldMap
	call Evolution_LoadPic ; the real picture back
	ld a, [wEvoOldSpeciesHi]
	ld [wWholeScreenPaletteMonSpeciesHi], a
	ld a, [wEvoOldSpecies]
	jr .done

; a = species: its cry, and the routine hl while it plays (it is not frame-timed: the cry
; hides its time)
Evolution_CryAnd:
	push hl
	ld hl, wSFXDontWait
	ld b, [hl]
	ld [hl], 1
	push bc
	call PlayCry ; (returns at once)  ; species-lo ok (the caller set wCurSpeciesHi)
	pop bc
	ld a, b
	ld [wSFXDontWait], a
	pop hl
	call .jumpHL
	jp WaitForSoundToFinish
.jumpHL
	jp hl

; The swap of the silhouettes uses the BG map $9800 (Evolution_PrepareSwap), which is the
; overworld's when the evolution starts on the map (an item, the Day Care): nothing would
; draw it again on the way back. So the part it writes, $9800-$9a3f in both VRAM banks (tile
; ids, attributes), is saved to WRAM bank 5 during the old species' cry and put back during
; the last cry, every time, whatever the caller. The LCD is on: one pair of bytes at a time,
; when the PPU leaves VRAM free (mode 0 or 1, and mode 2 follows: 20 cycles at least),
; interrupts held for that pair only. About 2 frames each.
DEF EVO_BGMAP_END EQU TILEMAP0 + SCREEN_HEIGHT * TILEMAP_WIDTH ; (vBGMap0)

MACRO evo_copy_bgmap ; \1: 1 to save (VRAM to WRAM), 0 to restore
	ld a, 5
	ldh [rWBK], a
	ld de, W5_EvoBGMap
	ld b, 0 ; the VRAM bank
.bank\@
	ld hl, vBGMap0
.pair\@
	di
	ld a, b
	ldh [rVBK], a
.wait\@
	ldh a, [rSTAT]
	and STAT_BUSY
	jr nz, .wait\@
REPT 2
IF \1
	ld a, [hli]
	ld [de], a
ELSE
	ld a, [de]
	ld [hli], a
ENDC
	inc de
ENDR
	xor a
	ldh [rVBK], a
	ei
	ld a, l
	cp LOW(EVO_BGMAP_END)
	jr nz, .pair\@
	ld a, h
	cp HIGH(EVO_BGMAP_END)
	jr nz, .pair\@
	inc b
	bit 1, b
	jr z, .bank\@
	xor a
	ldh [rWBK], a
	ret
ENDM

Evolution_SaveBGMap:
	evo_copy_bgmap 1

Evolution_RestoreBGMap:
	evo_copy_bgmap 0

EvolutionSetWholeScreenPalette:
	ld b, SET_PAL_POKEMON_WHOLE_SCREEN
	jp RunPaletteCommand

Evolution_LoadPic:
	ld a, [wCurPartySpeciesHi] ; GX 11.4 (d): the caller sets the species word (wCurSpecies / wCurPartySpecies + Hi)
	ld [wCurSpeciesHi], a ; (GetMonHeader consumes it)
	call GetMonHeader
	hlcoord 7, 2
	jp LoadFlippedFrontSpriteByMonIndex

Evolution_BackAndForthAnim:
; show the mon change back and forth between the new and old species b times
	call Evolution_Swap
	call Evolution_Swap
	dec b
	jr nz, Evolution_BackAndForthAnim
	ret

; The two silhouettes are two whole-screen tile maps ($9C00: the old, $9800: the new, see
; Evolution_PrepareSwap) and the window shows one of them: a swap is one write to LCDC, made
; by the VBlank hook (the code runs after the VBlank is over: a write from here would tear
; the frame), so no frame ever shows a mix of both. The original swap rewrote the tile map,
; which the window redraws a third of the screen a frame. Then 3 frames.
Evolution_Swap:
	push bc
	ld a, 2
	ldh [rWBK], a
	ld a, 1
	ld [W2_FlipWindowMap], a
	xor a
	ldh [rWBK], a
	ld c, 3
.wait
	call NightFrame
	dec c
	jr nz, .wait
	pop bc
	ret

; the window shows the old picture's map again ($9C00, the one the game draws the screen to)
Evolution_ShowOldMap:
	ldh a, [rLCDC]
	or LCDC_WIN_9C00
	ldh [rLCDC], a
	ret

; $9800 gets the screen with the new picture, to be swapped to ($9C00 keeps the old one, which
; is on screen): the game draws wTileMap to hAutoBGTransferDest, so the destination is moved
; and wTileMap changed to the new tile ids for a few frames, then both are put back. The
; transfer is off while either changes, so $9C00 never gets the new ids. 9 frames.
Evolution_PrepareSwap:
	xor a
	ldh [hAutoBGTransferEnabled], a
	ld a, HIGH(vBGMap0)
	ldh [hAutoBGTransferDest + 1], a
	ld a, $31
	ld [wEvoMonTileOffset], a
	call Evolution_ChangeMonPic ; 3 frames
	ld c, 3
	call NightWait ; the palettes of the map are rewritten, a third a frame
	xor a
	ldh [hAutoBGTransferEnabled], a
	ld a, HIGH(vBGMap1)
	ldh [hAutoBGTransferDest + 1], a
	ld a, -$31
	ld [wEvoMonTileOffset], a
	jp Evolution_ChangeMonPic ; 3 frames

Evolution_ChangeMonPic:
	push bc
	xor a
	ldh [hAutoBGTransferEnabled], a
	hlcoord 7, 2
	lb bc, 7, 7
	ld de, SCREEN_WIDTH - 7
.loop
	push bc
.innerLoop
	ld a, [wEvoMonTileOffset]
	add [hl]
	ld [hli], a
	dec c
	jr nz, .innerLoop
	pop bc
	add hl, de
	dec b
	jr nz, .loop
	ld a, 1
	ldh [hAutoBGTransferEnabled], a
	ld c, 3
.wait
	call NightFrame
	dec c
	jr nz, .wait
	pop bc
	ret

Evolution_CheckForCancel:
	call NightFrame
	push bc
	call JoypadLowSensitivity
	ldh a, [hJoy5]
	pop bc
	and PAD_B
	jr nz, .pressedB
.notAllowedToCancel
	dec c
	jr nz, Evolution_CheckForCancel
	and a
	ret
.pressedB
	ld a, [wForceEvolution]
	and a
	jr nz, .notAllowedToCancel
	scf
	ret

; ---------------------------------------------------------------- B8.7: the night screen
; As in the Gen 3 games: the background turns night blue and the Pokémon a white
; silhouette while sparkles spiral into it, the silhouettes alternate faster and faster,
; a white flash hides the swap, then the new species fades in with its real colors. The
; palettes and the sparkles are shared with the hatching scene (engine/gfx/night_screen.asm).
DEF EVO_FIRST_WAIT EQU 14 ; frames before the first back and forth; 2 less each time
DEF EVO_CENTER_X EQU 88 ; of the picture (tile 10.5, 5.5), as an OAM position of an 8x8 sprite
DEF EVO_CENTER_Y EQU 56
DEF EVO_WHITE_STEPS EQU 3
DEF EVO_PREPARE_FRAMES EQU 9 ; Evolution_PrepareSwap
DEF EVO_SILHOUETTE_FRAMES EQU 21 ; of NightFall spent in Evolution_OldSilhouette

; The old species turns white (its colours 1-3), and with the whole screen white the picture
; becomes its solid silhouette; then the sky darkens round it and the sparkles come in.
; 80 frames, as the pause it replaces.
Evolution_NightFall:
	call NightLoadSparkles
	call NightStopSparkles
	ld c, 12
	call DelayFrames ; the Pokémon as it is
	ld hl, NightWhitePalette
	lb bc, EVO_WHITE_STEPS, NIGHT_FADE_FRAMES
	call NightFade
	ld hl, NightWhitePalette
	call NightSetColors
	xor a
	lb bc, EVO_CENTER_X, EVO_CENTER_Y
	call NightStartSparkles ; (they come in on the white, while the picture is swapped: it can not be seen, white on white)
	call Evolution_OldSilhouette
	call Evolution_PrepareSwap
	ld hl, NightPalette
	lb bc, NIGHT_FADE_STEPS, NIGHT_FADE_FRAMES
	call NightFade
	ld hl, NightPalette
	call NightSetColors
	ld c, 80 - 12 - EVO_WHITE_STEPS * NIGHT_FADE_FRAMES - EVO_SILHOUETTE_FRAMES - EVO_PREPARE_FRAMES - NIGHT_FADE_STEPS * NIGHT_FADE_FRAMES
	jp NightWait

; the flash, the new pic under it, the sparkles bursting out, the real colors
Evolution_Reveal:
	ld a, SFX_STOP_ALL_MUSIC
	call PlaySound
	call Evolution_ShowOldMap ; (the picture the window shows is drawn to this one)
	call NightFlash
	ld a, 1
	lb bc, EVO_CENTER_X, EVO_CENTER_Y
	call NightStartSparkles
	ld a, [wEvoNewSpecies]
	ld [wCurPartySpecies], a
	ld [wCurSpecies], a ; species-lo ok (Evolution_LoadPic sets wCurSpeciesHi from wCurPartySpeciesHi)
	ld a, [wEvoNewSpeciesHi]
	ld [wCurPartySpeciesHi], a
	call Evolution_LoadPic ; the real picture of the new species, under the white
	ld a, [wEvoNewSpeciesHi]
	ld [wWholeScreenPaletteMonSpeciesHi], a
	ld a, [wEvoNewSpecies]
	call NightSetSpeciesPalette
	call NightFadeIn
	ld c, 8
	jp NightWait


; ---------------------------------------------------------------- B8.7: solid silhouettes
; Colour 0 of a picture is its background and also its light inside (belly, eyes,
; highlights), so under the night palette those would show blue. The silhouette is the
; picture with the pixels it does not touch from outside filled: a flood fill of the 56 x 56
; picture from a ring round it, then every pixel that is not outside is colour 3. It works
; on the 2bpp tile data that the picture was just decompressed to (sSpriteBuffer1-2: what
; the game copied to VRAM, which can not be read outside VBlank), in a map of bytes in
; WRAM bank 4: 0 = free, 1 = ink or wall, 2 = outside. The fill takes spans; the seeds
; are kept in a software stack in bank 4 (W4_SilhouetteSeeds), not on the CPU stack: an
; interrupt runs its handler on WRAM bank 1 with the SP it finds, so a deep SP would let
; its frames overwrite bank-1 data below the stack (the box). The stack holds 127 seeds
; (111 at most for the pictures of the game); a seed that finds it full is dropped, and once
; it is empty the map is scanned for free cells next to outside ones, seeded again.
DEF SIL_W EQU 58

; hl = a cell: on the seed stack (e = its size), or W4_SilhouetteLost set if it is full.
; Keeps d, hl. Clobbers a, bc.
MACRO push_seed
	ld b, HIGH(W4_SilhouetteSeeds)
	ld c, e
	ld a, l
	ld [bc], a
	inc c
	ld a, h
	ld [bc], a
	inc c
	jr z, .full\@
	ld e, c
	jr .pushed\@
.full\@
	ld [W4_SilhouetteLost], a ; (h: not 0)
.pushed\@
ENDM

; The picture in sSpriteBuffer1-2 becomes its silhouette. Clobbers everything.
Evolution_Silhouette:
	ld a, RAMG_SRAM_ENABLE
	ld [rRAMG], a
	xor a
	ld [rRAMB], a
	ld a, 4
	ldh [rWBK], a
	ld hl, W4_SilhouetteMap - SIL_W
	ld bc, SIL_W
	ld a, 1
	call FillMemory ; walls above the map
	ld hl, W4_SilhouetteMap
	ld bc, SIL_W * SIL_W
	xor a
	call FillMemory ; free cells: the picture and its ring
	ld hl, W4_SilhouetteMap + SIL_W * SIL_W
	ld bc, SIL_W
	ld a, 1
	call FillMemory ; walls below
; the ink: tile column c of the buffer is on screen column 6 - c (the pictures are flipped)
	ld hl, W4_SilhouetteMap + SIL_W + 1
	ld de, sSpriteBuffer1 + 42 * TILE_SIZE
	ld b, 56
.inkRow
	push de
	ld c, 7
.inkTile
	push bc
	ld a, [de]
	ld b, a
	inc de
	ld a, [de]
	or b ; the 8 pixels of the row, 1 = not colour 0
	scf
	rla ; carry = the first pixel, a bit set below the last one to stop on
.inkPixel
	jr nc, .free
	ld [hl], 1
.free
	inc hl
	add a
	jr nz, .inkPixel
	pop bc
	call .previousTile
	dec c
	jr nz, .inkTile
	pop de
	inc de
	inc de
	inc hl
	inc hl ; the ring: the end of this row, the start of the next
	dec b
	jr nz, .inkRow
; the fill, from the corner of the ring; e = the size of the seed stack, in bytes
	xor a
	ld [W4_SilhouetteLost], a
	ld e, a
	ld hl, W4_SilhouetteMap
.seed
	ld a, [hl]
	and a
	jr nz, .nextSeed ; a wall, or done already
.left
	dec hl
	ld a, [hl]
	and a
	jr z, .left
	inc hl ; the start of the span
	ld d, 0 ; bit 0: the cell above the last one was free (and has a seed), bit 1: below
.span
	ld [hl], 2
	ld bc, -SIL_W
	add hl, bc
	ld a, [hl]
	and a
	jr nz, .aboveBlocked
	bit 0, d
	jr nz, .belowStart
	set 0, d
	push_seed
	jr .belowStart
.aboveBlocked
	res 0, d
.belowStart
	ld bc, SIL_W * 2
	add hl, bc
	ld a, [hl]
	and a
	jr nz, .belowBlocked
	bit 1, d
	jr nz, .nextCell
	set 1, d
	push_seed
	jr .nextCell
.belowBlocked
	res 1, d
.nextCell
	ld bc, -SIL_W + 1
	add hl, bc
	ld a, [hl]
	and a
	jr z, .span
.nextSeed
	ld a, e
	and a
	jr z, .rescan
	dec e
	ld b, HIGH(W4_SilhouetteSeeds)
	ld c, e
	ld a, [bc]
	ld h, a
	dec c
	ld a, [bc]
	ld l, a
	ld e, c
	jr .seed
; the stack is empty: done, unless a seed was dropped. Then every free cell next to an
; outside one (its 4 neighbours OR-ed: bit 1 is only set by a 2) is a seed again.
.rescan
	ld hl, W4_SilhouetteLost
	ld a, [hl]
	and a
	jr z, .filled
	ld [hl], 0
	ld hl, W4_SilhouetteMap
.scan
	ld a, [hl]
	and a
	jr nz, .scanNext
	dec hl
	ld a, [hli]
	inc hl
	or [hl]
	dec hl
	ld bc, -SIL_W
	add hl, bc
	or [hl]
	ld bc, SIL_W * 2
	add hl, bc
	or [hl]
	ld bc, -SIL_W
	add hl, bc
	bit 1, a
	jr z, .scanNext
	push_seed
.scanNext
	inc hl
	ld a, l
	cp LOW(W4_SilhouetteMap + SIL_W * SIL_W)
	jr nz, .scan
	ld a, h
	cp HIGH(W4_SilhouetteMap + SIL_W * SIL_W)
	jr nz, .scan
	jr .nextSeed
.filled
; the silhouette: colour 3 for everything that is not outside, colour 0 outside
	ld hl, W4_SilhouetteMap + SIL_W + 1
	ld de, sSpriteBuffer1 + 42 * TILE_SIZE
	ld b, 56
.outRow
	push de
	ld c, 7
.outTile
	push bc
	ld c, 8
.outPixel
	ld a, [hli]
	cp 2
	rl b ; carry (the cell is 0 or 1) = inside
	dec c
	jr nz, .outPixel
	ld a, b
	ld [de], a
	inc de
	ld [de], a
	pop bc
	call .previousTile
	dec c
	jr nz, .outTile
	pop de
	inc de
	inc de
	inc hl
	inc hl
	dec b
	jr nz, .outRow
	xor a
	ldh [rWBK], a
	ret

; de = the second byte of a row of a tile: the same row of the previous tile column of
; the buffer (the next one to the right on screen)
.previousTile
	ld a, e
	sub 7 * TILE_SIZE + 1
	ld e, a
	ld a, d
	sbc 0
	ld d, a
	ret

; The picture on screen (the old species', real in sSpriteBuffer1-2) becomes its silhouette
; in VRAM, 8 tiles a frame, the sparkles still moving.
Evolution_OldSilhouette:
	call Evolution_Silhouette
	ld de, sSpriteBuffer1
	ld hl, vFrontPic
	ld a, PIC_SIZE / 8
.chunk
	push af
	push de
	push hl
	call NightMoveSparkles
	ld bc, 8
	call CopyVideoData
	pop hl
	pop de
	ld bc, 8 * TILE_SIZE
	add hl, bc
	ld a, e
	add 8 * TILE_SIZE & $ff
	ld e, a
	ld a, d
	adc 8 * TILE_SIZE >> 8
	ld d, a
	pop af
	dec a
	jr nz, .chunk
	call NightMoveSparkles
	ld bc, PIC_SIZE % 8
	jp CopyVideoData
