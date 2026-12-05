CeladonMansion3F_Script:
	jp EnableAutoTextBoxDrawing

CeladonMansion3F_TextPointers:
	def_text_pointers
	dw_const CeladonMansion3FProgrammerText,     TEXT_CELADONMANSION3F_PROGRAMMER
	dw_const CeladonMansion3FGraphicArtistText,  TEXT_CELADONMANSION3F_GRAPHIC_ARTIST
	dw_const CeladonMansion3FWriterText,         TEXT_CELADONMANSION3F_WRITER
	dw_const CeladonMansion3FGameDesignerText,   TEXT_CELADONMANSION3F_GAME_DESIGNER
	dw_const CeladonMansion3FGameProgramPCText,  TEXT_CELADONMANSION3F_GAME_PROGRAM_PC
	dw_const CeladonMansion3FPlayingGamePCText,  TEXT_CELADONMANSION3F_PLAYING_GAME_PC
	dw_const CeladonMansion3FGameScriptPCText,   TEXT_CELADONMANSION3F_GAME_SCRIPT_PC
	dw_const CeladonMansion3FDevRoomSignText,    TEXT_CELADONMANSION3F_DEV_ROOM_SIGN

CeladonMansion3FProgrammerText:
	text_far _CeladonMansion3FProgrammerText
	text_end

CeladonMansion3FGraphicArtistText:
	text_far _CeladonMansion3FGraphicArtistText
	text_end

CeladonMansion3FWriterText:
	text_far _CeladonMansion3FWriterText
	text_end

CeladonMansion3FGameDesignerText:
	text_asm
; GX Lot 16 (docs/species16.md "Completion"): the Diploma asks for the Kanto Pokédex only, the 193 numbers of the first range (wPokedexOwned); the
; Johto species (the second range) count for Oak's aides and posters, as Crystal's national total does, and have no diploma of their own
	ld hl, wPokedexOwned
	ld b, wPokedexOwnedEnd - wPokedexOwned
	call CountSetBits
	ld a, [wNumSetBits]
	cp NUM_POKEMON - 1 ; discount Mew
	jr nc, .completed_dex
	ld hl, .Text
	jr .done
.completed_dex
	ld hl, .CompletedDexText
.done
	call PrintText
	jp TextScriptEnd

.Text:
	text_far _CeladonMansion3FGameDesignerText
	text_end

.CompletedDexText:
	text_far _CeladonMansion3FGameDesignerCompletedDexText
	text_promptbutton
	text_asm
; GX: the Shiny Charm comes with the Diploma, once
	CheckEvent EVENT_GOT_SHINY_CHARM
	jr nz, .diploma
	ld hl, .ShinyCharmText
	call PrintText
	lb bc, SHINY_CHARM, 1
	call GiveItem
	ld hl, .ShinyCharmNoRoomText
	jr nc, .printCharmText
	SetEvent EVENT_GOT_SHINY_CHARM
	ld hl, .ReceivedShinyCharmText
	call PrintText
	ld hl, .ShinyCharmInfoText
.printCharmText
	call PrintText
.diploma
	callfar DisplayDiploma
	ld a, TRUE
	ld [wDoNotWaitForButtonPressAfterDisplayingText], a
	jp TextScriptEnd

.ShinyCharmText:
	text "Tiens, prends"
	line "aussi ce"
	cont "CHARME CHROMA!"
	prompt

.ReceivedShinyCharmText:
	text "<PLAYER> reçoit"
	line "un CHARME CHROMA!@"
	sound_get_key_item
	text_promptbutton
	text_end

.ShinyCharmInfoText:
	text "Les #MON"
	line "chromatiques"
	cont "apparaîtront plus"
	cont "souvent pour toi!"
	prompt

.ShinyCharmNoRoomText:
	text "Ton sac est plein!"
	line "Reviens plus tard"
	cont "pour un cadeau."
	prompt

CeladonMansion3FGameProgramPCText:
	text_far _CeladonMansion3FGameProgramPCText
	text_end

CeladonMansion3FPlayingGamePCText:
	text_far _CeladonMansion3FPlayingGamePCText
	text_end

CeladonMansion3FGameScriptPCText:
	text_far _CeladonMansion3FGameScriptPCText
	text_end

CeladonMansion3FDevRoomSignText:
	text_far _CeladonMansion3FDevRoomSignText
	text_end
