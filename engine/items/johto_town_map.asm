; GX 12.5 (docs/johto-town-map.md), debug ROM only until Lot 14: Johto's town map and its Fly menu. Included in the "Region" section by main.asm.
;
; Two pages show the world: Kanto's (GX's own, engine/items/town_map.asm, renamed ...Kanto in the debug ROM) and Johto's (Crystal's tilemap and
; tiles, Crystal's landmarks and fly points, French names: data/maps/johto/landmarks.asm, tools/gx/crystal_import/r1_townmap.py). The wrappers
; below, DisplayTownMap (the Town Map item and the poster) and LoadTownMap_Fly (Fly), open the page of the region the player is in and let LEFT
; or RIGHT turn to the other, as the Pokedex area page of Crystal does. A page that returns carry set asks for the other one.
; Fly goes to a map of either region: the Johto page sets BIT_FLY_TO_JOHTO, which LoadSpecialWarpData reads (engine/overworld/special_warps.asm).

DEF JOHTO_MAP_NUM_TILES EQU 48 ; johto_map.png (asserted below)
DEF JOHTO_PAGE EQU 1
DEF KANTO_PAGE EQU 0
DEF wJTMCursor EQUS "wBuffer + 4" ; the landmark (item page) or the fly point (Fly page) the cursor is on; wBuffer + 0-3 hold the fly flags
DEF TOWN_MAP_BUBBLE_FIRST_TILE EQU $30 ; Crystal's label bubble: the 4 corners, then the two arrows

; ---------------------------------------------------------------- the wrappers

; The Town Map item (farcall'ed by item_effects.asm and the poster of Red's house).
DisplayTownMap::
	ldh a, [hTileAnimations] ; the animated tiles of a Johto tileset (water, flowers) are numbers $00-$35: Crystal's map tiles, here
	push af
	xor a
	ldh [hTileAnimations], a
	call JohtoPlayerLandmark
	and a
	ld a, KANTO_PAGE
	jr z, .page
	ld a, JOHTO_PAGE
.page
	push af
	and a
	jr nz, .johto
	callfar DisplayTownMapKanto
	jr .back
.johto
	call JohtoTownMapPage
.back
	pop bc ; b = the page just shown (a pop keeps the carry)
	jr nc, .done
	ld a, b
	xor 1
	jr .page
.done
	pop af
	ldh [hTileAnimations], a
	ret

