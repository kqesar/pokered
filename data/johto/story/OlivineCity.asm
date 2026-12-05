; Lot 14b (docs/johto-story.md): the Battle Tower signs have no official French in pokecrystal-mobile-fra (the tower is parked): translated.
; Applied by tools/gx/crystal_import/r1_story.py on the generated data/maps/johto/r1/OlivineCity.asm.

;! replace-block OlivineCityBattleTowerSignText
OlivineCityBattleTowerSignText:
	text "TOUR DE COMBAT"
	line "tout droit!"
	cont "Ouverte!"
	done

;! replace-block OlivineCityBattleTowerSignText_NotYetOpen
OlivineCityBattleTowerSignText_NotYetOpen:
; originally shown when the Battle Tower was closed
	text "TOUR DE COMBAT"
	line "tout droit!"
	done
