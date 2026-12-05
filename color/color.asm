; Extending bank 1C, same bank as engine/palettes.asm (for "SetPal" functions)
SECTION "bank1C_extension", ROMX

; Set all palettes to black at beginning of battle
SetPal_BattleBlack:
	ld a, $02
	ldh [rWBK], a

	ld d, PAL_BLACK
	ld e, 7
.palLoop ; Set all bg and sprite palettes to SGB Palette $1e
	push de
	farcall LoadSGBPalette
	pop de
	push de
	farcall LoadSGBPalette_Sprite
	pop de
	dec e
	ld a, e
	inc a
	jr nz, .palLoop

	ld a, 1
	ld [W2_ForceBGPUpdate], a
	ld [W2_ForceOBPUpdate], a

	xor a
	ldh [rWBK], a
	ret


; This is almost identical to SetPal_Battle, but it's specifically called after the player
; and enemy scroll in, not at other times. The only difference is the timing of when it
; requests a palette update.
SetPal_BattleAfterBlack:
	call SetPal_Battle_Common

	; Wait 3 frames (if LCD is on) to allow tilemap updates to apply. Prevents garbage
	; from appearing on player/enemy silhouettes.
	ldh a, [rLCDC]
	and LCDC_ON
	jr z, .doneDelay
	ld c, 3
	call DelayFrames
.doneDelay

	; Update palettes (AFTER frame delay, so the tilemap is updated after player/enemy
	; scroll in)
	ld a, 2
	ldh [rWBK], a
	ld a, 1
	ld [W2_ForceBGPUpdate], a
	ld [W2_ForceOBPUpdate], a
	ldh [rWBK], a
	ret

; Set proper palettes for pokemon/trainers. Called a lot during battle, like when the
; active pokemon changes.
SetPal_Battle:
	call SetPal_Battle_Common

	; Update palettes (BEFORE frame delay, so lifebars get updated snappily)
	ld a, 2
	ldh [rWBK], a
	ld a, 1
	ld [W2_ForceBGPUpdate], a
	ld [W2_ForceOBPUpdate], a
	ldh [rWBK], a

	; Wait 3 frames (if LCD is on) to allow tilemap updates to apply. Prevents garbage
	; from appearing after closing pokemon menu.
	ldh a, [rLCDC]
	and LCDC_ON
	jr z, .doneDelay
	ld c, 3
	call DelayFrames
.doneDelay
	ret

SetPal_Battle_Common:
	ld a, [wPlayerBattleStatus3]
	bit TRANSFORMED, a
	jr z, .getBattleMonPal

	; If transformed, don't trust the "DetermineBackSpritePaletteID" function.
	ld a, $02
	ldh [rWBK], a
	ld a, [W2_BattleMonPalette]
	ld b, a
	xor a
	ldh [rWBK], a
	jr .getEnemyMonPal

.getBattleMonPal
	ld a, [wBattleMonSpeciesHi]      ; GX 11.4 c: the species word (the palette routines consume wCurSpeciesHi)
	ld [wCurSpeciesHi], a
	ld a, [wBattleMonSpecies]        ; player Pokemon ID
	call DetermineBackSpritePaletteID
	ld b, a

.getEnemyMonPal
	ld a, [wEnemyMonSpecies2Hi]       ; GX 11.4 c
	ld [wCurSpeciesHi], a
	ld a, [wEnemyMonSpecies2]         ; enemy Pokemon ID (without transform effect?)
	call DeterminePaletteID
	ld c, a

	ld a, $02
	ldh [rWBK], a

	; Save the player mon's palette in case it transforms later
	ld a, b
	ld [W2_BattleMonPalette], a
	ld a, c ; GX 11.3: ApplyBattleMonColors tells species (PAL_MON) from trainers
	ld [W2_EnemyMonPalette], a

	; Player palette
	push bc
	ld d, b
	ld e, 0
	farcall LoadSGBPalette

	; Enemy palette
	pop bc
	ld d, c
	ld e, 1
	farcall LoadSGBPalette

	; Player lifebar
	ld a, [wPlayerHPBarColor]
	add PAL_GREENBAR
	ld d, a
	ld e, 2
	farcall LoadSGBPalette

	; Enemy lifebar
	ld a, [wEnemyHPBarColor]
	add PAL_GREENBAR
	ld d, a
	ld e, 3
	farcall LoadSGBPalette

