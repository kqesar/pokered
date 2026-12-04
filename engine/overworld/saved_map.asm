; A map loaded from a save (CONTINUE, or any path that sets BIT_NO_PREVIOUS_MAP) used to be taken from the save as it
; is: LoadMapHeader returned before reading the header, so the copy of the header in the file (the tileset, the size,
; the ROM addresses of the blocks, the texts and the script, the connections), the tileset pointers, the warps, the
; signs and the NPC tables stayed those of the build that wrote the file. A build whose maps moved in ROM crashed
; or drew garbage. Now LoadMapHeader reloads all of it from the ROM, like on any map change, and two hooks keep what
; belongs to the player (docs/save-v5.md, "ROM-derived fields refreshed on load"):
;
; - SavedMapStash (the first line of LoadMapHeader, before anything reads wCurMap): SavedMapGuard first (a map id the
;   build does not have, or a map without warps whose size changed, where warp 1 would not exist: the player goes to
;   warp 1 of the last blackout town, REDS_HOUSE_2F if that is not a map either), then it keeps the saved size, header and NPCs
;   (their state, and the fields that come from the ROM) aside in wOverworldMap, which LoadTileBlockMap only fills later;
; - SavedMapPlace (at .finishUp, before LoadTilesetHeader): if the header is the saved one, nothing moved: the cell
;   stays as it was (a map script may have opened it: Victory Road's barriers, a cut tree). Otherwise, if the size
;   changed, the cell is outside the map or not walkable in the ROM's blocks, the player goes to warp 1
;   (LoadTilesetHeader does it: wDestinationWarpID = 0 and a different previous tileset); else the cell stays. The
;   NPCs are put back exactly as saved, when the ROM still describes the same NPCs (wGXLoadKeep stops the move of
;   the dungeon tilesets).
; The follower is not saved: it snaps onto the player when the map is new to it (FollowerTrack).

DEF SAVED_NPC_STATE EQU (NUM_SPRITESTATEDATA_STRUCTS - 1) * SPRITESTATEDATA1_LENGTH ; the NPCs 1-15 (not the player)
DEF SAVED_NPC_TABLES EQU MAX_OBJECT_EVENTS * 4 ; wMapSpriteData + wMapSpriteExtraData
DEF SAVED_MAP_STASH EQUS "wOverworldMap" ; state 1, state 2, tables, number of NPCs, the saved header
DEF SAVED_MAP_HEADER EQUS "(wOverworldMap + 2 * SAVED_NPC_STATE + SAVED_NPC_TABLES + 1)" ; wCurMapHeader as saved
DEF SAVED_MAP_SCRATCH EQUS "(SAVED_MAP_HEADER + wCurMapHeaderEnd - wCurMapHeader)" ; a map header and its bank (SavedMapGuard), or a tileset row (7 bytes)

ASSERT SPRITESTATEDATA1_LENGTH == SPRITESTATEDATA2_LENGTH
ASSERT wMapSpriteExtraData == wMapSpriteData + MAX_OBJECT_EVENTS * 2
DEF MAP_HEADER_MAX EQU 10 + 4 * 11 + 2 ; the header, four connections, the pointer to the object data
ASSERT SAVED_MAP_SCRATCH + MAP_HEADER_MAX + 1 <= wOverworldMapEnd, "the stash and the scratch fit wOverworldMap"

; A save of a map this build does not have, or of a map without warps whose size changed (the player could not be
; placed), goes to warp 1 of the last blackout town (wLastBlackoutMap: a town or Red's house, not a Pokémon Center): wCurMapWidth = $ff is a size no
; map has, so SavedMapPlace sends the player to warp 1. The scratch wCurMapScript of the lost map means nothing in the new one:
; back to 0. A map with warps whose size changed is left to SavedMapPlace (warp 1 of the same map).
SavedMapGuard:
IF DEF(_DEBUG)
; 10.5b: the id is looked up in the table set of the saved region (docs/regions.md): an id region 1 does not have
; is as lost as one Kanto does not have, and goes to Kanto's last heal point
	ld a, [wCurRegion]
	cp REGION_JOHTO
	jr z, .regionKnown
	xor a ; any other value is Kanto: keep it that way when a region 2 exists
	ld [wCurRegion], a
.regionKnown
	ld a, [wCurRegion]
	dec a
	ld a, [wCurMap] ; region: aware, looked up in the saved region's tables just below
	jr nz, .kantoMap
	ld d, a
	farcall RegionMapHeader ; hl = the header, e = its bank (the farcall clobbers a, b, c and hl)
	jr c, .lost
	ld a, e
	ld [SAVED_MAP_SCRATCH + MAP_HEADER_MAX], a
	jr .haveHeader
.kantoMap
ELSE
	ld a, [wCurMap] ; region: aware, the Kanto branch of the region test above
ENDC
	cp NUM_MAPS
	jr nc, .lost
	ld c, a
	ld b, 0
	ld hl, MapHeaderBanks
	add hl, bc
	ld a, BANK(MapHeaderBanks)
	call GetFarByte ; a = the bank of the map
	ld [SAVED_MAP_SCRATCH + MAP_HEADER_MAX], a
	farcall GetMapHeaderPointer ; hl = the header of wCurMap (the farcall clobbers a, b, c and hl; bc is not read again)
IF DEF(_DEBUG)
.haveHeader
ENDC
	ld de, SAVED_MAP_SCRATCH
	ld bc, MAP_HEADER_MAX
	ld a, [SAVED_MAP_SCRATCH + MAP_HEADER_MAX]
	call FarCopyData
; the pointer to the object data follows the header and the connections of the map (11 bytes each)
	ld a, [SAVED_MAP_SCRATCH + 9] ; the connections: one bit a direction
	ld hl, SAVED_MAP_SCRATCH + 10
	ld bc, 11
	ld d, 4
.connections
	srl a
	jr nc, .noConnection
	add hl, bc
.noConnection
	dec d
	jr nz, .connections
	ld a, [hli]
	ld h, [hl]
	ld l, a
	inc hl ; the number of warps
	ld a, [SAVED_MAP_SCRATCH + MAP_HEADER_MAX]
	call GetFarByte
	and a
	ret nz
	ld a, [SAVED_MAP_SCRATCH + 2] ; width
	ld b, a
	ld a, [wCurMapWidth]
	cp b
	jr nz, .lost
	ld a, [SAVED_MAP_SCRATCH + 1] ; height
	ld c, a
	ld a, [wCurMapHeight]
	cp c
	jr nz, .lost
	ld a, [wYCoord]
	srl a
	cp c
	jr nc, .lost
	ld a, [wXCoord]
	srl a
	cp b
	ret c
.lost
IF DEF(_DEBUG)
; GX 12.1: the last heal point, looked up in the tables of ITS region (wLastBlackoutRegion, set with the map by the
; nurse): a point the region does not have goes to Red's house of Kanto. wLastMap is reset: it is a map of the
; region the player left, and the exit of the house (LAST_MAP) would read it
	ld a, [wLastBlackoutRegion]
	cp REGION_JOHTO
	ld a, REGION_KANTO
	jr nz, .healRegion
	ld a, REGION_JOHTO
.healRegion
	ld [wCurRegion], a
	dec a
	ld a, [wLastBlackoutMap]
	jr nz, .kantoHeal
	cp NUM_R1_MAPS
	jr c, .map
	jr .noHeal
.kantoHeal
	cp NUM_MAPS
	jr c, .map
.noHeal
	xor a
	ld [wCurRegion], a
	ld a, REDS_HOUSE_2F
.map
	ld [wCurMap], a ; region: aware, the region byte is set just above
	xor a
	ld [wLastMap], a
ELSE
	ld a, [wLastBlackoutMap]
	cp NUM_MAPS
	jr c, .map
	ld a, REDS_HOUSE_2F
.map
	ld [wCurMap], a ; region: Kanto-only, the release has no region code
	xor a
ENDC
	ld [wCurMapScript], a
	dec a
	ld [wCurMapWidth], a
	ret

; LoadMapHeader's first line: wCurMapTileset has bit 7 (BIT_NO_PREVIOUS_MAP, set by LoadMainData) on a load from a save
SavedMapStash::
	ld a, [wCurMapTileset]
	bit BIT_NO_PREVIOUS_MAP, a
	ret z
	call SavedMapGuard
	ld a, [wCurMapWidth]
	ld [wGXLoadW], a
	ld a, [wCurMapHeight]
	ld [wGXLoadH], a
	ld hl, wSprite01StateData1
	ld de, SAVED_MAP_STASH
	ld bc, SAVED_NPC_STATE
	call CopyData
	ld hl, wSprite01StateData2
	ld bc, SAVED_NPC_STATE
	call CopyData
	ld hl, wMapSpriteData
	ld bc, SAVED_NPC_TABLES
	call CopyData
	ld a, [wNumSprites]
	ld [de], a
	inc de
	ld hl, wCurMapHeader ; the header as the save has it
	ld bc, wCurMapHeaderEnd - wCurMapHeader
	call CopyData
	ld hl, SAVED_MAP_HEADER
	res BIT_NO_PREVIOUS_MAP, [hl] ; (the tileset byte, as LoadMapHeader leaves it)
	ret

; hl = the def_warps_to table of the map (kept for LoadTilesetHeader)
SavedMapPlace::
	push hl
	ld a, [wGXLoadW]
	and a
	jp z, .done ; not a load from a save
	ld b, a
	xor a
	ld [wGXLoadW], a
; the ROM's header is the saved one: nothing moved, the cell stays whatever the blocks say (a script opens some)
	ld hl, wCurMapHeader
	ld de, SAVED_MAP_HEADER
	ld c, wCurMapHeaderEnd - wCurMapHeader
.headerLoop
	ld a, [de]
	cp [hl]
	jr nz, .headerMoved
	inc hl
	inc de
	dec c
	jr nz, .headerLoop
	jp .keep
.headerMoved
	ld a, [wCurMapWidth]
	cp b
	jp nz, .moved
	ld a, [wGXLoadH]
	ld b, a
	ld a, [wCurMapHeight]
	cp b
	jp nz, .moved
; the cell is inside the map: (y / 2, x / 2) against (height, width)
	ld a, [wYCoord]
	srl a
	ld d, a ; d = the block row
	ld hl, wCurMapHeight
	cp [hl]
	jp nc, .moved
	ld a, [wXCoord]
	srl a
	ld e, a ; e = the block column
	ld hl, wCurMapWidth
	cp [hl]
	jp nc, .moved
	ld a, [wWalkBikeSurfState]
	cp $2 ; surfing: water is not in the list of walkable tiles
	jp z, .keep
; a warp is a fine place to stand (arrivals), whatever its tile
	ld a, [wNumberOfWarps]
	and a
	jr z, .noWarps
	ld c, a
	ld hl, wWarpEntries
.warpLoop
	ld a, [hli]
	ld b, a
	ld a, [wYCoord]
	cp b
	jr nz, .nextWarp
	ld a, [wXCoord]
	cp [hl]
	jp z, .keep
.nextWarp
	inc hl
	inc hl
	inc hl
	dec c
	jr nz, .warpLoop
.noWarps
; the tile under the player: the bottom left tile of its 2 x 2 cell, in the block at (row, column)
	ld a, [wCurMapDataPtr]
	ld l, a
	ld a, [wCurMapDataPtr + 1]
	ld h, a
	ld a, [wCurMapWidth]
	ld c, a
	ld b, 0
	ld a, d
	and a
	jr z, .atRow
.rowLoop
	add hl, bc
	dec a
	jr nz, .rowLoop
.atRow
	ld c, e
	add hl, bc
	ldh a, [hMapROMBank]
	call GetFarByte ; a = the block
	ld l, a
	ld h, 0
	add hl, hl
	add hl, hl
	add hl, hl
	add hl, hl ; 16 bytes a block
	ld a, [wYCoord]
	and 1
	add a
	inc a
	add a
	add a ; (2 * (y & 1) + 1) * 4: the bottom row of the cell
	ld b, a
	ld a, [wXCoord]
	and 1
	add a ; the left column of the cell
	add b
	ld c, a
	ld b, 0
	add hl, bc
	push hl ; the offset of the tile in the block set
IF DEF(_DEBUG)
	ld a, [wCurRegion] ; 10.5b: region 1's own tileset rows
	dec a
	ld a, [wCurMapTileset]
	jr nz, .kantoTileset
	ld d, a
	farcall RegionTilesetRowFar
	jr nc, .regionRow
	ld a, [wCurMapTileset] ; no such tileset in region 1: Kanto's row, as RegionTilesetHook does
	jr .kantoTileset
.regionRow
	ld de, SAVED_MAP_SCRATCH
	ld bc, 7 ; bank, blocks, graphics, walkable tiles
	ld a, BANK(Region1TilesetRows)
	call FarCopyData
	jr .tilesetRow
.kantoTileset
ELSE
	ld a, [wCurMapTileset]
ENDC
	ld l, a
	ld h, 0
	add hl, hl
	add hl, hl ; * 4
	ld d, h
	ld e, l
	add hl, hl ; * 8
	add hl, de ; * 12: a row of the tileset headers
	ld de, Tilesets
	add hl, de
	ld de, SAVED_MAP_SCRATCH
	ld bc, 7 ; bank, blocks, graphics, walkable tiles
	ld a, BANK(Tilesets)
	call FarCopyData
IF DEF(_DEBUG)
.tilesetRow
ENDC
	pop hl
	ld a, [SAVED_MAP_SCRATCH + 1]
	ld e, a
	ld a, [SAVED_MAP_SCRATCH + 2]
	ld d, a
	add hl, de
	ld a, [SAVED_MAP_SCRATCH]
	call GetFarByte ; a = the tile
	ld b, a
	ld a, [SAVED_MAP_SCRATCH + 5]
	ld l, a
	ld a, [SAVED_MAP_SCRATCH + 6]
	ld h, a ; the list of walkable tiles (ROM0)
.tileLoop
	ld a, [hli]
	cp $ff
	jp z, .moved
	cp b
	jr nz, .tileLoop
.keep
	ld a, 1
	ld [wGXLoadKeep], a
; the NPCs the ROM describes are those of the save: they come back as saved (positions, facing, walking). Only
; wMapSpriteData (picture and text id) is compared, not wMapSpriteExtraData: that one is ROM data too (the trainer or
; item of each object), but Lot 11.2 changed what it holds for a trainer (the class, no longer class + 200) and for a
; Pokémon object (bit 7 of the level), so a 9.0 / 10.0 save never matches it on a map with such objects. It is reloaded
; from the ROM anyway; the picture loop below still checks that the NPCs are the same.
	ld a, [SAVED_MAP_STASH + 2 * SAVED_NPC_STATE + SAVED_NPC_TABLES]
	ld b, a
	ld a, [wNumSprites]
	cp b
	jr nz, .done
	ld hl, wMapSpriteData
	ld de, SAVED_MAP_STASH + 2 * SAVED_NPC_STATE
	ld c, MAX_OBJECT_EVENTS * 2 ; wMapSpriteData only (see above)
.tableLoop
	ld a, [de]
	cp [hl]
	jr nz, .done
	inc hl
	inc de
	dec c
	jr nz, .tableLoop
	ld hl, wSprite01StateData1 ; the picture of every NPC
	ld de, SAVED_MAP_STASH
	ld b, NUM_SPRITESTATEDATA_STRUCTS - 1
.pictureLoop
	ld a, [de]
	cp [hl]
	jr nz, .done
	ld a, SPRITESTATEDATA1_LENGTH
	add l
	ld l, a ; the NPC structs are page aligned in 16 bytes steps: no carry
	ld a, SPRITESTATEDATA1_LENGTH
	add e
	ld e, a
	jr nc, .samePage
	inc d
.samePage
	dec b
	jr nz, .pictureLoop
	ld hl, SAVED_MAP_STASH
	ld de, wSprite01StateData1
	ld bc, SAVED_NPC_STATE
	call CopyData
	ld hl, SAVED_MAP_STASH + SAVED_NPC_STATE
	ld de, wSprite01StateData2
	ld bc, SAVED_NPC_STATE
	call CopyData
	jr .done
.moved
; another size, outside the map, or not walkable in the ROM's blocks: warp 1. A map without warps keeps the saved
; cell: SavedMapGuard has already sent the player away if the size changed or the cell is outside the map
	ld a, [wNumberOfWarps]
	and a
	jr z, .done
	xor a
	ld [wDestinationWarpID], a
	ld a, [wWalkBikeSurfState]
	cp $2
	jr nz, .notSurfing
	xor a
	ld [wWalkBikeSurfState], a ; no water at warp 1
.notSurfing
	ld a, $ff
	ldh [hPreviousTileset], a ; LoadTilesetHeader then places the player (it does for a new tileset)
.done
	pop hl
	ret
