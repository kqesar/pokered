; Move Tutor, Move Reminder and Move Deleter, in Mr. Psychic's house (Saffron City).
; See docs/move-tutor.md.

; Move lists for the MOVESLISTMENU list menu (count, moves, $ff). wBuffer + 0 is
; skipped: FarCopyData stores its bank there.
DEF wTutorMoveList EQUS "(wBuffer + 1)"
DEF MAX_REMINDER_MOVES EQU 30 - 1 - 2 ; wBuffer size - skipped byte - count/$ff
ASSERT NUM_TUTOR_MOVES <= MAX_REMINDER_MOVES, "the tutor list (count, moves, $ff) must fit wBuffer: the next tutor move needs a bigger buffer"

; The tutor teaches the GX moves (FIRST_TUTOR_MOVE to NUM_ATTACKS) for money, to
; the species listed in TutorCompatibility (see CanLearnTutorMove). Two NPCs share the code, each with its list
; (the 27 moves of list 1 fill wBuffer, so the weather moves and ATTRACTION have their own, B9.12): the entry
; point sets b = the first move of the list, c = its length and hl = its greeting. They stay on the stack, under
; the saved scroll offset, until MoveTutorBye (every path out of the tutor goes through it).
MoveTutor::
	ld bc, FIRST_TUTOR_MOVE << 8 | NUM_TUTOR_MOVES
	ld hl, MoveTutorIntroText
	jr MoveTutorList

MoveTutor2::
	ld bc, FIRST_TUTOR_MOVE_2 << 8 | NUM_TUTOR_MOVES_2
	ld hl, MoveTutor2IntroText
MoveTutorList:
	ld a, [wListScrollOffset] ; shared with the bag
	push af
	push bc
	push hl
	call SaveScreenTilesToBuffer2
	pop hl
	call PrintText
	call MoveTutorYesNo
	jp nz, MoveTutorBye
	ld hl, MoveTutorWhichMoveText
	call PrintText
	call SaveScreenTilesToBuffer1
	xor a
	ld [wListScrollOffset], a
.listLoop
	call LoadScreenTilesFromBuffer1
	ld a, MONEY_BOX
	ld [wTextBoxID], a
	call DisplayTextBoxID
	pop bc
	push bc
	ld hl, wTutorMoveList
	ld a, c
	ld [hli], a
	ld a, b
.fillList
	ld [hli], a
	inc a
	dec c
	jr nz, .fillList
	ld [hl], $ff
	ld hl, wTutorMoveList
	ld a, l
	ld [wListPointer], a
	ld a, h
	ld [wListPointer + 1], a
	; GetItemPrice reads entry (id - 1) of the table at wItemPrices
	ld hl, TutorMovePrices - (FIRST_TUTOR_MOVE - 1) * 3
	ld a, l
	ld [wItemPrices], a
	ld a, h
	ld [wItemPrices + 1], a
	xor a
	ld [wCurrentMenuItem], a
	inc a
	ld [wPrintItemPrices], a
	ld a, MOVESLISTMENU
	ld [wListMenuID], a
	call DisplayListMenuID
	jp c, MoveTutorBye
	; wCurItem = chosen move, hItemPrice = its price
	ld a, [wCurItem]
	ld [wMoveNum], a
	ld [wNamedObjectIndex], a ; species-lo ok (a move id)
	xor a
	ld [wMoveNumHi], a ; GX 11.5: the tutor teaches Kanto-id moves
	call GetMoveName
	call CopyToStringBuffer
	ld hl, hItemPrice
	ld de, hMoney
	ld bc, 3
	call CopyData
	ld hl, MoveTutorPriceText
	call PrintText
	call MoveTutorYesNo
	jp nz, .listLoop
	ld de, wPlayerMoney
	ld hl, hMoney
	ld c, 3
	call StringCmp
	jr nc, .chooseMon
	ld hl, MoveTutorNotEnoughMoneyText
	call PrintText
	jp .listLoop
