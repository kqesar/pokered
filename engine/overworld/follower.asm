; Follower Pokémon (GX, batch 4), see docs/follower.md. The lead party Pokémon walks
; one cell behind the player, on the cell the player just left. It is not a map
; sprite: PrepareOAMData draws it in 4 OAM entries after the map sprites, so it
; takes no sprite slot, has no collision, and scripts never move it. Its views are
; in VRAM bank 1 (unused by the game), its colors in object palette 6.

; VRAM bank 1, tiles 0-23: its three views, 2 frames each (frame 1: 4 tiles, then frame 2)
DEF FOLLOWER_VRAM EQUS "vSprites" ; tiles 0-7: front (going down)
DEF FOLLOWER_BACK_TILE EQU 8 ; tiles 8-15: back (going up)
DEF FOLLOWER_SIDE_TILE EQU 16 ; tiles 16-23: side, facing left (mirrored for right)
DEF FOLLOWER_VIEW_SIZE EQU 8 * TILE_SIZE
DEF FOLLOWER_PLAYER_Y EQU $3c ; the player's sprite on screen (as x#SPRITESTATEDATA1_YPIXELS)
DEF FOLLOWER_PLAYER_X EQU $40

; PrepareOAMData, after the map sprites (every frame they are drawn)
FollowerOAM::
	call FollowerTrack
	call FollowerHidden
	ret c
	call FollowerScreenPosition
	call FollowerUnderTextBox ; a = the tile under its bottom left
	ret c
	jp FollowerWriteOAM

; OverworldLoop, each iteration (main context, wram bank 1): the icon of a new
; lead, and its colors when they must be loaded again
FollowerOverworldTick::
	call FollowerLoadIcon
	ld hl, wFollowerFlags
	bit BIT_FOLLOWER_PALETTE_DIRTY, [hl]
	ret z
	res BIT_FOLLOWER_PALETTE_DIRTY, [hl]
	ld a, [wOptions2]
	and PALETTE_STYLE_MASK
	ret nz ; RED / YELLOW colors: the overworld's classic palette for every sprite
	farjp LoadFollowerPalette ; (the shiny colors too: they are in FollowerPalettes)

FollowerLoadIcon:
	ld a, [wPartyCount]
	and a
	ret z
	xor a
	call GetPartyMonSpecies16 ; GX 11.4 g: de = the lead's species word (an egg: EGG)
	ld hl, wFollowerTilesSpecies
	ld a, e
	cp [hl]
	jr nz, .changed
	ld a, [wFollowerTilesSpeciesHi]
	cp d
	jr z, .sameSpecies
.changed
	ld a, e
	cp EGG
	jr z, .loaded ; (it never follows: no views)
	push de
	ld a, d
	ld [wCurSpeciesHi], a ; (consumed by GetFollowerViewPointer)
	ld a, e
	call GetFollowerViewPointer ; b = bank, hl = front, back and side views, one after another
	ld de, FOLLOWER_VRAM
	ld c, 3
.copyViews
	push bc
	ld a, b
	ld c, FOLLOWER_VIEW_SIZE
	call FarCopyToVRAMBank1 ; (hl and de move on to the next view)
	pop bc
	dec c
	jr nz, .copyViews
	pop de
.loaded
	ld a, e
	ld [wFollowerTilesSpecies], a
	ld a, d
	ld [wFollowerTilesSpeciesHi], a
	callfar StoreFollowerPaletteID ; (of [wPartySpecies])
	ld hl, wFollowerFlags
	res BIT_FOLLOWER_SHINY, [hl]
	push hl
	callfar IsLeadShiny
	pop hl
	jr nc, .notShiny
	set BIT_FOLLOWER_SHINY, [hl]
.notShiny
	set BIT_FOLLOWER_PALETTE_DIRTY, [hl]
	ret

; the views stay, but the lead may be another mon of the species (swapped, or its
; neighbour left the party): its shiny state decides the colors
.sameSpecies
	callfar IsLeadShiny
	ld hl, wFollowerFlags
	jr c, .nowShiny
	bit BIT_FOLLOWER_SHINY, [hl]
	ret z
	res BIT_FOLLOWER_SHINY, [hl]
	jr .colorsChanged
