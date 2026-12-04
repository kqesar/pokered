; Elm's lab, region 1 (Lot 10.5b). Debug ROM only: the two exit mats, one aide and the machine's sign.
; Texts: official French, pokecrystal-mobile-fra.
	map_header ElmsLab, ELMS_LAB, LAB
	end_map_header

ElmsLab_Script:
	jp EnableAutoTextBoxDrawing

ElmsLab_TextPointers:
	def_text_pointers
	dw_const ElmsLabAideText,    TEXT_ELMSLAB_AIDE
	dw_const ElmsLabMachineText, TEXT_ELMSLAB_MACHINE

ElmsLabAideText:
	text "On est seulement"
	line "deux, alors"
	cont "on est toujours"
	cont "occupé."
	done

ElmsLabMachineText:
	text "Je me demande à"
	line "quoi ça sert..."
	done

ElmsLab_Object:
	db 0 ; border block

	def_warp_events
	warp_event  4, 11, NEW_BARK_TOWN, 1
	warp_event  5, 11, NEW_BARK_TOWN, 1

	def_bg_events
	bg_event  2,  1, TEXT_ELMSLAB_MACHINE

	def_object_events
	object_event  2,  9, SPRITE_SCIENTIST, STAY, RIGHT, TEXT_ELMSLAB_AIDE

	def_warps_to ELMS_LAB

ElmsLab_Blocks: INCBIN "maps/johto/ElmsLab.blk"
