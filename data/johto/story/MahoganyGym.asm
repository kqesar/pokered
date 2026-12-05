; Lot 16b (docs/johto-postgame.md): Yellow beside Pryce (FREDO) after the Johto League, the manga's end of the Johto arc. The roadmap: "Acajou, près de
; Frédo (l'Homme Masqué du manga) après la Ligue de Johto ; elle choisit de le suivre ; combat final (équipe évoluée, ~70)".
;
; She stands at Pryce's side from the moment the Johto League is won (EVENT_JOHTO_BEAT_ELITE_FOUR: an OBJECTS callback shows or hides her at every
; load, so no initial event is needed and a save made before is fine). The first talk is the scene: the secret if the player never heard it
; (EVENT_YELLOW_REVEALED, Kanto's flag), what she and the old man decided, then her last fight, the manga team evolved (class YELLOW, party 2 of
; the debug ROM: data/trainers/parties.asm) at level ~70. A won fight sets EVENT_L16A_YELLOW_FINAL_DONE (Lot 16a's: the invitation rumours of
; Kanto stop). A lost fight is not a blackout (BATTLETYPE_CANLOSE): she heals the team and waits.
; Her sprite is the feathered one (gfx/sprites/yellow_feathers.png, tools/gx/gen_yellow_feathers.py): the manga's Lugia and Ho-Oh feathers.

;! after-last johto_object_event
	johto_object_event  6,  3, SPRITE_R1_YELLOW_FEATHERS, SPRITEMOVEDATA_STANDING_LEFT, 0, 0, -1, -1, PAL_NPC_GREEN, OBJECTTYPE_SCRIPT, 0, MahoganyGymYellowScript, EVENT_L16B_MAHOGANY_YELLOW_HIDDEN

;! after-last const MAHOGANYGYM_
	const MAHOGANYGYM_YELLOW

;! replace def_callbacks
	def_callbacks
	callback MAPCALLBACK_OBJECTS, MahoganyGymYellowCallback

;! append
MahoganyGymYellowCallback:
	checkevent EVENT_JOHTO_BEAT_ELITE_FOUR
	iffalse .Gone
	appear MAHOGANYGYM_YELLOW
	endcallback

.Gone:
	disappear MAHOGANYGYM_YELLOW
	endcallback


MahoganyGymYellowScript:
	faceplayer
	checkevent EVENT_L16A_YELLOW_FINAL_DONE
	iftrue .Done
	checkevent EVENT_YELLOW_REVEALED
	iftrue .Told
	opentext
	writetext MahoganyGymYellowSecretText
	waitbutton
	closetext
	setevent EVENT_YELLOW_REVEALED
.Told:
	opentext
	writetext MahoganyGymYellowSceneText
	waitbutton
	closetext
.Ask:
	opentext
	writetext MahoganyGymYellowAskText
	yesorno
	iffalse .NotYet
	closetext
	winlosstext MahoganyGymYellowBeatenText, MahoganyGymYellowLostText
	setlasttalked MAHOGANYGYM_YELLOW
	loadtrainer YELLOW, 2
	loadvar VAR_BATTLETYPE, BATTLETYPE_CANLOSE
	startbattle
	reloadmapafterbattle
	iftrue .Lost
	setevent EVENT_L16A_YELLOW_FINAL_DONE
	opentext
	writetext MahoganyGymYellowAfterWonText
	waitbutton
	closetext
	end

.Lost:
	special SPECIAL_FADE_OUT_TO_WHITE
	special SPECIAL_HEAL_PARTY
	special SPECIAL_FADE_IN_FROM_WHITE
	opentext
	writetext MahoganyGymYellowAfterLostText
	waitbutton
	closetext
	end

.NotYet:
	writetext MahoganyGymYellowNotYetText
	waitbutton
	closetext
	end

.Done:
	opentext
	writetext MahoganyGymYellowDoneText
	waitbutton
	closetext
	end


MahoganyGymYellowSecretText:
	text "Avant tout, une"
	line "vérité: je suis"
	cont "une fille."

	para "Je m'appelle JAUNE."
	line "Mon chapeau cache"
	cont "mes cheveux, et"
	cont "mon secret."
	done

MahoganyGymYellowSceneText:
	text "Tu as vaincu la"
	line "LIGUE de JOHTO."
	cont "CHUCHU l'a senti"
	cont "avant moi."

	para "Je suis venue ici"
	line "pour M. FREDO."
	cont "Il porta jadis un"
	cont "masque de glace."

	para "FREDO: ..."
	line "Un vieil homme"
	cont "n'a plus besoin de"
	cont "masque."

	para "Elle refuse que"
	line "je parte seul."

	para "JAUNE: Je le"
	line "suivrai où qu'il"
	cont "aille."

	para "Mais d'abord, un"
	line "dernier combat,"
	cont "toi et moi."

	para "Mes #MON ont"
	line "évolué depuis la"
	cont "FORET de JADE!"
	done

MahoganyGymYellowAskText:
	text "Prêt? Tu peux"
	line "te préparer."
	done

MahoganyGymYellowNotYetText:
	text "Prends ton temps."
	line "Je reste là."
	done

MahoganyGymYellowBeatenText:
	text "Quel combat!"
	line "CHUCHU est ravie."
	done

MahoganyGymYellowLostText:
	text "Oh... Ils sont"
	line "épuisés."
	done

MahoganyGymYellowAfterWonText:
	text "JAUNE: Merci,"
	line "<PLAYER>."

	para "Je peux le suivre"
	line "sans regret."

	para "FREDO: Va. Prends"
	line "soin de tes"
	cont "#MON."
	done

MahoganyGymYellowAfterLostText:
	text "Voilà, tes #MON"
	line "sont soignés."

	para "Reviens quand tu"
	line "veux."
	done

MahoganyGymYellowDoneText:
	text "JAUNE: Les plumes"
	line "de LUGIA et de"
	cont "HO-OH veillent"
	cont "sur nous."

	para "FREDO: ...Bonne"
	line "route, <PLAYER>."
	done
