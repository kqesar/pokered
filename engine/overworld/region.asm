; The region switch, Lot 10.5b (docs/regions.md). DEBUG ROM ONLY: main.asm includes this file under IF DEF(_DEBUG).
;
; wCurRegion (saved, Main Data) picks the table set a map id is looked up in: 1 = Johto, anything else = Kanto. The
; Kanto tables are untouched. Region 1 has its own, in this section, indexed by the region's own dense ids
; (constants/johto_map_constants.asm). Reached through `rst $30` hooks at the places of the map loader that read a
; table by map id, so the switch costs 2 bytes of ROM0 a site (docs/regions.md has the list).

; ---------------------------------------------------------------- region 1 tables, indexed by map id

Region1MapBanks:
	table_width 1, Region1MapBanks
	db BANK(NewBarkTown_h)
	t1_banks
	db BANK(ElmsLab_h)
	db BANK(PlayersHouse1F_h)
	db BANK(PlayersHouse2F_h)
	db BANK(GxjTestA_h)
	db BANK(GxjTestB_h)
	assert_table_length NUM_R1_MAPS

Region1MapHeaders:
	table_width 2, Region1MapHeaders
	dw NewBarkTown_h
	t1_headers
	dw ElmsLab_h
	dw PlayersHouse1F_h
	dw PlayersHouse2F_h
	dw GxjTestA_h
	dw GxjTestB_h
	assert_table_length NUM_R1_MAPS

Region1MapSongs:
	table_width 1, Region1MapSongs
	db MUSIC_NEW_BARK_TOWN ; NEW_BARK_TOWN
	t1_songs
	db MUSIC_ELMS_LAB      ; ELMS_LAB
	db MUSIC_NEW_BARK_TOWN ; PLAYERS_HOUSE_1F (Crystal's choice)
	db MUSIC_NEW_BARK_TOWN ; PLAYERS_HOUSE_2F
	db MUSIC_ELMS_LAB      ; GXJ_TEST_A
	db MUSIC_NEW_BARK_TOWN ; GXJ_TEST_B
	assert_table_length NUM_R1_MAPS

; What each map is: Crystal's map attributes that outdoor tests, the palette, the town map and the sprite code read
; (docs/johto-map-header-v2.md 3.3), 4 bytes a map. 12.1 reads byte 0 (the environment: Fly, Teleport, Dig, Escape Rope, the
; bike, the outdoor tests); the rest is for 12.2-12.6 and the converter (12.4) writes all of it for the 224 maps.
;   +0 bits 0-2 environment (R1_ENV_*), bits 4-6 palette mode (R1_PAL_*), bit 7 the follower takes palette 7
;   +1 landmark (Crystal's LANDMARK_*)   +2 bits 4-7 roof (0 = none, else ROOF_* + 1), bits 0-3 fishing group
;   +3 the index of the map's sprite list (12.3)
DEF LANDMARK_NEW_BARK_TOWN EQU 1
DEF FISHGROUP_SHORE EQU 1
DEF FISHGROUP_OCEAN EQU 2

MACRO region1_map ; environment, palette mode, follower palette 7, landmark, roof, fishing group, sprite list
	db (\1) | (\2) << 4 | (\3) << 7
	db \4
	db (\5) << 4 | (\6)
	db \7
ENDM

Region1MapAttributes::
	table_width 4, Region1MapAttributes
	region1_map R1_ENV_TOWN,   R1_PAL_AUTO, 0, LANDMARK_NEW_BARK_TOWN, 0, FISHGROUP_OCEAN, 0 ; NEW_BARK_TOWN
	t1_attributes ; 12.2: the T1 debug maps, ids 1-6
	region1_map R1_ENV_INDOOR, R1_PAL_DAY,  0, LANDMARK_NEW_BARK_TOWN, 0, FISHGROUP_SHORE, 0 ; ELMS_LAB
	region1_map R1_ENV_INDOOR, R1_PAL_DAY,  0, LANDMARK_NEW_BARK_TOWN, 0, FISHGROUP_SHORE, 0 ; PLAYERS_HOUSE_1F
	region1_map R1_ENV_INDOOR, R1_PAL_DAY,  0, LANDMARK_NEW_BARK_TOWN, 0, FISHGROUP_SHORE, 0 ; PLAYERS_HOUSE_2F
	region1_map R1_ENV_INDOOR, R1_PAL_DAY,  0, LANDMARK_NEW_BARK_TOWN, 0, FISHGROUP_SHORE, 0 ; GXJ_TEST_A (12.3 debug)
	region1_map R1_ENV_INDOOR, R1_PAL_DAY,  0, LANDMARK_NEW_BARK_TOWN, 0, FISHGROUP_SHORE, 0 ; GXJ_TEST_B (12.3 debug)
	assert_table_length NUM_R1_MAPS

; Where Fly, Escape Rope, Dig, Teleport and a blackout put the player in region 1: the maps a heal point can be
; (the town outside a Pokémon Center) and, for Fly (12.5), the fly points. The Kanto format: map, 0, the pointer to the
; 6 bytes copied to wCurrentTileBlockMapViewPointer (fly_warp, data/maps/special_warps.asm). Ends with $ff.
Region1FlyWarpDataPtr:
	db NEW_BARK_TOWN, 0
	dw .NewBarkTown
	db -1 ; end

.NewBarkTown: fly_warp NEW_BARK_TOWN, 13, 6 ; Crystal's spawn point

; Where a gateway warp lands: region, map id, warp index (0-based: the warp_event number - 1).
RegionGateways:
	table_width 3, RegionGateways
	db REGION_JOHTO, NEW_BARK_TOWN, 3 - 1  ; GATEWAY_TO_NEW_BARK: its first gateway warp, at the west edge
	db REGION_KANTO, ROUTE_22_GATE, 11 - 1 ; GATEWAY_TO_HUB: the hub's east door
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
ASSERT BANK(Region1MapSpriteSets) == BANK(InitOutsideMapSprites), "Region1MapSpriteSets: wrong bank"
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
	add a
	ld c, a
	ld b, 0
	ld hl, Region1MapHeaders
	add hl, bc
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
	ret nz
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
