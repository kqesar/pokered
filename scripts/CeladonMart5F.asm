CeladonMart5F_Script:
	jp EnableAutoTextBoxDrawing

CeladonMart5F_TextPointers:
	def_text_pointers
	dw_const CeladonMart5FGentlemanText,        TEXT_CELADONMART5F_GENTLEMAN
	dw_const CeladonMart5FSailorText,           TEXT_CELADONMART5F_SAILOR
	dw_const CeladonMart5FClerk1Text,           TEXT_CELADONMART5F_CLERK1
	dw_const CeladonMart5FClerk2Text,           TEXT_CELADONMART5F_CLERK2
	dw_const CeladonMart5FMintClerkText,        TEXT_CELADONMART5F_MINT_CLERK
	dw_const CeladonMart5FCurrentFloorSignText, TEXT_CELADONMART5F_CURRENT_FLOOR_SIGN

CeladonMart5FGentlemanText:
	text_far _CeladonMart5FGentlemanText
	text_end

CeladonMart5FSailorText:
	text_far _CeladonMart5FSailorText
	text_end

CeladonMart5FCurrentFloorSignText:
	text_far _CeladonMart5FCurrentFloorSignText
	text_end

; GX: the mints (docs/natures.md, Mints), on sale once the League is beaten. The stock is the 21 mints and 3 held items (EXPERT_BELT, LIFE_ORB, SHELL_BELL) in one shop
; (wItemList was made for it): this does what DisplayPokemartDialogue does for a TX_SCRIPT_MART text, after a check.
CeladonMart5FMintClerkText:
	text_asm
	CheckEvent EVENT_BEAT_ELITE_FOUR
	ld hl, CeladonMart5FMintClerkNotYetText
	jr z, .print
	ld hl, PokemartGreetingText
	call PrintText
	ld hl, CeladonMart5FMintStock + 1 ; after TX_SCRIPT_MART
	call LoadItemList
	ld a, PRICEDITEMLISTMENU
	ld [wListMenuID], a
	callfar DisplayPokemartDialogue_ ; (not homecall: this code is in a switched bank)
	jp TextScriptEnd
.print
	call PrintText
	jp TextScriptEnd

CeladonMart5FMintClerkNotYetText:
	text_far _CeladonMart5FMintClerkNotYetText
	text_end

CeladonMart5FMintStock:
	script_mart MINT_LONELY, MINT_BRAVE, MINT_ADAMANT, MINT_NAUGHTY, MINT_BOLD, MINT_RELAXED, MINT_IMPISH, MINT_LAX, MINT_TIMID, MINT_HASTY, MINT_SERIOUS, MINT_JOLLY, MINT_NAIVE, MINT_MODEST, MINT_MILD, MINT_QUIET, MINT_RASH, MINT_CALM, MINT_GENTLE, MINT_SASSY, MINT_CAREFUL, EXPERT_BELT, LIFE_ORB, SHELL_BELL ; GX (B9.6): + the 3 held items that wait for the League
