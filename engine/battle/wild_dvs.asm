; Wild Pokémon DVs (GX): alpha Pokémon and the Shiny Charm. See
; docs/alpha-pokemon.md and docs/shiny.md.
;
; An alpha is a random wild encounter (grass, water, caves: not fishing nor the
; static encounters) that is 5 levels higher and has its Defense, Speed and Special
; DVs at 15, and its Attack DV at 15 or, for a female (gender is drawn like a plain
; mon's), at the highest value that keeps it female (RollAlphaDVs, docs/breeding.md).
; Nothing new is saved: in battle, an alpha is a wild mon of a random encounter with
; such DVs (a plain roll gives them 1 time in 32768); a caught alpha keeps its DVs.

DEF ALPHA_ENCOUNTER_CHANCE EQU 3 ; out of 256
DEF ALPHA_LEVEL_BONUS EQU 5
; the alpha's cry: a little deeper and longer than its species', still recognizable
; ($40 and +25 % shifted high notes by up to 7 semitones: players could not tell
; the species any more)
DEF ALPHA_CRY_PITCH_DOWN EQU $10
DEF SHINY_CHARM_ROLLS EQU 3

; DetermineWildOpponent, once a random encounter happens: decide whether it is an
; alpha. The alpha DVs set here make RollWildMonDVs keep them, 0 a plain mon.
; (Deciding here and not in LoadEnemyMonData keeps it to one roll per encounter:
; with the SILPH SCOPE, the Pokémon Tower loads the enemy mon twice.)
RollAlphaEncounter::
	call Random
.roll ; (tests force an alpha here)
	cp ALPHA_ENCOUNTER_CHANCE
	ld a, 0
	jr nc, .store
	ld a, [wCurEnemyLevel]
	add ALPHA_LEVEL_BONUS
	cp MAX_LEVEL + 1
	jr c, .gotLevel
	ld a, MAX_LEVEL
.gotLevel
	ld [wCurEnemyLevel], a
	jpfar RollAlphaDVs
.store
	ld [wEnemyMonDVs], a
	ld [wEnemyMonDVs + 1], a
	ret

; LoadEnemyMonData, wild mon that is not transformed: set wEnemyMonDVs. With the
; Shiny Charm, DVs that are not shiny are rolled again twice (3 / 8192, close to the
; modern 3 / 4096 for the Gen 2 rule).
RollWildMonDVs::
	call IsAlphaWildMon
	ret c ; alpha DVs already
	ld b, SHINY_CHARM
	call IsItemInBag
	ld c, 1
	jr z, .roll
	ld c, SHINY_CHARM_ROLLS
.roll
	push bc
	call Random
	ld [wEnemyMonDVs], a
	call Random
	ld [wEnemyMonDVs + 1], a
	ld hl, wEnemyMonDVs
	call IsShinyDVs
	pop bc
	ret c
	dec c
	jr nz, .roll
	ret

; Returns carry if the enemy is an alpha: a random wild encounter (no
; wCurOpponent) whose Defense, Speed and Special DVs are 15 and whose Attack DV is 15
; or the female maximum of its species.
IsAlphaWildMon::
	ld a, [wIsInBattle]
	cp WILD_BATTLE
	jr nz, .no
	ld a, [wCurOpponent] ; species-lo ok (0 = a random encounter: no species has a low byte of 0)
	and a
	jr nz, .no
	ld a, [wEnemyMonDVs + 1]
	inc a
	jr nz, .no
	ld a, [wEnemyMonDVs]
	or $f0
	inc a
	jr nz, .no ; Defense DV
	ld a, [wEnemyMonDVs]
	cp $f0
	jr nc, .yes ; Attack DV 15
	push bc
	push hl
	callfar IsFemaleAlphaDVs
	pop hl
	pop bc
	ret
.yes
	scf
	ret
.no
	and a
	ret

; Enemy HUD marks, after the level: the gender at (9,1), then an α for an alpha or a
; ◆ for a mega at (10,1), for the whole battle (the glyphs use blank tiles of the
; font, $dd-$df; the HUD area is cleared at each redraw)
PlaceEnemyHUDMarks::
	callfar PlaceEnemyGender
	call IsAlphaWildMon
	ld a, 'α'
	jr c, .place
	callfar IsEnemyMegaOnField ; GX: ◆ for the enemy's mega
	ret nc
	ld a, '◆'
.place
	ldcoord_a 10, 1
	ret

; PrintBeginningBattleText: the cry of the wild mon, deeper and longer for an
; alpha (like a bigger Pokémon of the same line: lower pitch, longer length).
PlayWildMonIntroCry::
	call IsAlphaWildMon
	ld a, [wEnemyMonSpecies2Hi]
	ld [wCurSpeciesHi], a ; PlayCry's argument (consumed)
	ld a, [wEnemyMonSpecies2]
	jp nc, PlayCry
	ld [wPokedexNum], a
	ld hl, wCurSpeciesHi
	ld a, [hl]
	ld [hl], 0
	ld [wPokedexNumHi], a
	predef IndexToPokedex
	ld a, [wPokedexNum]
	ld e, a
	ld hl, wPokedexNumHi
	ld d, [hl]
	ld [hl], 0
	ld hl, PokemonCries
	ld bc, 6 ; MON_CRY_LENGTH
	call GetTableEntry16
	call .farWord
	push de ; cry
	call .farWord
	ld a, e
	sub LOW(ALPHA_CRY_PITCH_DOWN)
	ld [wCryPitch], a
	ld a, d
	sbc HIGH(ALPHA_CRY_PITCH_DOWN)
	ld [wCryPitch + 1], a
	call .farWord
	ld b, d
	ld c, e
	srl b
	rr c
	srl b
	rr c
	srl b
	rr c ; length / 8
	ld a, e
	add c
	ld [wCryLength], a
	ld a, d
	adc b
	ld [wCryLength + 1], a
	pop de
	farcall _PlayCry
	jp WaitForSoundToFinish

; de = little-endian word at hl in the cry headers' bank, hl += 2
.farWord
	ld a, BANK(PokemonCries)
	call GetFarByte
	ld e, a
	inc hl
	ld a, BANK(PokemonCries)
	call GetFarByte
	ld d, a
	inc hl
	ret
