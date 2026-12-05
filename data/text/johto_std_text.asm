; Standard texts of Crystal's std scripts: the official French (pokecrystal-mobile-fra data/text/std_text.asm), the ones the
; std scripts of engine/gx/std_scripts.asm use. Lifted as they are (the buffers wStringBuffer3/4 are the VM's, see gx_script_constants.asm).

NurseMornText:
	text "Bien le bonjour!"
	line "Bienvenue au"
	cont "CENTRE #MON."
	done

NurseDayText:
	text "Salut!"
	line "Bienvenue au"
	cont "CENTRE #MON."
	done

NurseNiteText:
	text "Bonsoir!"
	line "Bienvenue au"
	cont "CENTRE #MON."
	done

NurseAskHealText:
	text "Nous pouvons"
	line "soigner vos"
	cont "#MON."

	para "Voulez-vous les"
	line "soigner?"
	done

NurseTakePokemonText:
	text "OK, puis-je voir"
	line "vos #MON?"
	done

NurseReturnPokemonText:
	text "Merci d'avoir"
	line "attendu."

	para "Vos #MON sont"
	line "en super forme."
	done

NurseGoodbyeText:
	text "Encore merci et"
	line "à bientôt!"
	done


DifficultBookshelfText:
	text "C'est rempli de"
	line "livres compliqués."
	done

PictureBookshelfText:
	text "Une collection de"
	line "livres d'images"
	cont "#MON!"
	done

MagazineBookshelfText:
	text "Revues #MON..."
	line "STYLO #MON,"

	para "CAHIER #MON,"
	line "GRAPH #MON..."
	done

TeamRocketOathText:
	text "SERMENT ROCKET"

	para "Voler les #MON"
	line "pour le pognon!"

	para "Exploiter les"
	line "#MON pour le"
	cont "pognon!"

	para "Les #MON aident"
	line "à la gloire de la"
	cont "TEAM ROCKET!"
	done

IncenseBurnerText:
	text "C'est quoi donc?"

	para "Oh, c'est un"
	line "brûleur d'encens!"
	done

MerchandiseShelfText:
	text "Tout plein de"
	line "trucs #MON!"
	done

LookTownMapText:
	text "C'est la CARTE."
	done

WindowText:
	text "Oh..."
	line "Que c'est beau!"
	done

TVText:
	text "C'est la TV."
	done

TrashCanText:
	text "Il n'y a rien"
	line "là-dedans..."
	done



PokecenterSignText:
	text "Soignez donc vos"
	line "#MON au... "
	cont "CENTRE #MON!!!"
	done

JohtoMartSignText:
	text "Pour tout"
	line "acheter, pour"
	cont "tout trouver:"

	para "BOUTIQUE #MON!"
	done

ReceivedItemText:
	text "<PLAYER> reçoit"
	line "@"
	text_ram wStringBuffer4
	text "."
	done

FruitBearingTreeText:
	text "C'est un arbre à"
	line "fruits."
	done

HeyItsFruitText:
	text "Hé! C'est un(e)"
	line "@"
	text_ram wStringBuffer3
	text "!"
	done

ObtainedFruitText:
	text "Obtenu:"
	line "@"
	text_ram wStringBuffer3
	text "!"
	done

FruitPackIsFullText:
	text "Mais le SAC"
	line "est plein..."
	done

GXNothingHereText:
	text "Il n'y a rien"
	line "ici..."
	done

RadioTowerBroadcastText:
	text "Une radio grésille"
	line "dans l'ARENE..."

	para "...Bzzt! Ici la"
	line "TEAM ROCKET!"

	para "Nous tenons la"
	line "TOUR RADIO de"
	cont "DOUBLONVILLE!"

	para "BOSS GIOVANNI,"
	line "nous vous"
	cont "appelons!"

	para "Revenez diriger"
	line "la TEAM!"
	done
