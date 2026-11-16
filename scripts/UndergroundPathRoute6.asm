UndergroundPathRoute6_Script:
	ld a, ROUTE_6
	ld [wLastMap], a
	jp EnableAutoTextBoxDrawing

UndergroundPathRoute6_TextPointers:
	def_text_pointers
	dw_const UndergroundPathRoute6GirlText, TEXT_UNDERGROUNDPATHROUTE6_GIRL
	dw_const UndergroundPathRoute6OlderBrotherText, TEXT_UNDERGROUNDPATHROUTE6_OLDER_BROTHER

UndergroundPathRoute6GirlText:
	text_far _UndergroundPathRoute6GirlText
	text_end

; The older haircut brother (Tuesday, Thursday, Saturday), docs/happiness.md
UndergroundPathRoute6OlderBrotherText:
	text_asm
	farcall OlderHaircutBrother
	jp TextScriptEnd
