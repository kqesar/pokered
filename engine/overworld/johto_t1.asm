; Lot 12.2: the T1 renderer, in production (docs/t1-renderer.md).
;
; Johto's tilesets stay in Crystal's own 192-tile format: 96 tiles in VRAM bank 0 and 96 in VRAM bank 1, both at $9000,
; metatiles with ids $00-$5f and $80-$df. A tileset of id FIRST_JOHTO_TILESET or more is "T1" (docs/johto-map-header-v2.md
; 3.4); every other tileset is drawn exactly as before and none of the routines below touches it (W2_T1Active = 0).
;
; How a T1 map is drawn: wTileMap keeps VRAM tile numbers (Crystal's id with bit 7 cleared), and W2_T1AttrMap the CGB
; attribute (palette | VRAM bank 1 = bit 3) of each map cell, from the 256-byte table of the tileset. The colour engine's
; copies read that map instead of the per-tile palette map (color/refreshmaps.asm, color/vblank.asm). A cell whose
; tile is $60 or more is a text box or font tile: text palette 7. Hooks (constants/gx_hook_constants.asm, $e9-$ee):
;   HOOK_T1_MAPVIEW  LoadCurrentMapView: the 20x18 view with its attributes
;   HOOK_T1_ROW/COLUMN  the 40 attributes of the cells a step exposes
;   HOOK_T1_SCREEN   text boxes: the whole screen's attributes, precomputed outside VBlank
;   HOOK_T1_TILES    the VRAM bank 1 half and the roof
;   HOOK_T1_RELOAD   a connection between two tilesets
; Called routines: JohtoT1Tileset (LoadTilesetHeader), JohtoT1LoadPalettes (LoadTilesetPalette), JohtoT1Animate (VBlank).
; The renumbered tilesets and their tables are made by tools/gx/crystal_import/t1.py.


; The passable list of every Johto tileset is a window on this one: passable numbers are the suffix [first, $5f] of the
; renumbered VRAM numbers, so wTilesetCollisionPtr = JohtoPassableIdentity + first, and each reader of the pointer
; (home/overworld.asm, movement.asm, item_effects.asm, player_state.asm) scans to the $ff terminator as for any list:
; no hook, 17 bytes of ROM0 for 32 tilesets (the first passable number is 83 or more in all of them: JOHTO_PASSABLE_BASE).
SECTION "Johto T1 Collision", ROM0

JohtoPassableIdentity::
FOR i, JOHTO_PASSABLE_BASE, MAP_TILESET_SIZE
	db i
ENDR
	db -1


; The animated tiles' frames are in the bank of JohtoT1Anims, the routine that picks one (JohtoT1AnimateStep, color/vblank.asm)
; is in the colour bank: this copies one frame (hl, in the bank of the frames) to a tile (de) with the bank switched and
; restored. Called in VBlank. Keeps b. Clobbers a, c, hl, de.
SECTION "Johto T1 Frame Copy", ROM0

JohtoT1CopyFrame::
	ld a, BANK(JohtoT1Anims)
	ld [rROMB], a
	ld c, TILE_SIZE
.loop
	ld a, [hli]
	ld [de], a
	inc de
	dec c
	jr nz, .loop
	ldh a, [hLoadedROMBank]
	ld [rROMB], a
	ret


SECTION "Johto T1", ROMX, ALIGN[8]

IF DEF(_DEBUG)
INCLUDE "data/tilesets/johto_t1_tables.asm"
INCLUDE "data/maps/johto/t1_roofs.asm"
ELSE
; Nothing in the release ROM has a Johto tileset yet (Lot 14): the labels exist, the routines never read them.
JohtoT1AttrPages:
JohtoT1Bands:
JohtoT1Palettes:
JohtoT1Anims:
JohtoT1Roofs:
JohtoT1RoofColours:
JohtoT1MapRoofs:
ENDC


; HOOK_T1_MAPVIEW, at LoadCurrentMapView .copyToVisibleAreaBuffer, hl = the view's top-left cell in wSurroundingTiles.
; A T1 map: the 20x18 view goes to wTileMap with bit 7 of each id cleared, and the attribute of each id to
; W2_T1AttrMap (attributes first: a VBlank in between shows the old tiles); returns carry, the site skips its own copy.
; Other maps: no carry, nothing done. No stack use while WRAM bank 2 is mapped. Clobbers a, bc, de, hl.
JohtoT1MapView::
	ld a, 2
	ldh [rWBK], a
	ld a, [W2_T1Active]
	and a
	jr nz, .t1
	ldh [rWBK], a ; a = 0
	ret ; no carry
.t1
	ld a, [W2_T1AttrPage]
	ld b, a
	ld a, l
	ld [W2_T1Tmp], a
	ld a, h
	ld [W2_T1Tmp + 1], a
	ld de, W2_T1AttrMap
	ld a, SCREEN_HEIGHT
	ld [W2_T1RowCount], a
.attrRow
REPT SCREEN_WIDTH
	ld a, [hli]
	ld c, a
	ld a, [bc]
	ld [de], a
	inc de
ENDR
	ld a, SURROUNDING_WIDTH - SCREEN_WIDTH
	add l
	ld l, a
	jr nc, .attrNoCarry
	inc h
.attrNoCarry
	ld a, [W2_T1RowCount]
	dec a
	ld [W2_T1RowCount], a
	jp nz, .attrRow
	ld a, [W2_T1Tmp]
	ld l, a
	ld a, [W2_T1Tmp + 1]
	ld h, a
	ld de, wTileMap
	ld a, SCREEN_HEIGHT
	ld [W2_T1RowCount], a
.tileRow
REPT SCREEN_WIDTH
	ld a, [hli]
	and $7f
	ld [de], a
	inc de
ENDR
	ld a, SURROUNDING_WIDTH - SCREEN_WIDTH
	add l
	ld l, a
	jr nc, .tileNoCarry
	inc h
.tileNoCarry
	ld a, [W2_T1RowCount]
	dec a
	ld [W2_T1RowCount], a
	jp nz, .tileRow
	xor a
	ldh [rWBK], a
	scf
	ret

; HOOK_T1_ROW, at the end of CopyToRedrawRowOrColumnSrcTiles, hl = its source + 40 (two rows of wTileMap): their
; attributes go to W2_T1AttrSrc for DrawMapRow. Keeps every register.
JohtoT1RowAttr::
	push af
	push bc
	push de
	push hl
	ld de, -(wTileMap + 2 * SCREEN_WIDTH) + W2_T1AttrMap
	add hl, de
	ld de, W2_T1AttrSrc
	ld c, 2 * SCREEN_WIDTH
	ld a, 2
	ldh [rWBK], a
	ld a, [W2_T1Active]
	and a
	jr z, .done
.loop
	ld a, [hli]
	ld [de], a
	inc de
	dec c
	jr nz, .loop
.done
	xor a
	ldh [rWBK], a
	pop hl
	pop de
	pop bc
	pop af
	ret

; HOOK_T1_COLUMN, at the end of ScheduleColumnRedrawHelper, hl = its source + 18 rows: the attributes of the two
; columns, in the order of wRedrawRowOrColumnSrcTiles. Keeps every register.
JohtoT1ColumnAttr::
	push af
	push bc
	push de
	push hl
	ld de, -(wTileMap + SCREEN_HEIGHT * SCREEN_WIDTH) + W2_T1AttrMap
	add hl, de
	ld de, W2_T1AttrSrc
	ld c, SCREEN_HEIGHT
	ld a, 2
	ldh [rWBK], a
	ld a, [W2_T1Active]
	and a
	jr z, .done
.loop
	ld a, [hli]
	ld [de], a
	inc de
	ld a, [hl]
	ld [de], a
	inc de
	ld a, SCREEN_WIDTH - 1
	add l
	ld l, a
	jr nc, .noCarry
	inc h
.noCarry
	dec c
	jr nz, .loop
.done
	xor a
	ldh [rWBK], a
	pop hl
	pop de
	pop bc
	pop af
	ret

; HOOK_T1_SCREEN, at the start of CopyScreenTileBufferToVRAM (text boxes: the whole screen in three VBlanks of 6 rows).
; Looking the attributes up in VBlank (map cell or text cell) took 3,005 M-cycles for 6 rows, more than the 2,280 of
; a VBlank (spike 10.5e): they are computed here, outside VBlank, into W2_TilesetPaletteMap as a 20x18 grid (a T1 map
; never reads it as a per-tile table), and WindowTransferBgRowsAndColorsT1 only copies them. Keeps every register.
JohtoT1ScreenAttr::
	push af
	push bc
	push de
	push hl
	ld a, 2
	ldh [rWBK], a
	ld a, [W2_T1Active]
	and a
	jr z, .done
	ld a, [W2_TileBasedPalettes]
	and a
	jr z, .done
	ld hl, W2_T1AttrMap
	ld de, W2_TilesetPaletteMap
	ld bc, SCREEN_AREA
.copy
	ld a, [hli]
	ld [de], a
	inc de
	dec bc
	ld a, b
	or c
	jr nz, .copy
	ld hl, wTileMap ; WRAM0: readable with bank 2 mapped
	ld de, W2_TilesetPaletteMap
	ld bc, SCREEN_AREA
.text
	ld a, [hli]
	cp $60
	jr c, .mapCell
	ld a, 7
	ld [de], a
.mapCell
	inc de
	dec bc
	ld a, b
	or c
	jr nz, .text
.done
	xor a
	ldh [rWBK], a
	pop hl
	pop de
	pop bc
	pop af
	ret

; HOOK_T1_TILES, at the end of LoadTilesetTilePatternData (its callers turn the LCD off): a T1 map also gets the 96 tiles
; of VRAM bank 1 (the second half of its graphics, wTilesetGfxPtr + $600) and its map's roof over bank-0 numbers
; $0a-$12 (Crystal's LoadMapGroupRoof). Nothing else writes VRAM bank 1 at $9000-$95ff, so menus and battles that reload
; bank 0 leave these alone. Keeps every register.
JohtoT1Tiles::
	push af
	push bc
	push de
	push hl
	ldh a, [rLCDC]
	and LCDC_ON
	jr nz, .done ; never with the LCD on
	ld a, 2
	ldh [rWBK], a
	ld a, [W2_T1Active]
	ld c, a
	xor a
	ldh [rWBK], a
	ld a, c
	and a
	jr z, .done
	ld a, [wCurMapTileset]
	ld c, a
	ld a, 2
	ldh [rWBK], a
	ld a, c
	ld [W2_T1VramTileset], a
	xor a
	ldh [rWBK], a
	call JohtoT1LoadRoof
	ld a, [wTilesetGfxPtr]
	ld l, a
	ld a, [wTilesetGfxPtr + 1]
	ld h, a
	ld de, MAP_TILESET_SIZE tiles
	add hl, de
	ld de, vTileset
	ld bc, MAP_TILESET_SIZE tiles
	ld a, 1
	ldh [rVBK], a ; no interrupt touches VRAM while the LCD is off
	ld a, [wTilesetBank]
	call FarCopyData
	xor a
	ldh [rVBK], a
.done
	pop hl
	pop de
	pop bc
	pop af
	ret

; The roof of wCurMap over bank-0 tile numbers $0a-$12: JohtoT1MapRoofs lists (map id, roof + 1, colour group) for the
; maps that have one. Clobbers a, bc, de, hl.
JohtoT1LoadRoof:
	ld a, [wCurMap] ; region: aware, only called for a Johto tileset (region 1)
	ld b, a
	ld hl, JohtoT1MapRoofs
.search
	ld a, [hli]
	cp $ff
	ret z
	cp b
	jr z, .found
	inc hl
	inc hl
	jr .search
.found
	ld a, [hl] ; roof + 1, 0 = none
	and a
	ret z
	dec a
	ld hl, JohtoT1Roofs
	ld bc, ROOF_LENGTH tiles
	jr z, .gotRoof
.next
	add hl, bc
	dec a
	jr nz, .next
.gotRoof
	ld de, vTileset + $0a tiles
	jp CopyData ; hl -> de, bc bytes, the roof is in this bank

; HOOK_T1_RELOAD, in CheckMapConnections after the new map's header and blocks are loaded. The view on screen is the old
; map's, so it is redrawn at every connection of a T1 map: between two tilesets (johto and johto_modern) the new tiles are
; loaded and the view redrawn with the LCD off, for about 3 frames; inside one tileset the rows are redrawn with the screen
; on, two rows a frame (9 frames). The player stays where he is. Kanto maps: the first 8 instructions. Clobbers all.
JohtoT1Reload::
	ld a, 2
	ldh [rWBK], a
	ld a, [W2_T1Active]
	ld c, a
	ld a, [W2_T1VramTileset]
	ld b, a
	xor a
	ldh [rWBK], a
	ld a, c
	and a
	ret z
	ld a, [wCurMapTileset]
	cp b
	jr nz, .newTileset
	; the same tiles: the cells that showed the old map beyond the 3-block strip (the new map is a different size, and its
	; border blocks differ) are stale: the view is redrawn two rows per frame (the cut tree's RedrawMapView), no LCD off
	farjp RedrawMapView
.newTileset
	call DisableLCD
	xor a
	ldh [hSCX], a ; the step is complete: the view is a whole number of cells from the BG map's origin, so the map is
	ldh [hSCY], a ; redrawn from its top-left corner like LoadMapData does
	ldh [hRedrawRowOrColumnMode], a
	ld [wMapViewVRAMPointer], a
	ld a, HIGH(vBGMap0)
	ld [wMapViewVRAMPointer + 1], a
	call LoadTilesetTilePatternData
	call LoadCurrentMapView
	call _LoadMapVramAndColors
	jp EnableLCD

; Called at the end of LoadTilesetHeader (farcall): W2_T1Active, the attribute table and the animation program of the
; tileset just loaded (a Kanto tileset: nothing animates here, W2_T1Active = 0). No stack use while bank 2 is mapped.
; Clobbers a, bc, de, hl.
JohtoT1Tileset::
	ld a, [wCurMapTileset]
	sub FIRST_JOHTO_TILESET
	jr nc, .t1
	ld a, 2
	ldh [rWBK], a
	xor a
	ld [W2_T1Active], a
	ld [W2_T1AnimCycle], a
	ldh [rWBK], a
	ret
.t1
	ld c, a
	ld b, 0
	ld hl, JohtoT1AttrPages
	add hl, bc
	ld d, [hl] ; the attribute table's page
	ld hl, JohtoT1Anims
	add hl, bc
	add hl, bc
	ld a, [hli]
	ld h, [hl]
	ld l, a ; hl = the tileset's animation image, 0 if none
	ld a, 2
	ldh [rWBK], a
	ld a, d
	ld [W2_T1AttrPage], a
	ld a, 1
	ld [W2_T1Active], a
	xor a
	ld [W2_T1AnimCycle], a ; the VBlank sees "no program" until the image is in
	ld [W2_T1AnimTimer], a
	ld a, h
	or l
	jr z, .done
	ld a, [hli]
	ld c, a ; the cycle length, written last
	ld de, W2_T1AnimCycle + 1
	ld b, W2_T1AnimImageLength - 1
.copy
	ld a, [hli]
	ld [de], a
	inc de
	dec b
	jr nz, .copy
	ld a, c
	ld [W2_T1AnimCycle], a
.done
	xor a
	ldh [rWBK], a
	ret

; Called at the end of LoadTilesetPalette (farcall), d = the WRAM bank to leave mapped: for a Johto tileset, Crystal's
; seven BG palettes of the tileset's usual environment (day) over palettes 0-6 (7 stays the text box), and the colours of
; the map's roof in palette 6. The period rows of 10.6b (Kanto nights) and the roof colours by period are 12.6's.
; Keeps d (no stack use while bank 2 is mapped). Clobbers a, bc, e, hl.
JohtoT1LoadPalettes::
	xor a
	ldh [rWBK], a
	ld a, [wCurMapTileset]
	sub FIRST_JOHTO_TILESET
	jr c, .leave
	add a
	ld c, a
	ld b, 0
	ld hl, JohtoT1Palettes
	add hl, bc
	ld a, [hli]
	ld b, [hl]
	ld c, a ; bc = the tileset's 7 palettes
	ld a, [wCurMap] ; region: aware, only for a Johto tileset (region 1)
	ld e, a
	ld a, 2
	ldh [rWBK], a
	ld hl, W2_BgPaletteData
.copy
	ld a, [bc]
	inc bc
	ld [hli], a
	ld a, l
	cp LOW(W2_BgPaletteData + 7 * 8)
	jr nz, .copy
	ld hl, JohtoT1MapRoofs ; the roof of the map: (map, roof + 1, colour group)
.search
	ld a, [hli]
	cp $ff
	jr z, .leave
	cp e
	jr z, .found
	inc hl
	inc hl
	jr .search
.found
	inc hl
	ld a, [hl] ; colour group, 8 bytes each: the day pair, then the night pair
	ld l, a
	ld h, 0
	add hl, hl
	add hl, hl
	add hl, hl
	ld bc, JohtoT1RoofColours
	add hl, bc
	ld bc, W2_BgPaletteData + 6 * 8 + 2 ; colours 1 and 2 of palette 6
.roof
	ld a, [hli]
	ld [bc], a
	inc bc
	ld a, c
	cp LOW(W2_BgPaletteData + 6 * 8 + 6)
	jr nz, .roof
.leave
	ld a, d
	ldh [rWBK], a
	ret


; ---------------------------------------------------------------- collision classes (Crystal's COLL_* values)
; The renumbering gives each tileset a band table (first VRAM number, COLL_* value; $ff ends): the class of a probe tile is
; the class of the last band that starts at or below its number. One routine answers it for every consumer: the ledges
; below, and what Lots 14-15 add (grass encounters, surf and the waterfall, cut and headbutt trees, pits, ice).

; a = a probe tile number (wTileMap holds them stripped of the bank bit) -> a = its COLL_* value in the current Johto
; tileset (COLL_FLOOR for anything else). Meant for farcall: clobbers b, c, d, hl.
JohtoT1TileClass::
	ld c, a
	ld a, [wCurMapTileset]
	sub FIRST_JOHTO_TILESET
	jr c, .none
	add a
	ld e, a
	ld d, 0
	ld hl, JohtoT1Bands
	add hl, de
	ld a, [hli]
	ld h, [hl]
	ld l, a
	ld d, 0
.next
	ld a, [hli]
	cp $ff
	jr z, .found
	ld b, a ; the first number of the band
	ld a, c
	cp b
	jr c, .found
	ld a, [hli]
	ld d, a
	jr .next
.found
	ld a, d
	ret
.none
	xor a
	ret

; Crystal's hop classes: the directions a ledge cell can be entered from (the input that makes the player jump it)
JohtoLedgeInputs:
	db PAD_RIGHT            ; COLL_HOP_RIGHT
	db PAD_LEFT             ; COLL_HOP_LEFT
	db PAD_UP               ; COLL_HOP_UP
	db PAD_DOWN             ; COLL_HOP_DOWN
	db PAD_DOWN | PAD_RIGHT ; COLL_HOP_DOWN_RIGHT
	db PAD_DOWN | PAD_LEFT  ; COLL_HOP_DOWN_LEFT
	db PAD_UP | PAD_RIGHT   ; COLL_HOP_UP_RIGHT
	db PAD_UP | PAD_LEFT    ; COLL_HOP_UP_LEFT

; HandleLedges for a Johto tileset (farcall from engine/overworld/ledges.asm): is the tile in front of the player a hop cell
; that can be entered in the direction he faces and holds? e = that input (the jump), z = no ledge. Clobbers all.
JohtoT1LedgeInput::
	predef GetTileAndCoordsInFrontOfPlayer
	ld a, [wTileInFrontOfPlayer]
	call JohtoT1TileClass
	sub COLL_HOP_RIGHT
	jr c, .none
	cp COLL_HOP_UP_LEFT - COLL_HOP_RIGHT + 1
	jr nc, .none
	ld e, a
	ld d, 0
	ld hl, JohtoLedgeInputs
	add hl, de
	ld c, [hl] ; the inputs that enter this cell
	ld a, [wSpritePlayerStateData1FacingDirection]
	srl a
	srl a ; down 0, up 1, left 2, right 3
	ld e, a
	ld hl, .padOfFacing
	add hl, de
	ld a, [hl]
	ld b, a ; the input of the direction he faces
	and c
	jr z, .none
	ld a, b
	ld c, a
	ldh a, [hJoyHeld]
	and c
	ld e, a ; Bankswitch clobbers a: the result is in e (and z if the pad does not hold the input)
	ret
.none
	xor a
	ld e, a
	ret
.padOfFacing
	db PAD_DOWN, PAD_UP, PAD_LEFT, PAD_RIGHT
