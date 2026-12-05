; Lot 16b (docs/johto-postgame.md): GOLD waits at the top of Mt. Silver, where Crystal has Red. The roadmap's decision ("Mont Argenté, accord du
; 2026-12-03"): Gold, silent like Red, with a team of the manga (r1_extra_parties.py, "RED" / "GOLD": levels 75-82) instead of Red's. The class is
; Crystal's RED in the tables (R1CLASS_RED: the scripts and the party lists keep their names) but its name, picture and palette are Gold's
; (r1_classes.GOLD_PIC). Crystal's script is kept to the letter (the music fades, the fight, "..." and the heal) except the ending: Crystal's
; `credits` is not in the VM, so the fight is followed by a short French line instead. A defeat is the ordinary blackout (back to the Pokemon
; Center below), Gold stays where he is; the victory hides him for good (EVENT_RED_IN_MT_SILVER, Crystal's flag) and sets EVENT_L16B_GOLD_BEATEN.
; Crystal shows him from its Hall of Fame map (`clearevent EVENT_RED_IN_MT_SILVER`), which GX does not use (Kanto's Hall of Fame runs): an OBJECTS
; callback decides at every load instead, so a player who won the Johto League before this lot (a Lot 16a save) finds him too.

;! sub SPRITE_R1_RED, SPRITEMOVEDATA_STANDING_UP, 0, 0, -1, -1, PAL_NPC_RED ==> SPRITE_R1_GOLD, SPRITEMOVEDATA_STANDING_UP, 0, 0, -1, -1, PAL_NPC_BROWN

;! replace def_callbacks
	def_callbacks
	callback MAPCALLBACK_OBJECTS, SilverCaveRoom3GoldCallback

;! replace-block Red
Red:
	special SPECIAL_FADE_OUT_MUSIC
	faceplayer
	opentext
	writetext RedSeenText
	waitbutton
	closetext
	winlosstext RedWinLossText, RedWinLossText
	loadtrainer R1CLASS_RED, R1PARTY_RED_GOLD
	startbattle
	dontrestartmapmusic
	reloadmapafterbattle
	special SPECIAL_FADE_OUT_MUSIC
	opentext
	writetext RedLeavesText
	waitbutton
	closetext
	special SPECIAL_FADE_OUT_TO_BLACK
	special SPECIAL_RELOAD_SPRITES_NO_PALETTES
	disappear SILVERCAVEROOM3_RED
	pause 15
	special SPECIAL_FADE_IN_FROM_BLACK
	pause 30
	special SPECIAL_HEAL_PARTY
	reanchormap
	setevent EVENT_L16B_GOLD_BEATEN
	opentext
	writetext GoldEndText
	waitbutton
	closetext
	end

;! append
SilverCaveRoom3GoldCallback:
	checkevent EVENT_JOHTO_BEAT_ELITE_FOUR
	iffalse .Gone
	checkevent EVENT_L16B_GOLD_BEATEN
	iftrue .Gone
	appear SILVERCAVEROOM3_RED
	endcallback

.Gone:
	disappear SILVERCAVEROOM3_RED
	endcallback


GoldEndText:
	text "Le vent retombe"
	line "sur le sommet du"
	cont "MONT ARGENT."

	para "De KANTO à JOHTO,"
	line "ta route est un"
	cont "long chemin de"
	cont "rencontres."

	para "Un vrai DRESSEUR"
	line "ne s'arrête"
	cont "jamais..."
	done
