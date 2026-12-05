; Lot 14s: the pictures of a Johto map (docs/johto-sprites.md). Debug ROM only, included in the section of the sprite tables
; (data/maps/johto/maps.asm), so every table here is read with plain loads.
;
; pokered loads an outdoor map's NPC pictures from a fixed sprite set; Johto's 224 maps keep a LIST of pictures each (the map's own
; and its neighbours', data/maps/johto/r1_sprite_lists.asm) and every picture has one VRAM slot for the whole region
; (Region1SpriteSlots: bit 7 = VRAM bank, bits 0-3 = the nybble of the image index), so a connection never moves a loaded picture.
; The slots are pokered's own (bank 0: walking 1-9, still $a-$b) and bank 1's free half (walking 2-9 from tile 24, still $a-$d at
; tiles $78, $7c, $f8, $fc: the follower owns bank-1 tiles 0-23). PrepareOAMData reads the nybbles ($c and $d are new); the OAM
; attribute (palette, bank bit 3) is precomputed per object in SPRITESTATEDATA2_ATTR, so ColorOverworldSprite only copies it.
;
; Scratch: wSpriteSet (11 bytes, only pokered's own outdoor loader uses them; the HRAM temps of that loader share one union with hROMBankTemp).
; wSpriteSetID holds FIRST_R1_SET_ID + the list index of the pictures in VRAM (Kanto's sprite set ids and 0 are below: nothing of ours
; is in VRAM, which forces a full load: a warp, a menu, a battle, the gateway from Kanto).
; A connection loads only the pictures of the new list that the old one did not hold.

; HOOK_R1_SPRITES: the top of InitMapSprites. Carry = a region-1 map with a list: its pictures are loaded and the objects know
; their slot and attribute, InitMapSprites returns. No carry = the old code (Kanto, the two debug maps). Clobbers all.
DEF FIRST_R1_SET_ID EQU $40 ; Kanto's sprite set ids are below it (data/maps/sprite_sets.asm)

Region1InitMapSprites::
	ld a, [wCurRegion]
	cp REGION_JOHTO
	jr nz, .no
	ld c, 3
	call GetR1MapAttr ; the map's list
	cp $ff
	jr nz, .mine
.no
	and a
	ret
.mine
	ld b, a
	ld a, [wFontLoaded]
	bit BIT_FONT_LOADED, a ; after a text box: the font overwrote the walking halves of bank 0
	jp nz, .fontReload
	ld a, [wSpriteSetID]
	ld hl, .noList
	sub FIRST_R1_SET_ID ; Kanto's sprite set ids (and 0) are below: no list of ours is in VRAM
	jr c, .oldList
	call Region1GetSpriteList
.oldList
	ld a, h
	ld [wSpriteSet + 1], a
	ld a, l
	ld [wSpriteSet], a
	ld a, b
	add FIRST_R1_SET_ID
	ld [wSpriteSetID], a
	ld a, b
	call Region1GetSpriteList ; hl = the new list
	ld a, [hli]
	ld b, a
.picLoop
	ld a, b
	and a
	jr z, .objects
	ld a, [hli]
	ld c, a
	push hl
	ld a, [wSpriteSet + 1]
	ld h, a
	ld a, [wSpriteSet]
	ld l, a
	ld a, [hli]
	ld d, a
.oldLoop ; is the picture in the old list (already in VRAM)?
	ld a, d
	and a
	jr z, .notThere
	ld a, [hli]
	cp c
	jr z, .there
	dec d
	jr .oldLoop
.notThere
	push bc
	ld a, c
	call Region1LoadPicture
	pop bc
.there
	pop hl
	dec b
	jr .picLoop
.objects
	ld a, [wNumSprites]
	and a
	jr z, .done
	ld b, a
	ld e, $10 ; sprite 1
.object
	ld d, HIGH(wSpriteStateData1)
	ld a, [de] ; SPRITESTATEDATA1_PICTUREID
	cp SPRITE_VARS
	jr c, .picture
	sub SPRITE_VARS ; a variable sprite no script set: Crystal's initial picture
	ld l, a
	ld h, 0
	push de
	ld de, Region1VarSpriteDefaults
	add hl, de
	pop de
	ld a, [hl]
	ld [de], a
.picture
	sub FIRST_R1_SPRITE
	jr c, .nextObject
	push bc
	ld c, a
	ld b, 0
	ld hl, Region1SpriteSlots
	add hl, bc
	ld a, [hl]
	ld [wSpriteSet + 2], a
	ld hl, Region1SpritePals
	add hl, bc
	ld c, [hl] ; the picture's palette
	inc d ; sprite state data 2
	ld a, e
	add SPRITESTATEDATA2_FLAGS
	ld l, a
	ld h, d
	ld a, [hl]
	and $0f ; the object's own palette (PAL_NPC_*: 8-15) replaces it
	jr z, .gotPalette
	and 7
	ld c, a
.gotPalette
	ld a, [wSpriteSet + 2]
	rlca ; carry = VRAM bank 1
	ld a, c
	jr nc, .attribute
	or OAM_BANK1
.attribute
	ld b, a
	ld a, e
	add SPRITESTATEDATA2_ATTR
	ld l, a
	ld [hl], b
	ld a, [wSpriteSet + 2]
	and $0f
	inc a ; the VRAM slot: the nybble + 1
	ld b, a
	ld a, e
	add SPRITESTATEDATA2_IMAGEBASEOFFSET
	ld l, a
	ld [hl], b
	pop bc
.nextObject
	ld a, e
	add $10
	ld e, a
	dec b
	jr nz, .object
.done
	scf
	ret

; after a text box: the walking half of every bank-0 walking picture of the list again (bank 1 and the still slots are below the font)
.fontReload
	ld a, b
	call Region1GetSpriteList
	ld a, [hli]
	ld b, a
.fontLoop
	ld a, b
	and a
	jr z, .done
	ld a, [hli]
	push hl
	push bc
	call Region1ReloadWalkingHalf
	pop bc
	pop hl
	dec b
	jr .fontLoop

.noList
	db 0

; a = a list index. Out: hl = its record (the count, then the pictures). Clobbers a, de.
Region1GetSpriteList:
	ld l, a
	ld h, 0
	add hl, hl
	ld de, Region1SpriteListPtrs
	add hl, de
	ld a, [hli]
	ld h, [hl]
	ld l, a
	ret

; a = the nybble of a walking slot (1-9). Out: hl = $8000 + a * 12 tiles. Clobbers a, de.
Region1WalkDest:
	ld l, a
	ld h, 0
	ld d, h
	ld e, l
	add hl, hl
	add hl, de ; * 3
	REPT 6
		add hl, hl ; * 64
	ENDR
	set 7, h
	ret

; a = a picture id. Loads its sheet into its slot (the standing half and the walking half of a walking picture, the 4 tiles of a
; still one), with the screen on or off. Clobbers all.
Region1LoadPicture:
	sub FIRST_R1_SPRITE
	ret c
	ld c, a
	ld b, 0
	ld hl, Region1SpriteSlots
	add hl, bc
	ld a, [hl]
	ld [wSpriteSet + 2], a
	ld hl, Region1SpriteSheets
	add hl, bc
	add hl, bc
	add hl, bc
	add hl, bc
	ld a, [hli]
	ld e, a
	ld a, [hli]
	ld d, a
	ld a, [hli]
	ld [wSpriteSet + 3], a ; the sheet's ROM bank
	ld c, [hl] ; 12 or 4 tiles
	push de ; the sheet
	ld a, [wSpriteSet + 2]
	and $0f
	cp $0a
	jr c, .walking
; a still picture: $8780 + 4 tiles per slot, and the bank-1 slots $c and $d at $8f80 (the end of the walking half)
	sub $0a
	ld e, a
	rrca
	rrca
	ld l, a ; slot * $40
	ld h, 0
	ld de, $8780
	add hl, de
	ld a, [wSpriteSet + 2]
	and $0f
	cp $0c
	jr c, .gotDest
	ld de, $0780
	add hl, de
	jr .gotDest
.walking
	call Region1WalkDest
.gotDest
	ld d, h
	ld e, l
	pop hl ; the sheet
	push de ; where it goes
	ld a, [wSpriteSet + 2]
	rlca
	ld a, 0
	rla
	ld b, a ; the VRAM bank
	ld a, c
	swap a
	ld c, a ; bytes: 12 tiles = $c0, 4 tiles = $40
	ld a, [wSpriteSet + 3]
	call Region1VRAMCopy
	pop de
	ld a, [wSpriteSet + 2]
	and $0f
	cp $0a
	ret nc ; a still picture has no walking half
	ld a, d
	add 8 ; $800 further: the walking frames
	ld d, a
	ld c, $c0
	ld a, [wSpriteSet + 3]
	jp Region1VRAMCopy ; hl: the second half of the sheet follows the first

; a = a picture id. After a text box: its walking half again, if it is a bank-0 walking picture. Clobbers all.
Region1ReloadWalkingHalf:
	sub FIRST_R1_SPRITE
	ret c
	ld c, a
	ld b, 0
	ld hl, Region1SpriteSlots
	add hl, bc
	ld a, [hl]
	bit 7, a
	ret nz
	and $0f
	cp $0a
	ret nc
	call Region1WalkDest
	ld de, $0800
	add hl, de ; the walking frames
	push hl
	ld hl, Region1SpriteSheets
	add hl, bc
	add hl, bc
	add hl, bc
	add hl, bc
	ld a, [hli]
	ld e, a
	ld a, [hli]
	ld d, a
	ld a, [hl] ; the sheet's ROM bank
	ld hl, $00c0
	add hl, de ; the walking half is the second 12 tiles
	pop de
	ld b, 0
	ld c, $c0
	jp Region1VRAMCopy

INCLUDE "data/maps/johto/r1_sprite_lists.asm"
