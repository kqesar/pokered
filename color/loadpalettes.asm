INCLUDE "color/data/map_palettes.asm"
INCLUDE "color/data/map_palette_sets.asm"
INCLUDE "color/data/map_palette_assignments.asm"
INCLUDE "color/data/roofpalettes.asm"
INCLUDE "color/data/period_palettes.asm"

DEF TILESET_SIZE EQU $60

; Load colors for new map and tile placement
LoadTilesetPalette:
	push bc
	push de
	push hl
	ldh a, [rWBK]
	ld d, a
	xor a
	ldh [rWBK], a
	ld a, [wCurMapTileset] ; Located in wram bank 1
	cp FIRST_JOHTO_TILESET ; GX 12.2: a Johto tileset takes OVERWORLD's set and map here (JohtoT1LoadPalettes overrides below)
	jr c, .gxTileset
	xor a
.gxTileset
IF DEF(_DEBUG)
	ld b, a
	ld a, [wCurRegion] ; GX 10.5b: bit 7 of the saved tileset id says "region 1" for the palette map below
	dec a
	ld a, b
	jr nz, .tilesetOfRegion
	set 7, a
.tilesetOfRegion
ENDC
	ld b, a
	ld a, $02
	ldh [rWBK], a
	push de ; push previous wram bank

	ld a, 1
	ld [W2_TileBasedPalettes], a

	ld a, b ; Get wCurMapTileset
	push af
IF DEF(_DEBUG)
	and $7f
ENDC
	ld hl, MapPaletteSets
	ld b, 0
	ld c, a
	add hl, bc
	add hl, bc
	ld a, [hli]
	ld e, a
	ld a, [hl]
	ld d, a
	ld hl, W2_BgPaletteData ; palette data to be copied to wram at hl
	ld b, $08
.nextPalette
	ld c, $08
	ld a, [de] ; # at de is the palette index for MapPalettes
	inc de
	push de
	ld d, 0
	ld e, a
	sla e
	rl d
	sla e
	rl d
	sla e
	rl d
	push hl
	ld hl, MapPalettes
	add hl, de
	ld d, h
	ld e, l ; de now points to map's palette data
	pop hl
.nextColor
	ld a, [de]
	inc de
	ld [hli], a
	dec c
	jr nz, .nextColor
	pop de
	dec b
	jr nz, .nextPalette

	; Start copying palette assignments
	pop af ; Retrieve wCurMapTileset
IF DEF(_DEBUG)
	ld hl, MapPaletteAssignments
	bit 7, a
	jr z, .palMapOfKanto
	and $7f
	ld hl, Region1MapPaletteAssignments
.palMapOfKanto
ELSE
	ld hl, MapPaletteAssignments
ENDC
	ld b, 0
	ld c, a
	add hl, bc
	add hl, bc
	ld a, [hli]
	ld e, a
	ld a, [hl]
	ld d, a
	ld hl, W2_TilesetPaletteMap
	ld b, TILESET_SIZE
.copyLoop
	ld a, [de]
	inc de
	ld [hli], a
	dec b
	jr nz, .copyLoop

	; Set the remaining values to 7 for text
	ld b, $100 - TILESET_SIZE
	ld a, 7
.fillLoop
	ld [hli], a
	dec b
	jr nz, .fillLoop

	; There used to be special-case code for tile $78 here (pokeball in pc), but now
	; it uses palette 7 as well. Those areas still need to load the variant of the
	; textbox palette (PC_POKEBALL_PAL).

	; Switch to wram bank 1 just to read wCurMap
	xor a
	ldh [rWBK], a
	ld_kanto_map ; region: Kanto id (CELADON_MART_ROOF, in the bank 1 window)
	ld b, a
	ld a, 2
	ldh [rWBK], a

	; Check for celadon mart roof (make the "outside" blue)
	ld a, b
	cp CELADON_MART_ROOF
	jr nz, .notCeladonRoof
	ld a, PAL_BG_WATER
	ld hl, W2_TilesetPaletteMap + $4b
	ld [hli], a
	ld [hli], a
	ld [hli], a
	ld [hli], a
	ld [hli], a
.notCeladonRoof
	; Check for celadon 1st floor (change bench color from blue to yellow)
	ld a, b
	cp CELADON_MART_1F
	jr nz, .notCeladon1st
	ld hl, W2_TilesetPaletteMap + $07
	ld a, PAL_BG_YELLOW
	ld [hli], a
	ld [hli], a
	ld l, $17
	ld [hli], a
	ld [hli], a
