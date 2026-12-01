Daycare_Script:
	jp EnableAutoTextBoxDrawing

Daycare_TextPointers:
	def_text_pointers
	dw_const DaycareGentlemanText, TEXT_DAYCARE_GENTLEMAN
	dw_const DaycareGrannyText,    TEXT_DAYCARE_GRANNY

; Both keepers run the same code (the macro below) with their own texts; the old woman's
; script swaps the two Day Care slots around it (SwapDayCareSlots, docs/breeding.md).
; \1 = Gentleman | Granny, \2 = where the script ends, \3 = the mask of her / his PIERRE STASE bit
; (sGXBreedFlags, B7.7).
MACRO daycare_keeper
	call SaveScreenTilesToBuffer2
	ld a, [wDayCareInUse]
	and a
	jp nz, .daycareInUse
	ld hl, .IntroText
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	ld hl, .ComeAgainText
	jp nz, .done
	callfar CountPartyNonEggs ; GX: eggs do not count (and are refused below)
	dec e
	ld hl, .OnlyHaveOneMonText
	jp z, .done
	ld hl, .WhichMonText
	call PrintText
	xor a
	ld [wUpdateSpritesEnabled], a
	ld [wMenuItemToSwap], a
	ld a, DAYCARE_PARTY_MENU ; GX: an egg is not kept, the party menu shows the gender
	ld [wPartyMenuTypeOrMessageID], a
	call DisplayPartyMenu
	push af
	call GBPalWhiteOutWithDelay3
	call RestoreScreenTilesAndReloadTilePatterns
	call LoadGBPal
	pop af
	ld hl, .AllRightThenText
	jp c, .done
	callfar KnowsHMMove
	ld hl, .CantAcceptMonWithHMText
	jp c, .done
	xor a
	ld [wPartyAndBillsPCSavedMenuItem], a
	ld a, [wWhichPokemon]
	ld hl, wPartyMonNicks
	call GetPartyMonName
	ld hl, .WillLookAfterMonText
	call PrintText
	ld a, 1
	ld [wDayCareInUse], a
	ld a, PARTY_TO_DAYCARE
	ld [wMoveMonType], a
	call MoveMon
	xor a
	ld [wRemoveMonFromBox], a
	call RemovePokemon
	ld a, [wCurPartySpecies]
	call PlayCry
	ld e, \3
	callfar AskEverstone ; GX (B7.7): the PIERRE STASE goes to this parent, or not
	ld hl, .ComeSeeMeInAWhileText
	jp .done

.daycareInUse
	callfar BreedEggWaiting ; GX: the egg is built from the two mons in the slots: they stay until it is taken
	ld hl, .EggWaitingText
	jp c, .done
	xor a
	ld hl, wDayCareMonName
	call GetPartyMonName
	ld a, DAYCARE_DATA
	ld [wMonDataLocation], a
	call LoadMonData
	callfar CalcLevelFromExperience
; GX: the level cap applies (GetLevelCapFar returns MAX_LEVEL without it)
	ld a, d
	push af
	ld a, [wDayCareMonBoxLevel]
	ld e, a
	callfar GetLevelCapFar
	pop af
	cp d
	jr nc, .clampLevel
	ld d, a
	jr .skipCalcExp
.clampLevel
	push de
	callfar CalcExperience
	ld hl, wDayCareMonExp
	ldh a, [hExperience]
	ld [hli], a
	ldh a, [hExperience + 1]
	ld [hli], a
	ldh a, [hExperience + 2]
	ld [hl], a
	pop de

.skipCalcExp
	xor a
	ld [wDayCareNumLevelsGrown], a
	ld hl, wDayCareMonBoxLevel
	ld a, [hl]
	ld [wDayCareStartLevel], a
	cp d
	ld [hl], d
	ld hl, .MonNeedsMoreTimeText
	jr z, .next
	ld a, [wDayCareStartLevel]
	ld b, a
	ld a, d
	sub b
	ld [wDayCareNumLevelsGrown], a
	ld hl, .MonHasGrownText

.next
	call PrintText
	ld a, [wPartyCount]
	cp PARTY_LENGTH
	ld hl, .NoRoomForMonText
	jp z, .leaveMonInDayCare
	ld de, wDayCareTotalCost
	xor a
	ld [de], a
	inc de
	ld [de], a
	ld hl, wDayCarePerLevelCost
	ld a, $1
	ld [hli], a
	ld [hl], $0
	ld a, [wDayCareNumLevelsGrown]
	inc a
	ld b, a
	ld c, 2
