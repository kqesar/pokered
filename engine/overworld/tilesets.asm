LoadTilesetHeader:
	call GetPredefRegisters
	push hl
	ld a, [wCurMapTileset] ; Lot 12.4: Johto's ids go to 55, so tileset * 12 passes 511: 16 bits
	ld l, a
	ld h, 0
	add hl, hl
	add hl, hl
	ld d, h
	ld e, l
	add hl, hl
	add hl, de ; hl = tileset * 12
	ld de, Tilesets
	add hl, de
	gxhook HOOK_REGION_TILESET ; GX 10.5b: the row of a tileset of region 1
	ld de, wTilesetBank
	ld c, $b
.copyTilesetHeaderLoop
	ld a, [hli]
	ld [de], a
	inc de
	dec c
	jr nz, .copyTilesetHeaderLoop
	ld a, [hl]
	ldh [hTileAnimations], a
	xor a
	ldh [hMovingBGTilesCounter1], a
	pop hl
	ld a, [wCurMapTileset]
	push hl
	push de
	ld hl, DungeonTilesets
	ld de, $1
	call IsInArray
	pop de
	pop hl
	jr c, .dungeon
	ld a, [wCurRegion] ; GX 10.5b: in region 1 the player is always placed: two maps often share a tileset
	dec a
	jr z, .dungeon
	ld a, [wCurMapTileset]
	ld b, a
	ldh a, [hPreviousTileset]
	cp b
	jr z, .done
.dungeon
	ld a, [wGXLoadKeep] ; GX: a load from a save keeps the saved cell (SavedMapPlace)
	and a
	jr nz, .done
	ld a, [wDestinationWarpID]
	cp $ff
	jr z, .done
	call LoadDestinationWarpPosition
	ld a, [wYCoord]
	and $1
	ld [wYBlockCoord], a
	ld a, [wXCoord]
	and $1
	ld [wXBlockCoord], a
.done
	xor a
	ld [wGXLoadKeep], a
	farjp JohtoT1Tileset ; GX 12.2: W2_T1Active and the attribute table of a Johto tileset

INCLUDE "data/tilesets/dungeon_tilesets.asm"

INCLUDE "data/tilesets/tileset_headers.asm"
