ShowPokedexMenu:
	call GBPalWhiteOut
	call ClearScreen
	call UpdateSprites
	ld a, [wListScrollOffset]
	push af
	xor a
	ld [wCurrentMenuItem], a
	ld [wListScrollOffset], a
	ld [wDexScrollOffsetHi], a ; GX 11.4 e: the list has up to NUM_DEX_SLOTS (296) entries: the offset and the highest seen number are words
	ld [wLastMenuItem], a
	inc a
	ld [wPokedexNum], a
	ldh [hJoy7], a
.setUpGraphics
	ld b, SET_PAL_GENERIC
	call RunPaletteCommand
	callfar LoadPokedexTilePatterns
.doPokemonListMenu
	ld hl, wTopMenuItemY
	ld a, 3
	ld [hli], a ; top menu item Y
	xor a
	ld [hli], a ; top menu item X
	inc a
	ld [wMenuWatchMovingOutOfBounds], a
	inc hl
	inc hl
	ld a, 6
	ld [hli], a ; max menu item ID
	ld [hl], PAD_LEFT | PAD_RIGHT | PAD_B | PAD_A
	call HandlePokedexListMenu
	jr c, .goToSideMenu ; if the player chose a pokemon from the list
.exitPokedex
	xor a
	ld [wMenuWatchMovingOutOfBounds], a
	ld [wCurrentMenuItem], a
	ld [wLastMenuItem], a
	ldh [hJoy7], a
	ld [wUnusedOverrideSimulatedJoypadStatesIndex], a
	ld [wOverrideSimulatedJoypadStatesMask], a
	pop af
	ld [wListScrollOffset], a
	call GBPalWhiteOutWithDelay3
	call RunDefaultPaletteCommand
	jp ReloadMapData
.goToSideMenu
	call HandlePokedexSideMenu
	dec b
	jr z, .exitPokedex ; if the player chose Quit
	dec b
	jr z, .doPokemonListMenu ; if pokemon not seen or player pressed B button
	jp .setUpGraphics ; if pokemon data or area was shown

; handles the menu on the lower right in the pokedex screen
; OUTPUT:
; b = reason for exiting menu
; 00: showed pokemon data or area
; 01: the player chose Quit
; 02: the pokemon has not been seen yet or the player pressed the B button
HandlePokedexSideMenu:
	call PlaceUnfilledArrowMenuCursor
	ld a, [wCurrentMenuItem]
	push af
	ld b, a
	ld a, [wLastMenuItem]
	push af
	ld a, [wListScrollOffset]
	push af
	add b
	ld e, a
	ld a, [wDexScrollOffsetHi]
	adc 0
	ld d, a
	inc de ; the number: offset + the cursor row + 1 (11.4 e: 16 bits)
	ld a, d
	ld [wPokedexNumHi], a
	ld a, e
	ld [wPokedexNum], a
	push af
	ld a, [wDexMaxSeenMon]
	push af ; this doesn't need to be preserved
	ld hl, wPokedexSeen
	call IsPokemonBitSet
	ld b, 2
	jr z, .exitSideMenu
	call PokedexToIndex ; the species, a word
	ld a, [wPokedexNumHi]
	ld [wCurPartySpeciesHi], a ; kept in the persistent pair while the menu runs (wPokedexNumHi is 0 whenever a menu is)
	xor a
	ld [wPokedexNumHi], a
	ld a, [wPokedexNum]
	ld [wCurPartySpecies], a
	ld hl, wTopMenuItemY
	ld a, 10
	ld [hli], a ; top menu item Y
	ld a, 15
	ld [hli], a ; top menu item X
	xor a
	ld [hli], a ; current menu item ID
	inc hl
	ld a, 3
	ld [hli], a ; max menu item ID
	;ld a, PAD_A | PAD_B
	ld [hli], a ; menu watched keys (A button and B button)
	xor a
	ld [hli], a ; old menu item ID
	ld [wMenuWatchMovingOutOfBounds], a
.handleMenuInput
	call HandleMenuInput
	bit B_PAD_B, a
	ld b, 2
	jr nz, .buttonBPressed
	ld a, [wCurrentMenuItem]
	and a
	jr z, .choseData
	dec a
	jr z, .choseCry
	dec a
	jr z, .choseArea
