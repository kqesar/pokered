; GX 12.2b: the texts of the Johto field moves WATERFALL (CASCADE) and WHIRLPOOL (SIPHON). Crystal's own French, in GX's
; field-move voice ("Utiliser X avec ...?" like the COUPE and SURF prompts).

_JohtoAskWaterfallText::
	text "Une énorme"
	line "cascade."
	para "Utiliser CASCADE"
	line "avec @"
	text_ram wNameBuffer
	text "?"
	done

_JohtoHugeWaterfallText::
	text "Oh! Une énorme"
	line "cascade."
	done

_JohtoAskWhirlpoolText::
	text "Un siphon est sur"
	line "la route."
	para "Utiliser SIPHON"
	line "avec @"
	text_ram wNameBuffer
	text "?"
	done

_JohtoMayPassWhirlpoolText::
	text "C'est un terrible"
	line "siphon!"
	para "Un #MON peut"
	line "le traverser."
	done

_JohtoUsedWaterfallText::
	text_ram wNameBuffer
	text " lance"
	line "CASCADE!"
	prompt

_JohtoUsedWhirlpoolText::
	text_ram wNameBuffer
	text " lance"
	line "SIPHON!"
	prompt

_JohtoCantUseHereText::
	text "Impossible d'uti-"
	line "liser ça ici."
	prompt
