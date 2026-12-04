; Hooks for engine/battle/draw_hud_pokeball_gfx.asm


; Called whenever the pokeball graphics for listing your party are loaded.
; Also need to load the palettes for them.
; Note: this uses overworld palette 0, but palette 2 of the attack palettes would also be
; suitable.
LoadPartyPokeballGfx:
	CALL_INDIRECT LoadOverworldSpritePalettes

	ld a, 2
	ldh [rWBK], a

	; Set the palette the pokeball sprite uses
	ld hl, W2_SpritePaletteMap + $31
	xor a ; SPR_PAL_ORANGE
	ld [hli], a
	ld [hli], a
	ld [hli], a
	ld [hli], a

	xor a
	ldh [rWBK], a

	jp LoadPartyPokeballGfx_orig


IF GEN_2_GRAPHICS

PlayerHUDHAX:
	ld hl, PlayerHUDTileMap
	jp PlayerHUDUpdateDone

PlayerHUDTileMap:
	db $73, $75, $6F

EnemyHUDHAX:
	ld [hl], $72
	ld a, [wIsInBattle]
	dec a
	jr  nz, .notWildBattle
	push hl
	ld a, [wEnemyMonSpecies2Hi] ; GX 11.4 c: IndexToPokedex reads the species word in the pair
	ld [wPokedexNumHi], a
	ld a, [wEnemyMonSpecies2]
	ld [wPokedexNum], a
	callfar IndexToPokedex
	ld b, FLAG_TEST
	ld hl, wPokedexOwned
	call DexFlagActionNum
	xor a
	ld [wPokedexNumHi], a ; (11.4 e: the number's high byte)
	ld a, c
	and a
	jr z, .notOwned
	hlcoord 1, 1
	ld [hl], $E9
.notOwned
	pop hl
.notWildBattle
	ld de, $0001
	jp EnemyHUDUpdateDone

ENDC
