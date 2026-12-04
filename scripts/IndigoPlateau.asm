IndigoPlateau_Script:
	callfar YellowSyncPlateau ; GX 11.x: she waits here after a rematch won against PETER (docs/yellow.md)
	ret

IndigoPlateau_TextPointers:
	def_text_pointers
	dw_const IndigoPlateauYellowText, TEXT_INDIGOPLATEAU_YELLOW

IndigoPlateauYellowText:
	text_asm
	callfar YellowPlateauTalk
	jp TextScriptEnd
