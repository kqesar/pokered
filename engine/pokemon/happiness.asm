; Happiness (GX, batch 5), Crystal's friendship with the same table and thresholds.
; The box / party / battle struct byte `Happiness` was the species' catch rate
; (written at capture, never read); AddPartyMon and the wild battle mon set it to
; BASE_HAPPINESS, ChangeHappiness moves it. See docs/happiness.md.

; Adds the delta of event e (HAPPINESS_*) to the happiness of party mon d, from the
; HappinessChanges row and the column of its current value (< 100, < 200, >= 200).
; Saturates at 0 and 255. In battle, the battle mon's copy follows when mon d is out.
; Nothing moves during a link battle: Crystal reloads the party saved before the link
; afterwards, which discards every change made in it.
; Called with callfar (d = party index, e = event); clobbers everything.
ChangeHappiness::
	ld a, [wLinkState]
	cp LINK_STATE_BATTLING
	ret z
	ld a, d
	call IsPartyMonEgg
	ret z ; GX: the byte of an egg is its hatch counter
	push de
	ld hl, wPartyMon1Happiness
	ld bc, PARTYMON_STRUCT_LENGTH
	ld a, d
	call AddNTimes
	ld a, [hl]
	ld c, 0
	cp HAPPINESS_THRESHOLD_1
	jr c, .gotColumn
	inc c
	cp HAPPINESS_THRESHOLD_2
	jr c, .gotColumn
	inc c
.gotColumn
	ld a, e
	dec a
	ld d, a
	add a
	add d ; a = 3 * (event - 1)
	add c
	push hl
	ld hl, HappinessChanges
	ld c, a
	ld b, 0
	add hl, bc
	ld b, [hl] ; signed delta
	pop hl
	bit 7, b
	jr nz, .negativeDelta
	ld de, MON_ITEM - MON_HAPPINESS ; GX (B9.6): a GRELOT ZEN raises every gain by half (3 -> 4, 5 -> 7)
	add hl, de
	ld a, [hl]
	ld de, MON_HAPPINESS - MON_ITEM
	add hl, de
	cp SOOTHE_BELL
	jr nz, .negativeDelta
	ld a, b
	srl a
	add b
	ld b, a
.negativeDelta
	ld a, [hl]
	bit 7, b
	jr nz, .negative
	add b
	jr nc, .store
	ld a, $ff
	jr .store
.negative
	add b
	jr c, .store
	xor a
.store
	ld [hl], a
	pop de
	ld c, a
	ld a, [wIsInBattle]
	and a
	ret z
	ld a, [wPlayerMonNumber]
	cp d
	ret nz
	ld a, c
	ld [wBattleMonHappiness], a
	ret

; Return and Frustration (B5.10): once the move data is in wPlayerMoveNum / wEnemyMoveNum,
; the power byte is replaced by happiness * 10 / 25 (Return) or (255 - happiness) * 10 / 25
; (Frustration), of the mon whose turn it is. Crystal's formula, except that the power is
; at least 1 (Crystal deals no damage at 0 / 255: documented bug). The data table holds 1.
; Called with callfar from GetCurrentMove and ReloadMoveData; clobbers everything.
SetHappinessMovePower::
	call SetHappinessMovePower_
	gxhook HOOK_ABILITY_MOVE_LOAD ; B9.8: PEAU FEERIQUE changes the move just loaded
	ret

SetHappinessMovePower_:
	ld hl, wPlayerMoveNum ; move-lo ok (a pointer)
	ld a, [wBattleMonHappiness]
	ld b, a
	ldh a, [hWhoseTurn]
	and a
	jr z, .gotMon
	ld hl, wEnemyMoveNum ; move-lo ok (a pointer)
	ld a, [wEnemyMonHappiness]
	ld b, a
.gotMon
	call GetTurnMoveNumHi
	and a
	jr z, .kantoMove
	gxhook HOOK_J_MOVE_LOAD ; Lot 13c: a move of 256 and above (hl = its number): Flail, Magnitude, Present, Rollout...
	ret
.kantoMove
	ld a, [hli] ; move number
	inc hl ; hl = the power byte
	cp HIDDEN_POWER
	jr z, .hiddenPower
	cp LOW_KICK ; B9.14: its power comes from the weight of the target (MODERN rules, abilities_iv.asm) ; move-lo ok (a move of 256 and above has returned above (GetTurnMoveNumHi))
	jr z, .lowKick
	sub RETURN
	ret c
	cp 2
	ret nc
	rra ; carry = Frustration
	ld a, b
	jr nc, .gotValue
	cpl ; 255 - happiness
