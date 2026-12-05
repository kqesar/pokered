; Lot 14a: the Slowpoke Well is Jessie, James and Meowth's business, not four anonymous grunts' (docs/johto-story-a.md).
; Giovanni has left; they sell the Slowpoke tails to pay for the Team Rocket they now call theirs. They wait in the north-west
; room (the old grunts' four objects become Meowth, Jessie, James and a third tailless Slowpoke); the player steps on
; row 5 and the ambush plays, then the end of Crystal's well (Kurt, the warp to his house, the events) is unchanged.

;! sub \tjohto_object_event 15,  7, SPRITE_R1_ROCKET[^\n]*TrainerGruntM29[^\n]*\n ==> \tjohto_object_event  6,  4, SPRITE_R1_MEOWTH, SPRITEMOVEDATA_STANDING_DOWN, 0, 0, -1, -1, PAL_NPC_BROWN, OBJECTTYPE_SCRIPT, 0, SlowpokeWellB1FTrioScript, EVENT_SLOWPOKE_WELL_ROCKETS\n
;! sub \tjohto_object_event  5,  2, SPRITE_R1_ROCKET[^\n]*TrainerGruntM1,[^\n]*\n ==> \tjohto_object_event  5,  2, SPRITE_R1_JESSIE, SPRITEMOVEDATA_STANDING_DOWN, 0, 0, -1, -1, PAL_NPC_RED, OBJECTTYPE_SCRIPT, 0, SlowpokeWellB1FTrioScript, EVENT_SLOWPOKE_WELL_ROCKETS\n
;! sub \tjohto_object_event  5,  6, SPRITE_R1_ROCKET[^\n]*TrainerGruntM2,[^\n]*\n ==> \tjohto_object_event  7,  3, SPRITE_R1_JAMES, SPRITEMOVEDATA_STANDING_DOWN, 0, 0, -1, -1, PAL_NPC_BLUE, OBJECTTYPE_SCRIPT, 0, SlowpokeWellB1FTrioScript, EVENT_SLOWPOKE_WELL_ROCKETS\n
;! sub \tjohto_object_event 10,  4, SPRITE_R1_ROCKET_GIRL[^\n]*TrainerGruntF1,[^\n]*\n ==> \tjohto_object_event 10,  4, SPRITE_R1_SLOWPOKE, SPRITEMOVEDATA_STILL, 0, 0, -1, -1, PAL_NPC_RED, OBJECTTYPE_SCRIPT, 0, SlowpokeWellB1FTaillessSlowpokeScript, EVENT_SLOWPOKE_WELL_SLOWPOKES\n
;! drop TrainerGruntM29 GruntM29SeenText GruntM29BeatenText GruntM29AfterBattleText TrainerGruntM1 GruntM1SeenText GruntM1BeatenText TrainerGruntM1WhenTalkText TrainerGruntM2 GruntM2SeenText GruntM2BeatenText GruntM2AfterBattleText TrainerGruntF1 GruntF1SeenText GruntF1BeatenText GruntF1AfterBattleText
;! coord-events
	coord_event  4,  5, SCENE_ALWAYS, SlowpokeWellB1FTrioScript
	coord_event  5,  5, SCENE_ALWAYS, SlowpokeWellB1FTrioScript
	coord_event  6,  5, SCENE_ALWAYS, SlowpokeWellB1FTrioScript
	coord_event  7,  5, SCENE_ALWAYS, SlowpokeWellB1FTrioScript
;! append
SlowpokeWellB1FTrioScript:
	turnobject PLAYER, UP
	playmusic MUSIC_MEET_JESSIE_JAMES
	showemote EMOTE_SHOCK, SLOWPOKEWELLB1F_ROCKET2, 15
	opentext
	writetext SlowpokeWellB1FJessieJamesText1
	waitbutton
	closetext
	cry MEOWTH
	opentext
	writetext SlowpokeWellB1FJessieJamesText2
	waitbutton
	closetext
	winlosstext SlowpokeWellB1FJessieJamesBeatenText, 0
	setlasttalked SLOWPOKEWELLB1F_ROCKET2
	loadtrainer JESSIE_JAMES, 5
	startbattle
	reloadmapafterbattle
	opentext
	writetext SlowpokeWellB1FJessieJamesAfterText
	waitbutton
	closetext
	playmusic MUSIC_MEET_JESSIE_JAMES
	opentext
	writetext SlowpokeWellB1FJessieJamesBlastOffText
	waitbutton
	closetext
	special SPECIAL_FADE_OUT_TO_BLACK
	special SPECIAL_RELOAD_SPRITES_NO_PALETTES
	disappear SLOWPOKEWELLB1F_ROCKET1
	disappear SLOWPOKEWELLB1F_ROCKET2
	disappear SLOWPOKEWELLB1F_ROCKET3
	disappear SLOWPOKEWELLB1F_ROCKET_GIRL
	pause 15
	special SPECIAL_FADE_IN_FROM_BLACK
	disappear SLOWPOKEWELLB1F_KURT
	moveobject SLOWPOKEWELLB1F_KURT, 11, 6
	appear SLOWPOKEWELLB1F_KURT
	applymovement SLOWPOKEWELLB1F_KURT, KurtSlowpokeWellVictoryMovementData
	turnobject PLAYER, RIGHT
	opentext
	writetext KurtLeaveSlowpokeWellText
	waitbutton
	closetext
	setevent EVENT_CLEARED_SLOWPOKE_WELL
	variablesprite SPRITE_AZALEA_ROCKET, SPRITE_RIVAL
	setmapscene SCENE_SLOT_AZALEA_TOWN, SCENE_AZALEATOWN_RIVAL_BATTLE
	clearevent EVENT_ILEX_FOREST_APPRENTICE
	clearevent EVENT_ILEX_FOREST_FARFETCHD
	setevent EVENT_CHARCOAL_KILN_FARFETCH_D
	setevent EVENT_CHARCOAL_KILN_APPRENTICE
	setevent EVENT_SLOWPOKE_WELL_SLOWPOKES
	setevent EVENT_SLOWPOKE_WELL_KURT
	clearevent EVENT_AZALEA_TOWN_SLOWPOKES
	clearevent EVENT_KURTS_HOUSE_SLOWPOKE
	clearevent EVENT_KURTS_HOUSE_KURT_1
	special SPECIAL_FADE_OUT_TO_WHITE
	special SPECIAL_HEAL_PARTY
	pause 15
	warp KURTS_HOUSE, -1, 2 ; Crystal: warp KURTS_HOUSE, 3, 3
	end

SlowpokeWellB1FJessieJamesText1:
	text "JESSIE: Tiens,"
	line "tiens... Un"
	cont "visiteur!"

	para "JAMES: Mais c'est"
	line "le CHAMPION de"
	cont "KANTO!"

	para "MIAOUSS: Ca tombe"
	line "mal, ça!"
	done

SlowpokeWellB1FJessieJamesText2:
	text "JESSIE: Depuis le"
	line "départ du BOSS,"
	cont "la TEAM ROCKET,"
	cont "c'est nous!"

	para "JAMES: Les QUEUES"
	line "de RAMOLOSS font"
	cont "notre retour!"

	para "JESSIE: Tu vas"
	line "avoir des"
	cont "ennuis!"

	para "JAMES: Et ça va"
	line "barder!"

	para "MIAOUSS: Miaouss!"
	line "C'est ça!"
	done

SlowpokeWellB1FJessieJamesBeatenText:
	text "Quoi?! On a perdu?"
	line "Encore ce mioche!"
	done

SlowpokeWellB1FJessieJamesAfterText:
	text "JESSIE: Notre"
	line "grande affaire de"
	cont "QUEUES de"
	cont "RAMOLOSS..."

	para "JAMES: ...tombe"
	line "à l'eau."

	para "MIAOUSS: Et on n'a"
	line "même plus de quoi"
	cont "manger!"
	done

SlowpokeWellB1FJessieJamesBlastOffText:
	text "On se retrouvera,"
	line "CHAMPION!"

	para "La TEAM ROCKET..."
	line "A la vitesse de"
	cont "la lumière..."
	done
