; Hatching (Batch 6, B6.7). See docs/breeding.md#hatching.
;
; An egg is a party mon whose entry in wPartySpecies is EGG and whose happiness byte is
; the cycles left (B6.4). Every 256 steps (HappinessStep, at wHappinessStepCount ==
; EGG_CYCLE_STEP) EggStep takes one cycle off each egg of the party; HappinessStep returns
; carry when one is at 0 and ApplyOutOfBattlePoisonDamage starts the scene as a text
; predef (HatchEggsText), so the map is put back by the normal end of a text box.

DEF HATCH_PIC_X EQU 7 ; the 6x6 egg picture: tile column and row
DEF HATCH_BOX_ROW EQU 12 ; the text box: rows 12-17 of the tile map
DEF HATCH_PIC_Y EQU 6 ; rows 6-11: the egg stays inside one third of the BG copy (rows 6-11), so a pose never tears
DEF HATCH_MON_X EQU 7 ; the 7x7 box of the hatchling
DEF HATCH_MON_Y EQU 5 ; rows 5-11, the same middle as the egg, above the text box
DEF HATCH_ROUNDS EQU 8 ; each round wobbles the egg a few times, then (every other round) cracks it
DEF HATCH_MAX_WOBBLES EQU 4
DEF HATCH_CRACKS EQU 4
DEF HATCH_FRAGMENTS EQU 8
DEF HATCH_FRAGMENT_PHASES EQU 3
DEF HATCH_PHASE_FRAMES EQU 16
DEF HATCH_SPARKLES_AT EQU 2 ; the crack from which sparkles gather into the egg
DEF HATCH_CENTER_X EQU 86 ; between the egg and the hatchling (screen 82, 70), as an OAM position of an 8x8 sprite
DEF HATCH_CENTER_Y EQU 82

; Sprite tiles (gfx/hatch/egg_shell.png), at the start of the sprite tiles
DEF HATCH_TILE_CRACK_A EQU 0
DEF HATCH_TILE_CRACK_B EQU 1
DEF HATCH_TILE_SHARD EQU 2
DEF HATCH_TILE_SHARD_SMALL EQU 3

; ---------------------------------------------------------------- the egg cycle

; One egg cycle (256 steps): takes 1 off the hatch counter of every egg of the party.
; Carry if an egg is at 0 (it hatches now; an egg already at 0, which nothing but a damaged
; save can leave, hatches too). Called with farjp from HappinessStep: only the flags matter.
EggStep::
	ld a, [wPartyCount]
	and a ; no carry
	ret z
	ld c, a
	ld b, 0 ; 1 once an egg is due
	ld hl, wPartySpecies ; species-lo ok (EGG test of the list)
	ld de, wPartyMon1Happiness
.loop
	ld a, [hli]
	cp EGG
	jr nz, .next
	ld a, [de]
	and a
	jr z, .due
	dec a
	ld [de], a
	jr nz, .next
.due
	ld b, 1
.next
	push hl
	ld hl, PARTYMON_STRUCT_LENGTH
	add hl, de
	ld d, h
	ld e, l
	pop hl
	dec c
	jr nz, .loop
	ld a, b
	rra ; carry = b
	ret

; a = index of the first party egg whose counter is 0, no carry; carry if there is none
FindDueEgg:
	ld a, [wPartyCount]
	ld b, a
	ld c, 0
	ld hl, wPartyMon1Happiness
	ld de, PARTYMON_STRUCT_LENGTH
.loop
	ld a, c
	call IsPartyMonEgg
	jr nz, .next
	ld a, [hl]
	and a
	jr z, .found
.next
	add hl, de
	inc c
	dec b
	jr nz, .loop
	scf
	ret
.found
	ld a, c
	and a
	ret

; ---------------------------------------------------------------- the scene

; Every egg that is due hatches, one scene each. Called with callfar from HatchEggsText
; (engine/events/poison.asm), inside the text box of the predef: the screen is the window.
HatchEggs::
	call SaveScreenTilesToBuffer2
	ldh a, [hTileAnimations] ; the flower and water animations write into the tiles of the pictures
	push af
	ld a, [wWalkBikeSurfState] ; (LoadPlayerSpriteGraphics, run by the naming screen and by the end
	ld b, a                    ; of the scene, walks the player again while hTileAnimations is 0)
	ld a, [wWalkBikeSurfStateCopy]
	ld c, a
	push bc
	xor a
	ldh [hTileAnimations], a
