; Lot 15c (docs/johto-story-c.md): Jessie, James and Meowth hold the foot of the stairs to B2F, in the corridor of the traps and the cameras
; (they claim the gadgets, the anime's way). Giovanni has left, the HQ is theirs and the executives'. They stand in front of the stairs
; (3, 14) from the start; stepping on row 16 under them (x 1-5) or talking to one of them plays the ambush; the fight is the party 6
; of the class JESSIE_JAMES (debug ROM: data/trainers/parties.asm), then the blast-off and the way is free. Objects 8, 9 and 10.

;! after-last johto_object_event
	johto_object_event  2, 15, SPRITE_R1_JESSIE, SPRITEMOVEDATA_STANDING_DOWN, 0, 0, -1, -1, PAL_NPC_RED, OBJECTTYPE_SCRIPT, 0, TeamRocketBaseB1FTrioScript, EVENT_TEAM_ROCKET_BASE_B1F_JESSIE_JAMES
	johto_object_event  4, 15, SPRITE_R1_JAMES, SPRITEMOVEDATA_STANDING_DOWN, 0, 0, -1, -1, PAL_NPC_BLUE, OBJECTTYPE_SCRIPT, 0, TeamRocketBaseB1FTrioScript, EVENT_TEAM_ROCKET_BASE_B1F_JESSIE_JAMES
	johto_object_event  3, 15, SPRITE_R1_MEOWTH, SPRITEMOVEDATA_STANDING_DOWN, 0, 0, -1, -1, PAL_NPC_BROWN, OBJECTTYPE_SCRIPT, 0, TeamRocketBaseB1FTrioScript, EVENT_TEAM_ROCKET_BASE_B1F_JESSIE_JAMES

;! after-last const TEAMROCKETBASEB1F_
	const TEAMROCKETBASEB1F_JESSIE
	const TEAMROCKETBASEB1F_JAMES
	const TEAMROCKETBASEB1F_MEOWTH

;! coord-events
	coord_event  1, 16, SCENE_ALWAYS, TeamRocketBaseB1FTrioScript
	coord_event  2, 16, SCENE_ALWAYS, TeamRocketBaseB1FTrioScript
	coord_event  3, 16, SCENE_ALWAYS, TeamRocketBaseB1FTrioScript
	coord_event  4, 16, SCENE_ALWAYS, TeamRocketBaseB1FTrioScript
	coord_event  5, 16, SCENE_ALWAYS, TeamRocketBaseB1FTrioScript

;! append
TeamRocketBaseB1FTrioScript:
	checkevent EVENT_TEAM_ROCKET_BASE_B1F_JESSIE_JAMES
	iftrue .Done
	turnobject PLAYER, UP
	playmusic MUSIC_MEET_JESSIE_JAMES
	showemote EMOTE_SHOCK, TEAMROCKETBASEB1F_JESSIE, 15
	opentext
	writetext TeamRocketBaseB1FJessieJamesText1
	waitbutton
	closetext
	cry MEOWTH
	opentext
	writetext TeamRocketBaseB1FJessieJamesText2
	waitbutton
	closetext
	winlosstext TeamRocketBaseB1FJessieJamesBeatenText, 0
	setlasttalked TEAMROCKETBASEB1F_JESSIE
	loadtrainer JESSIE_JAMES, 6
	startbattle
	reloadmapafterbattle
	opentext
	writetext TeamRocketBaseB1FJessieJamesAfterText
	waitbutton
	closetext
	playmusic MUSIC_MEET_JESSIE_JAMES
	opentext
	writetext TeamRocketBaseB1FJessieJamesBlastOffText
	waitbutton
	closetext
	special SPECIAL_FADE_OUT_TO_BLACK
	special SPECIAL_RELOAD_SPRITES_NO_PALETTES
	disappear TEAMROCKETBASEB1F_JESSIE
	disappear TEAMROCKETBASEB1F_JAMES
	disappear TEAMROCKETBASEB1F_MEOWTH
	pause 15
	special SPECIAL_FADE_IN_FROM_BLACK
	setevent EVENT_TEAM_ROCKET_BASE_B1F_JESSIE_JAMES
	special SPECIAL_PLAY_MAP_MUSIC
.Done:
	end


TeamRocketBaseB1FJessieJamesText1:
	text "JESSIE: Eh bien,"
	line "eh bien... Qui"
	cont "voilà?"

	para "JAMES: Le CHAMPION"
	line "de KANTO! Chez"
	cont "nous!"

	para "MIAOUSS: Pas de"
	line "panique, il est"
	cont "tout seul!"
	done

TeamRocketBaseB1FJessieJamesText2:
	text "JESSIE: Les"
	line "caméras, les"
	cont "pièges, le"
	cont "couloir qui"
	cont "explose..."

	para "JAMES: Tout ça,"
	line "c'est du travail"
	cont "de pros! Et les"
	cont "pièges ont coûté"
	cont "une fortune!"

	para "MIAOUSS: Et qui"
	line "est tombé dedans?"
	cont "Nous, pardi!"

	para "JESSIE: Silence,"
	line "MIAOUSS! Au nom"
	cont "de la TEAM"
	cont "ROCKET, on ne"
	cont "passe pas!"

	para "JAMES: Pour"
	line "protéger le monde"
	cont "du chaos..."

	para "JESSIE: ...ou"
	line "plutôt notre QG!"
	done

TeamRocketBaseB1FJessieJamesBeatenText:
	text "Quoi?! Même avec"
	line "nos pièges?"

	para "On avait tout"
	line "prévu, sauf toi!"
	done

TeamRocketBaseB1FJessieJamesAfterText:
	text "JESSIE: Tant pis."
	line "Le BOSS parti, ce"
	cont "QG est notre"
	cont "seule chance..."

	para "JAMES: ...et les"
	line "EXECUTIFS, en"
	cont "bas, nous"
	cont "attendent de pied"
	cont "ferme."

	para "MIAOUSS: Mais pas"
	line "pour nous aider!"
	done

TeamRocketBaseB1FJessieJamesBlastOffText:
	text "On se retrouvera,"
	line "CHAMPION!"

	para "Voilà qu'on"
	line "reprend la fuite"
	cont "à la vitesse de"
	cont "la lumière..."
	done


; Lot 16a (docs/johto-league.md): the pair's second lair, the HQ they once held. Once they have settled in Kanto (EVENT_L16A_PAIR_SETTLED, after the Johto
; League) and the HQ is cleared they are back in the room west of the corridor (objects 10-12, off the way to the stairs), fight again once
; per League won (EVENT_L16A_MAHOGANY_LAIR_BEATEN, reset by the Hall of Fame script of Kanto): party 10 of the class JESSIE_JAMES, the Gyarados
; of James's Magikarp for the Lickitung. A defeat is the ordinary blackout.
;! after-last johto_object_event
	johto_object_event  4,  7, SPRITE_R1_JESSIE, SPRITEMOVEDATA_STANDING_RIGHT, 0, 0, -1, -1, PAL_NPC_RED, OBJECTTYPE_SCRIPT, 0, TeamRocketBaseB1FLairScript, EVENT_L16A_MAHOGANY_TRIO
	johto_object_event  4,  8, SPRITE_R1_JAMES, SPRITEMOVEDATA_STANDING_RIGHT, 0, 0, -1, -1, PAL_NPC_BLUE, OBJECTTYPE_SCRIPT, 0, TeamRocketBaseB1FLairScript, EVENT_L16A_MAHOGANY_TRIO
	johto_object_event  3,  8, SPRITE_R1_MEOWTH, SPRITEMOVEDATA_STANDING_RIGHT, 0, 0, -1, -1, PAL_NPC_BROWN, OBJECTTYPE_SCRIPT, 0, TeamRocketBaseB1FLairScript, EVENT_L16A_MAHOGANY_TRIO