IF GEN_2_GRAPHICS
	; Player exp bar
	ld d, PAL_EXP
ELSE
	; Black palette
	ld d, PAL_BLACK
ENDC
	ld e, 4
	farcall LoadSGBPalette


	; Now set the tilemap

	; Top half; enemy lifebar
	ld hl, W2_TilesetPaletteMap
	ld a, 3
	ld b, 4
	ld c, 11
	call FillBox

IF GEN_2_GRAPHICS
	; Bottom half; player lifebar
	ld hl, W2_TilesetPaletteMap + 7 * 20 + 9
	ld a, 2
	ld b, 4
	ld c, 11
	call FillBox

	; Player exp bar
	ld hl, W2_TilesetPaletteMap + 9 + 11 * 20
	ld a, 4
	ld b, 1
	ld c, 11
	call FillBox
ENDC

IF !GEN_2_GRAPHICS
	; Bottom half; player lifebar
	ld hl, W2_TilesetPaletteMap + 7 * 20 + 9
	ld a, 2
	ld b, 5
	ld c, 11
	call FillBox
ENDC

	; Player pokemon
	ld hl, W2_TilesetPaletteMap + 4 * 20
	ld a, 0
	ld b, 8
	ld c, 9
	call FillBox

	; Enemy pokemon
	ld hl, W2_TilesetPaletteMap + 11
	ld a, 1
	ld b, 7
	ld c, 9
	call FillBox

	; text box
	ld hl, W2_TilesetPaletteMap + 12 * 20
	ld a, 0
	ld b, 6
	ld c, 20
	call FillBox

	xor a
	ld [W2_TileBasedPalettes], a ; Use a direct color map instead of assigning colors to tiles
	ld a, 3
	ld [W2_StaticPaletteMapChanged], a

	xor a
	ldh [rWBK], a

	farcall ApplyBattleMonColors ; GX: species colors, shiny colors, mega colors

	ld a, SET_PAL_BATTLE
	ld [wDefaultPaletteCommand], a

	ret

; hl: starting address
; a: pal number
; b: number of rows
; c: number of columns
FillBox:
	push af
	ld a, SCREEN_WIDTH
	sub c
	ld e, a
	ld d, 0
	pop af
	push bc
.loop
	ld [hli], a
	dec c
	jr nz, .loop
	add hl, de
	pop bc
	dec b
	push bc
	jr nz, .loop
	pop bc
	ret

; Load town map
SetPal_TownMap:
	ld a, 2
	ldh [rWBK], a

	ld d, PAL_TOWNMAP
	ld e, 0
	farcall LoadSGBPalette

	ld d, PAL_ROUTE
	ld e, 1
	farcall LoadSGBPalette

	ld a, 1
	ld [W2_TileBasedPalettes], a

	ld hl, W2_TilesetPaletteMap
	ld bc, $100
	xor a
	call FillMemory

	; Give tile $65 a different color
	ld hl, W2_TilesetPaletteMap + $65
	ld [hl], 1

	xor a
	ldh [rWBK], a
	ret

; Status screen
SetPal_StatusScreen:
	ld a, [wCurPartySpeciesHi] ; GX 11.4 g: the species word (DeterminePaletteID consumes the argument byte)
	ld [wCurSpeciesHi], a
	and a
	ld a, [wCurPartySpecies]
	jr nz, .pokemon ; 256 and above is a species
	cp EGG + 1 ; (GX: the egg has its own palette) species-lo ok (the high byte is 0 here)
	jr c, .pokemon
	ld a, $1 ; not pokemon
.pokemon
	call DeterminePaletteID
	ld b, a

	ld a, 2
	ldh [rWBK], a

	push bc

	; Load Lifebar palette
	ld a, [wStatusScreenHPBarColor]
	add PAL_GREENBAR
	ld d, a
	ld e, 1
	farcall LoadSGBPalette

IF GEN_2_GRAPHICS
	ld d, PAL_EXP
	ld e, 4
	farcall LoadSGBPalette
