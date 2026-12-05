; TradeTextPointers1-3 indexes
	const_def
	const TRADETEXT_WANNA_TRADE ; 0
	const TRADETEXT_NO_TRADE    ; 1
	const TRADETEXT_WRONG_MON   ; 2
	const TRADETEXT_THANKS      ; 3
	const TRADETEXT_AFTER_TRADE ; 4
DEF NUM_TRADE_TEXTS EQU const_value

DoInGameTradeDialogue:
; trigger the trade offer/action specified by wWhichTrade (GX 11.4 f: the species of an entry are words. Their high bytes are
; wTradedPlayerMonSpeciesHi (the one given) and wTradedEnemyMonSpeciesHi (the one received) for the whole dialogue, and are
; 0 again when it ends: the trade animation and the link read the same bytes)
	call .dialogue
	xor a
	ld [wTradedPlayerMonSpeciesHi], a
	ld [wTradedEnemyMonSpeciesHi], a
	ret

.dialogue
	call SaveScreenTilesToBuffer2
	ld hl, TradeMons
	ASSERT NUM_NPC_TRADES <= 16, "InGameTrade: the entry offset is wWhichTrade * 16 in one byte"
	ASSERT TRADE_ENTRY_SIZE == 16
	ld a, [wWhichTrade]
	cp TRADE_JOHTO
	jr c, .kanto
	ld hl, wStringBuffer ; Lot 14v: Crystal's trades are rows of the script VM's bank (JohtoTradeMons), copied here by `trade`
	jr .gotRow
.kanto
	swap a
	ld c, a
	ld b, 0
	add hl, bc
.gotRow
	ld a, [hli]
	ld [wInGameTradeGiveMonSpecies], a
	ld a, [hli]
	ld [wTradedPlayerMonSpeciesHi], a
	ld a, [hli]
	ld [wInGameTradeReceiveMonSpecies], a
	ld a, [hli]
	ld [wTradedEnemyMonSpeciesHi], a
	ld a, [hli]
	push af
	ld de, wInGameTradeMonNick
	ld bc, NAME_LENGTH
	call CopyData
	pop af
	ld l, a
	ld h, 0
	ld de, InGameTradeTextPointers
	add hl, hl
	add hl, de
	ld a, [hli]
	ld [wInGameTradeTextPointerTablePointer], a
	ld a, [hl]
	ld [wInGameTradeTextPointerTablePointer + 1], a
	ld a, [wTradedPlayerMonSpeciesHi]
	ld b, a
	ld a, [wInGameTradeGiveMonSpecies]
	ld de, wInGameTradeGiveMonName
	call InGameTrade_GetMonName
	ld a, [wTradedEnemyMonSpeciesHi]
	ld b, a
	ld a, [wInGameTradeReceiveMonSpecies]
	ld de, wInGameTradeReceiveMonName
	call InGameTrade_GetMonName
	call InGameTradeFlagBit
	ld b, FLAG_TEST
	predef FlagActionPredef
	ld a, c
	and a
	ld a, TRADETEXT_AFTER_TRADE
	ld [wInGameTradeTextPointerTableIndex], a
	jr nz, .printText
; if the trade hasn't been done yet
	ASSERT TRADETEXT_WANNA_TRADE == 0
	xor a
	ld [wInGameTradeTextPointerTableIndex], a
	call .printText
	ld a, TRADETEXT_NO_TRADE
	ld [wInGameTradeTextPointerTableIndex], a
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jr nz, .printText
	call InGameTrade_DoTrade
	jr c, .printText
	ld hl, TradedForText
	call PrintText
.printText
	ld hl, wInGameTradeTextPointerTableIndex
	ld a, [hld] ; wInGameTradeTextPointerTableIndex
	ld e, a
	ld d, 0
	ld a, [hld] ; wInGameTradeTextPointerTablePointer + 1
	ld l, [hl] ; wInGameTradeTextPointerTablePointer
	ld h, a
	add hl, de
	add hl, de
	ld a, [hli]
	ld h, [hl]
	ld l, a
	jp PrintText

; hl = the flag array and c = the bit of the trade in wWhichTrade: the 16 Kanto flags (the debug rows included), and for Crystal's
; trades (TRADE_JOHTO on) the byte wGXJohtoTrades
InGameTradeFlagBit:
	ld a, [wWhichTrade]
	ld c, a
	ld hl, wCompletedInGameTradeFlags
	cp TRADE_JOHTO
	ret c
	ld hl, wGXJohtoTrades
	sub TRADE_JOHTO
	ld c, a
	ret