.calcPriceLoop
	push hl
	push de
	push bc
	predef AddBCDPredef
	pop bc
	pop de
	pop hl
	dec b
	jr nz, .calcPriceLoop
	ld hl, .OweMoneyText
	call PrintText
	ld a, MONEY_BOX
	ld [wTextBoxID], a
	call DisplayTextBoxID
	call YesNoChoice
	ld hl, .AllRightThenText
	ld a, [wCurrentMenuItem]
	and a
	jp nz, .leaveMonInDayCare
	ld hl, wDayCareTotalCost
	ldh [hMoney], a
	ld a, [hli]
	ldh [hMoney + 1], a
	ld a, [hl]
	ldh [hMoney + 2], a
	call HasEnoughMoney
	jr nc, .enoughMoney
	ld hl, .NotEnoughMoneyText
	jp .leaveMonInDayCare

.enoughMoney
	ld e, \3
	callfar ReleaseEverstone ; GX (B7.7): the mon leaves with its PIERRE STASE
	xor a
	ld [wDayCareInUse], a
	ld hl, wDayCareNumLevelsGrown
	ld [hli], a
	inc hl
	ld de, wPlayerMoney + 2
	ld c, $3
	predef SubBCDPredef
	ld a, SFX_PURCHASE
	call PlaySoundWaitForCurrent
	ld a, MONEY_BOX
	ld [wTextBoxID], a
	call DisplayTextBoxID
	ld hl, .HeresYourMonText
	call PrintText
	ld a, DAYCARE_TO_PARTY
	ld [wMoveMonType], a
	call MoveMon
	ld a, [wDayCareMonSpecies]
	ld [wCurPartySpecies], a
	ld a, [wPartyCount]
	dec a
	ld bc, PARTYMON_STRUCT_LENGTH

; set mon's HP to max
	ld hl, wPartyMon1HP
	call AddNTimes
	ld d, h
	ld e, l
	ld bc, MON_MAXHP - MON_HP
	add hl, bc
	ld a, [hli]
	ld [de], a
	inc de
	ld a, [hl]
	ld [de], a

	ld a, [wCurPartySpecies]
	call PlayCry
	ld hl, .GotMonBackText
	call PrintText
	farcall DaycareLearnAndEvolve ; GX: missed moves (with a choice), evolution
	jp \2

.leaveMonInDayCare
	ld a, [wDayCareStartLevel]
	ld [wDayCareMonBoxLevel], a

.done
	call PrintText
	jp \2

.IntroText:
	text_far _Daycare\1IntroText
	text_end

.WhichMonText:
	text_far _Daycare\1WhichMonText
	text_end

.WillLookAfterMonText:
	text_far _Daycare\1WillLookAfterMonText
	text_end

.ComeSeeMeInAWhileText:
	text_far _Daycare\1ComeSeeMeInAWhileText
	text_end

.MonHasGrownText:
	text_far _Daycare\1MonHasGrownText
	text_end

.OweMoneyText:
	text_far _Daycare\1OweMoneyText
	text_end

.GotMonBackText:
	text_far _Daycare\1GotMonBackText
	text_end

.MonNeedsMoreTimeText:
	text_far _Daycare\1MonNeedsMoreTimeText
	text_end

.AllRightThenText:
	text_far _Daycare\1AllRightThenText
.ComeAgainText:
	text_far _Daycare\1ComeAgainText
	text_end

.NoRoomForMonText:
	text_far _Daycare\1NoRoomForMonText
	text_end

.OnlyHaveOneMonText:
	text_far _Daycare\1OnlyHaveOneMonText
	text_end

.CantAcceptMonWithHMText:
	text_far _Daycare\1CantAcceptMonWithHMText
	text_end

.HeresYourMonText:
	text_far _Daycare\1HeresYourMonText
	text_end

.NotEnoughMoneyText:
	text_far _Daycare\1NotEnoughMoneyText
	text_end

.EggWaitingText:
	text_far _Daycare\1EggWaitingText
	text_end
ENDM

DaycareGentlemanText:
	text_asm
	daycare_keeper Gentleman, DaycareGentlemanEnd, 1 << BIT_BREED_EVERSTONE_SLOT1

DaycareGentlemanEnd:
	farcall BreedingUpdate ; GX: a new pair can breed, an emptied slot stops it
	jp TextScriptEnd

DaycareGrannyText:
	text_asm
	farcall EnterGrannySlot ; slot 2 plays slot 1's part
	daycare_keeper Granny, DaycareGrannyEnd, 1 << BIT_BREED_EVERSTONE_SLOT2

DaycareGrannyEnd:
	farcall SwapDayCareSlots
	farcall BreedingUpdate
	jp TextScriptEnd