;! after-last const TEAMROCKETBASEB1F_
	const TEAMROCKETBASEB1F_LAIR_JESSIE
	const TEAMROCKETBASEB1F_LAIR_JAMES
	const TEAMROCKETBASEB1F_LAIR_MEOWTH

;! after TeamRocketBaseB1FHideSecurityGruntCallback:
	checkevent EVENT_L16A_PAIR_SETTLED
	iffalse .L16aLairEmpty
	checkevent EVENT_CLEARED_ROCKET_HIDEOUT
	iffalse .L16aLairEmpty
	appear TEAMROCKETBASEB1F_LAIR_JESSIE
	appear TEAMROCKETBASEB1F_LAIR_JAMES
	appear TEAMROCKETBASEB1F_LAIR_MEOWTH
	sjump .L16aLairDone
.L16aLairEmpty:
	disappear TEAMROCKETBASEB1F_LAIR_JESSIE
	disappear TEAMROCKETBASEB1F_LAIR_JAMES
	disappear TEAMROCKETBASEB1F_LAIR_MEOWTH
.L16aLairDone:

;! append
TeamRocketBaseB1FLairScript:
	checkevent EVENT_L16A_MAHOGANY_LAIR_BEATEN
	iftrue .Beaten
	playmusic MUSIC_MEET_JESSIE_JAMES
	opentext
	writetext TeamRocketBaseB1FLairText
	waitbutton
	closetext
	winlosstext TeamRocketBaseB1FLairBeatenText, 0
	setlasttalked TEAMROCKETBASEB1F_LAIR_JESSIE
	loadtrainer JESSIE_JAMES, 10
	startbattle
	reloadmapafterbattle
	setevent EVENT_L16A_MAHOGANY_LAIR_BEATEN
	special SPECIAL_PLAY_MAP_MUSIC
	opentext
	writetext TeamRocketBaseB1FLairAfterText
	waitbutton
	closetext
	end

.Beaten:
	opentext
	writetext TeamRocketBaseB1FLairAfterText
	waitbutton
	closetext
	end


TeamRocketBaseB1FLairText:
	text "JESSIE: Ca alors!"
	line "Le CHAMPION dans"
	cont "nos ruines!"

	para "JAMES: Le vieux QG"
	line "d'ACAJOU reste"
	cont "notre second"
	cont "repaire."

	para "MIAOUSS: Un seul"
	line "meuble a survécu:"
	cont "un coffre vide!"

	para "JESSIE: Allez,"
	line "un combat pour"
	cont "la forme!"
	done

TeamRocketBaseB1FLairBeatenText:
	text "Aïe! Toujours"
	line "aussi redoutable!"
	done

TeamRocketBaseB1FLairAfterText:
	text "JESSIE: Reviens"
	line "quand tu auras"
	cont "gagné une LIGUE."

	para "JAMES: Nous serons"
	line "là, ici ou à"
	cont "JADIELLE!"

	para "MIAOUSS: Apporte"
	line "des croquettes!"
	done
