PrepareForSpecialWarp::
	ld a, [wCurRegion] ; GX 12.1 (docs/regions.md, "Special warps"): the region the player leaves
	push af
	xor a ; Fly (Kanto's list), a new game and the cable club go to Kanto; an escape warp (blackout, Teleport, Dig,
	ld [wCurRegion], a ; Escape Rope) takes the region of the heal point in LoadSpecialWarpData
	call LoadSpecialWarpData
	predef LoadTilesetHeader
	pop bc
	ld a, [wCurRegion]
	cp b
	jr z, .sameRegion
	ld a, $ff ; the same map id in the other region is not the same map: the follower snaps onto the player
	ld [wFollowerMap], a
.sameRegion
	ld hl, wStatusFlags6
	bit BIT_FLY_OR_DUNGEON_WARP, [hl]
	res BIT_FLY_OR_DUNGEON_WARP, [hl]
	jr z, .debugNewGameWarp
	ld a, [wDestinationMap]
	jr .next
.debugNewGameWarp
	bit BIT_DEBUG_MODE, [hl]
	jr z, .setNewGameMatWarp ; apply to StartNewGameDebug only
	call PrepareNewGameDebug
.setNewGameMatWarp
	; This is called by OakSpeech during StartNewGame and
	; loads the first warp event for the specified map index.
	ld a, PALLET_TOWN
.next
	ld b, a
	ld a, [wStatusFlags3]
	and a ; ???
	jr nz, .next2
	ld a, b
.next2
	ld hl, wStatusFlags6
	bit BIT_DUNGEON_WARP, [hl]
	ret nz
	ld [wLastMap], a
	ret

LoadSpecialWarpData:
	ld a, [wCableClubDestinationMap]
	cp TRADE_CENTER
	jr nz, .notTradeCenter
	ld hl, TradeCenterPlayerWarp
	ldh a, [hSerialConnectionStatus]
	cp USING_INTERNAL_CLOCK
	jr z, .copyWarpData
	ld hl, TradeCenterFriendWarp
	jr .copyWarpData
.notTradeCenter
	cp COLOSSEUM
	jr nz, .notColosseum
	ld hl, ColosseumPlayerWarp
	ldh a, [hSerialConnectionStatus]
	cp USING_INTERNAL_CLOCK
	jr z, .copyWarpData
	ld hl, ColosseumFriendWarp
	jr .copyWarpData
.notColosseum
	ld a, [wStatusFlags6]
	bit BIT_DEBUG_MODE, a
	; warp to wLastMap (PALLET_TOWN) for StartNewGameDebug
	jr nz, .notNewGameWarp
	bit BIT_FLY_OR_DUNGEON_WARP, a
	jr nz, .notNewGameWarp
	ld hl, NewGameWarp
.copyWarpData
	ld de, wCurMap ; region: aware, the new game and cable club warps are Kanto's: PrepareForSpecialWarp set the region to 0
	ld c, $7
.copyWarpDataLoop
	ld a, [hli]
	ld [de], a
	inc de
	dec c
	jr nz, .copyWarpDataLoop
	ld a, [hli]
	ld [wCurMapTileset], a
	xor a
	jp .done ; (12.1 made .done too far for a jr)
.notNewGameWarp
	ld a, [wLastMap] ; this value is overwritten before it's ever read
	ld hl, wStatusFlags6
	bit BIT_DUNGEON_WARP, [hl]
	jr nz, .usedDungeonWarp
	bit BIT_ESCAPE_WARP, [hl]
	res BIT_ESCAPE_WARP, [hl]
	jr z, .otherDestination
	ld a, [wLastBlackoutRegion] ; GX 12.1: the heal point is a (region, map) pair
	cp REGION_JOHTO
	ld a, REGION_KANTO
	jr nz, .healRegion
	ld a, REGION_JOHTO
.healRegion
	ld [wCurRegion], a
	ld a, [wLastBlackoutMap]
	jp .usedFlyWarp
.usedDungeonWarp
	ld hl, wStatusFlags3
	res BIT_ON_DUNGEON_WARP, [hl]
	ld a, [wDungeonWarpDestinationMap]
	ld b, a
	ld [wCurMap], a ; region: Kanto-only, the dungeon warps are Seafoam, Victory Road and the Mansion (region 0, set above)
	ld a, [wWhichDungeonWarp]
	ld c, a
	ld hl, DungeonWarpList
	ld de, 0
	ld a, 6
	ld [wDungeonWarpDataEntrySize], a
.dungeonWarpListLoop
	ld a, [hli]
	cp b
	jr z, .matchedDungeonWarpDestinationMap
	inc hl
	jr .nextDungeonWarp
.matchedDungeonWarpDestinationMap
	ld a, [hli]
	cp c
	jr z, .matchedDungeonWarpID
.nextDungeonWarp
	ld a, [wDungeonWarpDataEntrySize]
	add e
	ld e, a
	jr .dungeonWarpListLoop
.matchedDungeonWarpID
	ld hl, DungeonWarpData
	add hl, de
	jr .copyWarpData2
.otherDestination
	ld a, [wDestinationMap]
	ld hl, wStatusFlags7 ; GX 12.5: the Fly menu's Johto page chose a map of region 1
	bit BIT_FLY_TO_JOHTO, [hl]
	res BIT_FLY_TO_JOHTO, [hl]
	jr z, .usedFlyWarp
	ld hl, wCurRegion
	ld [hl], REGION_JOHTO
.usedFlyWarp
	ld b, a
	ld [wCurMap], a ; region: aware, the region of the map was set above (heal point) or is Kanto (Fly)
	ld a, [wCurRegion]
	dec a
	jr nz, .kantoFlyWarp
	ld d, b ; region 1: its own table of heal points and fly points
	farcall RegionFlyWarpCopy
	jr nc, .flyWarpCopied
	xor a ; a point region 1 does not have (a corrupted save): Pallet Town, where a new game starts
	ld [wCurRegion], a
	ld a, PALLET_TOWN
	ld [wCurMap], a ; region: aware, region 0 set just above
	ld b, a
.kantoFlyWarp
	ld hl, FlyWarpDataPtr
.flyWarpDataPtrLoop
	ld a, [hli]
	inc hl
	cp b
	jr z, .foundFlyWarpMatch
	inc hl
	inc hl
	jr .flyWarpDataPtrLoop
.foundFlyWarpMatch
	ld a, [hli]
	ld h, [hl]
	ld l, a
.copyWarpData2
	ld de, wCurrentTileBlockMapViewPointer
	ld c, $6
.copyWarpDataLoop2
	ld a, [hli]
	ld [de], a
	inc de
	dec c
	jr nz, .copyWarpDataLoop2
.flyWarpCopied
	xor a ; OVERWORLD
	ld [wCurMapTileset], a
.done
	ld [wYOffsetSinceLastSpecialWarp], a
	ld [wXOffsetSinceLastSpecialWarp], a
	ld a, -1 ; exclude normal warps
	ld [wDestinationWarpID], a
	ret

INCLUDE "data/maps/special_warps.asm"
