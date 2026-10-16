_CutTreeInfoText::
	text "This tree looks"
	line "like it can be"
	cont "CUT down!"
	done

_CutTreePromptText::
	text "This tree can be"
	line "CUT!"
	para "Want @"
	text_ram wNameBuffer
	text_start
	line "to use CUT?"
	done

_SurfPromptText::
	text "The water is calm."
	para "Want @"
	text_ram wNameBuffer
	text_start
	line "to use SURF?"
	done

_StrengthPromptText::
	text "A #MON may be"
	line "able to move it."
	para "Want @"
	text_ram wNameBuffer
	text_start
	line "to use STRENGTH?"
	done

_FlashPromptText::
	text "It's dark here."
	para "Want @"
	text_ram wNameBuffer
	text_start
	line "to use FLASH?"
	done

_FollowerTalkText::
	text_ram wPartyMonNicks
	text " is"
	line "happy to walk"
	cont "with you!"
	done