.nowShiny
	bit BIT_FOLLOWER_SHINY, [hl]
	ret nz
	set BIT_FOLLOWER_SHINY, [hl]
.colorsChanged
	set BIT_FOLLOWER_PALETTE_DIRTY, [hl]
	ret

; ---------------------------------------------------------------- tracking

; Follows the player's steps (the player's map coordinates change at the end of
; each step, when the walk counter reaches 0).
FollowerTrack:
	ld hl, wFollowerMap
	ld a, [wCurMap] ; region: aware, wFollowerMap is forgotten at every region change (gateway, special warp)
	cp [hl]
	jr z, .sameMap
	ld [hl], a
	call WalkedIntoConnectedMap ; d, e = the player's last step
	jp nz, FollowerSnapToPlayer ; a warp: on the player until its first step
; walked into a connected map: one cell behind the player, against its last step;
; it faces the way the player walked
	ld hl, wFollowerFlags
	res BIT_FOLLOWER_UP, [hl]
	res BIT_FOLLOWER_SIDE, [hl]
	bit 7, d
	jr z, .notUp
	set BIT_FOLLOWER_UP, [hl]
.notUp
	ld a, e
	and a
	jr z, .noSide
	set BIT_FOLLOWER_SIDE, [hl]
	res BIT_FOLLOWER_RIGHT, [hl]
	dec a
	jr nz, .noSide
	set BIT_FOLLOWER_RIGHT, [hl]
.noSide
	ld a, [wYCoord]
	sub d
	ld [wFollowerY], a
	ld a, [wXCoord]
	sub e
	ld [wFollowerX], a
	ld a, [wFollowerSteps]
	and $f0 ; standing
	ld [wFollowerSteps], a
	ld a, [wWalkCounter]
	ld [wFollowerLastWalkCounter], a
	ret

.sameMap
; a ledge jump (not fishing: the jump index moves): back on the player, it
; reappears behind after the next step instead of standing on the ledge
	ld a, [wMovementFlags]
	bit BIT_LEDGE_OR_FISHING, a
	jr z, .notJumping
	ld a, [wPlayerJumpingYScreenCoordsIndex]
	and a
	jp nz, FollowerSnapToPlayer
.notJumping
	ld hl, wFollowerLastWalkCounter
	ld b, [hl]
	ld a, [wWalkCounter]
	ld [hl], a
	and a
	jr z, .noStep
	ld a, b
	and a
	jr nz, .checkDistance ; in the middle of a step
; the player starts a step from (wYCoord, wXCoord): the follower walks there
	ld a, [wSpritePlayerStateData1YStepVector]
	and 3
	add a
	add a
	ld b, a
	ld a, [wSpritePlayerStateData1XStepVector]
	and 3
	or b
	swap a
	ld b, a ; the player's step, high nibble
	ld a, [wYCoord]
	ld hl, wFollowerY
	sub [hl]
	ld d, a
	ld a, [wXCoord]
	inc hl
	sub [hl]
	ld e, a
	call IsUnitStep
	ld a, b
	jr nz, .storeSteps ; on the player (after a warp): it stays
	ld a, d
	and 3
	add a
	add a
	ld c, a
	ld a, e
	and 3
	or c
	or b
	ld b, a
; facing: the direction of its own step, kept while it stands
	ld hl, wFollowerFlags
	res BIT_FOLLOWER_UP, [hl]
	res BIT_FOLLOWER_SIDE, [hl]
	ld a, e
	and a
	jr nz, .horizontal
	bit 7, d
	jr z, .gotFacing ; down: the front
	set BIT_FOLLOWER_UP, [hl]
	jr .gotFacing
.horizontal
	set BIT_FOLLOWER_SIDE, [hl]
	res BIT_FOLLOWER_RIGHT, [hl]
	dec a
	jr nz, .gotFacing
	set BIT_FOLLOWER_RIGHT, [hl]
.gotFacing
	ld a, b
.storeSteps
	ld [wFollowerSteps], a
	jr .checkDistance