; copies the name of species b:a (high byte, low byte) to de
InGameTrade_GetMonName:
	push de
	ld [wNamedObjectIndex], a
	ld a, b
	ld [wNamedObjectIndexHi], a ; (GetMonName consumes it)
	call GetMonName
	ld hl, wNameBuffer
	pop de
	ld bc, NAME_LENGTH
	jp CopyData

INCLUDE "data/events/trades.asm"

InGameTrade_DoTrade:
	xor a ; NORMAL_PARTY_MENU
	ld [wPartyMenuTypeOrMessageID], a
	dec a
	ld [wUpdateSpritesEnabled], a
	call DisplayPartyMenu
	push af
	call InGameTrade_RestoreScreen
	pop af
	ld a, TRADETEXT_NO_TRADE
	jp c, .tradeFailed ; jump if the player didn't select a pokemon
	ld a, [wInGameTradeGiveMonSpecies]
	ld b, a
	ld a, [wCurPartySpeciesHi] ; GX 11.4 f: the word of the party member must be the word asked for
	ld hl, wTradedPlayerMonSpeciesHi
	cp [hl]
	ld a, TRADETEXT_WRONG_MON
	jp nz, .tradeFailed
	ld a, [wCurPartySpecies] ; species-lo ok (the word was checked above (wCurPartySpeciesHi))
	cp b
	ld a, TRADETEXT_WRONG_MON
	jp nz, .tradeFailed ; jump if the selected mon's species is not the required one
	ld a, [wWhichPokemon]
	ld hl, wPartyMon1Level
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld a, [hl]
	ld [wCurEnemyLevel], a
	call InGameTradeFlagBit
	ld b, FLAG_SET
	predef FlagActionPredef
	ld hl, ConnectCableText
	call PrintText
	ld a, [wWhichPokemon]
	push af
	ld a, [wCurEnemyLevel]
	push af
	call LoadHpBarAndStatusTilePatterns
	call InGameTrade_PrepareTradeData
	ld a, [wTradedPlayerMonSpeciesHi] ; the animation consumes and clears both high bytes (Trade_Cleanup, GX 11.4 g), and
	ld b, a                           ; reuses wWhichTrade: they wait on the stack for the rest of the trade
	ld a, [wTradedEnemyMonSpeciesHi]
	ld c, a
	push bc
	predef InternalClockTradeAnim
	pop bc
	ld a, b
	ld [wTradedPlayerMonSpeciesHi], a
	ld a, c
	ld [wTradedEnemyMonSpeciesHi], a
	pop af
	ld [wCurEnemyLevel], a
	pop af
	ld [wWhichPokemon], a
	ld a, [wInGameTradeReceiveMonSpecies]
	ld [wCurPartySpecies], a
	ld a, [wTradedEnemyMonSpeciesHi]
	ld [wCurPartySpeciesHi], a
	xor a
	ld [wMonDataLocation], a ; not used
	ld [wRemoveMonFromBox], a
	call RemovePokemon
	ld a, $80 ; prevent the player from naming the mon
	ld [wMonDataLocation], a
	call AddPartyMon
	call InGameTrade_CopyDataToReceivedMon
	call InGameTrade_GiveHeldItem
	callfar InGameTrade_CheckForTradeEvo
	call ClearScreen
	call InGameTrade_RestoreScreen
	farcall RedrawMapView
	and a
	ld a, TRADETEXT_THANKS
	jr .tradeSucceeded
.tradeFailed
	scf
.tradeSucceeded
	ld [wInGameTradeTextPointerTableIndex], a
	ret

InGameTrade_RestoreScreen:
	call GBPalWhiteOutWithDelay3
	call RestoreScreenTilesAndReloadTilePatterns
	call ReloadTilesetTilePatterns
	call LoadScreenTilesFromBuffer2
	call Delay3
	call LoadGBPal
	ld c, 10
	call DelayFrames
	farjp LoadWildData

InGameTrade_PrepareTradeData:
	ld hl, wTradedPlayerMonSpecies ; species-lo ok (the high bytes were set by the dialogue)
	ld a, [wInGameTradeGiveMonSpecies] ; species-lo ok (idem)
	ld [hli], a ; wTradedPlayerMonSpecies
	ld a, [wInGameTradeReceiveMonSpecies] ; species-lo ok (idem)
	ld [hl], a ; wTradedEnemyMonSpecies
	ld hl, wPartyMonOT
	ld bc, NAME_LENGTH
	ld a, [wWhichPokemon]
	call AddNTimes
	ld de, wTradedPlayerMonOT
	ld bc, NAME_LENGTH
	call InGameTrade_CopyData
	ld hl, InGameTrade_TrainerString
	ld de, wTradedEnemyMonOT
	call InGameTrade_CopyData
	ld de, wLinkEnemyTrainerName
	call InGameTrade_CopyData
	ld hl, wPartyMon1OTID
	ld bc, PARTYMON_STRUCT_LENGTH
	ld a, [wWhichPokemon]
	call AddNTimes
	ld de, wTradedPlayerMonOTID
	ld bc, $2
	call InGameTrade_CopyData
	call Random
	ld hl, hRandomAdd
	ld de, wTradedEnemyMonOTID
	jp CopyData