.next
	call FindDueEgg
	jr c, .done
	ld [wWhichPokemon], a
	call HatchOne
	jr .next
.done
	xor a
	ld [wWholeScreenPaletteMonSpeciesHi], a ; (GX 11.4 g: 0 at rest, the Hall of Fame sets its own)
	call GBPalWhiteOutWithDelay3
	pop bc ; the walk / bike / surf state and the tile animations, back before the sprite reload that reads them
	pop af
	ldh [hTileAnimations], a ; (the screen is white: the animation cannot be seen before the tiles are reloaded)
	ld a, b
	ld [wWalkBikeSurfState], a
	ld a, c
	ld [wWalkBikeSurfStateCopy], a
	call RestoreScreenTilesAndReloadTilePatterns ; (sprites on again, the default colors)
	call UpdateSprites ; the map is in wTileMap again: the player and the NPCs get their images back at once
	call ReloadTilesetTilePatterns ; the pictures were in the tileset's tiles
	call PlayDefaultMusic ; (the surf or bike theme if the player is on one)
	jp Delay3

; The egg in party slot [wWhichPokemon] becomes the mon, then the scene.
HatchOne:
	ld a, [wWhichPokemon]
	push af ; (kept here: the naming screen may use wWhichPokemon)
	call HatchMakeMon
	xor a
	ld [wUpdateSpritesEnabled], a ; the map's sprites are hidden (PrepareOAMData)
	call GBPalWhiteOutWithDelay3
	call ClearScreen
	ld a, SFX_STOP_ALL_MUSIC
	call PlaySound
	ld c, 0
	ld a, MUSIC_SAFARI_ZONE ; the evolution theme of this game
	call PlayMusic
	ld de, HatchEggTiles
	ld hl, vFrontPic
	lb bc, BANK(HatchEggTiles), HATCH_EGG_TILES
	call CopyVideoData
	ld de, HatchShellTiles
	ld hl, vSprites
	lb bc, BANK(HatchShellTiles), 4
	call CopyVideoData
	call NightLoadSparkles ; (the 3 tiles after the shell's)
	call NightStopSparkles
	ld a, EGG
	call HatchSetColors
	ld b, 0
	xor a
	call HatchShowFrame
	call Delay3
	call GBPalNormal
	ld hl, HatchHeinText
	call PrintText
	call HatchWobble
	call HatchReveal
	; "Bravo! NAME vient d'éclore!", then the nickname question
	ld hl, HatchedText
	call PrintText
	pop af
	push af
	ld [wWhichPokemon], a
	ld hl, wPartyMonNicks
	call SkipFixedLengthTextEntries
	predef AskName ; hl = the nickname slot; [wCurPartySpecies] = the species
	pop af
	ld [wWhichPokemon], a
	ld a, [wCurPartySpeciesHi]
	ld [wWholeScreenPaletteMonSpeciesHi], a
	ld a, [wCurPartySpecies]
	call HatchSetColors ; (the naming screen had its own colors)
	ret

; The egg wobbles in rounds of more and more wobbles, and every other round a crack
; appears on its shell (Crystal's EggHatch_AnimationSequence).
HatchWobble:
	ld c, 40
	call NightWait
	ld d, 1 ; the round
	ld e, 0 ; the cracks shown
.round
	ld a, d
	cp HATCH_MAX_WOBBLES + 1
	jr c, .count
	ld a, HATCH_MAX_WOBBLES
.count
	ld b, a
.wobble
	push de
	push bc
	ld b, e
	ld a, 1
	call HatchShowFrame
	ld c, 2
	call NightWait
	ld a, 2
	call HatchShowFrame
	ld c, 2
	call NightWait
	pop bc
	pop de
	dec b
	jr nz, .wobble
	push de
	ld b, e
	xor a
	call HatchShowFrame
	ld c, 12
	call NightWait
	pop de
	ld a, d
	and 1
	jr nz, .noCrack
	inc e
	ld a, SFX_EGG_CRACK
	call PlaySound
	ld a, e
	cp HATCH_SPARKLES_AT
	jr nz, .noSparkles
	xor a ; the energy gathers into the egg from the second crack on
	lb bc, HATCH_CENTER_X, HATCH_CENTER_Y
	call NightStartSparkles
.noSparkles
	push de
	ld b, e
	xor a
	call HatchShowFrame
	ld c, 10
	call NightWait
	pop de
.noCrack
	inc d
	ld a, d
	cp HATCH_ROUNDS + 1
	jr c, .round
	ret

; a = frame (0 the egg in the middle, 1 to the left, 2 to the right), b = cracks shown:
; the picture's tile map and the crack sprites (OAM entries 0-3). Clobbers everything.
HatchShowFrame:
	push af
	push bc
	ld c, a
	ld hl, HatchEggFrames
	ld de, 6 * 6
	inc c
.skip
	dec c
	jr z, .found
	add hl, de
	jr .skip
.found
	ld d, h
	ld e, l
	hlcoord HATCH_PIC_X, HATCH_PIC_Y
	ld b, 6
.row
	push hl
	ld c, 6
.col
	ld a, [de]
	inc de
	ld [hli], a
	dec c
	jr nz, .col
	pop hl
	push de
	ld de, SCREEN_WIDTH
	add hl, de
	pop de
	dec b
	jr nz, .row
	pop bc
	pop af
	; the shift of the sprites follows the picture
	ld c, 0
	and a
	jr z, .shifted
	ld c, -3
	dec a
	jr z, .shifted
	ld c, 3
.shifted
	ld hl, wShadowOAM
	ld de, HatchCrackData
	ld a, b
.crack
	and a
	jr z, .hide
	dec a
	push af
	ld a, 16 + HATCH_PIC_Y * 8 + 21 ; y of the equator
	ld [hli], a
	ld a, [de]
	inc de
	add 8 ; (OAM x)
	add c
	ld [hli], a
	ld a, [de]
	inc de
	ld [hli], a
	xor a
	ld [hli], a
	pop af
	jr .next
.hide
	xor a
	ld [hli], a
	inc hl
	inc hl
	inc hl
	inc de
	inc de
.next
	ld b, a
	ld a, l
	cp LOW(wShadowOAM) + HATCH_CRACKS * 4
	ld a, b
	jr nz, .crack
	ret

HatchCrackData: ; x of the 8x8 piece, tile: from the middle of the egg outwards
	db 74, HATCH_TILE_CRACK_B
	db 82, HATCH_TILE_CRACK_A
	db 66, HATCH_TILE_CRACK_A
	db 90, HATCH_TILE_CRACK_B

; The egg breaks: a white flash, the hatchling's picture under it fading in from white
; (its real colors, a shiny one's shiny colors) as sparkles burst out, then the shell
; flies off and the species' cry.
HatchReveal:
	ld a, SFX_STOP_ALL_MUSIC
	call PlaySound
	ld a, SFX_EGG_HATCH
	call PlaySound
	ld a, 2
	ldh [rWBK], a
	ld hl, W2_TilesetPaletteMap + HATCH_BOX_ROW * SCREEN_WIDTH
	ld bc, (SCREEN_HEIGHT - HATCH_BOX_ROW) * SCREEN_WIDTH
	xor a ; the text box flashes with the rest
	call FillMemory
	ld a, 3
	ld [W2_StaticPaletteMapChanged], a
	xor a
	ldh [rWBK], a
	call NightFlash
	call HatchHideCracks
	ld a, 1
	lb bc, HATCH_CENTER_X, HATCH_CENTER_Y
	call NightStartSparkles
	ld c, 4
	call NightWait
	hlcoord 0, 0
	lb bc, SCREEN_HEIGHT, SCREEN_WIDTH ; (the egg, and "Hein?" with its box)
	call ClearScreenArea
	call CurPartyToCurSpecies ; GX 11.4: the species word
	call GetMonHeader
	hlcoord HATCH_MON_X, HATCH_MON_Y
	call LoadFrontSpriteByMonIndex
	ld a, [wCurPartySpeciesHi]
	ld [wWholeScreenPaletteMonSpeciesHi], a ; (the colors of a species of 256 and above: 11.4 g)
	ld a, [wCurPartySpecies]
	call HatchSetColors
	call NightFadeIn
	call HatchFragments
	call NightStopSparkles
	call WaitForSoundToFinish
	call PlayCurPartyCry
	jp WaitForSoundToFinish

HatchHideCracks:
	ld hl, wShadowOAM
	ld b, HATCH_CRACKS
	xor a
.loop
	ld [hli], a
	inc hl
	inc hl
	inc hl
	dec b
	jr nz, .loop
	ret

; The shell flies off in 8 pieces (OAM entries 0-7), by phases of the table, the fall
; getting faster.
HatchFragments:
	ld hl, wShadowOAM
	ld de, HatchFragmentStart
	ld b, HATCH_FRAGMENTS
.init
rept 4
	ld a, [de]
	inc de
	ld [hli], a
endr
	dec b
	jr nz, .init
	ld de, HatchFragmentSpeed
	ld a, HATCH_FRAGMENT_PHASES
.phase
	push af
	ld c, HATCH_PHASE_FRAMES
.frame
	push bc
	push de
	ld hl, wShadowOAM
	ld b, HATCH_FRAGMENTS
.sprite
	ld a, [de] ; dy
	inc de
	add [hl]
	ld [hli], a
	ld a, [de] ; dx
	inc de
	add [hl]
	ld [hli], a
	inc hl
	inc hl
	dec b
	jr nz, .sprite
	call NightFrame
	pop de
	pop bc
	dec c
	jr nz, .frame
	ld hl, HATCH_FRAGMENTS * 2
	add hl, de
	ld d, h
	ld e, l
	pop af
	dec a
	jr nz, .phase
	ld b, HATCH_FRAGMENTS
	ld hl, wShadowOAM
	xor a
.hide
	ld [hli], a
	inc hl
	inc hl
	inc hl
	dec b
	jr nz, .hide
	ret

MACRO shell_piece ; y, x on the screen, tile, attributes
	db \1 + 16, \2 + 8, \3, \4
ENDM

HatchFragmentStart:
	shell_piece HATCH_PIC_Y * 8 + 16, 70, HATCH_TILE_SHARD, 0
	shell_piece HATCH_PIC_Y * 8 + 22, 68, HATCH_TILE_SHARD_SMALL, 0
	shell_piece HATCH_PIC_Y * 8 + 30, 70, HATCH_TILE_SHARD_SMALL, OAM_YFLIP
	shell_piece HATCH_PIC_Y * 8 + 16, 90, HATCH_TILE_SHARD, OAM_XFLIP
	shell_piece HATCH_PIC_Y * 8 + 22, 92, HATCH_TILE_SHARD_SMALL, OAM_XFLIP
	shell_piece HATCH_PIC_Y * 8 + 30, 90, HATCH_TILE_SHARD_SMALL, OAM_XFLIP | OAM_YFLIP
	shell_piece HATCH_PIC_Y * 8 + 10, 76, HATCH_TILE_SHARD, OAM_YFLIP
	shell_piece HATCH_PIC_Y * 8 + 10, 86, HATCH_TILE_SHARD, OAM_XFLIP | OAM_YFLIP

; (dy, dx) per frame of each piece, in 3 phases of 16 frames: up, then the fall speeds up
HatchFragmentSpeed:
	; phase 1
	db -3, -2,  -1, -3,   1, -2,  -3,  2,  -1,  3,   1,  2,  -4, -1,  -4,  1
	; phase 2
	db -1, -2,   1, -3,   3, -2,  -1,  2,   1,  3,   3,  2,  -2, -1,  -2,  1
	; phase 3
	db  1, -2,   3, -3,   5, -2,   1,  2,   3,  3,   5,  2,   0, -1,   0,  1

; The colors of the scene: a = EGG or the species (of party mon [wWhichPokemon]). The
; whole-screen palette, the shell's sprite palette (object palette 0), the sparkles' (1),
; and a shiny hatchling's own colors. The egg's are on the night screen: its background is
; night blue, and the text box (rows 12-17) has the night palette in slot 1.
HatchSetColors:
	ld [wWholeScreenPaletteMonSpecies], a ; species-lo ok (wWholeScreenPaletteMonSpeciesHi is set by the callers)
	ld c, 0
	ld b, SET_PAL_POKEMON_WHOLE_SCREEN
	call RunPaletteCommand
	ld a, 2
	ldh [rWBK], a
	ld d, PAL_EGG ; the pieces of the shell: object palette 0
	ld e, 0
	farcall LoadSGBPalette_Sprite
	ld a, 1
	ld [W2_ForceOBPUpdate], a
	xor a
	ldh [rWBK], a
	call NightLoadSparklePalette
	ld a, [wWholeScreenPaletteMonSpecies] ; species-lo ok (idem)
	cp EGG
	jr z, .night
	callfar ApplyHatchShinyColors
	ret
.night
	ld hl, NightPalette ; the background
	ld de, W2_BgPaletteData
	ld c, 2
	call NightCopyColors
	ld hl, NightPalette ; the text box
	ld de, W2_BgPaletteData + 8
	call NightCopyPalette
	ld a, 2
	ldh [rWBK], a
	ld hl, W2_TilesetPaletteMap + HATCH_BOX_ROW * SCREEN_WIDTH
	ld bc, (SCREEN_HEIGHT - HATCH_BOX_ROW) * SCREEN_WIDTH
	ld a, 1
	call FillMemory
	ld a, 3
	ld [W2_StaticPaletteMapChanged], a
	xor a
	ldh [rWBK], a
	ret

; ---------------------------------------------------------------- the data

; Party mon [wWhichPokemon] stops being an egg: the species of the list from the struct,
; Pokédex seen and owned, the stats again from the DVs the egg carries (a hatched egg's
; DVs are its own), full HP, no status, happiness 120. The OT and the moves are kept; the
; name is asked for afterwards. Sets [wCurPartySpecies] and [wCurSpecies].
HatchMakeMon:
	ld a, [wWhichPokemon]
	ld hl, wPartyMon1
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	push hl ; the struct
	call GetStructSpecies16 ; GX 11.4: de = the species word, struct bytes 0 and 26
	call SetCurPartySpecies
	call CurPartyToNamedObject ; (the name and the Pokédex number, below: one byte pair)
	ld a, [wWhichPokemon]
	ld e, a
	ld d, 0
	ld hl, wPartySpecies ; species-lo ok (the list entry (the struct holds the high byte))
	add hl, de
	ld a, [wCurPartySpecies] ; species-lo ok (the list's low byte (the struct holds the high one))
	ld [hl], a
	predef IndexToPokedex ; the number, a word
	ld b, FLAG_SET
	ld hl, wPokedexOwned
	call DexFlagActionNum
	ld hl, wPokedexSeen
	call DexFlagActionNum
	xor a
	ld [wPokedexNumHi], a ; (11.4 e: the number's high byte)
	call CurPartyToCurSpecies
	call GetMonHeader
	pop hl
	push hl
	ld de, MON_LEVEL
	add hl, de
	ld a, [hl]
	ld [wCurEnemyLevel], a
	pop hl
	push hl
	ld de, MON_STATUS
	add hl, de
	xor a
	ld [hl], a
	pop hl
	push hl
	ld de, MON_MAXHP
	add hl, de
	ld d, h
	ld e, l
	pop hl
	push hl
	ld bc, MON_EVS - 1
	add hl, bc
	ld b, TRUE ; (the egg has no EVs, and keeps its nature)
	call CalcStats
	pop hl
	push hl
	ld de, MON_MAXHP
	add hl, de
	ld a, [hli]
	ld b, a
	ld c, [hl]
	pop hl
	push hl
	ld de, MON_HP
	add hl, de
	ld a, b
	ld [hli], a
	ld [hl], c
	pop hl
	ld de, MON_HAPPINESS
	add hl, de
	ld [hl], EGG_HATCH_HAPPINESS
	call CurPartyToNamedObject ; (IndexToPokedex wrote the Pokédex number over wNamedObjectIndex)
	call GetMonName ; (the default nickname, in wNameBuffer)
	ret

HatchEggTiles:
	INCBIN "gfx/hatch/egg_wobble.2bpp"

HatchShellTiles:
	INCBIN "gfx/hatch/egg_shell.2bpp"

INCLUDE "data/pokemon/egg_frames.asm"

; ---------------------------------------------------------------- texts

HatchHeinText:
	text "Hein? L'OEUF"
	line "se met à bouger!"
	done

HatchedText:
	text "Bravo! @"
	text_ram wNameBuffer
	text_start
	line "vient d'éclore!"
	prompt
