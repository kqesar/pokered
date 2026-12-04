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

; GX follower Pokémon: carry if the lead party mon is shiny (never an egg: it is not drawn,
; and EGG has no shiny palette)
IsLeadShiny::
	ld a, [wPartySpecies] ; species-lo ok (an egg test of the list)
	cp EGG
	ret z ; equal: no carry
	ld hl, wPartyMon1DVs
	jr IsShinyDVs

; a = species (low byte), b = its high byte, e = palette slot: replaces the two middle colors of that palette
; (wram bank 2) with the species' shiny colors, whatever wram bank is mapped. The colors are
; MonColors' (data/pokemon/mon_colors.asm), looked up by the 16-bit species id (GX 11.3, 11.4 g).
LoadShinyColors:
	ld d, a
	ld a, b
	or_species_hi_into_e
	set BIT_MON_COLORS_SHINY, e
	farjp LoadMonColors

; end of SetPal_Battle_Common (wram bank 1 mapped): the colors of the player's and the enemy's mon
; (GBC sprite style: the species' own, shiny ones for a shiny mon), then a mega's colors.
; W2_BattleMonPalette / W2_EnemyMonPalette are PAL_MON when the side is a species
; (a trainer's picture has its class palette and keeps it).
ApplyBattleMonColors::
	call .player
	call .enemy
	callfar ApplyBattleMegaColors
	ret

; The player's mon: a mon that transformed keeps its own colors, shiny ones if it is shiny (Transform changes the
; picture and the stats, not the palette: as W2_BattleMonPalette always kept it, and as the transform animation, which
; refreshes the palettes before TRANSFORMED is set, shows it). The two colors it ended up with are kept in
; W2_BattleMonColors at every refresh while it is not transformed, and put back while it is: the DVs it was given
; by Transform are the target's, so they must not decide the colors again.
.player
	ld a, [wPlayerBattleStatus3]
	bit TRANSFORMED, a
	jr nz, .playerTransformed
	ld hl, W2_BattleMonPalette
	call ReadColorByte
	cp PAL_MON
	jr nz, .playerShiny
	ld a, [wBattleMonSpecies]
	ld d, a
	ld e, 0 ; palette 0
	ld a, [wBattleMonSpeciesHi]
	or_species_hi_into_e
	farcall LoadMonColors
.playerShiny
	ld hl, wBattleMonDVs
	call IsShinyDVs
	jr nc, .keepColors
	ld a, [wBattleMonSpeciesHi]
	ld b, a
	ld a, [wBattleMonSpecies]
	ld e, 0
	call LoadShinyColors
.keepColors
	ld a, 2
	ldh [rWBK], a ; (nothing pushed while bank 2 is mapped)
	ld hl, W2_BgPaletteData + 2
	ld de, W2_BattleMonColors
	ld b, 2 * 2
.saveColors
	ld a, [hli]
	ld [de], a
	inc de
	dec b
	jr nz, .saveColors
	ld a, 1
	ldh [rWBK], a
	ret

.playerTransformed
	ld a, 2
	ldh [rWBK], a
	ld hl, W2_BattleMonColors
	ld de, W2_BgPaletteData + 2
	ld b, 2 * 2
.restoreColors
	ld a, [hli]
	ld [de], a
	inc de
	dec b
	jr nz, .restoreColors
	ld a, 1
	ld [W2_ForceBGPUpdate], a
	ldh [rWBK], a
	ret

; The enemy's mon: its own species (wEnemyMonSpecies2 ignores Transform), shiny by its own DVs: a transformed
; enemy has the target's DVs now, the ones it had are in wTransformedEnemyMonOriginalDVs.
.enemy
	ld hl, W2_EnemyMonPalette
	call ReadColorByte
	cp PAL_MON
	jr nz, .enemyShiny
	ld a, [wEnemyMonSpecies2]
	ld d, a
	ld e, 1 ; the enemy's palette (1)
	ld a, [wEnemyMonSpecies2Hi]
	or_species_hi_into_e
	farcall LoadMonColors
.enemyShiny
	ld hl, wEnemyMonDVs
	ld a, [wEnemyBattleStatus3]
	bit TRANSFORMED, a
	jr z, .enemyDVs
	ld hl, wTransformedEnemyMonOriginalDVs
.enemyDVs
	call IsShinyDVs
	ret nc
	ld a, [wEnemyMonSpecies2Hi]
	ld b, a
	ld a, [wEnemyMonSpecies2]
	ld e, 1
	jp LoadShinyColors

; a = the byte at hl of wram bank 2, with wram bank 1 mapped again (nothing pushed while bank 2 is)
ReadColorByte:
	ld a, 2
	ldh [rWBK], a
	ld a, [hl]
	ld b, a
	ld a, 1
	ldh [rWBK], a
	ld a, b
	ret

; end of SetPal_StatusScreen: the colors of the mon's picture, shiny ones if it is shiny
ApplyStatusScreenColors::
	ld a, [wCurPartySpeciesHi] ; GX 11.4 g: the species word
	ld b, a
	ld a, [wCurPartySpecies]
	inc b
	dec b
	jr nz, .species ; 256 and above: LoadMonColors knows what has colors
	cp NUM_POKEMON_INDEXES + 1 ; species-lo ok (the high byte is 0 here)
	ret nc
.species
	ld d, a
	ld e, 0 ; palette 0
	ld a, b
	or_species_hi_into_e
	farcall LoadMonColors
	ld hl, wLoadedMonDVs
	call IsShinyDVs
	ret nc
	ld a, [wCurPartySpeciesHi]
	ld b, a
	ld a, [wCurPartySpecies]
	ld e, 0
	jp LoadShinyColors

; B6.7: shiny colors for a hatchling's picture in the whole-screen palette (slot 0), after
; SET_PAL_POKEMON_WHOLE_SCREEN: the mon is party mon [wWhichPokemon], its species
; [wCurPartySpecies]. Called with callfar.
ApplyHatchShinyColors::
	ld a, [wWhichPokemon]
	ld hl, wPartyMon1DVs
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	call IsShinyDVs
	ret nc
	ld a, [wCurPartySpeciesHi] ; GX 11.4 g: set by NightSetSpeciesPalette
	ld b, a
	ld a, [wCurPartySpecies]
	ld e, 0
	jp LoadShinyColors

; status screen page 1: the gender at (18,0), and a star in the top-right corner for a
; shiny mon, where Crystal shows it (the glyph uses a blank tile of the English font, $df)
StatusScreenMarks::
	callfar StatusScreenGender
	call GetCurPartySpecies ; GX 11.4: the species word (an egg and a gap have no star)
	call SpeciesIsReal
	ret nc
	ld hl, wLoadedMonDVs
	call IsShinyDVs
	ret nc
	ld a, '★'
	ldcoord_a 19, 0
	ret

; d = 0 for the player's mon, 1 for the enemy's: after its send-out cry, a shiny
; mon sparkles as in Crystal (BattleAnim_Shiny in pret/pokecrystal).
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
; a pause after the cry, so that the sparkles' sound is not heard as part of it
	ld c, 20
	call DelayFrames
	; fallthrough

; Crystal's shiny animation, frame by frame: eight sparkles appear one every 4
; frames on a circle of radius 16 around the mon (BattleAnimFunc_Shiny), each a
; 16x16 burst, then a big and a small cross in turn (frameset SPARKLE, 4 frames per
; step), with SFX_SHINE for each; the background flashes inverted once (FLASH_INVERTED)
; and the sparkles' palette alternates every 3 frames (CYCLE_OBPALS_GRAY_AND_YELLOW).
; Coordinates are Crystal's OAM ones: the battle layout is the Gen 2 one.
DEF SHINY_SPARKLES     EQU 8
DEF SHINY_SPARKLE_GAP  EQU 4
DEF SHINY_SPARKLE_STEP EQU 4 ; frames per frameset step (oamframe duration 3, + 1)
DEF SHINY_SPARKLE_LIFE EQU 5 * SHINY_SPARKLE_STEP
DEF SHINY_ANIM_LENGTH  EQU (SHINY_SPARKLES - 1) * SHINY_SPARKLE_GAP + 32 ; anim_wait 32
DEF SHINY_TILE_BURST   EQU 0 ; tiles loaded at the start of the sprite tiles
DEF SHINY_TILE_BIG     EQU 1
DEF SHINY_TILE_SMALL   EQU 2

ShinySparkleAnim:
	push de
	ld de, ShinySparkleGFX
	ld hl, vSprites
	lb bc, BANK(ShinySparkleGFX), 3
	call CopyVideoData
	callfar _LoadAnimationTilesetPalettes ; the attack sprite palettes
	ld a, 2
	ldh [rWBK], a ; (nothing pushed while bank 2 is mapped)
	ld a, ATK_PAL_YELLOW ; PAL_BATTLE_OB_YELLOW in Crystal
	ld hl, W2_SpritePaletteMap + SHINY_TILE_BURST
	ld [hli], a
	ld [hli], a
	ld [hl], a
	ld a, 1
	ld [W2_ForceOBPUpdate], a
	ldh [rWBK], a
	pop de
	ldh a, [rBGP]
	push af
	ldh a, [rOBP0]
	push af
	ld a, d
	and a
	lb de, 48, 96 ; player: d = x, e = y
	jr z, .gotCenter
	lb de, 132, 40 ; enemy (Crystal's FIX_COORDS: x = 180 - 48, y = $88 - 96)
.gotCenter
	ld c, 0 ; frame
.frame
	push bc
	push de
; background: normal, inverted from frame 5 to 9, normal (FLASH_INVERTED $0, $4, $3)
	ld a, c
	cp 5
	ld b, %11100100
	jr c, .bgp
	cp 10
	jr nc, .bgp
	ld b, %00011011
.bgp
	ld a, b
	ldh [rBGP], a
; sparkle palette: %11100100 then %10010000, 3 frames each
	ld a, c
	ld b, -1
.div3
	inc b
	sub 3
	jr nc, .div3
	bit 0, b
	ld a, %11100100
	jr z, .obp
	ld a, %10010000
.obp
	ldh [rOBP0], a
; a new sparkle (and its sound) every 4 frames
	ld a, c
	cp SHINY_SPARKLES * SHINY_SPARKLE_GAP
	jr nc, .noSound
	and SHINY_SPARKLE_GAP - 1
	jr nz, .noSound
	ld a, SFX_SHINE
	call PlaySound
.noSound
	call .drawSparkles
	pop de
	pop bc
	call DelayFrame
	inc c
	ld a, c
	cp SHINY_ANIM_LENGTH
	jr c, .frame
	call ClearSprites
	pop af
	ldh [rOBP0], a
	pop af
	ldh [rBGP], a
	ret

; c = frame, d / e = center x / y (OAM coordinates; x < 80 is the player's side).
; Writes the OAM of every living sparkle.
.drawSparkles
	ld hl, wShadowOAM
	ld b, SHINY_SPARKLES * 4 ; at most 4 sprites per sparkle
	xor a
.clear
	ld [hli], a
	ld [hli], a
	ld [hli], a
	ld [hli], a
	dec b
	jr nz, .clear
	ld hl, wShadowOAM
	ld b, 0 ; sparkle index
.sparkle
	ld a, b
	add a
	add a ; * SHINY_SPARKLE_GAP: frame where it appears
	cp c
	jr z, .born
	jr nc, .next ; not born yet
.born
	cpl
	inc a
	add c ; age = frame - 4 * index
	cp SHINY_SPARKLE_LIFE
	jr nc, .next ; gone
	push bc
	push de
	push af
; anchor = center + circle offset (x mirrored on the enemy's side)
	ld a, b
	add a
	push hl
	ld hl, ShinySparkleOffsets
	add l
	ld l, a
	jr nc, .noCarry
	inc h
.noCarry
	ld a, [hli]
	ld c, a ; dx
	ld a, [hl] ; dy
	pop hl
	add e
	ld e, a ; y
	ld a, d
	cp 80
	ld a, c
	jr c, .playerSide
	cpl
	inc a
.playerSide
	add d
	ld d, a ; x
	pop af ; age
	cp SHINY_SPARKLE_STEP
	jr nc, .cross
; 16x16 burst: the quarter tile, mirrored four times around the anchor
	ld a, e
	sub 8
	ld b, a
	ld a, d
	sub 8
	ld c, 0
	call .sprite ; (-8, -8)
	ld a, d
	ld c, OAM_XFLIP
	call .sprite ; (0, -8)
	ld a, e
	ld b, a
	ld a, d
	sub 8
	ld c, OAM_YFLIP
	call .sprite ; (-8, 0)
	ld a, d
	ld c, OAM_XFLIP | OAM_YFLIP
	call .sprite ; (0, 0)
	jr .done
.cross ; steps 1-4: big, small, big, small cross at (-4, -4)
	sub SHINY_SPARKLE_STEP
	and SHINY_SPARKLE_STEP
	ld c, SHINY_TILE_BIG
	jr z, .gotCross
	ld c, SHINY_TILE_SMALL
.gotCross
	ld a, e
	sub 4
	ld b, a
	ld a, d
	sub 4
	call .crossSprite
.done
	pop de
	pop bc
.next
	inc b
	ld a, b
	cp SHINY_SPARKLES
	jr c, .sparkle
	ret

; b = y, a = x, c = flags: one burst tile at [hl]
.sprite
	ld [hl], b
	inc hl
	ld [hli], a
	ld [hl], SHINY_TILE_BURST
	inc hl
	ld [hl], c
	inc hl
	ret

; b = y, a = x, c = tile: one cross, not flipped
.crossSprite
	ld [hl], b
	inc hl
	ld [hli], a
	ld [hl], c
	inc hl
	ld [hl], 0
	inc hl
	ret

; (dx, dy) on a circle of radius 16, one sparkle every 45 degrees, as Crystal's
; BattleAnim_Sine / Cosine with params $00, $08 ... $38
ShinySparkleOffsets:
	db  16,   0
	db  11,  11
	db   0,  16
	db -11,  11
	db -16,   0
	db -11, -11
	db   0, -16
	db  11, -11

ShinySparkleGFX: INCBIN "gfx/battle/shiny_sparkle.2bpp"

