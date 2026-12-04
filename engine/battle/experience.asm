GainExperience:
	ld a, [wLinkState]
	cp LINK_STATE_BATTLING
	ret z ; return if link battle
	call DivideExpDataByNumMonsGainingExp
	ld hl, wPartyMon1
	xor a
	ld [wWhichPokemon], a
.partyMonLoop ; loop over each mon and add gained exp
	inc hl
	ld a, [hli]
	or [hl] ; is mon's HP 0?
	jp z, .nextMon ; if so, go to next mon
	push hl
	ld hl, wPartyGainExpFlags
	ld a, [wWhichPokemon]
	ld c, a
	ld b, FLAG_TEST
	predef FlagActionPredef
	ld a, c
	and a ; is mon's gain exp flag set?
	pop hl
	jp z, .nextMon ; if mon's gain exp flag not set, go to next mon
	ld de, MON_EVS - (MON_HP + 1)
	add hl, de
	ld d, h
	ld e, l
	callfar GainEVs ; GX: the EV yield of the defeated species; returns de = MON_DVS - 1 (as the old loop did)
	xor a
	ldh [hMultiplicand], a
	ldh [hMultiplicand + 1], a
	ld a, [wEnemyMonBaseExp]
	ldh [hMultiplicand + 2], a
	ld a, [wEnemyMonLevel]
	ldh [hMultiplier], a
	call Multiply
	ld a, 7
	ldh [hDivisor], a
	ld b, 4
	call Divide
	ld hl, MON_OTID - (MON_DVS - 1)
	add hl, de
	ld b, [hl] ; wPartyMon*OTID
	inc hl
	ld a, [wPlayerID]
	cp b
	jr nz, .tradedMon
	ld b, [hl]
	ld a, [wPlayerID + 1]
	cp b
	ld a, 0
	jr z, .next
.tradedMon
	call BoostExp ; traded mon exp boost
	ld a, 1
.next
	ld [wGainBoostedExp], a
	ld a, [wIsInBattle]
	dec a ; is it a trainer battle?
	call nz, BoostExp ; if so, boost exp
	push hl
	callfar IsAlphaWildMon ; GX: alphas give 1.5x exp too
	pop hl
	call c, BoostExp
	gxhook HOOK_HELD_LUCKY_EGG ; GX: OEUF CHANCE, carry = the mon holds it (keeps hl)
	call c, BoostExp
	inc hl
	inc hl
	inc hl
; add the gained exp to the party mon's exp
	ld b, [hl]
	ldh a, [hQuotient + 3]
	ld [wExpAmountGained + 1], a
	add b
	ld [hld], a
	ld b, [hl]
	ldh a, [hQuotient + 2]
	ld [wExpAmountGained], a
	adc b
	ld [hl], a
	jr nc, .noCarry
	dec hl
	inc [hl]
	inc hl
.noCarry
; calculate exp for the mon at max level, and cap the exp at that value
	inc hl
	push hl
	ld a, [wWhichPokemon]
	call GetPartyMonSpecies16 ; GX 11.4 c: the species word of the mon that gains experience
	ld a, d
	ld [wCurSpeciesHi], a
	ld a, e
	ld [wCurSpecies], a
	call GetMonHeader
	ld a, [wWhichPokemon]
	ld hl, wPartyMon1Level
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld e, [hl]
	callfar GetLevelCapFar ; d = MAX_LEVEL, or the level cap (GX)
	callfar CalcExperience ; get max exp
; compare max exp with current exp
	ldh a, [hExperience]
	ld b, a
	ldh a, [hExperience + 1]
	ld c, a
	ldh a, [hExperience + 2]
	ld d, a
	pop hl
	ld a, [hld]
	sub d
	ld a, [hld]
	sbc c
	ld a, [hl]
	sbc b
	jr c, .next2
; the mon's exp is greater than the max exp, so overwrite it with the max exp
	ld a, b
	ld [hli], a
	ld a, c
	ld [hli], a
	ld a, d
	ld [hld], a
	dec hl
.next2
	push hl
	ld a, [wWhichPokemon]
	ld hl, wPartyMonNicks
	call GetPartyMonName
	ld hl, GainedText
	call PrintText
	xor a ; PLAYER_PARTY_DATA
	ld [wMonDataLocation], a
IF GEN_2_GRAPHICS
	call AnimateEXPBar
ELSE
	call LoadMonData
ENDC
	pop hl
	ld bc, MON_LEVEL - MON_EXP
	add hl, bc
	push hl
	farcall CalcLevelFromExperience
	pop hl
	ld a, [hl] ; current level
	cp d
	jp z, .nextMon ; if level didn't change, go to next mon
IF GEN_2_GRAPHICS
	call KeepEXPBarFull