ENDC

	; Load pokemon palette
	pop af
	ld d, a
	ld e, 0
	farcall LoadSGBPalette


	; Set palette map
	xor a
	ld [W2_TileBasedPalettes], a
	ld a, 3
	ld [W2_StaticPaletteMapChanged], a

	; Set everything to the lifebar palette
	ld hl, W2_TilesetPaletteMap
	ld bc, 18 * 20
	ld d, 1
.fillLoop
	ld [hl], d
	inc hl
	dec bc
	ld a, b
	or c
	jr nz, .fillLoop

	; Set upper-left to pokemon's palette
	ld hl, W2_TilesetPaletteMap
	ld de, 20 - 8
	ld b, 7
	xor a
.drawRow
	ld c, 8
.palLoop
	ld [hli], a
	dec c
	jr nz, .palLoop
	add hl, de
	dec b
	jr nz, .drawRow

IF GEN_2_GRAPHICS
	; Player exp bar
	ld hl, W2_TilesetPaletteMap + 11 + 5 * SCREEN_WIDTH
	ld b, 8
	ld a, 4
.expLoop
	ld [hli], a
	dec b
	jr nz, .expLoop
ENDC

	xor a
	ldh [rWBK], a
	farcall ApplyStatusScreenColors ; GX: the species' colors, shiny ones
	farjp StatusScreenNatureColorsOn ; GX (B7.5): the labels of the stats a nature changes

; Show pokedex data
SetPal_Pokedex:
	ld a, [wCurPartySpeciesHi] ; GX 11.4 g: the species word
	ld [wCurSpeciesHi], a
	ld a, [wCurPartySpecies]
	call DeterminePaletteID
	ld d, a
	ld e, 0

	ld a, 2
	ldh [rWBK], a

	farcall LoadSGBPalette
	xor a
	ldh [rWBK], a
	ld a, [wCurPartySpecies]
	ld d, a
	ld e, 0 ; palette 0
	ld a, [wCurPartySpeciesHi]
	or_species_hi_into_e
	farcall LoadMonColors ; GX 11.3: the species' colors (the Pokédex shows species: never the shiny ones)
	ld a, 2
	ldh [rWBK], a

IF DEF(_BLUE)
	ld d, PAL_BLUEMON
ELSE
	ld d, PAL_REDMON
ENDC
	ld e, 1
	farcall LoadSGBPalette

	ld bc, 20 * 18
	ld hl, W2_TilesetPaletteMap
	ld d, 1
.palLoop
	ld [hl], d
	inc hl
	dec bc
	ld a, b
	or c
	jr nz, .palLoop

	ld hl, W2_TilesetPaletteMap + 21
	ld de, 20 - 8
	ld b, 7
	xor a
.pokeLoop
	ld c, 8
.pokeInnerLoop
	ld [hli], a
	dec c
	jr nz, .pokeInnerLoop
	add hl, de
	dec b
	jr nz, .pokeLoop

	CALL_INDIRECT ClearSpritePaletteMap

	ld a, 3
	ld [W2_StaticPaletteMapChanged], a
	xor a
	ld [W2_TileBasedPalettes], a

	;xor a
	ldh [rWBK], a
	ret

; Slots
SetPal_Slots:
	ld a, 2
	ldh [rWBK], a

	ld d, PAL_SLOTS1
	ld e, 0
	farcall LoadSGBPalette
	ld d, PAL_SLOTS2
	ld e, 1
	farcall LoadSGBPalette
	ld d, PAL_SLOTS3
	ld e, 2
	farcall LoadSGBPalette
	ld d, PAL_SLOTS4
	ld e, 3
	farcall LoadSGBPalette
	ld d, PAL_PALLET
	ld e, 4
	farcall LoadSGBPalette

	ld hl, SlotPaletteMap
	ld a, BANK(SlotPaletteMap)
	ld de, W2_TilesetPaletteMap
	ld bc, 20 * 18
	call FarCopyData

	ld a, 3
	ld [W2_StaticPaletteMapChanged], a

	xor a
	ld [W2_TileBasedPalettes], a

	; Manage sprites

	CALL_INDIRECT LoadAttackSpritePalettes

	xor a
	ld [W2_UseOBP1], a

	ld hl, SlotSpritePaletteMap
	ld a, BANK(SlotSpritePaletteMap)
	ld de, W2_SpritePaletteMap
	ld bc, $18
	call FarCopyData

	xor a
	ldh [rWBK], a
	
	; Wait 3 frames to allow tilemap updates to apply.
	; Prevents garbage from appearing when the slots machine open.
	jp Delay3

