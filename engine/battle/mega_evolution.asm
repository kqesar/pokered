; Mega Evolution (GX, batch 4), see docs/mega-evolution.md. A mega is a battle form
; of its species: the battle mon gets the form's base stats (recomputed with its
; level, DVs and EVs; HP never changes), types, pics and colors, while the
; party data stays untouched. The player needs the KEY STONE and the species'
; stone in the bag, chooses it with START in the FIGHT menu, once per battle; the
; mega lasts until the mon faints or the battle ends (it is mega again when sent
; back in). Some post-game trainers mega evolve their ace (MegaTrainers).

; a = MEGA_* -> hl = its MegaForms entry
GetMegaForm:
	dec a
	ld hl, MegaForms
	ld bc, MEGA_FORM_SIZE
	jp AddNTimes

; carry if the player's mega is the battle mon
IsPlayerMegaOnField::
	ld a, [wPlayerMegaSlot]
	and a
	ret z
	dec a
	ld b, a
	ld a, [wPlayerMonNumber]
	cp b
	jr nz, .no
	scf
	ret
.no
	and a
	ret

; carry if the enemy's mega is on the field
IsEnemyMegaOnField::
	ld a, [wEnemyMegaSlot]
	and a
	ret z
	dec a
	ld b, a
	ld a, [wEnemyMonPartyPos]
	cp b
	jr nz, .no
	scf
	ret
.no
	and a
	ret

; ---------------------------------------------------------------- FIGHT menu

; START in the FIGHT menu: no mega -> each form the player can use -> no mega
CyclePlayerMegaChoice::
	call CanPlayerChooseMega
	jr nc, .denied
	ld a, [wBattleMonSpeciesHi] ; GX 11.4 c: the species word (d:b)
	ld d, a
	ld a, [wBattleMonSpecies]
	ld b, a
	ld a, [wPlayerMegaChoice]
	ld c, a
	call NextMegaFormInBag
	jr c, .gotChoice
	ld a, [wPlayerMegaChoice]
	and a
	jr z, .denied ; no stone for this species
	xor a ; back to no mega
.gotChoice
	ld [wPlayerMegaChoice], a
	ld a, SFX_SWITCH
	jp PlaySound
.denied
	ld a, SFX_DENIED
	jp PlaySound

; carry if the player may mega evolve now: not done yet in this battle, KEY STONE
; in the bag, not a link battle, the battle mon neither transformed nor a mega
CanPlayerChooseMega:
	ld a, [wMegaFlags]
	bit BIT_PLAYER_MEGA_USED, a
	jr nz, .no
	ld a, [wLinkState]
	cp LINK_STATE_BATTLING
	jr z, .no
	ld a, [wPlayerBattleStatus3]
	bit TRANSFORMED, a
	jr nz, .no
	ld b, KEY_STONE
	predef GetQuantityOfItemInBag
	ld a, b
	and a
	jr z, .no
	scf
	ret
.no
	and a
	ret

; d:b = species (word), c = form to start after (0: from the first) -> carry and a = the
; next form of that species whose stone is in the bag
NextMegaFormInBag:
	ld a, c
.loop
	inc a
	cp NUM_MEGA_FORMS + 1
	jr nc, .none
	push af
	push bc
	call GetMegaForm
	pop bc
	ld a, [hli]
	cp b
	jr nz, .next
	ld a, [hli] ; (GX 11.4 c: the species of a form is a word)
	cp d
	jr nz, .next
	push bc
	push de
	ld b, [hl] ; stone
	predef GetQuantityOfItemInBag
	ld a, b
	pop de
	pop bc
	and a
	jr z, .next
	pop af
	scf
	ret
.next
	pop af
	jr .loop
.none
	and a
	ret

; FIGHT menu, each time the move box is drawn: "◆MEGA" (X / Y) over its top border
DrawMegaIndicator::
	hlcoord 11, 12
	ld a, '─'
	ld b, 8
.border
	ld [hli], a
	dec b
	jr nz, .border
	ld a, [wPlayerMegaChoice]
	and a
	ret z
	ld de, MegaIndicatorText
	cp MEGA_CHARIZARD_X
	jr z, .x
	cp MEGA_MEWTWO_X
	jr z, .x
	cp MEGA_CHARIZARD_Y
	jr z, .y
	cp MEGA_MEWTWO_Y
	jr nz, .gotText
.y
	ld de, MegaIndicatorYText
	jr .gotText
.x
	ld de, MegaIndicatorXText