.gotValue
	ld e, a
	ld d, 0
	sla e
	rl d ; de = value * 2, and value * 10 / 25 = value * 2 / 5
	ld b, 0 ; b = quotient
.divide
	ld a, e
	sub 5
	ld e, a
	ld a, d
	sbc 0
	ld d, a
	jr c, .done
	inc b
	jr .divide
.done
	ld a, b
	and a
	jr nz, .store
	inc a ; at least 1
.store
	ld [hl], a
	ret

.lowKick
	gxhook HOOK_LOW_KICK ; hl = the power byte
	ret

; Hidden Power (B8.3): the type, from the DVs of the mon whose turn it is. hl = the power byte,
; the type follows it in the move struct.
.hiddenPower
	inc hl
	push hl
	ld hl, wBattleMonDVs
	ldh a, [hWhoseTurn]
	and a
	jr z, .gotDVs
	ld hl, wEnemyMonDVs
.gotDVs
	call HiddenPowerTypeFromDVs
	pop hl
	ld [hl], a
	ret

; hl = DV bytes (Atk / Def, Spd / Spc) -> a = Hidden Power's type. Crystal's formula:
; type = ((Atk DV & 3) << 2) | (Def DV & 3), an index into HiddenPowerTypes. Keeps de.
HiddenPowerTypeFromDVs:
	ld a, [hl]
	ld c, a
	swap a
	and %11
	add a
	add a
	ld b, a
	ld a, c
	and %11
	or b
	ld c, a
	ld b, 0
	ld hl, HiddenPowerTypes
	add hl, bc
	ld a, [hl]
	ret

; Crystal's order, with this game's type constants (Bird, the unused "???" type, has no entry).
HiddenPowerTypes:
	db FIGHTING, FLYING, POISON, GROUND
	db ROCK, BUG, GHOST, STEEL
	db FIRE, WATER, GRASS, ELECTRIC
	db PSYCHIC_TYPE, ICE, DRAGON, DARK
.end
	assert HiddenPowerTypes.end - HiddenPowerTypes == 16

