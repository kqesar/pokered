; Lot 15c: the Card Key is a story event, not a second Silph card in the bag (the Kanto champion already carries that one and Radio Tower 3F's
; slot would open for it from the first visit): EVENT_RECEIVED_CARD_KEY is Crystal's own flag, set here as before.

;! sub \tverbosegiveitem CARD_KEY\n ==> \tplaysound SFX_ITEM\n\twritetext DirectorGaveCardKeyText\n\twaitsfx\n\tpromptbutton\n
;! append
DirectorGaveCardKeyText:
	text "<PLAYER> obtient"
	line "la CARTE MAGN.!"
	done

