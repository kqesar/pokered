; 60 fps overworld (GX, batch 4), see docs/overworld-60fps.md. With the option
; (wOptions3, BIT_OVERWORLD_60FPS), a walking iteration of OverworldLoop waits one
; frame instead of two and moves the player 1 px instead of 2, over a walk counter
; of 16 instead of 8: the map scrolls at 60 fps, a step still takes 16 frames.
; Everything else keeps the original rate: the iterations where the player stands
; (joypad, map scripts, simulated joypad pauses) still take two frames, and the
; sprites (NPC movement and animations, spinner tiles) and the ledge jump advance
; every other walking iteration.

; OverworldLoop, first frame of an iteration (the second one is always waited)
OverworldLoopDelay::
	farcall FollowerOverworldTick ; (a new lead's icon and colors)
	farcall UpdateTimeAndPals ; GX: the day / night clock (wTimeOfDay) and its colours, see docs/day-night.md
	ld a, [wOptions3]
	bit BIT_OVERWORLD_60FPS, a
	jp z, DelayFrame
	ld hl, wOverworldFpsFlags
	ld a, [wWalkCounter]
	and a
	jr z, .standing
	set BIT_FPS_WALKED, [hl] ; walking: one frame
	ret
.standing
; the iteration right after a step takes one frame too: it starts the next step
; when a direction is held (16 iterations, 16 frames per step)
	bit BIT_FPS_WALKED, [hl]
	res BIT_FPS_WALKED, [hl]
	ret nz
	jp DelayFrame

; OverworldLoop.moveAhead (walking iterations after the first one of a step):
; spinner tiles and sprites, every other iteration at 60 fps
OverworldWalkSprites::
	ld a, [wOptions3]
	bit BIT_OVERWORLD_60FPS, a
	jr z, .update
	ld hl, wOverworldFpsFlags
	ld a, [hl]
	xor 1 << BIT_FPS_SPRITE_TICK
	ld [hl], a
	bit BIT_FPS_SPRITE_TICK, a
	ret nz
.update
	ld a, [wMovementFlags]
	bit BIT_SPINNING, a
	jr z, .noSpinning
	farcall LoadSpinnerArrowTiles
.noSpinning
	jp UpdateSprites