.chooseMon
	; DisplayPartyMenu overwrites the move name
	ld hl, wStringBuffer
	ld de, wTempMoveNameBuffer
	ld bc, MOVE_NAME_LENGTH
	call CopyData
	ld a, TUTOR_PARTY_MENU ; ABLE / NOT ABLE through CanLearnTM
	call ChooseMonForMoveMenu
	push af
	ld hl, wTempMoveNameBuffer
	ld de, wStringBuffer
	ld bc, MOVE_NAME_LENGTH
	call CopyData
	pop af
	jp c, .listLoop
	predef CanLearnTM
	ld a, c
	and a
	jr nz, .compatible
	ld a, SFX_DENIED
	call PlaySoundWaitForCurrent
	ld hl, MoveTutorCannotLearnText
	call PrintText
	jr .chooseMon
.compatible
	callfar CheckIfMoveIsKnown
	jr c, .chooseMon
	predef LearnMove
	ld a, b
	and a
	jp z, .listLoop
	ld a, [wWhichPokemon]
	ld d, a
	ld e, HAPPINESS_LEARNMOVE ; GX: happiness (batch 5)
	callfar ChangeHappiness
	call SubtractAmountPaidFromMoney
	ld a, SFX_PURCHASE
	call PlaySoundWaitForCurrent
	call WaitForSoundToFinish
	ld hl, MoveTutorThanksText
	call PrintText
	jp .listLoop

MoveTutorBye:
	ld hl, MoveTutorByeText
	call PrintText
	pop bc
	pop af
	ld [wListScrollOffset], a
	ret

; The reminder teaches again a level-up move the mon could know at its level
; (its level-1 moves included). Free, like in the modern games.
MoveReminder::
	ld a, [wListScrollOffset]
	push af
	call SaveScreenTilesToBuffer2
	ld hl, MoveReminderIntroText
	call PrintText
	call MoveTutorYesNo
	jr nz, .bye
	ld hl, MoveTutorWhichMonText
	call PrintText
	ld a, NOEGG_PARTY_MENU ; GX: an egg learns nothing
	call ChooseMonForMoveMenu
	jr c, .bye
	call MoveReminderBuildList
	jr nz, .chooseMove
	ld hl, MoveReminderNothingText
	call PrintText
	jr .bye
.chooseMove
	ld hl, MoveReminderWhichMoveText
	call PrintText
	call SaveScreenTilesToBuffer1
	ld hl, wTutorMoveList
	ld a, l
	ld [wListPointer], a
	ld a, h
	ld [wListPointer + 1], a
	xor a
	ld [wListScrollOffset], a
	ld [wCurrentMenuItem], a
	ld [wPrintItemPrices], a
	ld a, MOVESLISTMENU
	ld [wListMenuID], a
	ld a, [wWhichPokemon]
	push af
	call DisplayListMenuID ; stores the chosen list index in wWhichPokemon
	pop bc
	push af
	ld a, b
	ld [wWhichPokemon], a
	call LoadScreenTilesFromBuffer1
	pop af
	jr c, .bye
	ld a, [wCurItem]
	call RemindEntryToMove ; GX 11.5: a = the low byte, wMoveArgHi = the high bit of the move the entry stands for
	ld [wMoveNum], a
	ld [wNamedObjectIndex], a ; species-lo ok (a move id)
	ld a, [wMoveArgHi]
	ld [wMoveNumHi], a
	call GetMoveName
	call CopyToStringBuffer
	predef LearnMove
.bye
	ld hl, MoveTutorByeText
	call PrintText
	pop af
	ld [wListScrollOffset], a
	ret

