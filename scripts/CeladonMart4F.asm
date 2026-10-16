CeladonMart4F_Script:
	jp EnableAutoTextBoxDrawing

CeladonMart4F_TextPointers:
	def_text_pointers
	dw_const CeladonMart4FClerkText,            TEXT_CELADONMART4F_CLERK
	dw_const CeladonMart4FSuperNerdText,        TEXT_CELADONMART4F_SUPER_NERD
	dw_const CeladonMart4FYoungsterText,        TEXT_CELADONMART4F_YOUNGSTER
	dw_const CeladonMart4FClerk2Text,           TEXT_CELADONMART4F_CLERK2
	dw_const CeladonMart4FGXGuideText,          TEXT_CELADONMART4F_GX_GUIDE
	dw_const CeladonMart4FMegaClerk1Text,       TEXT_CELADONMART4F_MEGA_CLERK1
	dw_const CeladonMart4FMegaClerk2Text,       TEXT_CELADONMART4F_MEGA_CLERK2
	dw_const CeladonMart4FCurrentFloorSignText, TEXT_CELADONMART4F_CURRENT_FLOOR_SIGN

CeladonMart4FSuperNerdText:
	text_far _CeladonMart4FSuperNerdText
	text_end

CeladonMart4FYoungsterText:
	text_far _CeladonMart4FYoungsterText
	text_end

CeladonMart4FGXGuideText:
	text_asm
	farcall GXGuide ; GX: topics about what GX adds (docs/gx-guide.md)
	jp TextScriptEnd

; GX: the MEGA STONES (here, not in data/items/marts.asm: ROM0 is full), for the post-game KEY STONE (docs/mega-evolution.md); a
; mart holds 14 items at most, so two clerks
CeladonMart4FMegaClerk1Text:
	script_mart VENUSAURITE, CHARIZITE_X, CHARIZITE_Y, BLASTOISITE, BEEDRILLITE, PIDGEOTITE, ALAKAZITE, SLOWBRONITE, GENGARITE, KANGASKHITE

CeladonMart4FMegaClerk2Text:
	script_mart PINSIRITE, GYARADOSITE, AERODACTITE, MEWTWONITE_X, MEWTWONITE_Y, STEELIXITE, SCIZORITE, TYRANITARITE, AGGRONITE, SALAMENCITE

CeladonMart4FCurrentFloorSignText:
	text_far _CeladonMart4FCurrentFloorSignText
	text_end