.gotText
	hlcoord 11, 12
	jp PlaceString

MegaIndicatorText:
	db "◆MEGA@"
MegaIndicatorXText:
	db "◆MEGA X@"
MegaIndicatorYText:
	db "◆MEGA Y@"

; ---------------------------------------------------------------- turn

; MainInBattleLoop, once both moves are chosen and before the order is decided:
; the player's mega, then the enemy's (their new Speed counts this turn)
MegaTurnStart::
	gxhook HOOK_ABILITY_TURN_START ; GX (B9.10): nobody has moved yet (ANALYSTE), no critical hit waits (COLERIQUE)
; a mega that fainted is over (it comes back in its usual form)
	call IsPlayerMegaFainted
	jr nc, .playerChoice
	xor a
	ld [wPlayerMegaSlot], a
	ld [wPlayerMegaForm], a
.playerChoice
	ld a, [wPlayerMegaChoice]
	and a
	jr z, .enemy
	ld b, a
	xor a
	ld [wPlayerMegaChoice], a
	ld a, [wActionResultOrTookBattleTurn]
	and a
	jr nz, .enemy ; an item, a switch or a run attempt instead of a move
	push bc
	call CanPlayerChooseMega
	pop bc
	jr nc, .enemy
	ld a, b
	call MegaEvolvePlayer
.enemy
	call EnemyMegaChoice
	and a
	ret z
	jp MegaEvolveEnemy

; carry if the player's mega (anywhere in the party) has no HP left
IsPlayerMegaFainted:
	ld a, [wPlayerMegaSlot]
	and a
	ret z
	dec a
	ld hl, wPartyMon1HP
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld a, [hli]
	or [hl]
	ret nz ; (nc)
	scf
	ret