; Titlescreen with cycling pokemon
SetPal_TitleScreen:
	ld a, [wWhichTrade] ; Get the pokemon on the screen
	call DeterminePaletteID
	ld d, a
	ld e, 0

	ld a, 2
	ldh [rWBK], a

	farcall LoadSGBPalette
	xor a
	ldh [rWBK], a
	ld a, [wWhichTrade]
	ld d, a
	ld e, 0 ; palette 0, high byte 0: the title screen cycles through Kanto species
	farcall LoadMonColors ; GX 11.3: the species' colors
	ld a, 2
	ldh [rWBK], a

	ld d, PAL_LOGO2 ; Title logo
	ld e, 1
	farcall LoadSGBPalette

	ld d, PAL_LOGO1
	ld e, 2
	farcall LoadSGBPalette

	ld d, PAL_BLACK
	ld e, 3
	farcall LoadSGBPalette

IF GEN_2_GRAPHICS
	ld d, PAL_HERO
ELSE
	ld d, PAL_REDMON
ENDC
	ld e, 0
	farcall LoadSGBPalette_Sprite

	; Start drawing the palette map

	; Pokemon logo
	ld hl, W2_TilesetPaletteMap
	ld a, 1
	ld b, 8
.logo2Loop
	ld c, 20
.logo2InnerLoop
	ld [hli], a
	dec c
	jr nz, .logo2InnerLoop
	dec b
	jr nz, .logo2Loop

	; "Red/Blue Version"
	ld bc, 20
	ld a, 2
	call FillMemory

	; Set the text at the bottom to grey
	ld hl, W2_TilesetPaletteMap + 17 * 20
	ld bc, 20
	ld a, 3
	call FillMemory

	ld a, 3
	ld [W2_StaticPaletteMapChanged], a
	xor a
	ld [W2_TileBasedPalettes], a

	ld a, 1
	ld [W2_ForceBGPUpdate], a ; Palettes must be redrawn

	;ld a, 1
	ldh [rWBK], a

	; This fixes the text at the bottom being the wrong color for a second or so.
	; It's a real hack, but the game's using two vram maps at once, and the color code
	; will only update one of them.
	; I'm not sure why this didn't used to be a problem...
	di
	ld a, 1
	ldh [rVBK], a
.vblankWait
	ldh a, [rLY]
	cp $90
	jr nz, .vblankWait

	ld hl, $9c00 + 9 * 32
	ld bc, 20
	ld a, 3
	call FillMemory

	xor a
	ldh [rVBK], a
	ei

	; Execute custom command 0e after titlescreen to clear colors.
	ld a, SET_PAL_OAK_INTRO
	ld [wDefaultPaletteCommand], a
	ret

; Called during the intro
SetPal_NidorinoIntro:
IF GEN_2_GRAPHICS
	ld a, [wOptions2]
	and SPRITE_STYLE_MASK
	ld d, PAL_MON ; GBC sprite style: Nidorino's colors (GX 11.3, MonColors) come over the base, below
	jr z, .gotPal
ENDC
	ld d, PAL_PURPLEMON
.gotPal
	ld a, 2
	ldh [rWBK], a
	ld e, 0
	farcall LoadSGBPalette_Sprite

	ld d, PAL_PURPLEMON
	ld e, 0
	farcall LoadSGBPalette

	ld a, 1
	ld [W2_ForceOBPUpdate], a
	ld [W2_ForceBGPUpdate], a ; Palettes must be redrawn

	xor a
	ldh [rWBK], a
IF GEN_2_GRAPHICS
	ld d, NIDORINO
	ld e, 1 << BIT_MON_COLORS_OBJECT ; object palette 0
	farjp LoadMonColors
ELSE
	ret
ENDC

