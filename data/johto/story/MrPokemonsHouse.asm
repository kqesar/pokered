; Lot 14a: Mr. Pokemon's house for a champion who comes from Kanto (docs/johto-story-a.md).
; The Mystery Egg is a story event (EVENT_GOT_MYSTERY_EGG_FROM_MR_POKEMON), not a bag item: the item list is Lot 14's, and until
; then the placeholder items would all be a POTION. The Red Scale branch goes with its item (the Lake of Rage is part B).
; Chen does not hand over a Pokedex: the player has one.

;! sub \tgiveitem MYSTERY_EGG\n ==>
;! sub \titemnotify\n ==>
;! replace-block MrPokemonsHouse_MrPokemonScript
MrPokemonsHouse_MrPokemonScript:
	faceplayer
	opentext
	checkevent EVENT_GAVE_MYSTERY_EGG_TO_ELM
	iftrue .AlwaysNewDiscoveries
	writetext MrPokemonText_ImDependingOnYou
	waitbutton
	closetext
	end

.AlwaysNewDiscoveries:
	writetext MrPokemonText_AlwaysNewDiscoveries
	waitbutton
	closetext
	end

;! replace-block MrPokemonsHouse_OakScript
MrPokemonsHouse_OakScript:
	playmusic MUSIC_PROF_OAK
	applymovement MRPOKEMONSHOUSE_OAK, MrPokemonsHouse_OakWalksToPlayer
	turnobject PLAYER, RIGHT
	opentext
	writetext MrPokemonsHouse_OakText1
	waitbutton
	writetext MrPokemonsHouse_OakText2
	waitbutton
	closetext
	turnobject PLAYER, DOWN
	applymovement MRPOKEMONSHOUSE_OAK, MrPokemonsHouse_OakExits
	playsound SFX_EXIT_BUILDING
	disappear MRPOKEMONSHOUSE_OAK
	waitsfx
	special SPECIAL_RESTART_MAP_MUSIC
	pause 15
	turnobject PLAYER, UP
	opentext
	writetext MrPokemonsHouse_MrPokemonHealText
	waitbutton
	closetext
	special SPECIAL_FADE_OUT_TO_BLACK
	special SPECIAL_RELOAD_SPRITES_NO_PALETTES
	playmusic MUSIC_HEAL
	special SPECIAL_HEAL_PARTY
	pause 60
	special SPECIAL_FADE_IN_FROM_BLACK
	special SPECIAL_RESTART_MAP_MUSIC
	opentext
	writetext MrPokemonText_ImDependingOnYou
	waitbutton
	closetext
	setevent EVENT_RIVAL_NEW_BARK_TOWN
	setevent EVENT_PLAYERS_HOUSE_1F_NEIGHBOR
	clearevent EVENT_PLAYERS_NEIGHBORS_HOUSE_NEIGHBOR
	setscene SCENE_MRPOKEMONSHOUSE_NOOP
	setmapscene SCENE_SLOT_CHERRYGROVE_CITY, SCENE_CHERRYGROVECITY_MEET_RIVAL
	setmapscene SCENE_SLOT_ELMS_LAB, SCENE_ELMSLAB_MEET_OFFICER
	clearevent EVENT_COP_IN_ELMS_LAB
	checkevent EVENT_GOT_TOTODILE_FROM_ELM
	iftrue .RivalTakesChikorita
	checkevent EVENT_GOT_CHIKORITA_FROM_ELM
	iftrue .RivalTakesCyndaquil
	setevent EVENT_TOTODILE_POKEBALL_IN_ELMS_LAB
	end

.RivalTakesChikorita:
	setevent EVENT_CHIKORITA_POKEBALL_IN_ELMS_LAB
	end

.RivalTakesCyndaquil:
	setevent EVENT_CYNDAQUIL_POKEBALL_IN_ELMS_LAB
	end

;! replace-block MrPokemonsHouse_OakText1
MrPokemonsHouse_OakText1:
	text "CHEN: Ahaa! C'est"
	line "toi <PLAYER>!"

	para "Je suis venu ren-"
	line "dre visite à mon"
	cont "vieil ami..."
	cont "M.#MON!"

	para "Le PROF.ORME m'a"
	line "dit que tu lui"
	cont "rendais service,"

	para "alors je t'ai"
	line "suivi jusqu'ici."

	para "Oh! C'est quoi ça?"
	line "Un #MON rare!"

	para "Voyons..."

	para "Hmm... Je vois!"

	para "Je comprends pour-"
	line "quoi le PROF.ORME"
	para "t'a confié un"
	line "#MON pour"
	cont "cette mission."

	para "Ton #DEX en-"
	line "registrera aussi"
	cont "les #MON de"
	cont "JOHTO."
	done
