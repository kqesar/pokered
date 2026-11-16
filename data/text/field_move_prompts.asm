_CutTreeInfoText::
	text "Cet arbre semble"
	line "pouvoir être"
	cont "coupé!"
	done

_CutTreePromptText::
	text "Cet arbre peut"
	line "être coupé!"
	para "Utiliser COUPE"
	line "avec @"
	text_ram wNameBuffer
	text "?"
	done

_SurfPromptText::
	text "L'eau est calme."
	para "Utiliser SURF"
	line "avec @"
	text_ram wNameBuffer
	text "?"
	done

_StrengthPromptText::
	text "Un #MON peut"
	line "peut-être le"
	cont "déplacer."
	para "Utiliser FORCE"
	line "avec @"
	text_ram wNameBuffer
	text "?"
	done

_FlashPromptText::
	text "Il fait sombre."
	para "Utiliser FLASH"
	line "avec @"
	text_ram wNameBuffer
	text "?"
	done

_FollowerTalkText::
	text_ram wPartyMonNicks
	text " est"
	line "ravi de marcher"
	cont "avec toi!"
	done
