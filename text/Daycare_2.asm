_DaycareGentlemanAllRightThenText::
	text "Parfait!"
	line "@"
	text_end

_DaycareGentlemanComeAgainText::
	text "A plus tard."
	done

_DaycareGentlemanNoRoomForMonText::
	text "Tu n'as plus de"
	line "place pour ce"
	cont "#MON!"
	done

_DaycareGentlemanOnlyHaveOneMonText::
	text "Tu n'as qu'un"
	line "#MON sur toi."
	done

_DaycareGentlemanCantAcceptMonWithHMText::
	text "Je ne peux pas"
	line "m'occuper d'un"
	cont "#MON qui a"
	cont "appris une CS."
	done

_DaycareGentlemanHeresYourMonText::
	text "Merci! Voilà ton"
	line "p'tit #MON!"
	prompt

_DaycareGentlemanNotEnoughMoneyText::
	text "Hé! Tu n'as pas"
	line "assez d'argent!"
	done

; The old woman (second slot, docs/breeding.md): same situations as the gentleman's texts.
_DaycareGrannyIntroText::
	text "Bonjour!"
	line "Moi aussi, je"
	cont "garde des"
	cont "#MON. Veux-tu"
	cont "m'en confier un?"
	done

_DaycareGrannyWhichMonText::
	text "Lequel veux-tu me"
	line "confier?"
	prompt

_DaycareGrannyWillLookAfterMonText::
	text "Entendu, je veille"
	line "sur @"
	text_ram wNameBuffer
	text "."
	prompt

_DaycareGrannyComeSeeMeInAWhileText::
	text "Reviens me voir"
	line "tout à l'heure."
	done

_DaycareGrannyMonHasGrownText::
	text "Oh, ton @"
	text_ram wNameBuffer
	text_start
	line "a bien grandi!"

	para "Son niveau a"
	line "augmenté de @"
	text_decimal wDayCareNumLevelsGrown, 1, 3
	text "!"
	prompt

_DaycareGrannyOweMoneyText::
	text "Cela fera @"
	text_bcd wDayCareTotalCost, 2 | LEADING_ZEROES | LEFT_ALIGN
	text "¥"
	line "pour reprendre"
	cont "ton #MON."
	done

_DaycareGrannyGotMonBackText::
	text "<PLAYER> récupère"
	line "@"
	text_ram wDayCareMonName
	text "!"
	done

_DaycareGrannyMonNeedsMoreTimeText::
	text "Déjà de retour?"
	line "Ton @"
	text_ram wNameBuffer
	text_start
	cont "n'a pas fini de"
	cont "s'amuser."
	prompt

_DaycareGrannyAllRightThenText::
	text "Très bien!"
	line "@"
	text_end

_DaycareGrannyComeAgainText::
	text "A la prochaine!"
	done

_DaycareGrannyNoRoomForMonText::
	text "Ton équipe est"
	line "déjà pleine!"
	done

_DaycareGrannyOnlyHaveOneMonText::
	text "Mais tu n'as qu'un"
	line "#MON avec toi!"
	done

_DaycareGrannyCantAcceptMonWithHMText::
	text "Je ne garde pas de"
	line "#MON qui sait"
	cont "utiliser une CS."
	done

_DaycareGrannyHeresYourMonText::
	text "Tiens, le voilà,"
	line "ton p'tit #MON!"
	prompt

_DaycareGrannyNotEnoughMoneyText::
	text "Tu n'as pas assez"
	line "d'argent!"
	done

_DaycareGrannyEggWaitingText::
	text "Oh, attends! Le"
	line "vieil homme a un"
	cont "OEUF pour toi,"
	cont "dehors. Va le"
	cont "prendre d'abord."
	done
