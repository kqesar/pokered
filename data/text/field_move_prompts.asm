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

; The follower's remark by its happiness: the happiness rater's six tiers
; (below 50, 100, 150, 200, 250, and the rest).
_FollowerTalkTier0Text::
	text_ram wPartyMonNicks
	text " te suit"
	line "à regret."
	done

_FollowerTalkTier1Text::
	text_ram wPartyMonNicks
	text " te suit"
	line "sans trop d'envie."
	done

_FollowerTalkTier2Text::
	text_ram wPartyMonNicks
	text " marche"
	line "tranquillement"
	cont "derrière toi."
	done

_FollowerTalkTier3Text::
	text_ram wPartyMonNicks
	text " est"
	line "content de"
	cont "marcher avec toi!"
	done

_FollowerTalkTier4Text::
	text_ram wPartyMonNicks
	text " est"
	line "ravi de marcher"
	cont "avec toi!"
	done

_FollowerTalkTier5Text::
	text_ram wPartyMonNicks
	text " t'adore!"
	line "Il ne te quitte"
	cont "pas d'une semelle!"
	done