.noStep
	ld a, b
	and a
	jr z, .checkDistance
; the step is over: the follower arrives
	ld a, [wFollowerSteps]
	call GetFollowerStepDE
	ld hl, wFollowerY
	ld a, [hl]
	add d
	ld [hli], a
	ld a, [hl]
	add e
	ld [hl], a
	ld a, [wFollowerSteps]
	and $f0
	ld [wFollowerSteps], a
.checkDistance
; more than one cell from the player (a teleport in the same map, a ledge jump):
; back on the player
	call FollowerOffsetDE
	ld a, d
	or e
	ret z
	call IsUnitStep
	ret z
FollowerSnapToPlayer::
	ld a, [wYCoord]
	ld [wFollowerY], a
	ld a, [wXCoord]
	ld [wFollowerX], a
	xor a
	ld [wFollowerSteps], a
	ld a, [wWalkCounter]
	ld [wFollowerLastWalkCounter], a
	ret

; After a map change: z if the player walked into a connected map, i.e. stands on
; the edge it came through (a step up ends on the bottom row of the map above...).
; d, e = the player's last step.
WalkedIntoConnectedMap:
	ld a, [wFollowerSteps]
	call GetPlayerStepDE
	ld a, d
	and a
	jr z, .horizontal
	ld a, [wCurMapHeight]
	add a
	dec a ; bottom row
	ld b, a
	ld a, d
	inc a
	ld a, [wYCoord]
	jr nz, .wentDown
	cp b ; up: on the bottom row
	ret
.wentDown
	and a ; down: on the top row
	ret
.horizontal
	ld a, e
	and a
	jr z, .noStep
	ld a, [wCurMapWidth]
	add a
	dec a ; right column
	ld b, a
	ld a, e
	inc a
	ld a, [wXCoord]
	jr nz, .wentRight
	cp b ; left: on the right column
	ret
.wentRight
	and a ; right: on the left column
	ret
.noStep
	or 1 ; nz
	ret

; d, e = follower's cell - player's cell
FollowerOffsetDE:
	ld a, [wFollowerY]
	ld hl, wYCoord
	sub [hl]
	ld d, a
	ld a, [wFollowerX]
	ld hl, wXCoord
	sub [hl]
	ld e, a
	ret

; z if (d, e) is one cell up, down, left or right
IsUnitStep:
	ld a, d
	and a
	jr z, .dZero
	ld a, e
	and a
	ret nz ; diagonal
	ld a, d
	jr .isUnit
.dZero
	ld a, e
.isUnit
	cp 1
	ret z
	cp -1
	ret

; a = [wFollowerSteps] -> d, e = the player's step (Y, X: -1, 0 or 1)
GetPlayerStepDE:
	swap a
; a = [wFollowerSteps] -> d, e = the follower's step
GetFollowerStepDE:
	ld b, a
	and 3
	call StepFieldToDelta
	ld e, a
	ld a, b
	rrca
	rrca
	and 3
	call StepFieldToDelta
	ld d, a
	ret

StepFieldToDelta:
	cp 3
	ret nz
	ld a, -1
	ret

; ---------------------------------------------------------------- drawing

; carry if the follower is not drawn
FollowerHidden:
	ld a, [wOptions3]
	bit BIT_FOLLOWER_OFF, a
	jr nz, .hidden
	ld a, [wPartyCount]
	and a
	jr z, .hidden
	ld a, [wPartyMon1HP]
	ld b, a
	ld a, [wPartyMon1HP + 1]
	or b
	jr z, .hidden ; fainted
	ld a, [wPartySpecies] ; species-lo ok (an egg test of the list)
	cp EGG
	jr z, .hidden ; an egg (0 HP too, but this does not depend on it)
	ld b, a
	ld a, [wFollowerTilesSpecies]
	cp b
	jr nz, .hidden ; its icon is loaded at the next OverworldLoop iteration
	ld a, [wFollowerTilesSpeciesHi] ; GX 11.4 g: the species word
	ld b, a
	ld a, [wPartyMon1 + MON_SPECIES_HI]
	cp b
	jr nz, .hidden
	ld a, [wWalkBikeSurfState]
	and a
	jr nz, .hidden ; bike, Surf
	ld a, [wMovementFlags]
	bit BIT_LEDGE_OR_FISHING, a
	jr nz, .hidden ; (these use the last 4 OAM entries)
	ld a, [wFollowerFlags]
	bit BIT_FOLLOWER_PALETTE_DIRTY, a
	jr nz, .hidden ; wrong colors until OverworldLoop loads them
	call FollowerOffsetDE
	ld a, d
	or e
	jr z, .hidden ; on the player
	ldh a, [hOAMBufferOffset]
	cp LOW(wShadowOAMSprite36) + 1
	jr nc, .hidden ; no room left in OAM
	and a
	ret