InGameTrade_CopyData:
	push hl
	push bc
	call CopyData
	pop bc
	pop hl
	ret

InGameTrade_CopyDataToReceivedMon:
	ld hl, wPartyMonNicks
	ld bc, NAME_LENGTH
	call InGameTrade_GetReceivedMonPointer
	ld hl, wInGameTradeMonNick
	ld bc, NAME_LENGTH
	call CopyData
	ld hl, wPartyMonOT
	ld bc, NAME_LENGTH
	call InGameTrade_GetReceivedMonPointer
	ld hl, InGameTrade_TrainerString
	ld bc, NAME_LENGTH
	call CopyData
	ld hl, wPartyMon1OTID
	ld bc, PARTYMON_STRUCT_LENGTH
	call InGameTrade_GetReceivedMonPointer
	ld hl, wTradedEnemyMonOTID
	ld bc, 2
	jp CopyData

; GX (B9.6): the CANARTICHO of Vermilion arrives holding a BATON (the one source of it besides the wild ones). Every other
; received Pokémon holds nothing (AddPartyMon wrote 0).
InGameTrade_GiveHeldItem:
	ld a, [wTradedEnemyMonSpeciesHi] ; (FARFETCHD is below 256)
	and a
	ret nz
	ld a, [wInGameTradeReceiveMonSpecies]
	cp FARFETCHD ; species-lo ok (the high byte was tested above)
	ret nz
	ld hl, wPartyMon1Item
	ld bc, PARTYMON_STRUCT_LENGTH
	call InGameTrade_GetReceivedMonPointer
	ld a, STICK
	ld [de], a
	ret

; the received mon's index is (partyCount - 1),
; so this adds bc to hl (partyCount - 1) times and moves the result to de
InGameTrade_GetReceivedMonPointer:
	ld a, [wPartyCount]
	dec a
	call AddNTimes
	ld e, l
	ld d, h
	ret

InGameTrade_TrainerString:
	dname "<TRAINER>", NAME_LENGTH

InGameTradeTextPointers:
; entries correspond to TRADE_DIALOGSET_* constants
	table_width 2
	dw TradeTextPointers1
	dw TradeTextPointers2
	dw TradeTextPointers3
	assert_table_length NUM_TRADE_DIALOGSETS

TradeTextPointers1:
	table_width 2
	dw WannaTrade1Text
	dw NoTrade1Text
	dw WrongMon1Text
	dw Thanks1Text
	dw AfterTrade1Text
	assert_table_length NUM_TRADE_TEXTS

TradeTextPointers2:
	table_width 2
	dw WannaTrade2Text
	dw NoTrade2Text
	dw WrongMon2Text
	dw Thanks2Text
	dw AfterTrade2Text
	assert_table_length NUM_TRADE_TEXTS

TradeTextPointers3:
	table_width 2
	dw WannaTrade3Text
	dw NoTrade3Text
	dw WrongMon3Text
	dw Thanks3Text
	dw AfterTrade3Text
	assert_table_length NUM_TRADE_TEXTS

ConnectCableText:
	text_far _ConnectCableText
	text_end

TradedForText:
	text_far _TradedForText
	sound_get_key_item
	text_pause
	text_end

WannaTrade1Text:
	text_far _WannaTrade1Text
	text_end

NoTrade1Text:
	text_far _NoTrade1Text
	text_end

WrongMon1Text:
	text_far _WrongMon1Text
	text_end

Thanks1Text:
	text_far _Thanks1Text
	text_end

AfterTrade1Text:
	text_far _AfterTrade1Text
	text_end

WannaTrade2Text:
	text_far _WannaTrade2Text
	text_end

NoTrade2Text:
	text_far _NoTrade2Text
	text_end

WrongMon2Text:
	text_far _WrongMon2Text
	text_end

Thanks2Text:
	text_far _Thanks2Text
	text_end

AfterTrade2Text:
	text_far _AfterTrade2Text
	text_end

WannaTrade3Text:
	text_far _WannaTrade3Text
	text_end

NoTrade3Text:
	text_far _NoTrade3Text
	text_end

WrongMon3Text:
	text_far _WrongMon3Text
	text_end

Thanks3Text:
	text_far _Thanks3Text
	text_end

AfterTrade3Text:
	text_far _AfterTrade3Text
	text_end
