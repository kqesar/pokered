; Lot 16a (docs/johto-league.md): Peter's room, the end of the Johto League for a champion of Kanto.
;
; 1. The surprise (roadmap, "baroud d'honneur"): the moment the champion has beaten Peter and before the Hall of Fame, Jessie, James and Meowth
;    burst in. Peter first heals the team (the fight that follows is the pair's best, party 8 of the class JESSIE_JAMES, data/trainers/parties.asm),
;    the fight CAN BE LOST without losing the title (BATTLETYPE_CANLOSE: no blackout, as Silver's first fight), and either way the pair leaves for the
;    Viridian gym, empty since Giovanni went west (EVENT_L16A_PAIR_SETTLED: Kanto's gym script puts them there, scripts/ViridianGym.asm).
;    Their objects (4, 5, 6) exist only during the scene: a NEWMAP callback hides them at every entry.
; 2. Crystal's `warp HALL_OF_FAME` is the gateway to Kanto's Hall of Fame (GATEWAY_TO_HALL_OF_FAME): the Johto League is inducted there and
;    the Hall of Fame script of Kanto marks it won (engine/events/johto_league.asm).

;! after-last johto_object_event
	johto_object_event  4,  5, SPRITE_R1_JESSIE, SPRITEMOVEDATA_STANDING_DOWN, 0, 0, -1, -1, PAL_NPC_RED, OBJECTTYPE_SCRIPT, 0, 0, EVENT_L16A_LANCES_ROOM_TRIO
	johto_object_event  5,  5, SPRITE_R1_JAMES, SPRITEMOVEDATA_STANDING_DOWN, 0, 0, -1, -1, PAL_NPC_BLUE, OBJECTTYPE_SCRIPT, 0, 0, EVENT_L16A_LANCES_ROOM_TRIO
	johto_object_event  4,  6, SPRITE_R1_MEOWTH, SPRITEMOVEDATA_STANDING_DOWN, 0, 0, -1, -1, PAL_NPC_BROWN, OBJECTTYPE_SCRIPT, 0, 0, EVENT_L16A_LANCES_ROOM_TRIO

;! after-last const LANCESROOM_
	const LANCESROOM_JESSIE
	const LANCESROOM_JAMES
	const LANCESROOM_MEOWTH

;! after def_callbacks
	callback MAPCALLBACK_NEWMAP, LancesRoomTrioCallback

;! before playsound SFX_ENTER_DOOR
	scall LancesRoomTrioScene

;! replace special SPECIAL_NOP ; unsupported: warp HALL_OF_FAME, 4, 13
	warp GATEWAY, -1, GATEWAY_TO_HALL_OF_FAME

;! append
LancesRoomTrioCallback:
	disappear LANCESROOM_JESSIE
	disappear LANCESROOM_JAMES
	disappear LANCESROOM_MEOWTH
	endcallback


LancesRoomTrioScene:
	; the surprise happens once: the pair has settled in the Viridian gym for good, the next Johto Leagues go straight to the Hall of Fame
	checkevent EVENT_L16A_PAIR_SETTLED
	iffalse .Surprise
	end

.Surprise:
	opentext
	writetext LancesRoomHealText
	waitbutton
	closetext
	special SPECIAL_FADE_OUT_TO_WHITE
	special SPECIAL_HEAL_PARTY
	pause 20
	special SPECIAL_FADE_IN_FROM_WHITE
	opentext
	writetext LancesRoomHealDoneText
	waitbutton
	closetext
	earthquake 30
	turnobject PLAYER, DOWN
	turnobject R1_LANCESROOM_LANCE, DOWN
	appear LANCESROOM_JESSIE
	appear LANCESROOM_JAMES
	appear LANCESROOM_MEOWTH
	playmusic MUSIC_MEET_JESSIE_JAMES
	showemote EMOTE_SHOCK, PLAYER, 15
	cry MEOWTH
	opentext
	writetext LancesRoomTrioText1
	waitbutton
	closetext
	opentext
	writetext LancesRoomTrioText2
	waitbutton
	closetext
	winlosstext LancesRoomTrioBeatenText, LancesRoomTrioLostText
	setlasttalked LANCESROOM_JESSIE
	loadtrainer JESSIE_JAMES, 8
	loadvar VAR_BATTLETYPE, BATTLETYPE_CANLOSE
	startbattle
	dontrestartmapmusic
	reloadmap
	iftrue .Lost ; the var is Crystal's battle result: 0 won, 1 lost
	opentext
	writetext LancesRoomTrioAfterWonText
	waitbutton
	closetext
	sjump .Leave

.Lost:
	opentext
	writetext LancesRoomTrioAfterLostText
	waitbutton
	closetext
.Leave:
	playmusic MUSIC_MEET_JESSIE_JAMES
	opentext
	writetext LancesRoomTrioBlastOffText
	waitbutton
	closetext
	special SPECIAL_FADE_OUT_TO_BLACK
	special SPECIAL_RELOAD_SPRITES_NO_PALETTES
	disappear LANCESROOM_JESSIE
	disappear LANCESROOM_JAMES
	disappear LANCESROOM_MEOWTH
	pause 15
	special SPECIAL_FADE_IN_FROM_BLACK
	setevent EVENT_L16A_PAIR_SETTLED
	special SPECIAL_PLAY_MAP_MUSIC
	opentext
	writetext LancesRoomPeterAfterTrioText
	waitbutton
	closetext
	end


LancesRoomHealText:
	text "PETER: Un instant,"
	line "<PLAYER>."

	para "Tes #MON ont"
	line "tout donné. Avant"
	cont "la cérémonie,"
	cont "laisse-moi les"
	cont "soigner."
	done

LancesRoomHealDoneText:
	text "PETER: Voilà."
	line "Ils sont comme"
	cont "neufs."

	para "Maintenant, au"
	line "PANTHEON..."
	done

LancesRoomTrioText1:
	text "JESSIE: Pas si"
	line "vite, MAITRE du"
	cont "jour!"

	para "JAMES: Nous avons"
	line "suivi le CHAMPION"
	cont "de KANTO jusqu'au"
	cont "bout de JOHTO!"

	para "MIAOUSS: Cachés"
	line "dans ses valises!"
	done

LancesRoomTrioText2:
	text "JESSIE: Et voilà"
	line "qu'on le couronne"
	cont "sous notre nez?"

	para "JAMES: Un dernier"
	line "baroud d'honneur"
	cont "avant la fête!"

	para "MIAOUSS: Pour la"
	line "gloire de la TEAM"
	cont "ROCKET!"

	para "JESSIE: A nous"
	line "deux, MAITRE!"
	done

LancesRoomTrioBeatenText:
	text "Quoi?! Même devant"
	line "le MAITRE?!"

	para "On avait pourtant"
	line "tout préparé!"
	done

LancesRoomTrioLostText:
	text "Ha ha! Même ton"
	line "titre ne te sauve"
	cont "pas de nous!"
	done

LancesRoomTrioAfterWonText:
	text "JESSIE: Tant pis."
	line "Le BOSS est parti"
	cont "et la TEAM ROCKET"
	cont "est à prendre."

	para "JAMES: L'ARENE de"
	line "JADIELLE? Vide!"
	cont "On s'y installe!"

	para "MIAOUSS: Reviens"
	line "nous voir, à la"
	cont "prochaine LIGUE!"
	done

LancesRoomTrioAfterLostText:
	text "JESSIE: Tu vois?"
	line "Même champion, on"
	cont "peut tomber."

	para "JAMES: Mais le"
	line "titre est à toi."
	cont "Dommage!"

	para "MIAOUSS: Nous, on"
	line "file à JADIELLE."
	cont "L'ARENE est vide!"

	para "JESSIE: Reviens"
	line "nous voir, à la"
	cont "prochaine LIGUE!"
	done

LancesRoomTrioBlastOffText:
	text "On se retrouvera,"
	line "MAITRE!"

	para "La TEAM ROCKET"
	line "s'envole vers un"
	cont "nouveau QG!"
	done

LancesRoomPeterAfterTrioText:
	text "PETER: Ces deux-"
	line "là... Quels"
	cont "énergumènes!"

	para "Bon. Le PANTHEON"
	line "t'attend,"
	cont "<PLAYER>."
	done

;! replace loadtrainer R1CLASS_CHAMPION, R1PARTY_CHAMPION_LANCE
	checkevent EVENT_JOHTO_BEAT_ELITE_FOUR
	iftrue .L16aAgain
	loadtrainer R1CLASS_CHAMPION, R1PARTY_CHAMPION_LANCE
	sjump .L16aGo
.L16aAgain:
	loadtrainer R1CLASS_CHAMPION, R1PARTY_CHAMPION_REMATCH
.L16aGo:
