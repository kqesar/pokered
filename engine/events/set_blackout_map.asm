SetLastBlackoutMap:
; Set the map to return to when
; blacking out or using Teleport or Dig.
; Safari rest houses don't count.

	push hl
	ld hl, SafariZoneRestHouses
	ld_kanto_map ; region: Kanto id (SafariZoneRestHouses)
	ld b, a
.loop
	ld a, [hli]
	cp -1
	jr z, .notresthouse
	cp b
	jr nz, .loop
	jr .done

.notresthouse
	ld a, [wLastMap]
	ld [wLastBlackoutMap], a
IF DEF(_DEBUG)
	ld a, [wCurRegion] ; GX 12.1: the point and its region are set together: wLastMap is a map of this region
	cp REGION_JOHTO
	ld a, REGION_KANTO
	jr nz, .setRegion
	ld a, REGION_JOHTO
.setRegion
	ld [wLastBlackoutRegion], a
ENDC
.done
	pop hl
	ret

INCLUDE "data/maps/rest_house_maps.asm"
