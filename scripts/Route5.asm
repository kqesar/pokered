Route5_Script:
	jp EnableAutoTextBoxDrawing

Route5_TextPointers:
	def_text_pointers
	dw_const Route5DaycareManText,          TEXT_ROUTE5_DAYCARE_MAN
	dw_const Route5UndergroundPathSignText, TEXT_ROUTE5_UNDERGROUND_PATH_SIGN

; GX (B6.6): the old man of the Day Care gives the egg of the two Pokémon it keeps
Route5DaycareManText:
	text_asm
	farcall DaycareOldMan
	jp TextScriptEnd

Route5UndergroundPathSignText:
	text_far _Route5UndergroundPathSignText
	text_end
