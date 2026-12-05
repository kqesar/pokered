; Lot 14b (docs/johto-story.md): the Bug-Catching Contest is parked (see Route35NationalParkGate.asm): the same short line, no contest officer.
; Applied by tools/gx/crystal_import/r1_story.py on the generated data/maps/johto/r1/Route36NationalParkGate.asm.

;! replace-block Route36NationalParkGateCheckIfContestAvailableCallback
Route36NationalParkGateCheckIfContestAvailableCallback:
	disappear ROUTE36NATIONALPARKGATE_OFFICER1
	appear ROUTE36NATIONALPARKGATE_OFFICER2
	endcallback

;! replace-block Route36NationalParkGateOfficerScript
Route36NationalParkGateOfficerScript:
	jumptextfaceplayer Route36NationalParkGateContestSuspendedText

;! append
Route36NationalParkGateContestSuspendedText:
	text "Le CONCOURS de"
	line "CAPTURE est"
	cont "suspendu."

	para "Profite du PARC!"
	line "Certains #MON"
	cont "ne vivent qu'ici."
	done