; used mostly for menus and the Oak intro, pokedex screen
SetPal_Generic:
	ld a, 2
	ldh [rWBK], a

	ld d, PAL_REDBAR ; Red lifebar color (for pokeballs)
	ld e, 0
	push de
	farcall LoadSGBPalette
	pop de
	inc e
	farcall LoadSGBPalette ; Load it into the second slot as well. Prevents a minor glitch.

	ld bc, 20 * 18
	ld hl, W2_TilesetPaletteMap
	xor a
	call FillMemory

	ld a, 3
	ld [W2_StaticPaletteMapChanged], a
	xor a
	ld [W2_TileBasedPalettes], a

	ld a, 1
	ld [W2_ForceBGPUpdate], a

	;xor a
	ldh [rWBK], a
	ret

; Any palette command but the overworld one: the time-of-day tint is off (battle, menus,
; Pokédex...). Called by _RunPaletteCommand; keeps a, bc, de and hl.
ClearTimeTint:
	push bc
	ld b, a
	ldh a, [rWBK]
	ld c, a
	ld a, 2
	ldh [rWBK], a
	xor a
	ld [W2_TintOn], a
	ld [W2_PeriodRows], a
	ld a, c
	ldh [rWBK], a
	ld a, b
	pop bc
	ret

; Loading a map. Called when first loading, and when transitioning between maps.
SetPal_Overworld:
	farcall SetOverworldTint ; GX: time-of-day colours of this map (color/time_of_day.asm)
	farcall GXT1Resume ; GX 12.5: the map is on screen again: its attribute map colours it (full screens suspended it)
	ld a, 2
	ldh [rWBK], a
	dec a ; ld a, 1
	ld [W2_TileBasedPalettes], a

	; Clear sprite palette map, except for exclamation marks above people's heads
	CALL_INDIRECT ClearSpritePaletteMap
	; Make exclamation mark bubble black & white. (Note: it's possible that other
	; sprites may use these tiles for different purposes...)
	ld a, 5
	ld hl, W2_SpritePaletteMap + $f8
	ld [hli], a
	ld [hli], a
	ld [hli], a
	ld [hli], a

	; Pokecenter uses OBP1 when healing pokemons; also cut animation
	ld a, 1
	ld [W2_UseOBP1], a

	CALL_INDIRECT LoadOverworldSpritePalettes

	xor a
	ldh [rWBK], a

	CALL_INDIRECT LoadTilesetPalette

	ld a, [wOptions2]
	and PALETTE_STYLE_MASK
	jr z, .gotOverworldPalettes ; PALETTE_STYLE_GBC keeps the tile-based palettes
	cp PALETTE_STYLE_MASK ; unused value: treated as GBC, like in LoadSGBPalette
	call nz, LoadClassicOverworldPalettes
.gotOverworldPalettes

	; Wait 2 frames before updating palettes (if LCD is on)
	ldh a, [rLCDC]
	and LCDC_ON
	jr z, .doneDelay
	ld c, 2
	call DelayFrames
.doneDelay:

	ld a, 2
	ldh [rWBK], a

	; Signal to refresh palettes
	ld a, 1
	ld [W2_ForceBGPUpdate], a
	ld [W2_ForceOBPUpdate], a

	xor a
	ldh [rWBK], a

	ld a, SET_PAL_OVERWORLD
	ld [wDefaultPaletteCommand], a
	ret

; COLOR PALETTE option RED or YELLOW: like on the Super Game Boy, the whole
; overworld (map, sprites and text boxes) uses a single palette, picked from the
; current town, route or dungeon. The tile-based palette map is left untouched:
; all 8 BG and OBJ palettes get the same colors instead.
LoadClassicOverworldPalettes:
	call GetClassicOverworldPalette
	ld e, 0
.loop
	push de
	farcall LoadSGBPalette
	pop de
	push de
	farcall LoadSGBPalette_Sprite
	pop de
	inc e
	ld a, e
	cp 8
	jr nz, .loop

	; pokered-gbc keeps OBP0 at %11100100, but the original games use %11010000:
	; bake that into the sprite palettes, which become colors 0, 0, 1, 3.
	; (no stack use while wram bank 2 is mapped, see LoadSGBPaletteInto)
	ldh a, [rWBK]
	ld b, a
	ld a, 2
	ldh [rWBK], a
	ld hl, W2_BgPaletteData + $40
	ld c, 8
