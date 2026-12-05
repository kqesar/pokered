; returns whether the player is standing on a door tile in carry
IsPlayerStandingOnDoorTile:
	push de
	ld hl, DoorTileIDPointers
	ld a, [wCurRegion] ; GX 10.5b: region 1's tilesets have their own door tiles
	dec a
	jr nz, .doorTilesChosen
	ld hl, Region1DoorTileIDPointers
.doorTilesChosen
	ld a, [wCurMapTileset]
	ld de, $3
	call IsInArray
	pop de
	jr nc, .notStandingOnDoor
	inc hl
	ld a, [hli]
	ld h, [hl]
	ld l, a
	lda_coord 8, 9 ; a = lower left background tile under player's sprite
	ld b, a
.loop
	ld a, [hli]
	and a
	jr z, .notStandingOnDoor
	cp b
	jr nz, .loop
	scf
	ret
.notStandingOnDoor
	and a
	ret

INCLUDE "data/tilesets/door_tile_ids.asm"

; Region 1 (10.5b): the tiles of the converter's subsets whose Crystal class is a door or a staircase
; (gfx/tilesets/johto/*_coll.asm, _CollClass $71 only: the player steps out of a door), by the tileset id the subset
; borrows. Staircases (class $7a) are warp tiles, like Kanto's (Region1WarpTileIDPointers in warp_tile_ids.asm): a door
; makes the player walk one step down after the warp, through whatever is there. The mats at the edge of an interior
; (WARP_CARPET_*) are neither: the player presses toward the edge, like in Kanto's houses.
Region1DoorTileIDPointers:
	dbw OVERWORLD, .NewBarkDoorTileIDs
	r1_door_pointers ; Lot 12.4: the Johto tilesets (data/tilesets/johto_t1_warps.asm)
	db -1 ; end

.NewBarkDoorTileIDs:
	door_tiles $1d
	r1_door_lists