; a = MEGA_*
MegaEvolvePlayer:
	ld [wPlayerMegaForm], a
	ld a, [wPlayerMonNumber]
	inc a
	ld [wPlayerMegaSlot], a
	ld hl, wMegaFlags
	set BIT_PLAYER_MEGA_USED, [hl]
	xor a
	ldh [hWhoseTurn], a
	ld hl, MegaReactingText
	call PrintText
	ld d, 0 ; the player's side
	callfar ShinySparkleAnim
	call ApplyPlayerMegaStats
	call ApplyPlayerMegaTypes
	xor a
	ld [wCalculateWhoseStats], a
	callfar CalculateModifiedStats
	callfar ApplyBurnAndParalysisPenaltiesToPlayer
	callfar ApplyBadgeStatBoosts
	predef LoadMonBackPic ; (MegaPatchBackPic: the form's pic)
	ld a, $31 ; the back pic's first tile, as when it is sent out
	ldh [hStartTileID], a
	hlcoord 1, 5
	predef CopyUncompressedPicToTilemap
	call MegaFlashAndColors
	call WaitForSoundToFinish ; (the sparkles' sound: the species' cry is heard alone)
	call PlayBattleMonCry ; (GX 11.4 c: the species word)
	callfar DrawPlayerHUDAndHPBar
	xor a
	ldh [hWhoseTurn], a
	ld hl, MegaEvolvedText
	call PrintText
	gxhook HOOK_ABILITY_MEGA ; GX: the Mega form's ability (hWhoseTurn = the side)
	ret

; [wPlayerMegaForm]: the battle mon's unmodified and current stats from the form's
; base stats, with its level, DVs and EVs (its party struct)
ApplyPlayerMegaStats:
	ld a, [wPlayerMonNumber]
	ld hl, wPartyMon1HPEV - 1
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld d, h
	ld e, l
	ld a, [wBattleMonSpeciesHi] ; GX 11.4 c: ComputeMegaStats takes the high byte there (it reloads the header twice)
	ld [wCurSpeciesHi], a
	ld a, [wBattleMonSpecies]
	ld b, a
	ld a, [wBattleMonLevel]
	ld c, a
	ld a, [wPlayerMegaForm]
	ld hl, wPlayerMonUnmodifiedAttack
	call ComputeMegaStats
	call BattleMonToCurSpecies ; the species' own header again
	call GetMonHeader
	ld hl, wMegaTemp
	ld de, wPlayerMonUnmodifiedSpDef
	ld bc, 2
	call CopyData
; copy them to the current stats (the stat modifiers are applied by the caller)
	ld hl, wPlayerMonUnmodifiedAttack
	ld de, wBattleMonAttack
	ld bc, (NUM_STATS - 1) * 2
	call CopyData
	ld hl, wPlayerMonUnmodifiedSpDef
	ld de, wBattleMonSpDef
	ld bc, 2
	jp CopyData

; a = MEGA_*, b = species (its high byte in wCurSpeciesHi, consumed: GX 11.4 c), c = level, de = struct base for CalcStat (struct +
; MON_EVS - 1), hl = unmodified attack (defense, speed and special follow it).
; The Sp. Def is left in wMegaTemp (big endian).
ComputeMegaStats:
	push hl ; destination
	push de ; struct base
	push bc
	call GetMegaForm
	pop bc
	push bc
	push hl
	ld a, b
	ld [wCurSpecies], a ; species-lo ok (its high byte is wCurSpeciesHi, set by the caller)
	call GetMonHeader ; species-lo ok (its high byte is wCurSpeciesHi, set by the caller)
	pop hl
	pop bc
	ld de, MEGA_FORM_STATS
	add hl, de
	ld a, [hli]
	ld [wMonHBaseAttack], a
	ld a, [hli]
	ld [wMonHBaseDefense], a
	ld a, [hli]
	ld [wMonHBaseSpeed], a
	ld a, [hli]
	ld [wMonHBaseSpecial], a ; Sp. Atk
	ld a, [hl]
	ld [wMegaTemp], a
; CalcStat reads the level from wCurEnemyLevel
	ld a, [wCurEnemyLevel]
	ld b, a
	ld a, c
	ld [wCurEnemyLevel], a
	pop de ; struct base
	pop hl ; destination
	push bc ; b = the level to restore
	ld c, STAT_ATTACK
.statLoop
	push hl
	ld h, d
	ld l, e
	ld b, TRUE ; with EVs
	call CalcStat
	pop hl
	ldh a, [hMultiplicand + 1]
	ld [hli], a
	ldh a, [hMultiplicand + 2]
	ld [hli], a
	inc c
	ld a, c
	cp STAT_SPECIAL + 1
	jr c, .statLoop
; Sp. Def: the Special formula with the form's Sp. Def (as CalcSpDef does)
	ld a, [wMegaTemp]
	ld [wMonHBaseSpecial], a
	ld h, d
	ld l, e
	ld b, TRUE
	ld c, STAT_SP_DEF ; with the mon's Sp. Def EV
	call CalcStat
	ldh a, [hMultiplicand + 1]
	ld [wMegaTemp], a
	ldh a, [hMultiplicand + 2]
	ld [wMegaTemp + 1], a
	pop bc
	ld a, b
	ld [wCurEnemyLevel], a
	ret ; (the header holds the form's stats now: the caller loads the species' own again, GX 11.4 c)

ApplyPlayerMegaTypes:
	ld a, [wPlayerMegaForm]
	call GetMegaForm
	ld de, MEGA_FORM_TYPES
	add hl, de
	ld a, [hli]
	ld [wBattleMonType1], a
	ld a, [hl]
	ld [wBattleMonType2], a
	ret

; replaces LoadBattleMonSpDef (battle mon sent out, or levelled up): the Sp. Def,
; then the form's stats and types if the mon is the player's mega
LoadBattleMonSpDefMega::
	callfar LoadBattleMonSpDef
	call IsPlayerMegaOnField
	ret nc
	call ApplyPlayerMegaStats
	jr ApplyPlayerMegaTypes

; LoadMonBackPic, the header of the battle mon loaded: its mega's pic
MegaPatchBackPic::
	call IsPlayerMegaOnField
	ret nc
	ld a, [wPlayerBattleStatus3]
	bit TRANSFORMED, a
	ret nz
	ld a, [wPlayerMegaForm]
	call GetMegaForm
	ld de, MEGA_FORM_PIC_BANK
	add hl, de
	ld a, [hli]
	ld [wMonHPicBank], a
	inc hl
	inc hl ; (front)
	ld a, [hli]
	ld [wMonHBackSprite], a
	ld a, [hl]
	ld [wMonHBackSprite + 1], a
	ret

; ---------------------------------------------------------------- enemy

; Trainers who mega evolve (post-game rematches only): trainer class, species of
; the ace (a word, GX 11.4 c), form
MegaTrainers:
	db LANCE
	dw SALAMENCE
	db MEGA_SALAMENCE
	db RIVAL3
	dw CHARIZARD
	db MEGA_CHARIZARD_X
	db RIVAL3
	dw VENUSAUR
	db MEGA_VENUSAUR
	db RIVAL3
	dw BLASTOISE
	db MEGA_BLASTOISE
	db -1

; a = the form the enemy's mon mega evolves into now, 0: none
EnemyMegaChoice:
	ld a, [wMegaFlags]
	bit BIT_ENEMY_MEGA_USED, a
	jr nz, .none
	ld a, [wIsInBattle]
	cp TRAINER_BATTLE
	jr nz, .none
	ld a, [wLinkState]
	cp LINK_STATE_BATTLING
	jr z, .none
	ld a, [wEnemyBattleStatus3]
	bit TRANSFORMED, a
	jr nz, .none
	CheckEvent EVENT_BEAT_ELITE_FOUR
	jr z, .none
	ld hl, MegaTrainers
	ld a, [wTrainerClass]
	ld b, a
	ld a, [wEnemyMonSpecies]
	ld c, a
	ld a, [wEnemyMonSpeciesHi] ; GX 11.4 c: the rows hold the species word
	ld d, a
.loop
	ld a, [hli]
	cp -1
	jr z, .none
	cp b
	jr nz, .skipClass
	ld a, [hli]
	cp c
	jr nz, .skipHigh
	ld a, [hli]
	cp d
	jr nz, .next
	ld a, [hl]
	ret
.skipClass
	inc hl
.skipHigh
	inc hl
.next
	inc hl
	jr .loop
.none
	xor a
	ret

; a = MEGA_*
MegaEvolveEnemy:
	ld [wEnemyMegaForm], a
	ld a, [wEnemyMonPartyPos]
	inc a
	ld [wEnemyMegaSlot], a
	ld hl, wMegaFlags
	set BIT_ENEMY_MEGA_USED, [hl]
	ld a, 1
	ldh [hWhoseTurn], a
	ld a, [wTrainerClass] ; a line from the trainer first (B8.5), chosen per class: a MegaTrainers class
	ld hl, MegaLanceText  ; with no line here says nothing (add it below when adding a row to MegaTrainers)
	cp LANCE
	jr z, .speech
	ld hl, MegaChampionText
	cp RIVAL3
	jr nz, .noSpeech
.speech
	call PrintText
.noSpeech
	ld hl, MegaReactingText
	call PrintText
	ld d, 1 ; the enemy's side
	callfar ShinySparkleAnim
; stats from its trainer party data
	ld a, [wEnemyMonPartyPos]
	ld hl, wEnemyMon1HPEV - 1
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld d, h
	ld e, l
	ld a, [wEnemyMonSpeciesHi] ; GX 11.4 c: ComputeMegaStats takes the species' high byte here
	ld [wCurSpeciesHi], a
	ld a, [wEnemyMonSpecies]
	ld b, a
	ld a, [wEnemyMonLevel]
	ld c, a
	ld a, [wEnemyMegaForm]
	ld hl, wEnemyMonUnmodifiedAttack
	call ComputeEnemyMegaStats
	ld a, [wEnemyMegaForm]
	call GetMegaForm
	ld de, MEGA_FORM_TYPES
	add hl, de
	ld a, [hli]
	ld [wEnemyMonType1], a
	ld a, [hl]
	ld [wEnemyMonType2], a
	ld a, 1
	ld [wCalculateWhoseStats], a
	callfar CalculateModifiedStats
	callfar ApplyBurnAndParalysisPenaltiesToEnemy
; its front pic
	ld a, [wEnemyMonSpeciesHi] ; (GX 11.4: the species word)
	ld [wCurSpeciesHi], a
	ld [wCurPartySpeciesHi], a
	ld a, [wEnemyMonSpecies]
	ld [wCurSpecies], a
	ld [wCurPartySpecies], a
	call GetMonHeader ; species-lo ok (wCurSpeciesHi is set above, with wCurPartySpeciesHi)
	ld a, [wEnemyMegaForm]
	call GetMegaForm
	ld de, MEGA_FORM_PIC_BANK
	add hl, de
	ld a, [hli]
	ld [wMonHPicBank], a
	ld a, [hli]
	ld [wMonHFrontSprite], a
	ld a, [hli]
	ld [wMonHFrontSprite + 1], a
	inc hl
	inc hl ; (back)
	ld a, [hl]
	ld [wMonHSpriteDim], a
	ld de, vFrontPic
	call LoadMonFrontSprite
	call EnemyMonToCurSpecies ; (GX 11.4 c: the species word again, the first header consumed it)
	call GetMonHeader ; (its own header again)
	call MegaFlashAndColors
	call WaitForSoundToFinish
	call PlayEnemyMonCry
	callfar DrawEnemyHUDAndHPBar
	ld a, 1
	ldh [hWhoseTurn], a
	ld hl, MegaEvolvedText
	call PrintText
	gxhook HOOK_ABILITY_MEGA ; GX: the Mega form's ability (hWhoseTurn = the side)
	ret

; as ComputeMegaStats, then copied to the enemy's unmodified and current stats
ComputeEnemyMegaStats:
	call ComputeMegaStats
	call EnemyMonToCurSpecies ; the species' own header again
	call GetMonHeader
	ld hl, wMegaTemp
	ld de, wEnemyMonUnmodifiedSpDef
	ld bc, 2
	call CopyData
	ld hl, wEnemyMonUnmodifiedAttack
	ld de, wEnemyMonAttack
	ld bc, (NUM_STATS - 1) * 2
	call CopyData
	ld hl, wEnemyMonUnmodifiedSpDef
	ld de, wEnemyMonSpDef
	ld bc, 2
	jp CopyData

; ---------------------------------------------------------------- colors, flash

; the form's colors (SET_PAL_BATTLE: ApplyBattleMegaColors), with a white flash
MegaFlashAndColors:
	ld b, SET_PAL_BATTLE
	call RunPaletteCommand
	ld c, 3
.flash
	ldh a, [rBGP]
	push af
	ld a, %00000000 ; white
	ldh [rBGP], a
	push bc
	ld c, 4
	call DelayFrames
	pop bc
	pop af
	ldh [rBGP], a
	push bc
	ld c, 4
	call DelayFrames
	pop bc
	dec c
	jr nz, .flash
	ret

; end of SetPal_Battle (after the shiny colors): colors 1-2 of the megas on the
; field (wram bank 1 mapped; nothing pushed while bank 2 is)
ApplyBattleMegaColors::
	call IsPlayerMegaOnField
	jr nc, .enemy
	ld a, [wPlayerBattleStatus3]
	bit TRANSFORMED, a
	jr nz, .enemy
	ld hl, wBattleMonDVs
	call IsShinyDVsMega
	ld a, [wPlayerMegaForm]
	ld e, 0 ; the player's mon palette
	call LoadMegaColors
.enemy
	call IsEnemyMegaOnField
	ret nc
	ld a, [wEnemyBattleStatus3]
	bit TRANSFORMED, a
	ret nz
	ld hl, wEnemyMonDVs
	call IsShinyDVsMega
	ld a, [wEnemyMegaForm]
	ld e, 1 ; the enemy's mon palette
	; fallthrough

; a = MEGA_*, e = background palette, carry = shiny colors
LoadMegaColors:
	push af
	ld d, MEGA_FORM_COLORS
	jr nc, .gotColors
	ld d, MEGA_FORM_SHINY_COLORS
.gotColors
	pop af
	push de
	call GetMegaForm
	pop de
	ld a, d
	add l
	ld l, a
	jr nc, .noCarry
	inc h
.noCarry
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

; hl = DVs -> carry if shiny (as IsShinyDVs)
IsShinyDVsMega:
	ld a, [hli]
	ld b, a
	and $0f
	cp 10
	jr nz, .no
	ld a, [hl]
	cp $aa
	jr nz, .no
	bit 5, b
	jr z, .no
	scf
	ret
.no
	and a
	ret

; ---------------------------------------------------------------- HUD

; DrawPlayerHUDAndHPBar (instead of PlacePlayerHUDTiles): the HUD, the gender next
; to the level (B6.2), and ◆ before the name of a mega
PlacePlayerHUDTilesMega::
	callfar PlacePlayerHUDTiles
	callfar PlacePlayerGender
	call IsPlayerMegaOnField
	ret nc
	ld a, '◆'
	ldcoord_a 9, 7
	ret

; what the enemy trainer says before its Pokémon mega evolves (B8.5)
MegaLanceText:
	text "PETER:"
	line "Voici la vraie"
	cont "puissance des"
	cont "dragons!"

	para "MEGA-EVOLUTION!"
	prompt

MegaChampionText:
	text "<RIVAL>:"
	line "Tu croyais avoir"
	cont "tout vu, minable?"

	para "Admire ma"
	line "MEGA-EVOLUTION!"
	prompt

MegaReactingText:
	text "<USER>"
	line "réagit à la"
	cont "GEMME SESAME!"
	prompt

MegaEvolvedText:
	text "<USER>"
	line "a MEGA-EVOLUE!"
	prompt