; The FIGHT menu's effectiveness marks (core.asm) read the types from the move table: d = that
; type, e = the slot in wBattleMonMoves. d becomes Hidden Power's type if that is the move.
; Called with callfar; keeps de.
HiddenPowerMarkType::
	ld hl, wBattleMonMoves ; move-lo ok (compared with HIDDEN_POWER (above the new moves' low bytes))
	ld c, e
	ld b, 0
	add hl, bc
	ld a, [hl]
	cp HIDDEN_POWER
	ret nz
	ld hl, wBattleMonDVs
	call HiddenPowerTypeFromDVs
	ld d, a
	ret

; The trainer AI (ReadMove) copied a move into wEnemyMoveNum from the table: Hidden Power gets
; the type of the enemy mon's DVs. Called with callfar.
HiddenPowerEnemyMove::
	ld a, [wEnemyMoveNum] ; move-lo ok (the same)
	cp HIDDEN_POWER
	ret nz
	ld hl, wEnemyMonDVs
	call HiddenPowerTypeFromDVs
	ld [wEnemyMoveType], a
	ret

; The smart AI rates a party mon's moves from its struct (smart_ai.asm keeps the move in
; wBuffer + 8 and the mon's DVs in wBuffer + 9, + 10). d = the table's type, becomes Hidden
; Power's. Called with callfar; keeps de.
HiddenPowerSmartAIType::
	ld a, [wBuffer + 8]
	cp HIDDEN_POWER
	ret nz
	ld hl, wBuffer + 9
	call HiddenPowerTypeFromDVs
	ld d, a
	ret

HappinessChanges:
; entries correspond to the HAPPINESS_* constants
	table_width 3
	; change if happiness < 100, change if happiness < 200, change otherwise
	db  +5,  +3,  +2 ; Gained a level
	db  +5,  +3,  +2 ; Vitamin
	db  +1,  +1,  +0 ; X Item
	db  +3,  +2,  +1 ; Battled a Gym Leader
	db  +1,  +1,  +0 ; Learned a move
	db  -1,  -1,  -1 ; Lost to an enemy
	db  -5,  -5, -10 ; Fainted due to poison
	db  -5,  -5, -10 ; Lost to a much stronger enemy
	db  +1,  +1,  +1 ; Haircut (older brother) 1
	db  +3,  +3,  +1 ; Haircut (older brother) 2
	db  +5,  +5,  +2 ; Haircut (older brother) 3
	db  +1,  +1,  +1 ; Haircut (younger brother) 1
	db  +3,  +3,  +1 ; Haircut (younger brother) 2
	db +10, +10,  +4 ; Haircut (younger brother) 3
	db  +3,  +3,  +1 ; Grooming
	assert_table_length NUM_HAPPINESS_CHANGES

; The player's mon fainted in battle (HandlePlayerMonFainted): "lost to an enemy",
; or "lost to a much stronger enemy" if the foe is 30 or more levels above it.
HappinessPlayerMonFainted::
	ld a, [wBattleMonLevel]
	add 30
	ld b, a
	ld a, [wEnemyMonLevel]
	cp b
	ld e, HAPPINESS_FAINTED
	jr c, .gotEvent
	ld e, HAPPINESS_BEATENBYSTRONGFOE
.gotEvent
	ld a, [wPlayerMonNumber]
	ld d, a
	jp ChangeHappiness

; A trainer battle starts (InitBattleCommon, wTrainerClass is set): against a gym
; leader, an Elite Four member or the Champion (Crystal's GymLeaders list holds its
; Elite Four and Champion too), every party mon that is not fainted gains
; HAPPINESS_GYMBATTLE, as in Crystal. Giovanni counts only in his gym: his class is
; also the Rocket boss of the Hideout and Silph Co.
HappinessGymBattle::
	ld a, [wTrainerClass]
	cp GIOVANNI
	jr nz, .notGiovanni
	ld_kanto_map ; region: Kanto id (VIRIDIAN_GYM)
	cp VIRIDIAN_GYM
	ret nz
	jr .gymLeader
.notGiovanni
	ld hl, HappinessGymLeaders
	ld de, 1
	call IsInArray
	ret nc
.gymLeader
	xor a
.loop
	push af
	ld hl, wPartyMon1HP
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld a, [hli]
	or [hl]
	jr z, .next ; fainted
	pop af
	push af
	ld d, a
	ld e, HAPPINESS_GYMBATTLE
	call ChangeHappiness
.next
	pop af
	inc a
	ld hl, wPartyCount
	cp [hl]
	jr c, .loop
	ret

HappinessGymLeaders:
	db BROCK, MISTY, LT_SURGE, ERIKA, KOGA, SABRINA, BLAINE
	db LORELEI, BRUNO, AGATHA, LANCE, RIVAL3 ; the Elite Four and the Champion
	johto_happiness_leaders ; GX 14t
	db -1

; Called after every step the player walks (ApplyOutOfBattlePoisonDamage). Every 256 steps
; the phase bit of wGXSaveVersion flips; when it falls back to 0 (every 512 steps)
; every party mon gains 1, as Crystal's StepHappiness.
;
; Returns carry if a party egg must hatch now (B6.7, docs/breeding.md "Hatching"): the same
; counter gives the egg cycle, 256 steps, at every $80 (EggStep). Called with callfar.
HappinessStep::
	ld hl, wHappinessStepCount
	inc [hl]
	ld a, [hl]
	cp EGG_CYCLE_STEP
	jr z, .eggCycle
	and a ; no carry
	ret nz
	ld hl, wGXSaveVersion
	ld a, [hl]
	xor 1 << BIT_HAPPINESS_STEP_PHASE
	ld [hl], a
	bit BIT_HAPPINESS_STEP_PHASE, a
	ret nz
	ld a, [wPartyCount]
	and a
	ret z
	ld b, a
	ld c, 0
	ld hl, wPartyMon1Happiness
	ld de, PARTYMON_STRUCT_LENGTH
.loop
	ld a, c
	call IsPartyMonEgg ; GX: the byte of an egg is its hatch counter
	jr z, .next
	inc [hl]
	jr nz, .next
	ld [hl], $ff
.next
	inc c
	add hl, de
	dec b
	jr nz, .loop
	and a ; no carry
	ret
.eggCycle
	gxhook HOOK_ABILITY_EGG_CYCLE ; GX (B9.10): EggStep, twice with CORPS ARDENT in the party
	ret

; After a successful load (TryLoadSaveFile): a save made before batch 5 (version 0)
; holds the species' catch rate in the happiness byte of every mon; sets
; BASE_HAPPINESS in the party, the current box, the day care mon and the boxes in
; SRAM, then the current version. A later format change adds its step here and raises
; GX_SAVE_VERSION. Version 2 renames the default English nicknames
; (rename_english_nicks.asm); version 3 zeroes the SRAM extension block (a save from
; before it never wrote one); version 4 turns stat exp into EVs and gives every Pokémon a
; nature (natures.asm); version 5 (held item, ball, ability slot: docs/save-v5.md) changes no
; struct here, its one step (the Day Care Everstones, MigrateToV5) needs the extension block
; and runs in FinishMigration. Each step runs only for the versions below it: a nickname
; the player typed in version 2 must not be renamed again. A file of version 3 or older
; becomes a version 5 one in the same load
; (a version 6 one since Lot 11.1: MigrateToV6, in TryLoadSaveFile before this step since 11.4).
; Returns carry if the save was upgraded (TryLoadSaveFile then saves it at once, FinishMigration).
UpgradeGXSave::
	ld a, [wGXSaveVersion]
	and GX_SAVE_VERSION_MASK
	cp GX_V6_VERSION ; (MigrateToV7 takes a v6 file to the current version)
	ret nc
	cp 1
	call c, .happinessStep
	ld a, [wGXSaveVersion]
	and GX_SAVE_VERSION_MASK
	cp 2
	jr nc, .nicksDone
	callfar RenameEnglishNicknames
.nicksDone
	ld a, [wGXSaveVersion]
	and GX_SAVE_VERSION_MASK
	cp 3
	jr nc, .extDone
	callfar ResetGXExtData
.extDone
	ld a, [wGXSaveVersion]
	and GX_SAVE_VERSION_MASK
	cp 4
	jr nc, .v4Done
	callfar MigrateToV4 ; stat exp -> EVs, natures (batch 7, docs/natures.md)
.v4Done
	ld a, [wGXSaveVersion]
	and 1 << BIT_HAPPINESS_STEP_PHASE
	or GX_V6_VERSION
	ld [wGXSaveVersion], a
	scf ; the save was migrated: TryLoadSaveFile writes it at once
	ret

; version 0 to 1
.happinessStep
	ld a, [wPartyCount]
	ld c, PARTY_LENGTH + 1
	ld hl, wPartyMon1Happiness
	ld de, PARTYMON_STRUCT_LENGTH
	call .setMons
	ld a, [wBoxCount]
	ld c, MONS_PER_BOX + 1
	ld hl, wBoxMon1Happiness
	ld de, BOXMON_STRUCT_LENGTH
	call .setMons
	ld a, BASE_HAPPINESS
	ld [wDayCareMonHappiness], a
	ld a, [wCurrentBoxNum]
	bit BIT_HAS_CHANGED_BOXES, a
	jr z, .done ; the SRAM boxes were never written
	ld a, RAMG_SRAM_ENABLE
	ld [rRAMG], a
	ld a, BANK("Saved Boxes 1")
	call .setSRAMBoxes
	ld a, BANK("Saved Boxes 2")
	call .setSRAMBoxes
	xor a ; RAMG_SRAM_DISABLE
	ld [rRAMG], a
.done
	ret

; a = number of mons (ignored if not below c), hl = happiness of the first,
; de = size of a struct
.setMons
	and a
	ret z
	cp c
	ret nc
	ld b, a
.setMonsLoop
	ld [hl], BASE_HAPPINESS
	add hl, de
	dec b
	jr nz, .setMonsLoop
	ret

; a = SRAM bank of 6 boxes: sets BASE_HAPPINESS in each (a box whose count is not
; valid is left alone), then writes the box checksums again
.setSRAMBoxes
	ld [rRAMB], a
	ld hl, sBox1 ; sBox7 in bank 3
	ld a, NUM_BOXES / 2
.boxLoop
	push af
	push hl
	ld a, [hl] ; mons in the box
	ld de, wBoxMon1Happiness - wBoxDataStart
	add hl, de
	ld de, BOXMON_STRUCT_LENGTH
	ld c, MONS_PER_BOX + 1
	call .setMons
	pop hl
	ld de, wBoxDataEnd - wBoxDataStart
	add hl, de
	pop af
	dec a
	jr nz, .boxLoop
	jpfar RecalcBoxChecksums
