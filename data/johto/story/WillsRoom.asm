; Lot 16a (docs/johto-league.md): the Johto League for a champion of Kanto.
;
; Crystal resets the Elite Four in the callback of the Pokemon Center of the Plateau (its doors, the beaten flags, the five rooms' scenes).
; GX's Plateau is Kanto's lobby, an asm map that knows nothing of Johto's event bits, so the reset is made by the first room instead, in its
; TILES callback (the one that places the doors, which runs before the map is set up: the scenes written here are the ones the map then
; reads): the mark EVENT_L16A_JOHTO_LEAGUE_ENTERED says "this run is already reset". The lobby clears the mark at every load (a blackout, the
; Hall of Fame, a new try), so the next entry through the lobby's door starts clean; a battle or a CONTINUE inside the League keeps its state.
; The Hall of Fame script of Kanto reads the same mark to know the League just won is Johto's (engine/events/johto_league.asm).
;
; Other Lot 16a events used by Kanto code and the other patches of this lot (named here so that the converter allocates them from the top
; of the free bits, data/johto/event_allocation.json): EVENT_L16A_LEAGUE_CHOICE_JOHTO (the hostess' choice), EVENT_L16A_LANCES_ROOM_TRIO
; (the pair's objects in Peter's room), EVENT_L16A_PAIR_SETTLED (they have taken the Viridian gym), EVENT_L16A_VIRIDIAN_LAIR_BEATEN and
; EVENT_L16A_MAHOGANY_LAIR_BEATEN (their lairs, once per League), EVENT_L16A_MAHOGANY_TRIO (the pair's objects in the HQ),
; EVENT_L16A_YELLOW_FINAL_DONE (Lot 16b sets it when the last fight
; against Yellow is won: the invitation to Johto stops there).

;! after WillsRoomDoorsCallback:
	checkevent EVENT_L16A_JOHTO_LEAGUE_ENTERED
	iftrue .L16aRunning
	setevent EVENT_L16A_JOHTO_LEAGUE_ENTERED
	clearevent EVENT_WILLS_ROOM_ENTRANCE_CLOSED
	clearevent EVENT_WILLS_ROOM_EXIT_OPEN
	clearevent EVENT_KOGAS_ROOM_ENTRANCE_CLOSED
	clearevent EVENT_KOGAS_ROOM_EXIT_OPEN
	clearevent EVENT_BRUNOS_ROOM_ENTRANCE_CLOSED
	clearevent EVENT_BRUNOS_ROOM_EXIT_OPEN
	clearevent EVENT_KARENS_ROOM_ENTRANCE_CLOSED
	clearevent EVENT_KARENS_ROOM_EXIT_OPEN
	clearevent EVENT_LANCES_ROOM_ENTRANCE_CLOSED
	clearevent EVENT_LANCES_ROOM_EXIT_OPEN
	clearevent EVENT_BEAT_ELITE_4_WILL
	clearevent EVENT_BEAT_ELITE_4_KOGA
	clearevent EVENT_BEAT_ELITE_4_BRUNO
	clearevent EVENT_BEAT_ELITE_4_KAREN
	clearevent EVENT_BEAT_CHAMPION_LANCE
	setevent EVENT_LANCES_ROOM_OAK_AND_MARY
	setmapscene SCENE_SLOT_WILLS_ROOM, SCENE_WILLSROOM_LOCK_DOOR
	setmapscene SCENE_SLOT_KOGAS_ROOM, SCENE_KOGASROOM_LOCK_DOOR
	setmapscene SCENE_SLOT_R1_BRUNOS_ROOM, SCENE_BRUNOSROOM_LOCK_DOOR
	setmapscene SCENE_SLOT_KARENS_ROOM, SCENE_KARENSROOM_LOCK_DOOR
	setmapscene SCENE_SLOT_R1_LANCES_ROOM, SCENE_LANCESROOM_LOCK_DOOR
.L16aRunning:

;! append
; Lot 16a events that only Kanto's code and the other patches use: the converter allocates a name from the places it is written in the
; generated maps, so they are listed here (the bits go to data/johto/event_allocation.json, append only).
;   EVENT_L16A_LEAGUE_CHOICE_JOHTO        the hostess' last choice: the League door leads to Johto
;   EVENT_L16A_VIRIDIAN_LAIR_BEATEN       the pair beaten in the Viridian gym since the last League won
;   EVENT_L16A_MAHOGANY_LAIR_BEATEN       the same in the Mahogany HQ
;   EVENT_L16A_MAHOGANY_TRIO              the pair's objects in the HQ's first floor are hidden
;   EVENT_L16A_YELLOW_FINAL_DONE          Lot 16b: the last fight against Yellow is won (the invitation to Johto stops)

;! replace loadtrainer R1CLASS_WILL, R1PARTY_WILL_WILL1
	checkevent EVENT_JOHTO_BEAT_ELITE_FOUR
	iftrue .L16aAgain
	loadtrainer R1CLASS_WILL, R1PARTY_WILL_WILL1
	sjump .L16aGo
.L16aAgain:
	loadtrainer R1CLASS_WILL, R1PARTY_WILL_REMATCH
.L16aGo:
