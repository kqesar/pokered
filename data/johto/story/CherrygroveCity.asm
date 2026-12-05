; Lot 14a: Cherrygrove for a Kanto champion (docs/johto-story-a.md). The guide's gift is the map of Johto (no Pokegear), and
; Silver, Giovanni's son, knows who he is talking to. He keeps his name back ("???") until the officer of Elm's lab learns it.

;! sub \tdb "MAP CARD@" ==> \tdb "CARTE JOHTO@"
;! replace-block GotMapCardText
GotMapCardText:
	text "<PLAYER> reçoit"
	line "la CARTE de"
	cont "JOHTO!"
	done

;! replace-block GuideGentPokegearText
GuideGentPokegearText:
	text "Avec elle, tu ne"
	line "te perdras pas"
	cont "dans JOHTO."

	para "Je te souhaite"
	line "bonne chance!"
	done

;! replace-block CherrygroveRivalText_Seen
CherrygroveRivalText_Seen:
	text "... ... ..."

	para "Tu as un #MON"
	line "du LABO."

	para "Et tu es <PLAYER>."
	line "Le CHAMPION de"
	cont "KANTO."

	para "Celui qui a battu"
	line "mon père."

	para "Un champion avec"
	line "un #MON de"
	cont "débutant... Hmm."

	para "Je vais te montrer"
	line "le bon #MON"
	cont "que j'ai moi!"
	done


; (Crystal's labels: _YouLost is what Silver says when the player won, _YouWon when the player lost)

;! replace-block CherrygroveRivalText_YouLost
CherrygroveRivalText_YouLost:
	text "... ... ..."

	para "Mon nom est ???."

	para "Mon père a perdu"
	line "contre toi..."
	cont "Moi, je te"
	cont "dépasserai."

	para "Je serai le plus"
	line "grand dresseur de"
	cont "#MON du"
	cont "monde."
	done

;! replace-block CherrygroveRivalText_YouWon
CherrygroveRivalText_YouWon:
	text "... ... ..."

	para "Mon nom est ???."

	para "Mon père a perdu"
	line "contre toi. Pas"
	cont "moi."

	para "Je serai le plus"
	line "grand dresseur de"
	cont "#MON du"
	cont "monde."
	done