.hidden
	scf
	ret

; b, c = screen Y, X of the follower (as x#SPRITESTATEDATA1_YPIXELS / XPIXELS):
; the player's + offset * 16, + (its step - the player's step) * pixels walked
FollowerScreenPosition:
	call FollowerOffsetDE
	ld a, d
	swap a
	and $f0 ; * 16 (-1 -> -16)
	add FOLLOWER_PLAYER_Y
	ld b, a
	ld a, e
	swap a
	and $f0
	add FOLLOWER_PLAYER_X
	ld c, a
	push bc
	ld a, [wFollowerSteps]
	call GetPlayerStepDE
	push de
	ld a, [wFollowerSteps]
	call GetFollowerStepDE
	pop bc ; b, c = the player's step
	ld a, d
	sub b
	ld d, a
	ld a, e
	sub c
	ld e, a ; d, e = (follower - player) steps
	call FollowerScreenProgress
	ld l, a ; pixels walked in this step
	pop bc
	ld a, d
	call MultiplyStepByPixels
	add b
	ld b, a
	ld a, e
	call MultiplyStepByPixels
	add c
	ld c, a
	ret

; a = -2..2, l = pixels -> a = a * l
MultiplyStepByPixels:
	and a
	ret z
	push bc
	bit 7, a
	jr nz, .negative
	ld b, a
	xor a
.addLoop
	add l
	dec b
	jr nz, .addLoop
	pop bc
	ret
.negative
	cpl
	inc a
	ld b, a
	xor a
.subLoop
	sub l
	dec b
	jr nz, .subLoop
	pop bc
	ret

; b, c = screen Y, X -> carry if a text box (or the START menu) covers the
; follower: tile IDs from MAP_TILESET_SIZE on are text box and font tiles, which
; hide the map sprites too. Else a = the tile under its bottom left.
FollowerUnderTextBox:
	push bc
	ld a, b
	add 4
	srl a
	srl a
	srl a
	cp SCREEN_HEIGHT - 1
	jr nc, .hidden
	ld l, a
	ld h, 0
	ld d, h
	ld e, l
	add hl, hl
	add hl, hl
	add hl, de
	add hl, hl
	add hl, hl ; row * SCREEN_WIDTH
	ld a, c
	srl a
	srl a
	srl a
	cp SCREEN_WIDTH - 1
	jr nc, .hidden
	ld e, a
	ld d, 0
	add hl, de
	ld de, wTileMap
	add hl, de
	ld a, [hli] ; top left
	cp MAP_TILESET_SIZE
	jr nc, .hidden
	ld a, [hl] ; top right
	cp MAP_TILESET_SIZE
	jr nc, .hidden
	ld de, SCREEN_WIDTH - 1
	add hl, de
	ld a, [hli] ; bottom left
	cp MAP_TILESET_SIZE
	jr nc, .hidden
	ld d, a
	ld a, [hl] ; bottom right
	cp MAP_TILESET_SIZE
	jr nc, .hidden
	ld a, d
	pop bc
	and a
	ret
.hidden
	pop bc
	scf
	ret

; b, c = screen Y, X, a = the tile under its bottom left: 4 OAM entries after the
; map sprites; the bottom half goes behind tall grass, as for the map sprites
FollowerWriteOAM:
	ld hl, wGrassTile
	cp [hl]
	ld a, 0
	jr nz, .gotGrassPriority
	ld a, OAM_PRIO
