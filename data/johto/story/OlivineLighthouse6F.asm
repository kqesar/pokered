; Lot 14b (docs/johto-story.md): Yellow at the top of the Olivine Lighthouse (roadmap: "elle apaise Pharamp et demande d'apporter le médicament").
; Applied by tools/gx/crystal_import/r1_story.py on the generated data/maps/johto/r1/OlivineLighthouse6F.asm.
;
; She stands next to Amphy (the Ampharos) from the first visit, calming him with CHUCHU, until Jasmine's cure: she says goodbye in the
; middle of Jasmine's thanks and leaves. She is object 4. No battle.

;! after-last johto_object_event
	johto_object_event 10,  8, SPRITE_R1_YELLOW, SPRITEMOVEDATA_STANDING_LEFT, 0, 0, -1, -1, PAL_NPC_GREEN, OBJECTTYPE_SCRIPT, 0, OlivineLighthouse6FYellowScript, EVENT_OLIVINE_LIGHTHOUSE_6F_YELLOW

;! after-last const OLIVINELIGHTHOUSE6F_
	const OLIVINELIGHTHOUSE6F_YELLOW

;! after def_callbacks
	callback MAPCALLBACK_OBJECTS, OlivineLighthouse6FYellowCallback

; Jasmine has thanked the player: Yellow says goodbye before Jasmine walks away
;! before setevent EVENT_JASMINE_RETURNED_TO_GYM
	scall OlivineLighthouse6FYellowGoodbye

;! append
OlivineLighthouse6FYellowCallback:
	checkevent EVENT_JASMINE_RETURNED_TO_GYM
	iffalse .Stays
	disappear OLIVINELIGHTHOUSE6F_YELLOW
.Stays:
	endcallback


OlivineLighthouse6FYellowScript:
	faceplayer
	opentext
	checkitem SECRETPOTION
	iftrue .HaveMedicine
	checkevent EVENT_OLIVINE_LIGHTHOUSE_YELLOW_MET
	iftrue .Again
	writetext OlivineLighthouse6FYellowCalmText
	waitbutton
	cry PIKACHU
	writetext OlivineLighthouse6FYellowMedicineText
	waitbutton
	setevent EVENT_OLIVINE_LIGHTHOUSE_YELLOW_MET
	sjump .Done

.Again:
	writetext OlivineLighthouse6FYellowAgainText
	waitbutton
	sjump .Done

.HaveMedicine:
	writetext OlivineLighthouse6FYellowHaveMedicineText
	waitbutton
.Done:
	closetext
	turnobject OLIVINELIGHTHOUSE6F_YELLOW, LEFT
	end


OlivineLighthouse6FYellowGoodbye:
	turnobject OLIVINELIGHTHOUSE6F_YELLOW, DOWN
	pause 10
	opentext
	writetext OlivineLighthouse6FYellowGoodbyeText
	waitbutton
	closetext
	applymovement OLIVINELIGHTHOUSE6F_YELLOW, OlivineLighthouse6FYellowLeavesMovement
	playsound SFX_EXIT_BUILDING
	disappear OLIVINELIGHTHOUSE6F_YELLOW
	waitsfx
	end


; She walks to the stairs (9, 15), as far as the bottom of the room: the engine lets a scripted NPC walk off the screen (movement.asm,
; Lot 14b) and Jasmine's own exit by the top does the same.
OlivineLighthouse6FYellowLeavesMovement:
	step DOWN
	step DOWN
	step LEFT
	step DOWN
	step DOWN
	step DOWN
	step DOWN
	step DOWN
	step_end


OlivineLighthouse6FYellowCalmText:
	text "Chut... Doucement."
	line "Il souffre, mais"
	cont "il tient bon."

	para "CHUCHU et moi,"
	line "on l'aide à mieux"
	cont "respirer."
	done


OlivineLighthouse6FYellowMedicineText:
	text "Mais ça ne"
	line "suffira pas."

	para "Il lui faut un"
	line "vrai remède."
	cont "Celui d'IRISIA."

	para "Rapporte-le à"
	line "JASMINE. PHARY"
	cont "n'accepte que"
	cont "sa main."

	para "Moi, je reste là"
	line "avec lui."
	done


OlivineLighthouse6FYellowAgainText:
	text "Il est faible,"
	line "mais il n'a pas"
	cont "peur."

	para "Apporte vite le"
	line "remède à JASMINE."
	done


OlivineLighthouse6FYellowHaveMedicineText:
	text "C'est le remède?"
	line "Vite, donne-le à"
	cont "JASMINE!"

	para "Ne perds pas de"
	line "temps, s'il te"
	cont "plaît."
	done


OlivineLighthouse6FYellowGoodbyeText:
	text "Tu l'entends,"
	line "<PLAYER>? Il"
	cont "respire!"

	para "CHUCHU peut se"
	line "reposer."

	para "Moi, je repars."
	line "D'autres #MON"
	cont "ont besoin qu'on"
	cont "les écoute."
	done