; Builds at wTutorMoveList the moves the party mon wWhichPokemon learns by level
; up at or below its level and doesn't know. Returns z if there are none.
MoveReminderBuildList:
	ld hl, wTutorMoveList
	xor a
	ld [hli], a
	ld [hl], $ff
	ld a, [wWhichPokemon]
	ld hl, wPartyMon1Moves ; move-lo ok (the slots are addressed and the high bits read from byte 25 / wMovesHi)
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	push hl
	ld de, wMoves
	ld bc, NUM_MOVES
	call CopyData
	pop hl
	push hl ; GX 11.5: wMovesHi = the high bits of the known moves; wMoveSpare = the high bit of the move that .addMove is handed;
	        ; wMoveRemap + REMIND_NEW_MAX counts the entries of wMoveRemap (a move of 256 and above is listed as REMIND_NEW_FIRST + index)
	ld bc, MON_BALL - MON_MOVES
	add hl, bc
	ld a, [hl]
	ld [wMovesHi], a
	pop hl
	xor a
	ld [wMoveRemap + REMIND_NEW_MAX], a
	ld [wMoveSpare], a
	ld bc, MON_LEVEL - MON_MOVES
	add hl, bc
	ld a, [hl]
	ld [wCurEnemyLevel], a ; free outside battles
	; level-1 moves (base data)
	ld a, [wCurPartySpeciesHi]
	ld [wCurSpeciesHi], a
	ld a, [wCurPartySpecies]
	ld [wCurSpecies], a
	call GetMonHeader
	ld hl, wMonHMoves ; move-lo ok (the base moves of a species are below 256 (wMoveSpare = 0))
	ld b, NUM_MOVES
.baseMoves
	ld a, [hli]
	and a
	call nz, .addMove
	dec b
	jr nz, .baseMoves
	; learnset: skip the evolutions, then (level, move) pairs sorted by level
	ld a, [wCurPartySpecies]
	ld e, a
	ld a, [wCurPartySpeciesHi]
	ld d, a
	ld hl, EvosMovesPointerTable
	ld bc, 2
	call GetSpeciesTableEntry
	ld a, BANK(EvosMovesPointerTable)
	call GetFarByte
	ld e, a
	inc hl
	ld a, BANK(EvosMovesPointerTable)
	call GetFarByte
	ld h, a
	ld l, e
.skipEvolutions
	ld a, BANK(EvosMovesPointerTable)
	call GetFarByte
	inc hl
	and a
	jr nz, .skipEvolutions
.learnset
	ld a, BANK(EvosMovesPointerTable)
	call GetFarByte
	inc hl
	and a
	jr z, .done
	ld b, a
	rlca ; GX 11.5: bit 7 of the level byte is the high bit of the move
	and 1
	ld [wMoveSpare], a
	ld a, b
	and $7f
	ld b, a
	ld a, [wCurEnemyLevel]
	cp b
	jr c, .done
	ld a, BANK(EvosMovesPointerTable)
	call GetFarByte
	inc hl
	call .addMove
	jr .learnset
.done
	xor a
	ld [wMoveSpare], a
	ld a, [wTutorMoveList]
	and a
	ret