; Fly (farjp'ed by ChooseFlyDestination, home/reload_tiles.asm). The page of the player's region first when it has a point to fly to.
LoadTownMap_Fly::
	ldh a, [hTileAnimations] ; (as DisplayTownMap)
	push af
	xor a
	ldh [hTileAnimations], a
	ld hl, wStatusFlags7
	res BIT_FLY_TO_JOHTO, [hl]
	call JohtoFlyHasPoints
	ld a, 0
	rla
	ld b, a ; b = 1 if Johto has a fly point
	ld a, [wTownVisitedFlag]
	ld hl, wTownVisitedFlag + 1
	or [hl]
	ld a, 0
	jr z, .noKanto
	inc a
.noKanto
	ld c, a ; c = 1 if Kanto has a visited town
	ld a, [wCurRegion]
	dec a
	jr nz, .kantoFirst
	ld a, b
	and a
	jr z, .kantoFirst
	ld a, JOHTO_PAGE
	jr .page
.kantoFirst
	ld a, c
	and a
	ld a, KANTO_PAGE
	jr nz, .page
	ld a, b
	and a
	jr z, .done ; nowhere to fly: the party menu is shown again
	ld a, JOHTO_PAGE
.page
	push af
	and a
	jr nz, .johto
	call JohtoFlyHasPoints ; the Kanto page turns to Johto only when Johto has a point: its last list byte says so
	ld a, 0
	rla
	ld [wFlyLocationsList + NUM_CITY_MAPS + 1], a ; (BuildFlyLocationsList leaves this byte alone)
	callfar LoadTownMap_FlyKanto
	jr .back
.johto
	call JohtoFlyPage
.back
	pop bc
	jr nc, .done
	ld a, b
	xor 1
	jr .page
.done
	pop af
	ldh [hTileAnimations], a
	ret

; ---------------------------------------------------------------- where the player is

; Out: a = the Johto landmark (1 .. NUM_JOHTO_LANDMARKS) of the map the player is on, 0 when the player is not in Johto (region 0, a Kanto
; landmark such as Route 26, a map with no landmark). A map of no landmark (a Pokemon Center's 2F) takes the one of the map before.
JohtoPlayerLandmark::
	ld a, [wCurRegion]
	dec a
	jr nz, .none
	ld a, [wCurMap] ; region: aware, region 1's attribute table
	call .landmarkOf
	and a
	jr nz, .got
	ld a, [wLastMap] ; region: aware, region 1 (a map id of the same region while no gateway was crossed)
	call .landmarkOf
.got
	cp NUM_JOHTO_LANDMARKS + 1
	ret c
.none
	xor a
	ret
.landmarkOf
	cp NUM_R1_MAPS
	jr nc, .noMap
	ld l, a
	ld h, 0
	add hl, hl
	add hl, hl
	ld de, Region1MapAttributes + 1
	add hl, de
	ld a, [hl]
	ret
.noMap
	xor a
	ret

; farcall'ed by the Kanto page after it drew the player: in Johto proper the player is not on Kanto's map. Hides the player's four sprites.
TownMapHideAwayPlayer::
	call JohtoPlayerLandmark
	and a
	ret z
	ld hl, wShadowOAMSprite36
	ld de, wShadowOAMBackupSprite36
	ld b, 4
.loop
	xor a
	ld [hl], a
	ld [de], a
	ld a, OBJ_SIZE
	add l
	ld l, a
	ld a, OBJ_SIZE
	add e
	ld e, a
	dec b
	jr nz, .loop
	ret

; ---------------------------------------------------------------- the page

; Loads the screen: Crystal's tiles and tilemap, the label bubble, the six palettes. LCD on and faded in at the end.
JohtoTownMapLoad:
	call GBPalWhiteOutWithDelay3
	call ClearScreen
	call UpdateSprites
	call DisableLCD
	ld hl, JohtoMapTiles
	ld de, vChars2 tile 0
	ld bc, JOHTO_MAP_NUM_TILES tiles
	call CopyData
	ld hl, JohtoMapBubbleTiles
	ld de, vChars2 tile TOWN_MAP_BUBBLE_FIRST_TILE
	ld bc, JohtoMapBubbleTilesEnd - JohtoMapBubbleTiles
	ld a, BANK(JohtoMapBubbleTiles)
	call FarCopyDataDouble
	ld hl, JohtoMapTilemap
	decoord 0, 0
	ld bc, SCREEN_WIDTH * SCREEN_HEIGHT
	call CopyData
	; the bubble that holds the name (Crystal's TownMapBubble): rows 0-2, columns 1-18
	hlcoord 1, 0
	ld a, TOWN_MAP_BUBBLE_FIRST_TILE
	ld [hli], a
	ld bc, SCREEN_WIDTH - 4
	ld a, ' '
	call FillMemory
	ld [hl], TOWN_MAP_BUBBLE_FIRST_TILE + 1
	hlcoord 1, 1
	ld bc, SCREEN_WIDTH - 2
	ld a, ' '
	call FillMemory
	hlcoord 1, 2
	ld a, TOWN_MAP_BUBBLE_FIRST_TILE + 2
	ld [hli], a
	ld bc, SCREEN_WIDTH - 4
	ld a, ' '
	call FillMemory
	ld [hl], TOWN_MAP_BUBBLE_FIRST_TILE + 3
	call EnableLCD
	ld b, SET_PAL_TOWN_MAP ; (it suspends the overworld's attribute map: GXT1Suspend)
	call RunPaletteCommand
	call JohtoTownMapSetPalettes
	call Delay3
	call GBPalNormal
	xor a
	ld [wAnimCounter], a
	inc a
	ld [wTownMapSpriteBlinkingEnabled], a
	ret

; Crystal's six palettes over BG palettes 0-5, the palette of each tile of the map in the tile-based palette map (SetPal_TownMap made it).
; No stack use while WRAM bank 2 is mapped.
JohtoTownMapSetPalettes:
	ld a, 2
	ldh [rWBK], a
	ld hl, JohtoTownMapPalettes
	ld de, W2_BgPaletteData
	ld c, 6 * 8
.pal
	ld a, [hli]
	ld [de], a
	inc de
	dec c
	jr nz, .pal
	ld hl, W2_TilesetPaletteMap
	ld b, 0 ; 256 entries
	xor a
.clear
	ld [hli], a
	dec b
	jr nz, .clear
	ld hl, JohtoTownMapTilePals
	ld de, W2_TilesetPaletteMap
	ld c, JOHTO_MAP_NUM_TILES
.tilePal
	ld a, [hli]
	ld [de], a
	inc de
	dec c
	jr nz, .tilePal
	ld hl, JohtoTownMapObjPalette ; the player's and the bird's sprites: Red's palette in both object palettes the sprites use (a Fly
	ld de, W2_SprPaletteData ; menu opens from the party menu, whose own object palettes are the Pokemon icons')
	ld c, 8
.objPal
	ld a, [hli]
	ld [de], a
	inc de
	dec c
	jr nz, .objPal
	ld hl, JohtoTownMapObjPalette
	ld c, 8
.objPal1
	ld a, [hli]
	ld [de], a
	inc de
	dec c
	jr nz, .objPal1
	ld a, 1
	ld [W2_ForceBGPUpdate], a
	ld [W2_ForceOBPUpdate], a
	xor a
	ldh [rWBK], a
	ret

JohtoTownMapObjPalette:
	RGB 27,31,27, 31,19,10, 31,07,01, 00,00,00 ; PAL_OW_RED (color/data/spritepalettes.asm)

; In: a = a Johto landmark (1 .. NUM_JOHTO_LANDMARKS). Out: b, c = the OAM Y and X of the top-left of a 16x16 sprite centred on its marker,
; hl = the address of its name pointer. Keeps de.
JohtoLandmarkPlace:
	dec a
	ld l, a
	ld h, 0
	add hl, hl
	add hl, hl
	push de
	ld de, JohtoLandmarks
	add hl, de
	pop de
	ld a, [hli]
	sub 8
	ld c, a
	ld a, [hli]
	sub 8
	ld b, a
	ret

; In: a = a first sprite tile, b, c = the OAM Y, X of its top-left, hl = the first of its four OAM entries (row-major tiles, as the Kanto page).
JohtoPutSprite:
	ld e, a
	ld d, 2
.row
	push bc
	ld a, b
	ld [hli], a
	ld a, c
	ld [hli], a
	ld a, e
	ld [hli], a
	inc e
	xor a
	ld [hli], a
	ld a, b
	ld [hli], a
	ld a, c
	add 8
	ld [hli], a
	ld a, e
	ld [hli], a
	inc e
	xor a
	ld [hli], a
	pop bc
	ld a, b
	add 8
	ld b, a
	dec d
	jr nz, .row
	ret

; In: a = a landmark. The player's four sprites (OAM 36-39, which the blinking leaves alone) at its marker, in the shadow and the backup OAM.
JohtoDrawPlayer:
	call JohtoLandmarkPlace
	ld hl, wShadowOAMSprite36
	xor a ; the player's standing sprite is tiles 0-3
	call JohtoPutSprite
	ld hl, wShadowOAMSprite36
	ld de, wShadowOAMBackupSprite36
	ld bc, OBJ_SIZE * 4
	jp CopyData

; ---------------------------------------------------------------- the Town Map item, Johto's page

; Out: carry = the player pressed LEFT or RIGHT (the other page), else A or B left it.
JohtoTownMapPage:
	call JohtoTownMapLoad
	ld hl, wUpdateSpritesEnabled
	ld a, [hl]
	push af
	ld [hl], $ff
	push hl
	ld a, 1
	ldh [hJoy7], a
	ld hl, vSprites tile BIRD_BASE_TILE
	ld de, TownMapCursor
	lb bc, BANK(TownMapCursor), (TownMapCursorEnd - TownMapCursor) / TILE_1BPP_SIZE
	call CopyVideoDataDouble
	call JohtoPlayerLandmark
	ld [wJTMCursor], a
	and a
	jr z, .firstLandmark
	call JohtoDrawPlayer
	jr .show
.firstLandmark
	ld a, 1
	ld [wJTMCursor], a
.show
	call JohtoTownMapShowCursor
.input
	callfar TownMapSpriteBlinkingAnimation
	call JoypadLowSensitivity
	ldh a, [hJoy5]
	ld b, a
	and PAD_A | PAD_B | PAD_UP | PAD_DOWN | PAD_LEFT | PAD_RIGHT
	jr z, .input
	ld a, SFX_TINK
	call PlaySound
	bit B_PAD_UP, b
	jr nz, .up
	bit B_PAD_DOWN, b
	jr nz, .down
	xor a
	ld [wTownMapSpriteBlinkingEnabled], a
	ldh [hJoy7], a
	ld [wAnimCounter], a
	ld a, b
	and PAD_LEFT | PAD_RIGHT
	jr nz, .otherPage
	callfar ExitTownMap
	call ReloadTilesetTilePatterns ; the map's tiles over numbers $00-$35 were Crystal's map (a Johto tileset uses them, so does Kanto's)
	pop hl
	pop af
	ld [hl], a
	and a ; no carry: the Town Map is closed
	ret
.otherPage
	call ClearSprites
	call GBPalWhiteOutWithDelay3
	call ReloadTilesetTilePatterns
	pop hl
	pop af
	ld [hl], a
	scf
	ret
.up
	ld a, [wJTMCursor]
	inc a
	cp NUM_JOHTO_LANDMARKS + 1
	jr nz, .store
	ld a, 1
	jr .store
.down
	ld a, [wJTMCursor]
	dec a
	jr nz, .store
	ld a, NUM_JOHTO_LANDMARKS
.store
	ld [wJTMCursor], a
	call JohtoTownMapShowCursor
	jr .input

; The cursor (sprite 4, the pair of the blinking) at the marker of landmark [wJTMCursor] and its name in the bubble's second row.
JohtoTownMapShowCursor:
	ld a, [wJTMCursor]
	call JohtoLandmarkPlace
	push hl
	ld hl, wShadowOAMSprite04
	ld a, BIRD_BASE_TILE
	call JohtoPutSprite
	ld hl, wShadowOAMSprite04
	ld de, wShadowOAMBackupSprite04
	ld bc, OBJ_SIZE * 4
	call CopyData
	pop hl
	jp JohtoPrintLandmarkName

; In: hl = the address of a landmark's name pointer. Prints it in the bubble's second row (the previous name cleared).
JohtoPrintLandmarkName:
	ld a, [hli]
	ld e, a
	ld d, [hl]
	push de
	hlcoord 2, 1
	lb bc, 1, SCREEN_WIDTH - 4
	call ClearScreenArea
	pop de
	hlcoord 2, 1
	jp PlaceString

; ---------------------------------------------------------------- Fly, Johto's page

; Carry set when the player has flown to at least one fly point of Johto. Reads the four flag bytes of the Johto block into wBuffer[0-3].
JohtoFlyReadFlags:
	callfar SelectGXExtSRAM
	ld hl, sGXJohto + JOHTO_FLYPOINT_FLAGS
	ld de, wBuffer
	ld c, 4
.copy
	ld a, [hli]
	ld [de], a
	inc de
	dec c
	jr nz, .copy
	callfar CloseGXExtSRAM
	ret

; Out: carry set when a fly point of Johto has been visited. Clobbers all (wBuffer 0-3 get the flag bytes).
JohtoFlyHasPoints::
	call JohtoFlyReadFlags
	ld de, JohtoFlyPoints
	ld b, NUM_JOHTO_FLYPOINTS
.loop
	ld a, [de]
	inc de
	ld l, a
	ld h, 0
	push de
	ld de, wBuffer
	add hl, de
	pop de
	ld a, [de]
	inc de
	inc de
	inc de
	and [hl]
	jr nz, .yes
	dec b
	jr nz, .loop
	and a
	ret
.yes
	scf
	ret

; wFlyLocationsList (between its two $ff) = the fly point numbers visited, NOT_VISITED for the others, like Kanto's list of town maps.
JohtoFlyBuildList:
	call JohtoFlyReadFlags
	ld hl, wFlyAnimUsingCoordList
	ld [hl], $ff
	inc hl
	ld de, JohtoFlyPoints
	ld b, 0
.loop
	ld a, [de]
	inc de
	push de
	push hl
	ld e, a
	ld d, 0
	ld hl, wBuffer
	add hl, de
	ld c, [hl] ; the flag byte
	pop hl
	pop de
	ld a, [de] ; the mask
	inc de
	inc de ; the landmark
	inc de ; the map
	and c
	ld a, NOT_VISITED
	jr z, .store
	ld a, b
.store
	ld [hli], a
	inc b
	ld a, b
	cp NUM_JOHTO_FLYPOINTS
	jr nz, .loop
	ld [hl], $ff
	ret

; In: a = a fly point number. Out: hl = its row of JohtoFlyPoints.
JohtoFlyPointRow:
	ld l, a
	ld h, 0
	add hl, hl
	add hl, hl
	ld de, JohtoFlyPoints
	add hl, de
	ret

; Out: carry = LEFT or RIGHT asked for Kanto's page (only when a town of Kanto can be flown to), else A or B left it (A: the flags of the Fly warp).
JohtoFlyPage:
	call JohtoFlyBuildList
	call JohtoTownMapLoad
	ld hl, wUpdateSpritesEnabled
	ld a, [hl]
	push af
	ld [hl], $ff
	push hl
	call ClearSprites
	call LoadPlayerSpriteGraphics
	call LoadFontTilePatterns
	ld de, BirdSprite
	ld hl, vSprites tile BIRD_BASE_TILE
	lb bc, BANK(BirdSprite), 12
	call CopyVideoData
	hlcoord 2, 0
	ld de, JohtoFlyWhereText
	call PlaceString
	hlcoord 18, 1
	ld [hl], TOWN_MAP_BUBBLE_FIRST_TILE + 4 ; the up and down arrows
	call JohtoPlayerLandmark
	and a
	call nz, JohtoDrawPlayer
	ld a, NUM_JOHTO_FLYPOINTS - 1 ; the cursor starts on the first fly point visited (New Bark Town, in a game that played Johto's start)
	ld [wJTMCursor], a
	call JohtoFlyNext
.show
	call JohtoFlyShow
.input
	call DelayFrame
	call JoypadLowSensitivity
	ldh a, [hJoy5]
	ld b, a
	and PAD_A | PAD_B | PAD_UP | PAD_DOWN | PAD_LEFT | PAD_RIGHT
	jr z, .input
	bit B_PAD_A, b
	jr nz, .pressedA
	ld a, SFX_TINK
	call PlaySound
	bit B_PAD_UP, b
	jr nz, .up
	bit B_PAD_DOWN, b
	jr nz, .down
	bit B_PAD_B, b
	jr nz, .leave
	call JohtoKantoFlyHasPoints ; LEFT or RIGHT
	jr nc, .input
	xor a
	ld [wTownMapSpriteBlinkingEnabled], a
	call ClearSprites
	call GBPalWhiteOutWithDelay3
	call ReloadTilesetTilePatterns
	pop hl
	pop af
	ld [hl], a
	scf
	ret
.pressedA
	ld a, SFX_HEAL_AILMENT
	call PlaySound
	ld a, [wJTMCursor]
	call JohtoFlyPointRow
	inc hl
	inc hl
	inc hl
	ld a, [hl]
	ld [wDestinationMap], a
	ld hl, wStatusFlags6
	set BIT_FLY_WARP, [hl]
	ASSERT wStatusFlags6 + 1 == wStatusFlags7
	inc hl
	set BIT_USED_FLY, [hl]
	set BIT_FLY_TO_JOHTO, [hl]
.leave
	xor a
	ld [wTownMapSpriteBlinkingEnabled], a
	call GBPalWhiteOutWithDelay3
	call ReloadTilesetTilePatterns
	pop hl
	pop af
	ld [hl], a
	and a
	ret
.up
	call JohtoFlyNext
	call JohtoFlyShow
	jr .input
.down
	call JohtoFlyPrevious
	call JohtoFlyShow
	jr .input

JohtoFlyWhereText:
	db "Où ?@"

; Carry set when a town of Kanto has been visited (the Fly page of Kanto can open).
JohtoKantoFlyHasPoints:
	ld a, [wTownVisitedFlag]
	ld hl, wTownVisitedFlag + 1
	or [hl]
	ret z ; no carry
	scf
	ret

; [wJTMCursor] = the next visited fly point (the list wraps), or the previous one.
JohtoFlyNext:
	ld a, [wJTMCursor]
.loop
	inc a
	cp NUM_JOHTO_FLYPOINTS
	jr c, .inList
	xor a
.inList
	call JohtoFlyNotVisited
	jr z, .loop
	ld [wJTMCursor], a
	ret

JohtoFlyPrevious:
	ld a, [wJTMCursor]
.loop
	and a
	jr nz, .dec
	ld a, NUM_JOHTO_FLYPOINTS
.dec
	dec a
	call JohtoFlyNotVisited
	jr z, .loop
	ld [wJTMCursor], a
	ret

; In: a = a fly point number. Z set if it has NOT been visited (its byte of wFlyLocationsList is NOT_VISITED). Keeps a.
JohtoFlyNotVisited:
	push bc
	push hl
	ld c, a
	ld b, 0
	ld hl, wFlyLocationsList
	add hl, bc
	ld a, [hl]
	cp NOT_VISITED
	ld a, c
	pop hl
	pop bc
	ret

; The bird (sprite 32, as Kanto's Fly) at the marker of fly point [wJTMCursor] and its name in the bubble's second row.
JohtoFlyShow:
	ld a, [wJTMCursor]
	call JohtoFlyPointRow
	inc hl
	inc hl
	ld a, [hl] ; the landmark
	call JohtoLandmarkPlace
	push hl
	ld hl, wShadowOAMSprite32
	ld a, BIRD_BASE_TILE
	call JohtoPutSprite
	ld hl, wShadowOAMSprite32
	ld de, wShadowOAMBackupSprite32
	ld bc, OBJ_SIZE * 4
	call CopyData
	pop hl
	jp JohtoPrintLandmarkName

INCLUDE "data/maps/johto/landmarks.asm"
INCLUDE "data/maps/johto/town_map_palettes.asm"

JohtoMapTiles:
	INCBIN "gfx/town_map/johto_map.2bpp"
JohtoMapTilesEnd:
	ASSERT (JohtoMapTilesEnd - JohtoMapTiles) == JOHTO_MAP_NUM_TILES * TILE_SIZE, "johto_map.png: JOHTO_MAP_NUM_TILES"
JohtoMapTilemap:
	INCBIN "gfx/town_map/johto_map.bin"
JohtoMapBubbleTiles:
	INCBIN "gfx/town_map/johto_label.1bpp"
JohtoMapBubbleTilesEnd:
