; Map header pointers, moved out of ROM0 (496 bytes, P1 / docs/home-budget.md). Only LoadMapHeader and SavedMapGuard read
; them, once per map load, through this routine (farcall: a, b, c and hl are clobbered, de is kept).
; hl = MapHeaderPointers[wCurMap], the base of that map's header (in the map's own bank).
GetMapHeaderPointer::
	ld a, [wCurMap] ; region: aware, Kanto's table; HOOK_REGION_HEADER replaces the header in region 1
	ld c, a
	ld b, 0
	ld hl, MapHeaderPointers
	add hl, bc
	add hl, bc
	ld a, [hli]
	ld h, [hl]
	ld l, a
	ret

INCLUDE "data/maps/map_header_pointers.asm"
