; GX 12.5, debug ROM only until Lot 14: which badge lets a Pokemon use a field move depends on the region of the map, as in Crystal. Kanto keeps its
; own (Cut Cascade, Fly Thunder, Surf Soul, Strength Rainbow, Flash Boulder); region 1 asks for the Johto badges (Cut Hive, Fly Storm, Surf Fog,
; Strength Plain, Flash Zephyr, and the two moves Kanto never had, Whirlpool Glacier and Waterfall Rising). Every check in the game already
; reads "a Kanto badge bit of a", so the translation is made once, here, and the sites keep their constants (ld_field_badges).
; A section of ROM0 of its own: the "Home" section is full up to the pinned LoadMonFrontSprite.
SECTION "Field Badges", ROM0

; GX 12.5: the badge byte of the field-move checks (ld_field_badges, docs/johto-town-map.md "Badges"): Kanto's wObtainedBadges as ever, region 1's
; Johto badges translated into the bit positions those checks read. Keeps everything but a and the flags: the start menu holds the
; field move's address in hl while it asks, so no farcall (which clobbers a, b, c, hl).
GetFieldBadges::
	ld a, [wCurRegion]
	dec a
	ld a, [wObtainedBadges]
	ret nz
	push bc
	push hl
	ld a, [wJohtoBadges]
	ld c, a
	ld hl, JohtoBadgeToFieldMask
	ld b, NUM_JOHTO_BADGES
	xor a
.loop
	srl c
	jr nc, .next
	or [hl]
.next
	inc hl
	dec b
	jr nz, .loop
	pop hl
	pop bc
	ret

; one byte per Johto badge (BIT_ZEPHYRBADGE ... BIT_RISINGBADGE): the bit its field move reads; the Mineral Badge gates no field move
JohtoBadgeToFieldMask:
	db 1 << BIT_BOULDERBADGE    ; Zephyr:  Flash
	db 1 << BIT_CASCADEBADGE    ; Hive:    Cut
	db 1 << BIT_RAINBOWBADGE    ; Plain:   Strength
	db 1 << BIT_SOULBADGE       ; Fog:     Surf
	db 0                        ; Mineral: (Crystal: obedience and stats only)
	db 1 << BIT_THUNDERBADGE    ; Storm:   Fly
	db 1 << BIT_FIELD_WHIRLPOOL ; Glacier: Whirlpool
	db 1 << BIT_FIELD_WATERFALL ; Rising:  Waterfall
	ASSERT @ - JohtoBadgeToFieldMask == NUM_JOHTO_BADGES