ELSE
	ld a, [wCurEnemyLevel]
ENDC
	push af
	push hl
	ld a, d
	ld [wCurEnemyLevel], a
	ld [hl], a
	ld bc, MON_SPECIES - MON_LEVEL
	add hl, bc
	call GetStructSpecies16 ; GX 11.4 c: the species word (keeps hl and bc)
	ld a, d
	ld [wCurSpeciesHi], a
	ld a, e
	ld [wCurSpecies], a
	ld [wPokedexNum], a ; species-lo ok (rewritten with its high byte before LearnMoveFromLevelUp)
	call GetMonHeader
	ld bc, (MON_MAXHP + 1) - MON_SPECIES ; species-lo ok (an offset)
	add hl, bc
	push hl
	ld a, [hld]
	ld c, a
	ld b, [hl]
	push bc ; push max HP (from before levelling up)
	ld d, h
	ld e, l
	ld bc, (MON_EVS - 1) - MON_MAXHP
	add hl, bc
	ld b, $1 ; consider EVs when calculating stats
	call CalcStats
	pop bc ; pop max HP (from before levelling up)
	pop hl
	ld a, [hld]
	sub c
	ld c, a
	ld a, [hl]
	sbc b
	ld b, a ; bc = difference between old max HP and new max HP after levelling
	ld de, (MON_HP + 1) - MON_MAXHP
	add hl, de
; add to the current HP the amount of max HP gained when levelling
	ld a, [hl] ; wPartyMon*HP + 1
	add c
	ld [hld], a
	ld a, [hl] ; wPartyMon*HP + 1
	adc b
	ld [hl], a ; wPartyMon*HP
	ld a, [wPlayerMonNumber]
	ld b, a
	ld a, [wWhichPokemon]
	cp b ; is the current mon in battle?
	jr nz, .printGrewLevelText
; current mon is in battle
	ld de, wBattleMonHP
; copy party mon HP to battle mon HP
	ld a, [hli]
	ld [de], a
	inc de
	ld a, [hl]
	ld [de], a
; copy other stats from party mon to battle mon
	ld bc, MON_LEVEL - (MON_HP + 1)
	add hl, bc
	push hl
	ld de, wBattleMonLevel
	ld bc, 1 + NUM_STATS * 2 ; size of stats
	call CopyData
	pop hl
	ld a, [wPlayerBattleStatus3]
	bit TRANSFORMED, a
	jr nz, .recalcStatChanges
; the mon is not transformed, so update the unmodified stats
	ld de, wPlayerMonUnmodifiedLevel
	ld bc, 1 + NUM_STATS * 2
	call CopyData
	callfar LoadBattleMonSpDefMega ; GX: a mega keeps its form's stats
.recalcStatChanges
	xor a ; battle mon
	ld [wCalculateWhoseStats], a
	callfar CalculateModifiedStats
	callfar ApplyBurnAndParalysisPenaltiesToPlayer
	callfar ApplyBadgeStatBoosts
	callfar DrawPlayerHUDAndHPBar
	callfar PrintEmptyString
	call SaveScreenTilesToBuffer1
.printGrewLevelText
	ld a, [wWhichPokemon]
	ld d, a
	ld e, HAPPINESS_GAINLEVEL ; GX: happiness (batch 5)
	callfar ChangeHappiness
	ld hl, GrewLevelText
	call PrintText
	xor a ; PLAYER_PARTY_DATA
	ld [wMonDataLocation], a
IF GEN_2_GRAPHICS
	call AnimateEXPBarAgain
ELSE
	call LoadMonData
ENDC
	ld d, LEVEL_UP_STATS_BOX
	callfar PrintStatsBox
	call WaitForTextScrollButtonPress
	call LoadScreenTilesFromBuffer1
	xor a ; PLAYER_PARTY_DATA
	ld [wMonDataLocation], a
	ld a, [wWhichPokemon] ; GX 11.4 c: the species word of the mon that levelled up
	call GetPartyMonSpecies16
	ld a, d
	ld [wPokedexNumHi], a
	ld a, e
	ld [wPokedexNum], a
	predef LearnMoveFromLevelUp
	xor a
	ld [wPokedexNumHi], a ; (the routine hands the word back)
	ld hl, wCanEvolveFlags
	ld a, [wWhichPokemon]
	ld c, a
	ld b, FLAG_SET
	predef FlagActionPredef
	pop hl
	pop af
	ld [wCurEnemyLevel], a

.nextMon
	ld a, [wPartyCount]
	ld b, a
	ld a, [wWhichPokemon]
	inc a
	cp b
	jr z, .done
	ld [wWhichPokemon], a
	ld bc, PARTYMON_STRUCT_LENGTH
	ld hl, wPartyMon1
	call AddNTimes
	jp .partyMonLoop
