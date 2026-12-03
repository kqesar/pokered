Route18Gate2F_Script:
	jp DisableAutoTextBoxDrawing

Route18Gate2F_TextPointers:
	def_text_pointers
	dw_const Route18Gate2FYoungsterText,       TEXT_ROUTE18GATE2F_YOUNGSTER
	dw_const Route18Gate2FOaksAideText,        TEXT_ROUTE18GATE2F_OAKS_AIDE ; (the objects come first, then the bg_events)
	dw_const Route18Gate2FLeftBinocularsText,  TEXT_ROUTE18GATE2F_LEFT_BINOCULARS
	dw_const Route18Gate2FRightBinocularsText, TEXT_ROUTE18GATE2F_RIGHT_BINOCULARS

Route18Gate2FYoungsterText:
	text_asm
	ld a, TRADE_FOR_MARC
	ld [wWhichTrade], a
	predef DoInGameTradeDialogue
	jp TextScriptEnd

Route18Gate2FLeftBinocularsText:
	text_asm
	ld hl, .Text
	jp GateUpstairsScript_PrintIfFacingUp

.Text:
	text_far _Route18Gate2FLeftBinocularsText
	text_end

Route18Gate2FRightBinocularsText:
	text_asm
	ld hl, .Text
	jp GateUpstairsScript_PrintIfFacingUp

.Text:
	text_far _Route18Gate2FRightBinocularsText
	text_end

; GX (B9.6): Oak's aide, as on Route 15: 100 different #MON for the OEUF CHANCE.
Route18Gate2FOaksAideText:
	text_asm
	CheckEvent EVENT_GOT_LUCKY_EGG
	jr nz, .got_item
	ld a, 100
	ldh [hOaksAideRequirement], a
	ld a, LUCKY_EGG
	ldh [hOaksAideRewardItem], a
	ld [wNamedObjectIndex], a
	call GetItemName
	ld hl, wNameBuffer
	ld de, wOaksAideRewardItemName
	ld bc, ITEM_NAME_LENGTH
	call CopyData
	predef OaksAideScript
	ldh a, [hOaksAideResult]
	cp OAKS_AIDE_GOT_ITEM
	jr nz, .no_item
	SetEvent EVENT_GOT_LUCKY_EGG
.got_item
	ld hl, .LuckyEggText
	call PrintText
.no_item
	jp TextScriptEnd

.LuckyEggText:
	text "Le #MON qui"
	line "tient l'OEUF"
	cont "CHANCE gagne plus"
	cont "de points d'EXP."
	done
