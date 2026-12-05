; The region switch, Lot 10.5b (docs/regions.md). Every build since the Johto release enablement (Lot 16).
;
; wCurRegion (saved, Main Data) picks the table set a map id is looked up in: 1 = Johto, anything else = Kanto. The
; Kanto tables are untouched. Region 1 has its own, in this section, indexed by the region's own dense ids
; (constants/johto_map_constants.asm). Reached through `rst $30` hooks at the places of the map loader that read a
; table by map id, so the switch costs 2 bytes of ROM0 a site (docs/regions.md has the list).

; ---------------------------------------------------------------- region 1 tables, indexed by map id

Region1MapBanks:
	table_width 1, Region1MapBanks
	r1_banks ; Lot 12.4: the 224 maps of region 1 (data/maps/johto/r1_maps.inc)
IF DEF(_DEBUG)
	db BANK(GxjTestA_h)
	db BANK(GxjTestB_h)
ELSE
	db BANK(Region1NoScript) ; GXJ_TEST_A, _B: not in the release (no map reaches them)
	db BANK(Region1NoScript)
ENDC
	assert_table_length NUM_R1_MAPS

Region1MapHeaders:
	table_width 2, Region1MapHeaders
	r1_headers
IF DEF(_DEBUG)
	dw GxjTestA_h
	dw GxjTestB_h
ELSE
	dw Region1NoScript
	dw Region1NoScript
ENDC
	assert_table_length NUM_R1_MAPS

Region1MapSongs:
	table_width 1, Region1MapSongs
	r1_songs
	db MUSIC_ELMS_LAB      ; GXJ_TEST_A
	db MUSIC_NEW_BARK_TOWN ; GXJ_TEST_B
	assert_table_length NUM_R1_MAPS

