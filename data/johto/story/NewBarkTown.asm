; Kanto side of the way here (docs/johto-chen-letter.md): the two events of scripts/PalletTown.asm, OaksLab.asm and Route22Gate.asm are named here so that the allocator gives them bits from the top: EVENT_MOM_JADIELLE_NEWS, EVENT_GOT_CHEN_LETTER.
; Lot 14a: New Bark Town for a champion who arrives from Kanto, over the sea from Route 27 (docs/johto-story-a.md).
; No mother and no home intro: the player's house is empty (its events start set, r1_story.STORY_INITIAL_EVENTS), the teacher
; greets the champion on the east shore, and the one who stops the player at the west edge sends him to the lab first.

;! coord-events
	coord_event 17,  6, SCENE_NEWBARKTOWN_TEACHER_STOPS_YOU, NewBarkTown_ArrivalScene
	coord_event 17,  7, SCENE_NEWBARKTOWN_TEACHER_STOPS_YOU, NewBarkTown_ArrivalScene
	coord_event 17,  8, SCENE_NEWBARKTOWN_TEACHER_STOPS_YOU, NewBarkTown_ArrivalScene
	coord_event 17,  9, SCENE_NEWBARKTOWN_TEACHER_STOPS_YOU, NewBarkTown_ArrivalScene
;! append
NewBarkTown_ArrivalScene:
	checkevent EVENT_NEW_BARK_ARRIVAL_GREETED
	iftrue .Done
	setevent EVENT_NEW_BARK_ARRIVAL_GREETED
	setmapscene SCENE_SLOT_PLAYERS_HOUSE_1F, SCENE_PLAYERSHOUSE1F_NOOP
	playmusic MUSIC_MOM
	turnobject PLAYER, LEFT
	showemote EMOTE_SHOCK, NEWBARKTOWN_TEACHER, 15
	turnobject NEWBARKTOWN_TEACHER, RIGHT
	opentext
	writetext NewBarkTownArrivalText1
	waitbutton
	closetext
	applymovement NEWBARKTOWN_TEACHER, NewBarkTown_ArrivalTeacherComesMovement
	turnobject NEWBARKTOWN_TEACHER, RIGHT
	opentext
	writetext NewBarkTownArrivalText2
	waitbutton
	closetext
	applymovement NEWBARKTOWN_TEACHER, NewBarkTown_ArrivalTeacherLeavesMovement
	turnobject NEWBARKTOWN_TEACHER, DOWN
	special SPECIAL_RESTART_MAP_MUSIC
.Done:
	end

NewBarkTown_ArrivalTeacherComesMovement:
	step UP
	step RIGHT
	step RIGHT
	step RIGHT
	step RIGHT
	step RIGHT
	step RIGHT
	step RIGHT
	step RIGHT
	step RIGHT
	step_end

NewBarkTown_ArrivalTeacherLeavesMovement:
	step LEFT
	step LEFT
	step LEFT
	step LEFT
	step LEFT
	step LEFT
	step LEFT
	step LEFT
	step LEFT
	step DOWN
	step_end

NewBarkTownArrivalText1:
	text "Hé! Toi, là-bas!"
	line "Attends!"
	done

NewBarkTownArrivalText2:
	text "Tu arrives de"
	line "KANTO par la mer?"

	para "Tu dois être"
	line "<PLAYER>, le"
	cont "CHAMPION de la"
	cont "LIGUE!"

	para "Le PROF.CHEN a"
	line "prévenu le PROF."
	cont "ORME de ta venue."

	para "Son LABO est au"
	line "nord de la place."
	cont "Va le voir, il"
	cont "t'attend!"
	done

;! replace-block Text_GearIsImpressive
Text_GearIsImpressive:
	text "Tu es <PLAYER>,"
	line "le CHAMPION de"
	cont "KANTO, non?"

	para "Le PROF.ORME"
	line "t'attend à son"
	cont "LABO, au nord de"
	cont "la place."
	done

;! replace-block Text_WhatDoYouThinkYoureDoing
Text_WhatDoYouThinkYoureDoing:
	text "Où vas-tu comme"
	line "ça, <PLAYER>?"
	done

;! replace-block Text_ItsDangerousToGoAlone
Text_ItsDangerousToGoAlone:
	text "Le PROF.ORME"
	line "t'attend à son"
	cont "LABO!"

	para "Va le voir avant"
	line "de repartir."
	done

;! replace-block Text_TellMomIfLeaving
Text_TellMomIfLeaving:
	text "Salut <PLAYER>!"
	line "Tu pars déjà?"

	para "Bonne route à"
	line "JOHTO, champion!"
	done

;! replace-block Text_CallMomOnGear
Text_CallMomOnGear:
	text "JOHTO est grand,"
	line "<PLAYER>."

	para "Passe par VILLE"
	line "GRIOTTE: tout"
	cont "le monde y"
	cont "commence."
	done

;! replace-block NewBarkTownRivalText2
NewBarkTownRivalText2:
	text "...Tu es <PLAYER>?"

	para "Le CHAMPION qui a"
	line "battu mon père."

	para "...Pousse-toi."
	done

;! replace-block NewBarkTownPlayersHouseSignText
NewBarkTownPlayersHouseSignText:
	text "MAISON A LOUER"
	done
