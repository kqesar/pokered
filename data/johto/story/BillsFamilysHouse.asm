; Lot 14b (docs/johto-story.md): Bill's younger sister. Crystal's script gives out BILL's phone number; the phone is parked (docs/script-vm.md),
; and pokecrystal-mobile-fra has no French for her four texts: she says her one useful line, in French. Bill and his mother are untouched.
; Applied by tools/gx/crystal_import/r1_story.py on the generated data/maps/johto/r1/BillsFamilysHouse.asm.

;! replace-block BillsYoungerSisterScript
BillsYoungerSisterScript:
	jumptextfaceplayer BillsYoungerSisterStorageSystemText

;! replace-block BillsYoungerSisterUsefulNumberText
BillsYoungerSisterUsefulNumberText:
	text "Tu es dresseur?"

	para "J'ai un numéro"
	line "de téléphone qui"
	cont "peut t'aider."
	done

;! replace-block BillsYoungerSisterStorageSystemText
BillsYoungerSisterStorageSystemText:
	text "C'est mon grand"
	line "frère LEO qui a"
	cont "créé le système"
	cont "de stockage des"
	cont "#MON sur PC."
	done

;! replace-block BillsYoungerSisterRefusedNumberText
BillsYoungerSisterRefusedNumberText:
	text "Mon frère a créé"
	line "le système de"
	cont "stockage des"
	cont "#MON sur PC."

	para "Je voulais te"
	line "donner le numéro"
	cont "de LEO..."
	done

;! replace-block BillsYoungerSisterPhoneFullText
BillsYoungerSisterPhoneFullText:
	text "Tu ne peux plus"
	line "enregistrer de"
	cont "numéros."
	done
