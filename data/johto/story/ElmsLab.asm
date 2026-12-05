; Lot 14a: Elm's lab for a champion who comes from Kanto (docs/johto-story-a.md). Crystal's script is kept; what changes:
; the greeting (Chen sent word), no phone number, and the Mystery Egg is a story event, not an item (the item list is Lot 14's).

;! replace-block ElmText_Intro
ElmText_Intro:
	text "ORME: <PLAYER>!"
	line "Te voilà!"

	para "Le PROF.CHEN m'a"
	line "écrit que le"
	cont "CHAMPION de KANTO"
	cont "viendrait ici!"

	para "Justement, j'ai un"
	line "service à te"
	cont "demander."

	para "Je fais de"
	line "nouvelles"
	cont "recherches sur"

	para "les #MON et il"
	line "y a certains élé-"

	para "ments qui me"
	line "manquent."

	para "Vois-tu..."

	para "J'écris un article"
	line "pour une grande"
	cont "conférence."

	para "Mais certains"
	line "points restent"
	cont "mystérieux."

	para "Donc!"

	para "J'aimerais que tu"
	line "entraînes un de"

	para "mes nouveaux"
	line "#MON."
	done

;! replace-block ElmDirectionsText1
ElmDirectionsText1:
	text "M.#MON vit"
	line "après VILLE"

	para "GRIOTTE, la"
	line "ville voisine."

	para "C'est tout droit."
	line "Tu ne peux pas te"
	cont "perdre."

	para "Les dresseurs de"
	line "JOHTO ne sont pas"
	cont "ceux de KANTO:"
	cont "reste prudent."
	done

;! replace-block ElmDirectionsScript
ElmDirectionsScript:
	turnobject PLAYER, UP
	opentext
	writetext ElmDirectionsText1
	waitbutton
	closetext
	turnobject ELMSLAB_ELM, LEFT
	opentext
	writetext ElmDirectionsText2
	waitbutton
	closetext
	turnobject ELMSLAB_ELM, DOWN
	opentext
	writetext ElmDirectionsText3
	waitbutton
	closetext
	setevent EVENT_GOT_A_POKEMON_FROM_ELM
	setevent EVENT_RIVAL_CHERRYGROVE_CITY
	setscene SCENE_ELMSLAB_AIDE_GIVES_POTION
	setmapscene SCENE_SLOT_NEW_BARK_TOWN, SCENE_NEWBARKTOWN_NOOP
	end

;! replace-block ElmAfterTheftScript
ElmAfterTheftScript:
	writetext ElmAfterTheftText1
	checkevent EVENT_GOT_MYSTERY_EGG_FROM_MR_POKEMON
	iffalse ElmAfterTheftDoneScript
	promptbutton
	writetext ElmAfterTheftText2
	waitbutton
	scall ElmJumpBackScript1
	writetext ElmAfterTheftText3
	waitbutton
	scall ElmJumpBackScript2
	writetext ElmAfterTheftText4
	promptbutton
	writetext ElmAfterTheftText5
	promptbutton
	setevent EVENT_GAVE_MYSTERY_EGG_TO_ELM
	clearevent EVENT_ROUTE_30_YOUNGSTER_JOEY
	setevent EVENT_ROUTE_30_BATTLE
	writetext ElmAfterTheftText6
	waitbutton
	closetext
	setscene SCENE_ELMSLAB_AIDE_GIVES_POKE_BALLS
	end

;! replace-block ElmAfterTheftText5
ElmAfterTheftText5:
	text "ORME: Alors c'est"
	line "toi, le CHAMPION"
	cont "de KANTO..."

	para "Le PROF.CHEN a"
	line "l'oeil pour trou-"
	cont "ver les bons"
	cont "dresseurs."

	para "<PLAYER>..."
	line "Tu as les épaules"

	para "pour devenir aussi"
	line "MAITRE à JOHTO."

	para "Tu t'entends bien"
	line "avec les #MON."

	para "Pourquoi ne pas te"
	line "lancer à la con-"
	cont "quête des ARENES"
	cont "de JOHTO?"

	para "La plus proche est"
	line "celle de MAUVILLE."
	done

;! replace-block ElmAfterTheftText6
ElmAfterTheftText6:
	text "...<PLAYER>."
	line "La route vers la"

	para "victoire est"
	line "longue, même pour"
	cont "un CHAMPION."

	para "Attention à ce"
	line "garçon aux che-"
	cont "veux rouges..."
	done