; adds move a (its high bit in wMoveSpare) to the list unless the mon knows it or it is already listed
.addMove
	push hl
	push bc
	ld c, a
	ld hl, wMoves ; move-lo ok (wMovesHi is the list's high bits)
	ld b, NUM_MOVES
.knownLoop
	ld a, [hli]
	cp c
	jr nz, .notKnown
	call .knownHighBitMatches
	jr z, .skip
.notKnown
	dec b
	jr nz, .knownLoop
	ld a, [wMoveSpare]
	and a
	call nz, .remapEntry ; a move of 256 and above is listed as an entry of wMoveRemap: c = the entry
	jr c, .skip
	ld hl, wTutorMoveList
	ld a, [hli]
	cp MAX_REMINDER_MOVES
	jr nc, .skip
	ld b, a
	and a
	jr z, .append
.listedLoop
	ld a, [hli]
	cp c
	jr z, .skip
	dec b
	jr nz, .listedLoop
.append ; hl = $ff at the end of the list
	ld a, c
	ld [hli], a
	ld [hl], $ff
	ld hl, wTutorMoveList
	inc [hl]
.skip
	pop bc
	pop hl
	ret

; z if the high bit of slot (NUM_MOVES - b) of wMovesHi is the one of wMoveSpare. Keeps bc.
.knownHighBitMatches
	push bc
	ld a, NUM_MOVES
	sub b
	call MoveHiMask
	ld b, a
	ld a, [wMovesHi]
	and b
	jr z, .slotBitClear
	ld a, 1
.slotBitClear
	ld b, a
	ld a, [wMoveSpare]
	cp b
	pop bc
	ret

; c = the low byte of a move of 256 and above -> c = its entry REMIND_NEW_FIRST + index (the move is added to wMoveRemap if it
; is not there yet); carry if the table is full (the move is not listed). Clobbers a, b, d, hl.
.remapEntry
	ld hl, wMoveRemap + REMIND_NEW_MAX
	ld b, [hl] ; the count
	ld hl, wMoveRemap
	ld d, 0
.findRemap
	ld a, d
	cp b
	jr z, .addRemap
	ld a, [hli]
	cp c
	jr z, .foundRemap
	inc d
	jr .findRemap
.addRemap
	ld a, b
	cp REMIND_NEW_MAX
	ccf
	ret c
	ld [hl], c
	inc a
	ld [wMoveRemap + REMIND_NEW_MAX], a
.foundRemap
	ld a, d
	add REMIND_NEW_FIRST
	ld c, a
	and a
	ret

; The deleter makes a mon forget any move, HMs included, as long as it keeps one.
MoveDeleter::
	call SaveScreenTilesToBuffer2
	ld hl, MoveDeleterIntroText
	call PrintText
	call MoveTutorYesNo
	jp nz, .bye
	ld hl, MoveTutorWhichMonText
	call PrintText
	ld a, NOEGG_PARTY_MENU ; GX: an egg learns nothing
	call ChooseMonForMoveMenu
	jp c, .bye
	ld a, [wWhichPokemon]
	ld hl, wPartyMon1Moves
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	push hl ; GX 11.5: wMovesHi = the high bits of the four moves
	ld bc, MON_BALL - MON_MOVES
	add hl, bc
	ld a, [hl]
	ld [wMovesHi], a
	pop hl
	ld de, wMoves
	ld bc, NUM_MOVES
	call CopyData
	ld a, [wMoves + 1]
	and a
	jr nz, .chooseMove
	ld hl, MoveDeleterOnlyOneMoveText
	call PrintText
	jr .bye
.chooseMove
	callfar FormatMovesString
	ld hl, MoveDeleterWhichMoveText
	call PrintText
	call ChooseMoveFromMoveList
	jr c, .bye
	push af ; slot
	ld c, a
	ld hl, wMoves
	ld a, [wMovesHi]
	ld b, a
	call GetMove9Bits ; GX 11.5: de = the move
	ld a, e
	ld [wNamedObjectIndex], a ; species-lo ok (a move id)
	ld a, d
	ld [wMoveArgHi], a
	call GetMoveName
	call CopyToStringBuffer
	call GetPartyMonName2
	ld hl, MoveDeleterConfirmText
	call PrintText
	call MoveTutorYesNo
	jr nz, .cancel
	ld a, [wWhichPokemon]
	ld hl, wPartyMon1Moves ; move-lo ok (the slots are addressed and the high bits read from byte 25 / wMovesHi)
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	pop af
	call DeleteMoveSlot
	ld hl, MoveDeleterForgotText
	call PrintText
	jr .bye
.cancel
	pop af
.bye
	ld hl, MoveTutorByeText
	jp PrintText

; Same box as "Which move should be forgotten?" when learning a 5th move.
; Input: wMovesString / wNumMovesMinusOne (FormatMovesString).
; Output: a = chosen slot, carry if B was pressed.
ChooseMoveFromMoveList:
	call SaveScreenTilesToBuffer1
	hlcoord 4, 7
	ld b, 4
	ld c, 14
	call TextBoxBorder
	call UpdateSprites ; hide the map sprites behind the box
	hlcoord 6, 8
	ld de, wMovesString
	ldh a, [hUILayoutFlags]
	set BIT_SINGLE_SPACED_LINES, a
	ldh [hUILayoutFlags], a
	call PlaceString
	ldh a, [hUILayoutFlags]
	res BIT_SINGLE_SPACED_LINES, a
	ldh [hUILayoutFlags], a
	ld hl, wTopMenuItemY
	ld a, 8
	ld [hli], a ; wTopMenuItemY
	ld a, 5
	ld [hli], a ; wTopMenuItemX
	xor a
	ld [hli], a ; wCurrentMenuItem
	inc hl
	ld a, [wNumMovesMinusOne]
	ld [hli], a ; wMaxMenuItem
	ld a, PAD_A | PAD_B
	ld [hli], a ; wMenuWatchedKeys
	ld [hl], 0 ; wLastMenuItem
	ld hl, hUILayoutFlags
	set BIT_DOUBLE_SPACED_MENU, [hl]
	call HandleMenuInput
	ld hl, hUILayoutFlags
	res BIT_DOUBLE_SPACED_MENU, [hl]
	push af
	call LoadScreenTilesFromBuffer1
	pop af
	bit B_PAD_B, a
	scf
	ret nz
	ld a, [wCurrentMenuItem]
	and a
	ret

; Removes move slot a (0-3) of the moves at hl, shifting the next moves and their
; PP (PP Ups included) up and clearing the last slot.
DeleteMoveSlot:
	push hl ; GX 11.5: the high bits (struct byte 25): the slots below a stay, the slots above shift down one, the last is cleared
	push af
	ld de, MON_BALL - MON_MOVES
	add hl, de
	ld b, a
	ld a, 1 << MOVE_HI_SHIFT
	inc b
.maskLoop ; a = the bit of slot b - 1... built as ((1 << MOVE_HI_SHIFT) << slot) - (1 << MOVE_HI_SHIFT): the bits below the slot
	dec b
	jr z, .gotMask
	add a
	jr .maskLoop
.gotMask
	sub 1 << MOVE_HI_SHIFT
	ld c, a ; c = the bits of the slots below
	ld a, [hl]
	and MOVE_HI_MASK
	ld d, a
	and c
	ld b, a ; b = the kept bits
	ld a, d
	srl a
	and MOVE_HI_MASK & $70 ; the upper bits one slot down (slot 3's bit leaves, a 0 comes in)
	ld d, a
	ld a, c
	cpl
	and d
	or b
	ld b, a
	ld a, [hl]
	and ~MOVE_HI_MASK
	or b
	ld [hl], a
	pop af
	pop hl
	ld e, a
	ld d, 0
	add hl, de
	ld a, NUM_MOVES - 1
	sub e
	ld b, a
	jr z, .clearLast
.shift
	inc hl
	ld a, [hld]
	ld [hli], a
	push hl
	ld de, MON_PP - MON_MOVES ; move-lo ok (a PP offset)
	add hl, de
	ld a, [hld]
	ld [hl], a
	pop hl
	dec b
	jr nz, .shift
.clearLast
	xor a
	ld [hl], a
	ld de, MON_PP - MON_MOVES ; move-lo ok (a PP offset)
	add hl, de
	ld [hl], a
	ret

; Party menu opened from an NPC text, a = party menu type.
; Returns carry if cancelled; otherwise wWhichPokemon, wCurPartySpecies and the
; nickname in wNameBuffer are set. The screen saved in buffer 2 is restored.
; The same with the normal party menu (haircut brothers, Daisy), callfar-able.
ChooseMonForGrooming::
	ld a, NOEGG_PARTY_MENU ; GX: an egg is not groomed
ChooseMonForMoveMenu:
	ld [wPartyMenuTypeOrMessageID], a
	xor a
	ld [wUpdateSpritesEnabled], a
	ld [wMenuItemToSwap], a
	call DisplayPartyMenu
	push af
	call GBPalWhiteOutWithDelay3
	call RestoreScreenTilesAndReloadTilePatterns
	call LoadGBPal
	pop af
	ret c
	call GetPartyMonName2
	and a
	ret

; YES/NO box over the text box. Returns z if YES was chosen.
MoveTutorYesNo:
	xor a ; YES_NO_MENU
	ld [wTwoOptionMenuID], a
	hlcoord 14, 7
	lb bc, 8, 15
	ld a, TWO_OPTION_MENU
	ld [wTextBoxID], a
	call DisplayTextBoxID
	ld a, [wCurrentMenuItem]
	and a
	ret

; Called by CanLearnTM for the tutor moves ([wMoveNum] >= FIRST_TUTOR_MOVE).
; Output: c = 1 if [wCurPartySpecies] can learn it, 0 otherwise.
CanLearnTutorMove:
	sub FIRST_TUTOR_MOVE
	ld hl, TutorCompatibility
	ld bc, TUTOR_FLAGS_LENGTH
	call AddNTimes
; hl = a row of bits (one per species slot): c = 1 if [wCurPartySpecies] is in it (also MachineCompat's rows, Lot 15d)
CanLearnTutorRow:
	ld a, [wCurPartySpecies]
	ld e, a
	ld a, [wCurPartySpeciesHi]
	ld d, a
	call SpeciesToSlot
	dec de ; the bit: the slot - 1
	ld a, e
	and 7
	ld c, a
	srl d
	rr e
	srl d
	rr e
	srl d
	rr e
	add hl, de
	ld b, [hl]
	ld a, c
	and a
	jr z, .test
.shift
	srl b
	dec a
	jr nz, .shift
.test
	ld a, b
	and 1
	ld c, a
	ret

INCLUDE "data/moves/tutor_moves.asm"
INCLUDE "data/moves/machine_compat.asm"

MoveTutorIntroText:
	text "Je suis le MAITRE"
	line "des ATTAQUES! Je"
	cont "t'apprends des"
	cont "attaques venues"
	cont "de contrées"
	cont "lointaines."
	para "Tu en veux une?"
	done

MoveTutor2IntroText:
	text "Pluie, soleil,"
	line "sable ou neige..."
	cont "Je t'apprends à"
	cont "changer le temps,"
	cont "et à séduire!"
	para "Tu en veux une?"
	done

MoveTutorWhichMoveText:
	text "Quelle attaque?"
	done

MoveTutorPriceText:
	text_ram wStringBuffer
	text "?"
	line "Cela fera"
	cont "@"
	text_bcd hMoney, 3 | LEADING_ZEROES | LEFT_ALIGN
	text "¥. OK?"
	done

MoveTutorNotEnoughMoneyText:
	text_far _PokemartNotEnoughMoneyText
	text_end

MoveTutorCannotLearnText:
	text_far _MonCannotLearnMachineMoveText
	text_end

MoveTutorThanksText:
	text "Voilà!"
	line "Autre chose?"
	prompt

MoveTutorByeText:
	text "Reviens quand"
	line "tu veux!"
	done

MoveTutorWhichMonText:
	text "Quel #MON?"
	done

MoveReminderIntroText:
	text "Je suis le"
	line "RAPPELEUR!"
	para "Je rappelle à un"
	line "#MON une"
	cont "attaque connue"
	cont "autrefois."
	cont "Gratuitement!"
	para "On y va?"
	done

MoveReminderNothingText:
	text_ram wNameBuffer
	text " n'a"
	line "rien à rappeler."
	prompt

MoveReminderWhichMoveText:
	text "Quelle attaque"
	line "faut-il rappeler?"
	done

MoveDeleterIntroText:
	text "Je suis"
	line "l'EFFACEUR!"
	para "Je fais oublier"
	line "à un #MON"
	cont "n'importe quelle"
	cont "attaque, même une"
	cont "CS. Gratuit!"
	para "On y va?"
	done

MoveDeleterOnlyOneMoveText:
	text_ram wNameBuffer
	text " ne sait"
	line "qu'une attaque!"
	prompt

MoveDeleterWhichMoveText:
	text "Quelle attaque"
	line "faut-il oublier?"
	done

MoveDeleterConfirmText:
	text_ram wNameBuffer
	text_start
	line "doit oublier"
	cont "@"
	text_ram wStringBuffer ; (a 12-character move does not fit after a verb)
	text "?"
	done

MoveDeleterForgotText:
	text_ram wNameBuffer
	text_start
	line "a oublié"
	cont "@"
	text_ram wStringBuffer
	text "!@"
	sound_get_item_1
	text_promptbutton
	text_end
