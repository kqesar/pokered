; Lot 14b (docs/johto-story.md): Yellow in the Burned Tower, when the three beasts have fled (roadmap: "elle comprend ce qu'ils ressentent").
; Applied by tools/gx/crystal_import/r1_story.py on the generated data/maps/johto/r1/BurnedTowerB1F.asm.
;
; She is the object after Eusine (index 9), hidden by an OBJECTS callback at every load and shown only by this scene. No battle.

;! after-last johto_object_event
	johto_object_event 10,  9, SPRITE_R1_YELLOW, SPRITEMOVEDATA_STANDING_UP, 0, 0, -1, -1, PAL_NPC_GREEN, OBJECTTYPE_SCRIPT, 0, 0, EVENT_BURNED_TOWER_B1F_YELLOW

;! after-last const BURNEDTOWERB1F_
	const BURNEDTOWERB1F_YELLOW

;! after def_callbacks
	callback MAPCALLBACK_OBJECTS, BurnedTowerB1FYellowCallback

; the beasts are gone: Yellow arrives by the stairs, before Eusine shows himself
;! after special SPECIAL_RESTART_MAP_MUSIC
	scall BurnedTowerB1FYellowScene

;! append
BurnedTowerB1FYellowCallback:
	disappear BURNEDTOWERB1F_YELLOW
	endcallback


BurnedTowerB1FYellowScene:
	pause 20
	playsound SFX_ENTER_DOOR
	appear BURNEDTOWERB1F_YELLOW
	applymovement BURNEDTOWERB1F_YELLOW, BurnedTowerB1FYellowArrivesMovement
	opentext
	writetext BurnedTowerB1FYellowFeelText
	waitbutton
	cry PIKACHU
	writetext BurnedTowerB1FYellowChuchuText
	waitbutton
	writetext BurnedTowerB1FYellowBeastsText
	waitbutton
	closetext
	applymovement BURNEDTOWERB1F_YELLOW, BurnedTowerB1FYellowLeavesMovement
	playsound SFX_EXIT_BUILDING
	disappear BURNEDTOWERB1F_YELLOW
	waitsfx
	setevent EVENT_BURNED_TOWER_YELLOW_SEEN
	end


BurnedTowerB1FYellowArrivesMovement:
	step UP
	step UP
	step_end


BurnedTowerB1FYellowLeavesMovement:
	step DOWN
	step DOWN
	step_end


BurnedTowerB1FYellowFeelText:
	text "Ils sont partis..."
	line "Tu les as sentis,"
	cont "toi aussi?"

	para "Ils ne sont pas"
	line "méchants. Ils ont"
	cont "juste peur."

	para "Si longtemps"
	line "enfermés sous les"
	cont "cendres..."
	done


BurnedTowerB1FYellowChuchuText:
	text "CHUCHU tremble"
	line "encore."

	para "Elle a ressenti"
	line "leur colère, et"
	cont "leur solitude."
	done


BurnedTowerB1FYellowBeastsText:
	text "Un jour, l'un"
	line "d'eux se laissera"
	cont "approcher."

	para "Il t'a regardé,"
	line "tout à l'heure."
	cont "Je l'ai senti."

	para "Prends soin de"
	line "toi, <PLAYER>."
	done
