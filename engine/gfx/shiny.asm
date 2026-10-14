; Shiny Pokémon (GX), see docs/shiny.md.

; hl = DVs (Attack/Defense, Speed/Special). Returns carry if shiny, with the Gen 2
; rule: Defense, Speed and Special 10, Attack 2, 3, 6, 7, 10, 11, 14 or 15
; (1 in 8192). Trainers' Pokémon have fixed DVs ($98, $88): never shiny.
IsShinyDVs::
	ld a, [hli]
	ld b, a
	and $0f
	cp 10
	jr nz, .no
	ld a, [hl]
	cp $aa
	jr nz, .no
	bit 5, b ; Attack bit 1
	jr z, .no
	scf
	ret
.no
	and a
	ret

; a = species, e = palette slot: replaces the two middle colors of that palette
; (wram bank 2) with the species' shiny colors. Call with wram bank 1 mapped;
; nothing is pushed while bank 2 is mapped (the stack is in switchable wram).
LoadShinyColors:
	push de
	ld [wPokedexNum], a
	predef IndexToPokedex
	pop de
	ld a, [wPokedexNum]
	dec a
	ld l, a
	ld h, 0
	add hl, hl
	add hl, hl
	ld bc, ShinyPalettes
	add hl, bc
	ld a, e
	add a
	add a
	add a
	add LOW(W2_BgPaletteData + 2)
	ld e, a
	ld a, HIGH(W2_BgPaletteData + 2)
	adc 0
	ld d, a
	ld a, 2
	ldh [rWBK], a
	ld b, 2 * 2
.copy
	ld a, [hli]
	ld [de], a
	inc de
	dec b
	jr nz, .copy
	ld a, 1
	ld [W2_ForceBGPUpdate], a
	ldh [rWBK], a ; back to bank 1
	ret

; end of SetPal_Battle_Common: shiny colors for the player's and the enemy's mon
ApplyBattleShinyColors::
	ld a, [wPlayerBattleStatus3]
	bit TRANSFORMED, a
	jr nz, .enemy
	ld hl, wBattleMonDVs
	call IsShinyDVs
	jr nc, .enemy
	ld a, [wBattleMonSpecies]
	ld e, 0
	call LoadShinyColors
.enemy
	ld a, [wEnemyBattleStatus3]
	bit TRANSFORMED, a
	ret nz
	ld hl, wEnemyMonDVs
	call IsShinyDVs
	ret nc
	ld a, [wEnemyMonSpecies2]
	ld e, 1
	jp LoadShinyColors

; end of SetPal_StatusScreen: shiny colors for the mon's picture
ApplyStatusScreenShinyColors::
	ld a, [wCurPartySpecies]
	cp NUM_POKEMON_INDEXES + 1
	ret nc
	ld hl, wLoadedMonDVs
	call IsShinyDVs
	ret nc
	ld a, [wCurPartySpecies]
	ld e, 0
	jp LoadShinyColors

; status screen page 1: a star in the top-right corner for a shiny mon, where
; Crystal shows it (the glyph uses a blank tile of the English font, $df)
StatusScreenShinyStar::
	ld a, [wCurPartySpecies]
	cp NUM_POKEMON_INDEXES + 1
	ret nc
	ld hl, wLoadedMonDVs
	call IsShinyDVs
	ret nc
	ld a, '★'
	ldcoord_a 19, 0
	ret

; d = 0 for the player's mon, 1 for the enemy's: after its send-out cry, a shiny
; mon sparkles (the X item stars) with a twinkle sound, as in Gen 2.
ShinySparkle::
	ld hl, wBattleMonDVs
	ld a, d
	and a
	jr z, .gotDVs
	ld hl, wEnemyMonDVs
.gotDVs
	push de
	call IsShinyDVs
	pop de
	ret nc
	ldh a, [hWhoseTurn]
	push af
	ld a, d
	ldh [hWhoseTurn], a
	xor a
	ld [wAnimationType], a
	ld a, XSTATITEM_ANIM
	ld [wAnimationID], a
	predef MoveAnimation
	ld a, SFX_SHOOTING_STAR
	call PlaySoundWaitForCurrent
	call WaitForSoundToFinish
	pop af
	ldh [hWhoseTurn], a
	ret

INCLUDE "data/pokemon/shiny_palettes.asm"