; What each map is: Crystal's map attributes that outdoor tests, the palette, the town map and the sprite code read
; (docs/johto-map-header-v2.md 3.3), 4 bytes a map. 12.1 reads byte 0 (the environment: Fly, Teleport, Dig, Escape Rope, the
; bike, the outdoor tests); the rest is for 12.2-12.6 and the converter (12.4) writes all of it for the 224 maps.
;   +0 bits 0-2 environment (R1_ENV_*), bits 4-6 palette mode (R1_PAL_*), bit 7 the follower takes palette 7
;   +1 landmark (Crystal's LANDMARK_*)   +2 bits 4-7 roof (0 = none, else ROOF_* + 1), bits 0-3 fishing group
;   +3 the index of the map's sprite list (12.3)
; (the LANDMARK_* and FISHGROUP_* values are Crystal's, constants/johto_r1_consts.asm)

MACRO region1_map ; environment, palette mode, follower palette 7, landmark, roof, fishing group, sprite list
	db (\1) | (\2) << 4 | (\3) << 7
	db \4
	db (\5) << 4 | (\6)
	db \7
ENDM

Region1MapAttributes::
	table_width 4, Region1MapAttributes
	r1_attributes
	region1_map R1_ENV_INDOOR, R1_PAL_DAY,  0, LANDMARK_NEW_BARK_TOWN, 0, FISHGROUP_SHORE, $ff ; GXJ_TEST_A (12.3 debug)
	region1_map R1_ENV_INDOOR, R1_PAL_DAY,  0, LANDMARK_NEW_BARK_TOWN, 0, FISHGROUP_SHORE, $ff ; GXJ_TEST_B (12.3 debug)
	assert_table_length NUM_R1_MAPS

; Where Fly, Escape Rope, Dig, Teleport and a blackout put the player in region 1: Region1FlyWarpDataPtr, in data/maps/johto/fly_points.asm
; (Lot 12.5: Crystal's spawn points, made by the converter r1_townmap.py).

; Where a gateway warp lands: region, map id, warp index (0-based: the warp_event number - 1). In the order of the GATEWAY_* constants
; (constants/johto_r1_consts.asm, the converter's: data/maps/johto/r1_maps.inc).
RegionGateways:
	table_width 3, RegionGateways
	r1_gateways
	assert_table_length NUM_GATEWAYS

; The tileset ids of region 1, in the order of the rows of Region1TilesetRows (data/tilesets/tileset_headers.asm: the
; rows are in the bank of LoadTilesetHeader, which reads them after its hook). A region's tileset ids are its own; here
; they are the ids of the GX tilesets whose colours, door tiles and behaviour the map borrows (docs/regions.md).
Region1TilesetIDs:
	db OVERWORLD, REDS_HOUSE_2, HOUSE, LAB
	db -1 ; end

; A table a hook or a farcall hands back by pointer is read after the return, with the CALLER's bank mapped: it must be
; in the bank of the code that reads it (a table in the hook's own bank is read as garbage). Link-time checks.
ASSERT BANK(Region1TilesetRows) == BANK(LoadTilesetHeader), "Region1TilesetRows: not in the bank of LoadTilesetHeader"
ASSERT BANK(Region1DoorTileIDPointers) == BANK(IsPlayerStandingOnDoorTile), "Region1DoorTileIDPointers: wrong bank"
ASSERT BANK(Region1WarpTileIDPointers) == BANK(IsPlayerStandingOnDoorTileOrWarpTile), "Region1WarpTileIDPointers: wrong bank"
ASSERT BANK(Region1MapPaletteAssignments) == BANK(LoadTilesetPalette), "Region1MapPaletteAssignments: wrong bank"

; ---------------------------------------------------------------- hooks

; HOOK_REGION_BANK, in SwitchToMapRomBank. In: a = the bank of Kanto's map c, c = the map id. Out: a = the bank of
; region 1's map c when wCurRegion = 1 (an id the region does not have is left alone). Keeps all but a, b, hl.
RegionBankHook:
	ld b, a
	ld a, [wCurRegion]
	cp REGION_JOHTO
	ld a, b
	ret nz
	ld a, c
	cp NUM_R1_MAPS
	ld a, b
	ret nc
	ld b, 0
	ld hl, Region1MapBanks
	add hl, bc
	ld a, [hl]
	ret

; HOOK_REGION_HEADER, in LoadMapHeader. In: hl = the header pointer Kanto's table gave for wCurMap. Out: region 1's
; when wCurRegion = 1. Keeps all but a, hl.
RegionHeaderHook:
	ld a, [wCurRegion]
	cp REGION_JOHTO
	ret nz
	ld a, [wCurMap] ; region: aware, this is region 1's header table
	cp NUM_R1_MAPS
	ret nc
	push bc
	ld c, a
	ld b, 0
	ld hl, Region1MapHeaders
	add hl, bc
	add hl, bc ; two bytes a map: 16 bits (Lot 12.4: the 224 ids pass $7f, `add a` overflowed)
	ld a, [hli]
	ld h, [hl]
	ld l, a
	pop bc
	ret

; HOOK_REGION_SONG, in LoadMapHeader after it stored Kanto's song of wCurMap in wMapMusicSoundID. Keeps all but a.
RegionSongHook:
	ld a, [wCurRegion]
	cp REGION_JOHTO
	ret nz
	ld a, [wCurMap] ; region: aware, this is region 1's song table
	cp NUM_R1_MAPS
	ret nc
	push hl
	push bc
	ld c, a
	ld b, 0
	ld hl, Region1MapSongs
	add hl, bc
	ld a, [hl]
	ld [wMapMusicSoundID], a
	pop bc
	pop hl
	ret

; HOOK_REGION_GATEWAY, at the top of WarpFound2 (bc = the warps left to check, kept). A warp whose destination map is
; GATEWAY names a gateway in its destination warp: region, map and warp come from RegionGateways, and the engine
; goes on as for an ordinary warp to that map. wFollowerMap is forgotten: the same id in two regions is not the same
; map. Keeps bc, de, hl.
RegionGatewayHook:
	ldh a, [hWarpDestinationMap]
	cp GATEWAY
	jr z, .gateway
	push bc ; GX 12.2b: a warp from a pit tile is a fall (engine/overworld/johto_field.asm)
	push hl
	farcall JohtoPitFall
	pop hl
	pop bc
	ret
.gateway
	ld a, [wDestinationWarpID]
	cp NUM_GATEWAYS
	jr c, .known
	ld a, LAST_MAP ; a data error: the warp leads back to the previous map, not to map $FE
	ldh [hWarpDestinationMap], a
	ret
.known
	push hl
	push bc
	ld c, a
	add a
	add c
	ld c, a
	ld b, 0
	ld hl, RegionGateways
	add hl, bc
	ld a, [hli]
	ld [wCurRegion], a
	ld a, [hli]
	ldh [hWarpDestinationMap], a
	ld a, [hl]
	ld [wDestinationWarpID], a
	ld a, $ff
	ld [wFollowerMap], a
	pop bc
	pop hl
	ret

; HOOK_REGION_TILESET, in LoadTilesetHeader after hl = Tilesets + 12 * wCurMapTileset. Out: hl = the row of region
; 1's table when wCurRegion = 1 (the Kanto row when the region has no such tileset). Keeps all but a, hl.
RegionTilesetHook:
	ld a, [wCurRegion]
	cp REGION_JOHTO
	ret nz
	push bc
	push hl
	ld a, [wCurMapTileset]
	call RegionTilesetRow
	jr c, .notFound
	inc sp ; the Kanto row is not needed
	inc sp
	pop bc
	ret
.notFound
	pop hl
	pop bc
	ret

; HOOK_REGION_OUTSIDE and HOOK_REGION_BIKE: the region-1 branches of CheckIfInOutsideMap and IsBikeRidingAllowed
; (home/overworld.asm), moved out of ROM0 (HOME budget, GX 12.3 hook sites). The sites test wCurRegion; the environment
; of the map is Crystal's CheckOutdoorMap / the bike's rule. Keep bc, de, hl.
RegionOutsideHook:
	call GetR1Environment
	cp R1_ENV_ROUTE
	ret z
	cp R1_ENV_TOWN
	ret

RegionBikeHook:
	call GetR1Environment
	cp R1_ENV_TOWN
	jr z, .allowed
	cp R1_ENV_ROUTE
	jr z, .allowed
	cp R1_ENV_CAVE
	jr z, .allowed
	cp R1_ENV_GATE
	jr z, .allowed
	and a
	ret
.allowed
	scf
	ret

; In: a = a tileset id. Out: carry reset and hl = its row of Region1TilesetRows, or carry set. Keeps de.
RegionTilesetRow:
	ld hl, Region1TilesetIDs
	ld b, a
	ld c, 0 ; the index of the id
.loop
	ld a, [hli]
	cp $ff
	jr z, .notFound
	cp b
	jr z, .found
	inc c
	jr .loop
.found
	ld hl, Region1TilesetRows
	ld a, c
	and a
	ret z ; (carry reset: the first row)
.nextRow
	ld b, 12
.rowLoop
	inc hl
	dec b
	jr nz, .rowLoop
	dec c
	jr nz, .nextRow
	and a
	ret
.notFound
	scf
	ret

; farcall'ed by SavedMapGuard (a farcall clobbers a, b, c and hl on the way in: the arguments go in d). In: d = a map id.
; Out: hl = its header, e = its bank, carry set if region 1 has no such map. Keeps d.
RegionMapHeader::
	ld a, d
	cp NUM_R1_MAPS
	jr nc, .unknown
	ld c, d
	ld b, 0
	ld hl, Region1MapBanks
	add hl, bc
	ld e, [hl]
	ld hl, Region1MapHeaders
	add hl, bc
	add hl, bc
	ld a, [hli]
	ld h, [hl]
	ld l, a
	and a
	ret
.unknown
	scf
	ret

; farcall'ed by SavedMapPlace. In: d = a tileset id. Out: hl = its row of Region1TilesetRows (the bank is
; BANK(Region1TilesetRows)), carry set if the region has no such tileset.
RegionTilesetRowFar::
	ld a, d
	jr RegionTilesetRow

; farcall'ed by PrepareForSpecialWarp (the arguments go in d: a farcall clobbers a, b, c and hl on the way in). In: d = a
; region-1 map id. Out: the 6 bytes of its fly warp copied to wCurrentTileBlockMapViewPointer and carry reset, or carry
; set if the map is not a heal point or a fly point of region 1.
RegionFlyWarpCopy::
	ld hl, Region1FlyWarpDataPtr
.loop
	ld a, [hli]
	cp -1
	jr z, .notFound
	cp d
	jr z, .found
	inc hl ; the 0 byte and the pointer
	inc hl
	inc hl
	jr .loop
.found
	inc hl
	ld a, [hli]
	ld h, [hl]
	ld l, a
	ld de, wCurrentTileBlockMapViewPointer
	ld c, 6
.copy
	ld a, [hli]
	ld [de], a
	inc de
	dec c
	jr nz, .copy
	and a
	ret
.notFound
	scf
	ret