; chose Quit
	ld b, 1
.exitSideMenu
	xor a
	ld [wPokedexNumHi], a ; (11.4 e: the number's or the species' high byte)
	pop af
	ld [wDexMaxSeenMon], a
	pop af
	ld [wPokedexNum], a
	pop af
	ld [wListScrollOffset], a
	pop af
	ld [wLastMenuItem], a
	pop af
	ld [wCurrentMenuItem], a
	push bc
	hlcoord 0, 3
	ld de, 20
	lb bc, ' ', 13
	call DrawTileLine ; cover up the menu cursor in the pokemon list
	pop bc
	ret

.buttonBPressed
	push bc
	hlcoord 15, 10
	ld de, 20
	lb bc, ' ', 7
	call DrawTileLine ; cover up the menu cursor in the side menu
	pop bc
	jr .exitSideMenu

.choseData
	ld a, [wCurPartySpeciesHi]
	ld [wPokedexNumHi], a
	ld a, [wCurPartySpecies]
	ld [wPokedexNum], a ; (the data screen takes the species in the pair, and clears the high byte)
	call ShowPokedexDataInternal
	ld b, 0
	jr .exitSideMenu

; play pokemon cry
.choseCry
	ld a, [wCurPartySpeciesHi]
	ld [wCurSpeciesHi], a ; PlayCry's argument (consumed)
	ld a, [wCurPartySpecies]
	call PlayCry
	jr .handleMenuInput

.choseArea
	ld a, [wCurPartySpeciesHi]
	ld [wPokedexNumHi], a ; (GetMonName of the nest screen consumes it)
	ld a, [wCurPartySpecies]
	ld [wPokedexNum], a
	predef LoadTownMap_Nest ; display pokemon areas
	xor a
	ld [wPokedexNumHi], a
	ld b, 0
	jr .exitSideMenu

; handles the list of pokemon on the left of the pokedex screen
; sets carry flag if player presses A, unsets carry flag if player presses B
HandlePokedexListMenu:
	xor a
	ldh [hAutoBGTransferEnabled], a
; draw the horizontal line separating the seen and owned amounts from the menu
	hlcoord 15, 8
	ld a, '─'
	ld [hli], a
	ld [hli], a
	ld [hli], a
	ld [hli], a
	ld [hli], a
	hlcoord 14, 0
	ld [hl], $71 ; vertical line tile
	hlcoord 14, 1
	call DrawPokedexVerticalLine
	hlcoord 14, 9
	call DrawPokedexVerticalLine
	ld hl, wPokedexSeen
	call CountDexFlags
	hlcoord 16, 3
	call PrintDexCount ; print number of seen pokemon (11.4 e: 16 bits, flags 201-296 included)
	ld hl, wPokedexOwned
	call CountDexFlags
	hlcoord 16, 6
	call PrintDexCount ; print number of owned pokemon
	hlcoord 16, 2
	ld de, PokedexSeenText
	call PlaceString
	hlcoord 16, 5
	ld de, PokedexOwnText
	call PlaceString
	hlcoord 1, 1
	ld de, PokedexContentsText
	call PlaceString
	hlcoord 16, 10
	ld de, PokedexMenuItemsText
	call PlaceString
; find the highest pokedex number among the pokemon the player has seen (GX 11.4 e: from the last flag down, through the 16-bit flag
; routine, which reads the SRAM range too; from NUM_DEX_FLAGS and not NUM_DEX_SLOTS so that a stray bit of 194-200 counts, as the old bit scan did)
	ld de, NUM_DEX_FLAGS
	ld hl, wPokedexSeen
	ld b, FLAG_TEST
.maxSeenPokemonLoop
	call DexFlagAction
	ld a, c
	and a
	jr nz, .storeMaxSeenPokemon
	dec de
	ld a, d
	or e
	jr nz, .maxSeenPokemonLoop
.storeMaxSeenPokemon
	ld a, e
	ld [wDexMaxSeenMon], a
	ld a, d
	ld [wDexMaxSeenHi], a
