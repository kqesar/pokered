IncrementDayCareMonExp:
	ld a, [wDayCareInUse]
	and a
	ret z
; GX: 1 exp per step, +1 per badge (docs/daycare.md)
	ld a, [wObtainedBadges]
	ld b, 1
.countBadges
	srl a
	jr nc, .noBadge
	inc b
.noBadge
	and a
	jr nz, .countBadges
	ld hl, wDayCareMonExp + 2
	ld a, [hl]
	add b
	ld [hld], a
	ret nc
	inc [hl]
	ret nz
	dec hl
	inc [hl]
	ld a, [hl]
	cp $50
	ret c
	ld a, $50
	ld [hl], a
	ret
