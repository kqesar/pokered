VermilionOldRodHouse_Script:
	callfar YellowSyncVermilionHouse ; GX 11.x: he is on the quay with his niece in the morning (docs/yellow.md)
	jp EnableAutoTextBoxDrawing

VermilionOldRodHouse_TextPointers:
	def_text_pointers
	dw_const VermilionOldRodHouseFishingGuruText, TEXT_VERMILIONOLDRODHOUSE_FISHING_GURU

; GX 11.x: the rod, then the talk about his niece and the DODUO, are the same on his quay and in his house
; (engine/events/yellow.asm); the lines of the rod are still _VermilionOldRodHouse* (text/VermilionOldRodHouse.asm)
VermilionOldRodHouseFishingGuruText:
	text_asm
	callfar YellowUncleHouseTalk
	jp TextScriptEnd