.loop
	xor a
	ldh [hAutoBGTransferEnabled], a
	hlcoord 4, 2
	lb bc, 14, 10
	call ClearScreenArea
	hlcoord 1, 3
	ld a, [wListScrollOffset]
	ld [wPokedexNum], a
	ld a, [wDexScrollOffsetHi]
	ld [wPokedexNumHi], a
	ld d, 7
	ld a, [wDexMaxSeenHi]
	and a
	jr nz, .printPokemonLoop ; 256 entries or more
	ld a, [wDexMaxSeenMon]
	cp 7
	jr nc, .printPokemonLoop
	ld d, a
	dec a
	ld [wMaxMenuItem], a
; loop to print pokemon pokedex numbers and names
; if the player has owned the pokemon, it puts a pokeball beside the name
.printPokemonLoop
	ld a, [wPokedexNum]
	inc a
	ld [wPokedexNum], a
	jr nz, .noCarry
	ld a, [wPokedexNumHi]
	inc a
	ld [wPokedexNumHi], a
.noCarry
	ld a, [wPokedexNumHi]
	push af
	ld a, [wPokedexNum]
	push af
	push de
	push hl
	ld de, -SCREEN_WIDTH
	add hl, de
	call PrintDexNum ; the number, 3 digits (GX 11.4 e: 16 bits)
	ld de, SCREEN_WIDTH
	add hl, de
	dec hl
	push hl
	ld hl, wPokedexOwned
	call IsPokemonBitSet
	pop hl
	ld a, ' '
	jr z, .writeTile
	ld a, $72 ; pokeball tile
.writeTile
	ld [hl], a ; put a pokeball next to pokemon that the player has owned
	push hl
	ld hl, wPokedexSeen
	call IsPokemonBitSet
	jr nz, .getPokemonName ; if the player has seen the pokemon
	ld de, .dashedLine ; print a dashed line in place of the name if the player hasn't seen the pokemon
	jr .skipGettingName
.dashedLine ; for unseen pokemon in the list
	db "----------@"
.getPokemonName
	call PokedexToIndex
	call GetMonName
.skipGettingName
	pop hl
	inc hl
	call PlaceString
	pop hl
	ld bc, 2 * SCREEN_WIDTH
	add hl, bc
	pop de
	pop af
	ld [wPokedexNum], a
	pop af
	ld [wPokedexNumHi], a ; (GetMonName consumed it)
	dec d
	jr nz, .printPokemonLoop
	xor a
	ld [wPokedexNumHi], a ; the high byte of the last number: 0 while the menu runs
	ld a, 01
	ldh [hAutoBGTransferEnabled], a
	call Delay3
	call GBPalNormal
	call HandleMenuInput
	bit B_PAD_B, a
	jp nz, .buttonBPressed
; check if Up pressed
	bit B_PAD_UP, a
	jr z, .checkIfDownPressed
; the scroll offset is a word (GX 11.4 e), 0 to the highest seen number - 7
.upPressed ; scroll up one row
	call .getOffset
	ld a, b
	or c
	jp z, .loop
	dec bc
	jp .setOffset
.checkIfDownPressed
	bit B_PAD_DOWN, a
	jr z, .checkIfRightPressed
; Down pressed, scroll down one row
	call .getMaxOffset
	jp c, .loop ; can't if the list is shorter than 7
	call .getOffset
	ld a, c
	cp e
	jr nz, .scrollDown
	ld a, b
	cp d
	jp z, .loop
.scrollDown
	inc bc
	jp .setOffset
.checkIfRightPressed
	bit B_PAD_RIGHT, a
	jr z, .checkIfLeftPressed
; Right pressed, scroll down 7 rows (not past the last offset)
	call .getMaxOffset
	jp c, .loop ; can't if the list is shorter than 7
	call .getOffset
	ld hl, 7
	add hl, bc
	ld a, e
	sub l
	ld a, d
	sbc h
	jr nc, .rightInRange
	ld h, d
	ld l, e
.rightInRange
	ld b, h
	ld c, l
	jp .setOffset
.checkIfLeftPressed ; scroll up 7 rows
	bit B_PAD_LEFT, a
	jr z, .buttonAPressed
; Left pressed
	call .getOffset
	ld a, c
	sub 7
	ld c, a
	ld a, b
	sbc 0
	ld b, a
	jp nc, .setOffset
	ld bc, 0
	jp .setOffset