.gotGrassPriority
	ldh [hSpritePriority], a ; (PrepareOAMData's temporary, free by now)
; frame 2 in the second half of a step, or one second out of two
	ld a, [wWalkCounter]
	and a
	jr z, .standing
	call FollowerScreenProgress
	cp 8
	jr .gotFrame
.standing
	ld a, [wPlayTimeFrames]
	cp 30
.gotFrame
	ld d, 0 ; frame 1: first tile 0 (front), 8 (back) or 16 (side)
	jr c, .gotTile
	ld d, 4 ; frame 2: first tile 4, 12 or 20
.gotTile
	ld e, FOLLOWER_PALETTE | OAM_BANK1
	ld a, [wFollowerFlags]
	bit BIT_FOLLOWER_PAL7, a ; GX 14s: object palette 7 on a map whose fruit trees use palette 6
	jr z, .palette6
	inc e
.palette6
	bit BIT_FOLLOWER_UP, a
	jr z, .notUp
	set 3, d ; the back view (tiles 8-15), never mirrored
	jr .gotAttributes
.notUp
	bit BIT_FOLLOWER_SIDE, a
	jr z, .gotAttributes ; the front view (tiles 0-7), never mirrored
	set 4, d ; the side view (tiles 16-23), facing left
	bit BIT_FOLLOWER_RIGHT, a
	jr z, .gotAttributes
	set 5, e ; OAM_XFLIP: e keeps its palette (6 or 7)
	inc d ; tile of entry i = d xor i: mirrored, the columns swap
.gotAttributes
	ldh a, [hOAMBufferOffset]
	ld l, a
	ld h, HIGH(wShadowOAM)
	ld a, b
	add OAM_Y_OFS
	ld b, a
	ld a, c
	add OAM_X_OFS
	ld c, a
; top left
	ld a, b
	ld [hli], a
	ld a, c
	ld [hli], a
	ld a, d
	ld [hli], a
	ld a, e
	ld [hli], a
; top right
	ld a, b
	ld [hli], a
	ld a, c
	add TILE_WIDTH
	ld [hli], a
	ld a, d
	xor 1
	ld [hli], a
	ld a, e
	ld [hli], a
; bottom left
	ld a, b
	add TILE_WIDTH
	ld [hli], a
	ld a, c
	ld [hli], a
	ld a, d
	xor 2
	ld [hli], a
	ldh a, [hSpritePriority]
	or e
	ld [hli], a
; bottom right
	ld a, b
	add TILE_WIDTH
	ld [hli], a
	ld a, c
	add TILE_WIDTH
	ld [hli], a
	ld a, d
	xor 3
	ld [hli], a
	ldh a, [hSpritePriority]
	or e
	ld [hli], a
	ld a, l
	ldh [hOAMBufferOffset], a
	ret

; a = pixels walked in the current step (0-16)
FollowerScreenProgress:
	ld a, [wWalkCounter]
	and a
	ret z
	ld l, a
	ld a, [wOptions3]
	bit BIT_OVERWORLD_60FPS, a
	ld a, l
	jr nz, .sixty
	add a
.sixty
	cpl
	add 16 + 1
	ret

; ---------------------------------------------------------------- talking

; FieldMoveOnA: carry if the follower is drawn in front of the player
IsFollowerInFront::
	call FollowerHidden
	ccf
	ret nc
	ld a, [wWalkCounter]
	and a
	ret nz ; (nc)
	call FollowerOffsetDE
	ld a, [wSpritePlayerStateData1FacingDirection]
	ld bc, 0
	cp SPRITE_FACING_UP
	jr nz, .notUp
	dec b
.notUp
	cp SPRITE_FACING_DOWN
	jr nz, .notDown
	inc b
.notDown
	cp SPRITE_FACING_LEFT
	jr nz, .notLeft
	dec c
.notLeft
	cp SPRITE_FACING_RIGHT
	jr nz, .notRight
	inc c
.notRight
	ld a, d
	cp b
	jr nz, .no
	ld a, e
	cp c
	jr nz, .no
	scf
	ret
.no
	and a
	ret
