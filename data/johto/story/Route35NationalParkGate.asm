; Lot 14b (docs/johto-story.md): the Bug-Catching Contest is parked (docs/script-vm.md "Parked"): no contest officer, no contest.
; The gate keeps its two ordinary NPCs (the officer by the park door, the youngster) every day, and the officer says so in one short line.
; Applied by tools/gx/crystal_import/r1_story.py on the generated data/maps/johto/r1/Route35NationalParkGate.asm.

;! replace-block Route35NationalParkGateCheckIfContestAvailableCallback
Route35NationalParkGateCheckIfContestAvailableCallback:
	disappear ROUTE35NATIONALPARKGATE_OFFICER1
	appear ROUTE35NATIONALPARKGATE_YOUNGSTER
	appear ROUTE35NATIONALPARKGATE_OFFICER2
	endcallback

;! replace-block Route35NationalParkGateOfficerScript
Route35NationalParkGateOfficerScript:
	jumptextfaceplayer Route35NationalParkGateContestSuspendedText

;! append
Route35NationalParkGateContestSuspendedText:
	text "Le CONCOURS de"
	line "CAPTURE est"
	cont "suspendu."

	para "Profite du PARC!"
	line "Certains #MON"
	cont "ne vivent qu'ici."
	done