.getOffset ; bc = the scroll offset
	ld a, [wListScrollOffset]
	ld c, a
	ld a, [wDexScrollOffsetHi]
	ld b, a
	ret
.getMaxOffset ; de = the highest seen number - 7, carry if it is below 7 (the list is shorter than 7)
	ld a, [wDexMaxSeenMon]
	sub 7
	ld e, a
	ld a, [wDexMaxSeenHi]
	sbc 0
	ld d, a
	ret
.setOffset ; bc = the new offset
	ld a, c
	ld [wListScrollOffset], a
	ld a, b
	ld [wDexScrollOffsetHi], a
	jp .loop
.buttonAPressed
	scf
	ret
.buttonBPressed
	and a
	ret

DrawPokedexVerticalLine:
	ld c, 9 ; height of line
	ld de, SCREEN_WIDTH
	ld a, $71 ; vertical line tile
.loop
	ld [hl], a
	add hl, de
	xor 1 ; toggle between vertical line tile and box tile
	dec c
	jr nz, .loop
	ret

PokedexSeenText:
	db "VUS@"

PokedexOwnText:
	db "PRIS@"

PokedexContentsText:
	db "SOMMAIRE@"

PokedexMenuItemsText:
	db   "INFO"
	next "CRI"
	next "ZONE"
	next "RET@"

; tests if a pokemon's bit is set in the seen or owned pokemon bit fields
; INPUT:
; [wPokedexNum], [wPokedexNumHi] = pokedex number (GX 11.4 e: 16 bits, flags 201-296 are in SRAM, DexFlagAction)
; hl = address of bit field
IsPokemonBitSet:
	ld b, FLAG_TEST
	call DexFlagActionNum
	ld a, c
	and a
	ret

; function to display pokedex data from outside the pokedex
ShowPokedexData:
	call GBPalWhiteOutWithDelay3
	call ClearScreen
	call UpdateSprites
	callfar LoadPokedexTilePatterns ; load pokedex tiles

