; 60 fps overworld (GX), see engine/overworld/overworld_fps.asm. These run in the
; middle of AdvancePlayerSprite and OverworldLoop, where b and c (the step
; vectors) are live: ROM0, no bank switch.

	assert BIT_OVERWORLD_60FPS == 0 ; rrca puts it in the carry

; OverworldLoop.noCollision: a step starts
SetWalkCounter::
	ld a, [wOptions3]
	rrca
	ld a, 8
	jr nc, .gotCount
	ld hl, wOverworldFpsFlags
	res BIT_FPS_SPRITE_TICK, [hl] ; sprites updated this iteration: not the next one
	add a ; 16
.gotCount
	ld [wWalkCounter], a
	ret

; AdvancePlayerSprite: z if the walk counter shows the step's first advancement
; (7 out of 8, 15 out of 16); keeps b and c
IsFirstWalkAdvancement::
	ld a, [wOptions3]
	rrca
	ld a, [wWalkCounter]
	jr nc, .gotCount
	sub 8
.gotCount
	cp 7
	ret

; DoBikeSpeedup: an extra advancement, unless it would end the step. The walk
; counter must reach 0 in OverworldLoop's own AdvancePlayerSprite: one that
; skips 0 wraps to 255 and the player walks through walls and off the map.
ExtraWalkAdvancement::
	ld a, [wWalkCounter]
	cp 2
	ret c
	jp AdvancePlayerSprite

; AdvancePlayerSprite: b, c = step vectors -> scroll deltas (2 px at 30 fps, 1 px at 60)
GetWalkScrollDeltas::
	ld a, [wOptions3]
	rrca
	ret c
	sla b
	sla c
	ret