.notCeladon1st

	; GX 10.6b: Crystal's morning / night colours (GBC colour style, outdoor maps)
	call ApplyPeriodRows

	; Retrieve former wram bank
	pop af
	ld b, a

	xor a
	ldh [rWBK], a
	ld a, [wCurMapTileset]
	ld c, a

	ld a, b
	ldh [rWBK], a ; Restore previous wram bank

	ld a, c
	and a ; Check whether tileset 0 is loaded
	call z, LoadTownPalette
	cp PLATEAU ; tileset 0 isn't the only outside tileset
	call z, LoadTownPalette
	ldh a, [rWBK] ; GX 12.2: a Johto tileset's own colours (the routine keeps this bank mapped)
	ld d, a
	farcall JohtoT1LoadPalettes

	pop hl
	pop de
	pop bc
	ret

; Towns have different roof colors while using the same tileset
LoadTownPalette:
	ldh a, [rWBK]
	ld b, a
	xor a
	ldh [rWBK], a

	; Get the current map.
	ld a, [wCurMap] ; region: aware, the roof index is shifted in region 1 just below
IF DEF(_DEBUG)
	ld c, a
	ld a, [wCurRegion] ; GX 10.5b: region 1's roof colours follow Kanto's in RoofPalettes
	dec a
	ld a, c
	jr nz, .roofOfKanto
	add FIRST_INDOOR_MAP
.roofOfKanto
ENDC
	ld c, a
	cp ROUTE_6 ; Route 6 has 2 rows in saffron city; check if player is there or not.
	jr nz, .notRoute6
	ld a, [wYCoord]
	cp 2
	jr nc, .notRoute6
	ld c, SAFFRON_CITY
.notRoute6
	ld a, c
	add a
	ld c, a

	ld a, $02
	ldh [rWBK], a
	push bc ; push previous wram bank

	push de
	push hl
	ld hl, RoofPalettes
	ld b, 0
	add hl, bc
	ld e, [hl]
	inc hl
	ld d, [hl]
; GX 10.6b: each roof is its day pair, then Crystal's night pair (bank 2 is mapped here)
	ld a, [W2_PeriodRows]
	and a
	jr z, .roofPair
	bit 0, a ; odd = morning: the day pair
	jr nz, .roofPair
	ld a, e
	add 4
	ld e, a
	jr nc, .roofPair
	inc d
.roofPair
	ld hl, W2_BgPaletteData + $32
	ld b, $04
.copyLoop
	ld a, [de]
	inc de
	ld [hli], a
	dec b
	jr nz, .copyLoop
	pop hl
	pop de

	ld a, [wCurMap] ; region: Kanto-only, W2_TownMapLoaded is written and never read
	ld [W2_TownMapLoaded], a

	pop af
	ldh [rWBK], a ; Restore wram bank
	ret

IF DEF(_DEBUG)
; GX 10.5b: region 1's per-tile palette maps, from the converter (gfx/tilesets/johto/*_palmap.asm), indexed like
; MapPaletteAssignments by the tileset id the subset borrows: the other ids keep Kanto's map. The colours still come
; from MapPaletteSets (the GX set the subset names), only the roof pair of New Bark Town is Crystal's.
Region1MapPaletteAssignments:
	table_width 2, Region1MapPaletteAssignments
	dw JohtoNewBarkPalMap   ; OVERWORLD
	dw RedsHouse1PalMap     ; REDS_HOUSE_1
	dw MartPalMap           ; MART
	dw ForestPalMap         ; FOREST
	dw RoomPlayers2FPalMap  ; REDS_HOUSE_2
	dw DojoPalMap           ; DOJO
	dw PokecenterPalMap     ; POKECENTER
	dw GymPalMap            ; GYM
	dw HousePlayers1FPalMap ; HOUSE
	dw ForestGatePalMap     ; FOREST_GATE
	dw MuseumPalMap         ; MUSEUM
	dw UndergroundPalMap    ; UNDERGROUND
	dw GatePalMap           ; GATE
	dw ShipPalMap           ; SHIP
	dw ShipPortPalMap       ; SHIP_PORT
	dw CemeteryPalMap       ; CEMETERY
	dw InteriorPalMap       ; INTERIOR
	dw CavernPalMap         ; CAVERN
	dw LobbyPalMap          ; LOBBY
	dw MansionPalMap        ; MANSION
	dw LabElmPalMap         ; LAB
	dw ClubPalMap           ; CLUB
	dw FacilityPalMap       ; FACILITY
	dw PlateauPalMap        ; PLATEAU
	assert_table_length NUM_TILESETS

JohtoNewBarkPalMap:
	INCLUDE "gfx/tilesets/johto/johto_newbark_palmap.asm"
LabElmPalMap:
	INCLUDE "gfx/tilesets/johto/lab_elm_palmap.asm"
HousePlayers1FPalMap:
	INCLUDE "gfx/tilesets/johto/house_players_1f_palmap.asm"
RoomPlayers2FPalMap:
	INCLUDE "gfx/tilesets/johto/room_players_2f_palmap.asm"
ENDC