; function to display pokedex data from inside the pokedex
ShowPokedexDataInternal:
	ld hl, wStatusFlags2
	set BIT_NO_AUDIO_FADE_OUT, [hl]
	ld a, $33 ; 3/7 volume
	ldh [rAUDVOL], a
	call GBPalWhiteOut ; zero all palettes
	call ClearScreen
	ld a, [wPokedexNumHi] ; GX 11.4: the species is 16 bits (GetMonName consumes this byte, wCurPartySpeciesHi keeps it)
	ld [wCurPartySpeciesHi], a
	ld a, [wPokedexNum]
	ld [wCurPartySpecies], a
	push af
	ld b, SET_PAL_POKEDEX
	call RunPaletteCommand ; (DeterminePaletteID consumes wPokedexNumHi: it is restored from wCurPartySpeciesHi)
	pop af
	ld [wPokedexNum], a
	ld a, [wCurPartySpeciesHi]
	ld [wPokedexNumHi], a ; GetMonName reads it below
	ldh a, [hTileAnimations]
	push af
	xor a
	ldh [hTileAnimations], a

	hlcoord 0, 0
	ld de, 1
	lb bc, $64, SCREEN_WIDTH
	call DrawTileLine ; draw top border

	hlcoord 0, 17
	ld b, $6f
	call DrawTileLine ; draw bottom border

	hlcoord 0, 1
	ld de, 20
	lb bc, $66, $10
	call DrawTileLine ; draw left border

	hlcoord 19, 1
	ld b, $67
	call DrawTileLine ; draw right border

	ld a, $63 ; upper left corner tile
	ldcoord_a 0, 0
	ld a, $65 ; upper right corner tile
	ldcoord_a 19, 0
	ld a, $6c ; lower left corner tile
	ldcoord_a 0, 17
	ld a, $6e ; lower right corner tile
	ldcoord_a 19, 17

	hlcoord 0, 9
	ld de, PokedexDataDividerLine
	call PlaceString ; draw horizontal divider line

	hlcoord 9, 6
	ld de, HeightWeightText
	call PlaceString

	call GetMonName ; species-lo ok (wPokedexNumHi is restored above)
	hlcoord 9, 2
	call PlaceString

	ld a, [wPokedexNum] ; species-lo ok (high byte wCurPartySpeciesHi)
	ld e, a
	ld a, [wCurPartySpeciesHi]
	ld d, a
	ld hl, PokedexEntryPointers
	ld bc, 2
	call GetSpeciesTableEntry
	ld a, [hli]
	ld e, a
	ld d, [hl] ; de = address of pokedex entry

	hlcoord 9, 4
	call PlaceString ; print species name

	ld h, b
	ld l, c
	push de
	ld a, [wPokedexNum]
	push af
	ld a, [wCurPartySpeciesHi]
	ld [wPokedexNumHi], a
	call IndexToPokedex

	hlcoord 2, 8
	ld a, '№'
	ld [hli], a
	ld a, '<DOT>'
	ld [hli], a
	call PrintDexNum ; print pokedex number (GX 11.4 e: 16 bits)

	ld hl, wPokedexOwned
	call IsPokemonBitSet
	pop af
	ld [wPokedexNum], a
	xor a
	ld [wPokedexNumHi], a ; the number's high byte, left by IndexToPokedex
	ld a, [wCurPartySpeciesHi]
	ld [wCurSpeciesHi], a
	ld a, [wCurPartySpecies]
	ld [wCurSpecies], a
	pop de

	push af
	push bc
	push de
	push hl

	call Delay3
	call GBPalNormal
	call GetMonHeader ; load pokemon picture location ; species-lo ok (wCurSpeciesHi is set above)
	hlcoord 1, 1
	call LoadFlippedFrontSpriteByMonIndex ; draw pokemon picture

	ld a, [wPokedexNum]
	push af
	ld a, [wCurPartySpeciesHi]
	ld [wCurSpeciesHi], a
	ld a, [wCurPartySpecies]
	call PlayCry
	pop af
	ld [wPokedexNum], a

	pop hl
	pop de
	pop bc
	pop af

	ld a, c
	and a
	jp z, .waitForButtonPress ; if the pokemon has not been owned, don't print the height, weight, or description
	inc de ; de = address of decimetre (height)
	ld a, [de] ; reads decimetre, but a is overwritten without being used
	push af
	hlcoord 13, 6
	lb bc, 1, 3
	call PrintNumber ; print decimetre (height)
	hlcoord 14, 6
	pop af
	cp $a
	jr nc, .heightNext
	ld [hl], '0' ; if the height is less than 10, put a 0 before the decimal point
.heightNext
	inc hl
	ld a, [hli]
	ld [hld], a ; make space for the decimal point by moving the last digit forward one tile
	ld [hl], '<DOT>' ; decimal point tile
; now print the weight (note that weight is stored in tenths of kilograms internally)
	inc de
	inc de
	inc de ; de = address of upper byte of weight
	push de
; put weight in big-endian order at hDexWeight
	ld hl, hDexWeight
	ld a, [hl] ; save existing value of [hDexWeight]
	push af
	ld a, [de] ; a = upper byte of weight
	ld [hli], a ; store upper byte of weight in [hDexWeight]
	ld a, [hl] ; save existing value of [hDexWeight + 1]
	push af
	dec de
	ld a, [de] ; a = lower byte of weight
	ld [hl], a ; store lower byte of weight in [hDexWeight + 1]
	ld de, hDexWeight
	hlcoord 12, 8
	lb bc, 2, 4 ; 2 bytes, 4 digits
	call PrintNumber ; print weight
	hlcoord 14, 8
	ldh a, [hDexWeight + 1]
	sub 10
	ldh a, [hDexWeight]
	sbc 0
	jr nc, .weightNext
	ld [hl], '0' ; if the weight is less than 10, put a 0 before the decimal point
.weightNext
	inc hl
	ld a, [hli]
	ld [hld], a ; make space for the decimal point by moving the last digit forward one tile
	ld [hl], '<DOT>' ; decimal point tile
	pop af
	ldh [hDexWeight + 1], a ; restore original value of [hDexWeight + 1]
	pop af
	ldh [hDexWeight], a ; restore original value of [hDexWeight]
	pop hl
	inc hl ; hl = address of pokedex description text
	bccoord 1, 11
	ld a, %10
	ldh [hClearLetterPrintingDelayFlags], a
	call TextCommandProcessor ; print pokedex description text
	xor a
	ldh [hClearLetterPrintingDelayFlags], a
	farcall ShowPokedexGXPages ; GX: base stats and evolutions (waits for A / B)
	jr .exit
.waitForButtonPress
	call JoypadLowSensitivity
	ldh a, [hJoy5]
	and PAD_A | PAD_B
	jr z, .waitForButtonPress
.exit
	xor a
	ld [wCurPartySpeciesHi], a ; (a persistent byte, no unconverted writer of wCurPartySpecies would clear it: 11.4 I6)
	ld [wPokedexNumHi], a
	pop af
	ldh [hTileAnimations], a
	call GBPalWhiteOut
	call ClearScreen
	call RunDefaultPaletteCommand
	call LoadTextBoxTilePatterns
	call GBPalNormal
	ld hl, wStatusFlags2
	res BIT_NO_AUDIO_FADE_OUT, [hl]
	ld a, $77 ; max volume
	ldh [rAUDVOL], a
	ret

HeightWeightText:
	db   "TAI  ???<M>"
	next "PDS  ???<K><G>@"

; leftover from JPN Pokedex, where species have the suffix "Pokemon"
PokeText: ; unreferenced
	db "#@"

; horizontal line that divides the pokedex text description from the rest of the data
PokedexDataDividerLine:
	db $68, $69, $6B, $69, $6B, $69, $6B, $69, $6B, $6B
	db $6B, $6B, $69, $6B, $69, $6B, $69, $6B, $69, $6A
	db "@"

; draws a line of tiles
; INPUT:
; b = tile ID
; c = number of tile ID's to write
; de = amount to destination address after each tile (1 for horizontal, 20 for vertical)
; hl = destination address
DrawTileLine:
	push bc
	push de
.loop
	ld [hl], b
	add hl, de
	dec c
	jr nz, .loop
	pop de
	pop bc
	ret

INCLUDE "data/pokemon/dex_entries.asm"

PokedexToIndex:
	; converts the Pokédex number at [wPokedexNum], [wPokedexNumHi] to an index, in the same bytes
	; (GX 11.4: a new species is FIRST_NEW_SPECIES + number - FIRST_NEW_DEX, no table)
	push bc
	push hl
	ld a, [wPokedexNumHi]
	ld b, a
	ld a, [wPokedexNum]
	ld c, a
	sub LOW(FIRST_NEW_DEX)
	ld a, b
	sbc HIGH(FIRST_NEW_DEX)
	jr c, .kanto
	ld a, c
	add LOW(NEW_SPECIES_DEX_SHIFT)
	ld [wPokedexNum], a
	ld a, b
	adc HIGH(NEW_SPECIES_DEX_SHIFT)
	ld [wPokedexNumHi], a
	pop hl
	pop bc
	ret
.kanto
	ld b, c
	ld c, 0
	ld hl, PokedexOrder

.loop ; go through the list until we find an entry with a matching dex number
	inc c
	ld a, [hli]
	cp b
	jr nz, .loop

	ld a, c
	ld [wPokedexNum], a ; species-lo ok (the high byte is stored with it)
	pop hl
	pop bc
	ret

IndexToPokedex:
	; converts the index number at [wPokedexNum], [wPokedexNumHi] (a species) to a Pokédex number, in the same bytes
	; (GX 11.4: an id of 256 and above is a new species, its number is the id - NEW_SPECIES_DEX_SHIFT, no table)
	push bc
	push hl
	ld a, [wPokedexNumHi]
	and a
	jr nz, .new
	ld a, [wPokedexNum]
	dec a
	ld hl, PokedexOrder
	ld b, 0
	ld c, a
	add hl, bc
	ld a, [hl]
	ld [wPokedexNum], a ; species-lo ok (the high byte is stored with it)
	pop hl
	pop bc
	ret
.new
	ld a, [wPokedexNum]
	sub LOW(NEW_SPECIES_DEX_SHIFT)
	ld [wPokedexNum], a
	ld a, [wPokedexNumHi]
	sbc HIGH(NEW_SPECIES_DEX_SHIFT)
	ld [wPokedexNumHi], a
	pop hl
	pop bc
	ret

INCLUDE "data/pokemon/dex_order.asm"