.done
	ld hl, wPartyGainExpFlags
	xor a
	ld [hl], a ; clear gain exp flags
	ld a, [wPlayerMonNumber]
	ld c, a
	ld b, FLAG_SET
	push bc
	predef FlagActionPredef ; set the gain exp flag for the mon that is currently out
	ld hl, wPartyFoughtCurrentEnemyFlags
	xor a
	ld [hl], a
	pop bc
	predef_jump FlagActionPredef ; set the fought current enemy flag for the mon that is currently out

; divide enemy base stats, catch rate, and base exp by the number of mons gaining exp
DivideExpDataByNumMonsGainingExp:
	ld a, [wPartyGainExpFlags]
	ld b, a
	xor a
	ld c, $8
	ld d, $0
.countSetBitsLoop ; loop to count set bits in wPartyGainExpFlags
	xor a
	srl b
	adc d
	ld d, a
	dec c
	jr nz, .countSetBitsLoop
	cp $2
	ret c ; return if only one mon is gaining exp
	ld [wTempByteValue], a ; store number of mons gaining exp
	ld hl, wEnemyMonBaseStats
	ld c, wEnemyMonBaseExp + 1 - wEnemyMonBaseStats
.divideLoop
	xor a
	ldh [hDividend], a
	ld a, [hl]
	ldh [hDividend + 1], a
	ld a, [wTempByteValue]
	ldh [hDivisor], a
	ld b, $2
	call Divide ; divide value by number of mons gaining exp
	ldh a, [hQuotient + 3]
	ld [hli], a
	dec c
	jr nz, .divideLoop
	ret

; multiplies exp by 1.5
BoostExp:
	ldh a, [hQuotient + 2]
	ld b, a
	ldh a, [hQuotient + 3]
	ld c, a
	srl b
	rr c
	add c
	ldh [hQuotient + 3], a
	ldh a, [hQuotient + 2]
	adc b
	ldh [hQuotient + 2], a
	ret

GainedText:
	text_far _GainedText
	text_asm
	ld a, [wBoostExpByExpAll]
	ld hl, WithExpAllText
	and a
	ret nz
	ld hl, ExpPointsText
	ld a, [wGainBoostedExp]
	and a
	ret z
	ld hl, BoostedText
	ret

WithExpAllText:
	text_far _WithExpAllText
	text_asm
	ld hl, ExpPointsText
	ret

BoostedText:
	text_far _BoostedText

ExpPointsText:
	text_far _ExpPointsText
	text_end

GrewLevelText:
	text_far _GrewLevelText
	sound_level_up
	text_end

; EXP. SHARE option (GX, Gen 6+ style), see docs/quality-of-life.md: the mons that
; fought get their usual experience, then every other healthy party mon gets half
; of the full experience, not split between them. The Exp. All item is ignored.
; State: the experience data on the stack (7 bytes), the fighters in wExpAllFighters and the slot
; in wExpShareSlot (battle-scope WRAM): a move prompt in GainExperience overwrites wBuffer + 0..29.
DEF EXP_DATA_LENGTH EQU NUM_STATS + 2 ; wEnemyMonBaseStats .. wEnemyMonBaseExp, as in FaintEnemyPokemon
ExpShareGiveExp::
	add sp, -EXP_DATA_LENGTH
	ld hl, sp + 0
	ld d, h
	ld e, l
	ld hl, wEnemyMonBaseStats
	ld bc, EXP_DATA_LENGTH
	call CopyData
	ld a, [wPartyGainExpFlags]
	ld [wExpAllFighters], a
	xor a
	ld [wBoostExpByExpAll], a
	ld [wExpShareSlot], a
	call GainExperience
.loop
	ld a, [wExpShareSlot]
	ld hl, wPartyCount
	cp [hl]
	jr c, .notDone
	add sp, EXP_DATA_LENGTH
	ret
.notDone
	ld c, a
	ld a, [wExpAllFighters]
	inc c
.findFlag
	rrca
	dec c
	jr nz, .findFlag
	jr c, .next ; it fought: already done
	ld hl, sp + 0
	ld de, wEnemyMonBaseStats
	ld bc, EXP_DATA_LENGTH
	call CopyData
	ld hl, wEnemyMonBaseStats
	ld b, EXP_DATA_LENGTH
.halve
	srl [hl]
	inc hl
	dec b
	jr nz, .halve
	ld a, [wExpShareSlot]
	ld c, a
	ld a, 1
	inc c
.makeFlag
	dec c
	jr z, .gotFlag
	add a
	jr .makeFlag
.gotFlag
	ld [wPartyGainExpFlags], a
	call GainExperience ; skips fainted mons
.next
	ld hl, wExpShareSlot
	inc [hl]
	jr .loop
