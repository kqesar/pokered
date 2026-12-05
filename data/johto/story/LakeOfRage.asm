; Lot 15c: Lake of Rage for a champion of Kanto (docs/johto-story-c.md).
; - the Red Scale and Wesley's Black Belt are real items since Lot 15d (docs/johto-items.md): Crystal's gifts run unchanged; his gift line is re-wrapped
;   so that the item's name (CEINT.NOIRE, one word in the item table) is not split at its dot (b54_names_consistency);
; - PETER (Crystal's Lance) has already met the player: the Kanto League's fourth member lost to him. His intro says so.

;! replace-block WesleyGaveGiftText
WesleyGaveGiftText:
	text "HOMER: La"
	line "CEINT.NOIRE"
	cont "renforce le pou-"
	cont "voir des capaci-"
	cont "tés de COMBAT."
	done

;! replace-block LakeOfRageLanceIntroText
LakeOfRageLanceIntroText:
	text "Tiens... <PLAYER>!"

	para "Le CHAMPION de"
	line "KANTO, ici?"

	para "Je suis PETER."
	line "Tu m'as battu à"
	cont "la LIGUE, tu t'en"
	cont "souviens?"

	para "J'enquête sur ce"
	line "LAC: des"
	cont "MAGICARPE forcés"
	cont "d'évoluer, un"
	cont "signal radio venu"
	cont "d'ACAJOU..."

	para "Je t'ai vu com-"
	line "battre, <PLAYER>."
	cont "Je ne trouverai"
	cont "pas meilleur"
	cont "allié."

	para "Ca te dirait de"
	line "me donner un coup"
	cont "de main?"
	done