.objPaletteLoop
	ld a, [hli]
	ld e, a
	ld a, [hli]
	ld d, a ; de = color 0, hl = color 1
	ld a, [hli]
	inc hl
	ld [hld], a ; color 2 = color 1 (low byte)
	ld a, [hli]
	inc hl
	ld [hl], a ; color 2 = color 1 (high byte)
	dec hl
	dec hl
	dec hl
	ld a, e
	ld [hli], a ; color 1 = color 0
	ld a, d
	ld [hli], a
	inc hl
	inc hl
	inc hl
	inc hl ; next palette
	dec c
	jr nz, .objPaletteLoop
	ld a, b
	ldh [rWBK], a
	ret

; d = PAL_* of the current map, as chosen by SetPal_Overworld in the original game
GetClassicOverworldPalette:
	ld d, PAL_ROUTE ; GX 12.1: region 1 has no classic palette (its colours are 12.6's): a Kanto map id means nothing there
	ld a, [wCurRegion]
	dec a
	ret z
	ld a, [wCurMapTileset]
	ld d, PAL_GRAYMON
	cp CEMETERY ; Pokémon Tower or Agatha's room
	ret z
	ld d, PAL_CAVE
	cp CAVERN
	ret z
	ld a, [wCurMap] ; region: Kanto-only, region 1 returned above
	cp FIRST_INDOOR_MAP
	jr c, .townOrRoute
	cp CERULEAN_CAVE_2F
	jr c, .normalDungeonOrBuilding
	cp CERULEAN_CAVE_1F + 1
	ret c ; PAL_CAVE
	cp BRUNOS_ROOM
	ret z ; PAL_CAVE
	ld d, PAL_PALLET
	cp LORELEIS_ROOM
	ret z
.normalDungeonOrBuilding
	ld a, [wLastMap] ; town or route that current dungeon or building is located
.townOrRoute
	ld d, PAL_ROUTE
	cp NUM_CITY_MAPS
	ret nc
	inc a ; a town's palette ID is its map ID + 1
	ld d, a
	ret

; Open pokemon menu
SetPal_PartyMenu:
	ld a, 2
	ldh [rWBK], a

	CALL_INDIRECT LoadOverworldSpritePalettes

; GX: object palette N = colors of party mon N, for its menu icon. The party data
; lives in wram bank 1 and the palettes in bank 2: the stack is only used while
; the bank it was pushed in is mapped, and the loop counter stays in HRAM.
	xor a
	ldh [hColorHackTmp], a
.iconPaletteLoop
	xor a
	ldh [rWBK], a
	ldh a, [hColorHackTmp]
	ld c, a
	ld a, [wPartyCount]
	cp c
	jr z, .iconPalettesDone
	ld a, c
	call GetPartyMonSpecies16 ; GX 11.4 g: de = the species word of party mon c (an egg: EGG)
	ld a, d
	ld [wCurSpeciesHi], a
	ld a, e
	call DeterminePaletteID
	ld d, a
	ldh a, [hColorHackTmp]
	ld e, a
	ld a, 2
	ldh [rWBK], a
	farcall LoadSGBPalette_Sprite
; the icon's own colors in place of the two middle ones (follower_palettes.asm)
	xor a
	ldh [rWBK], a
	ldh a, [hColorHackTmp]
	call GetPartyMonSpecies16
	ldh a, [hColorHackTmp]
	ld c, d ; the high byte, packed into e after the slot (LoadIconColors: e bits 5-7)
	ld d, e ; the low byte
	ld e, a
	ld a, c
	or_species_hi_into_e
	farcall LoadIconColors
	ldh a, [hColorHackTmp]
	inc a
	ldh [hColorHackTmp], a
	cp PARTY_LENGTH
	jr c, .iconPaletteLoop
.iconPalettesDone
	ld a, 2
	ldh [rWBK], a
	xor a
	ld [W2_UseOBP1], a ; palettes 4-7 too follow OBP0 (the overworld sets it)
	inc a
	ld [W2_ForceOBPUpdate], a

	ld d, PAL_GREENBAR ; Filler for palette 0 (technically, green)
	ld e, 0
	farcall LoadSGBPalette
	ld d, PAL_GREENBAR
	ld e, 1
	farcall LoadSGBPalette
	ld d, PAL_YELLOWBAR
	ld e, 2
	farcall LoadSGBPalette
	ld d, PAL_REDBAR
	ld e, 3
	farcall LoadSGBPalette

	ld b, 9 ; there are only 6 pokemon but iterate 9 times to fill the whole screen
	ld hl, wPartyMenuHPBarColors
	ld de, W2_TilesetPaletteMap
.loop
	ld a, [hli]
	and 3
	inc a

	ld c, 40
.loop2
	ld [de], a
	inc de
	dec c
	jr nz, .loop2

	dec b
	jr nz, .loop

	CALL_INDIRECT ClearSpritePaletteMap

	ld a, 3
	ld [W2_StaticPaletteMapChanged], a
	xor a
	ld [W2_TileBasedPalettes], a
	ldh [rWBK], a
	ret


; used when a Pokemon is the only thing on the screen
; such as evolution, trading and the Hall of Fame
; Evolution / Hall of Fame
;
; Takes parameter 'c' from 0-2.
; 0: calculate palette based on loaded pokemon
; 1: make palettes black
; 2: previously used during trades, now unused.
SetPal_PokemonWholeScreen:
	ld a, c
	dec a
	ld a, PAL_BLACK
	jr z, .loadPalette
	ld a, c
	cp 2
	ld a, PAL_MEWMON
	jr z, .loadPalette
	ld a, [wWholeScreenPaletteMonSpeciesHi] ; GX 11.4 g: the species word (the caller sets both bytes)
	ld [wCurSpeciesHi], a
	ld a, [wWholeScreenPaletteMonSpecies]
	; Use the "BackSprite" version for the player sprite in the hall of fame.
	call DetermineBackSpritePaletteID

.loadPalette
	ld d, a
	ldh [hColorHackTmp], a ; GX 11.3: PAL_MON says "write the species' colors", see the end
	ld a, 2
	ldh [rWBK], a

	ld e, 0
	farcall LoadSGBPalette

	ld d, PAL_MEWMON
	ld e, 1
	push de
.loop
	farcall LoadSGBPalette
	pop de
	ld a, e
	inc a
	ld e, a
	push de
	cp 8
	jr nz, .loop
	pop de

	ld d, PAL_MEWMON
	ld e, 0
	push de
.loop_sprites
	farcall LoadSGBPalette_Sprite
	pop de
	ld a, e
	inc a
	ld e, a
	push de
	cp 8
	jr nz, .loop_sprites
	pop de

	xor a
	ld [W2_TileBasedPalettes], a
	ld hl, W2_TilesetPaletteMap
	ld bc, 20 * 18
	call FillMemory

	inc a ; ld a, 1
	ld [W2_ForceBGPUpdate], a ; Refresh palettes
	ld a, 3
	ld [W2_StaticPaletteMapChanged], a

	xor a
	ldh [rWBK], a
	ldh a, [hColorHackTmp]
	cp PAL_MON
	ret nz
	ld a, [wWholeScreenPaletteMonSpecies]
	ld d, a
	ld e, 0 ; palette 0
	ld a, [wWholeScreenPaletteMonSpeciesHi]
	or_species_hi_into_e
	farjp LoadMonColors ; GX 11.3: the species' colors in slot 0


; Called as the game starts up
SetPal_GameFreakIntro:
	ld a, $02
	ldh [rWBK], a

	; Load "INTRO_GRAY" palette from map_palettes.asm
	ld hl, MapPalettes + INTRO_GRAY * 4
	ld a, BANK(MapPalettes)
	ld de, W2_BgPaletteData
	ld bc, $08
	call FarCopyData

	; Palette 0 used by logo; palettes 4-7 used by sparkles
	ld d, PAL_GAMEFREAK
	ld e, 0
	farcall LoadSGBPalette_Sprite

	ld d, PAL_REDMON
	ld e, 4
	farcall LoadSGBPalette_Sprite

	ld d, PAL_BLUEMON
	ld e, 5
	farcall LoadSGBPalette_Sprite

	ld d, PAL_GAMEFREAK
	ld e, 6
	farcall LoadSGBPalette_Sprite

	ld d, PAL_VIRIDIAN ; PAL_GREENMON
	ld e, 7
	farcall LoadSGBPalette_Sprite

	; Set the star to use palette 6
	ld a, 6
	ld hl, W2_SpritePaletteMap + $a0
	ld [hli], a
	ld [hli], a
	; Set the sparkles underneath the logo to all use different palettes (4-7)
	ld [hl], 10

	; Everything else will use palette 0 by default

	; Use OBP1 just for the shooting star
	ld a, 1
	ld [W2_UseOBP1], a

	xor a
	ldh [rWBK], a
	ret

; Trainer card
SetPal_TrainerCard:
	ld a, 2
	ldh [rWBK], a

	ld d, PAL_MEWMON
	ld e, 0
	farcall LoadSGBPalette
	ld d, PAL_BADGE
	ld e, 1
	farcall LoadSGBPalette
	ld d, PAL_REDMON
	ld e, 2
	farcall LoadSGBPalette
	ld d, PAL_YELLOWMON
	ld e, 3
	farcall LoadSGBPalette

	; Red's palette
IF GEN_2_GRAPHICS
	ld d, PAL_HERO
ELSE
	ld d, PAL_REDMON
ENDC
	ld e, 4
	farcall LoadSGBPalette

	; Palette for border tiles
IF DEF(_BLUE)
	ld d, PAL_BLUEMON
ELSE ; _RED
	ld d, PAL_REDMON
ENDC
	ld e, 5
	farcall LoadSGBPalette

	; Load palette map
	ld hl, BadgePalettes
	ld a, BANK(BadgePalettes)
	ld de, W2_TilesetPaletteMap
	ld bc, $60
	call FarCopyData
	; Set everything else to be red or blue (depending on game)
	push de
	pop hl
	ld bc, $a0
	ld a, 5
	call FillMemory


	; Wait 2 frames before updating palettes
	ld c, 2
	call DelayFrames

	ld a, 1
	ld [W2_ForceBGPUpdate], a ; Signal to update palettes
	ldh [rWBK], a
	ret


; Clear colors after titlescreen
SetPal_OakIntro:
	ld a, 2
	ldh [rWBK], a

	ld bc, 20 * 18
	ld hl, W2_TilesetPaletteMap
	ld d, 0
.palLoop
	ld [hl], d
	inc hl
	dec bc
	ld a, b
	or c
	jr nz, .palLoop

	xor a
	ld [W2_TileBasedPalettes], a
	ld a, 3
	ld [W2_StaticPaletteMapChanged], a

	xor a
	ldh [rWBK], a
	ret

; Name entry
; Deals with sprites for the pokemon naming screen
SetPal_NameEntry:
	ld a, 2
	ldh [rWBK], a

	CALL_INDIRECT LoadOverworldSpritePalettes

	CALL_INDIRECT ClearSpritePaletteMap

	xor a
	ldh [rWBK], a
	ret


; Code for the pokemon in the titlescreen.
; There's no particular reason it needs to be in this bank.
LoadTitleMonTilesAndPalettes:
	push de
	ld b, SET_PAL_TITLE_SCREEN
	call RunPaletteCommand
	pop de
	farcall TitleScroll ; removed from caller to make space for hook
	ret


; Everything else goes in bank $2C (unused by original game)
SECTION "bank2C", ROMX

INCLUDE "color/init.asm"
INCLUDE "color/refreshmaps.asm"
INCLUDE "color/loadpalettes.asm"

INCLUDE "color/vblank.asm"
INCLUDE "color/time_of_day.asm"
INCLUDE "color/sprites.asm"
INCLUDE "color/mon_colors.asm"
INCLUDE "color/ssanne.asm"
INCLUDE "color/boulder.asm"
INCLUDE "color/super_palettes.asm"
INCLUDE "data/pokemon/follower_palettes.asm"

INCLUDE "color/data/badgepalettemap.asm"

; Lot 13a: the DMG error screen (1.2 KB, reached by jpfar) left bank $2C, which the 94 Johto species' palettes filled
SECTION "DMG Error", ROMX

INCLUDE "color/dmg.asm"
