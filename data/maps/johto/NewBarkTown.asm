; New Bark Town, region 1 (Lot 10.5b, docs/regions.md). Debug ROM only. The blocks and the tileset are the converter's
; (maps/johto/, gfx/tilesets/johto/). The warps are Crystal's two doors (Elm's lab, the player's house) plus two debug
; gateway warps on the west edge, standing in for the Route 29 connection, that lead back to the Route 22 hub.
; Texts are the official French ones of pokecrystal-mobile-fra.
	map_header NewBarkTown, NEW_BARK_TOWN, OVERWORLD
	end_map_header

NewBarkTown_Script:
	jp EnableAutoTextBoxDrawing

NewBarkTown_TextPointers:
	def_text_pointers
	dw_const NewBarkTownTeacherText,     TEXT_NEWBARKTOWN_TEACHER
	dw_const NewBarkTownSignText,        TEXT_NEWBARKTOWN_SIGN
	dw_const NewBarkTownElmsLabSignText, TEXT_NEWBARKTOWN_ELMS_LAB_SIGN

NewBarkTownTeacherText:
	text "Oh! Ton #MATOS"
	line "est balèze!"

	para "C'est ta mère qui"
	line "l'a acheté?"
	done

NewBarkTownSignText:
	text "BOURG GEON"

	para "La ville où"
	line "souffle le vent"
	cont "d'une nouvelle vie"
	done

NewBarkTownElmsLabSignText:
	text "LABO #MON du"
	line "PROF.ORME"
	done

NewBarkTown_Object:
	db 3 ; border block

	def_warp_events
	warp_event  6,  3, ELMS_LAB, 1
	warp_event 13,  5, PLAYERS_HOUSE_1F, 1
	gateway_warp  0,  8, GATEWAY_TO_HUB ; debug: the way back to the Route 22 hub
	gateway_warp  0,  9, GATEWAY_TO_HUB

	def_bg_events
	bg_event  8,  8, TEXT_NEWBARKTOWN_SIGN
	bg_event  3,  3, TEXT_NEWBARKTOWN_ELMS_LAB_SIGN

	def_object_events
	object_event  6,  8, SPRITE_GIRL, STAY, DOWN, TEXT_NEWBARKTOWN_TEACHER

	def_warps_to NEW_BARK_TOWN

NewBarkTown_Blocks: INCBIN "maps/johto/NewBarkTown.blk"
