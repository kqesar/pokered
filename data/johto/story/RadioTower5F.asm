; Lot 15c (docs/johto-story-c.md): the fall of the Goldenrod Radio Tower for a champion of Kanto.
;
; 1. (Lot 15d) The Basement Key is a real item: Crystal's gift and the Underground's `checkitem` run unchanged.
; 2. Jessie, James and Meowth bar the corridor to the boss's room (objects 6, 7, 8): they do not want Giovanni back, because a returned
;    boss ends their promotion (the seed of the "new bosses" arc). Party 7 of the class JESSIE_JAMES (debug ROM, data/trainers/parties.asm).
; 3. Crystal's boss script (the executive Archer, class EXECUTIVEM party 1) goes on with the roadmap's arc: the Rocket broadcast has called
;    Giovanni (the executive's own lines already say so), he comes (object 9), Silver comes after him (object 10) and confronts him, then two
;    CHAINED battles with no healing between: Silver (Crystal's RIVAL1_5 team, the starter that beats the player's), then Giovanni (party 5 of
;    the class GIOVANNI). Giovanni refuses to take the Team Rocket back and leaves; Silver leaves after him; Crystal's ending goes on.
;    The true double battle is NOT built (decision of 2026-12-03). A defeat in either fight is the ordinary blackout; the scene state stays
;    on the boss, EVENT_RADIO_TOWER_ARCHER_BEATEN skips the executive's fight at the replay.


;! after-last johto_object_event
	johto_object_event 14,  2, SPRITE_R1_JESSIE, SPRITEMOVEDATA_STANDING_RIGHT, 0, 0, -1, -1, PAL_NPC_RED, OBJECTTYPE_SCRIPT, 0, RadioTower5FTrioScript, EVENT_RADIO_TOWER_5F_JESSIE_JAMES
	johto_object_event 15,  2, SPRITE_R1_JAMES, SPRITEMOVEDATA_STANDING_LEFT, 0, 0, -1, -1, PAL_NPC_BLUE, OBJECTTYPE_SCRIPT, 0, RadioTower5FTrioScript, EVENT_RADIO_TOWER_5F_JESSIE_JAMES
	johto_object_event 14,  1, SPRITE_R1_MEOWTH, SPRITEMOVEDATA_STANDING_RIGHT, 0, 0, -1, -1, PAL_NPC_BROWN, OBJECTTYPE_SCRIPT, 0, RadioTower5FTrioScript, EVENT_RADIO_TOWER_5F_JESSIE_JAMES
	johto_object_event 12,  0, SPRITE_R1_GIOVANNI, SPRITEMOVEDATA_STANDING_DOWN, 0, 0, -1, -1, PAL_NPC_BROWN, OBJECTTYPE_SCRIPT, 0, 0, EVENT_RADIO_TOWER_5F_GIOVANNI
	johto_object_event 12,  0, SPRITE_R1_RIVAL, SPRITEMOVEDATA_STANDING_DOWN, 0, 0, -1, -1, 0, OBJECTTYPE_SCRIPT, 0, 0, EVENT_RADIO_TOWER_5F_SILVER

;! after-last const RADIOTOWER5F_
	const RADIOTOWER5F_JESSIE
	const RADIOTOWER5F_JAMES
	const RADIOTOWER5F_MEOWTH
	const RADIOTOWER5F_GIOVANNI
	const RADIOTOWER5F_SILVER

;! coord-events
	coord_event 12,  1, SCENE_ALWAYS, RadioTower5FTrioScript
	coord_event 12,  2, SCENE_ALWAYS, RadioTower5FTrioScript
	coord_event 13,  1, SCENE_ALWAYS, RadioTower5FTrioScript
	coord_event 13,  2, SCENE_ALWAYS, RadioTower5FTrioScript

;! after def_callbacks
	callback MAPCALLBACK_NEWMAP, RadioTower5FGiovanniCallback

;! replace-block RadioTower5FRocketBossScript
RadioTower5FRocketBossScript:
	applymovement PLAYER, RadioTower5FPlayerTwoStepsLeftMovement
	playmusic MUSIC_ROCKET_ENCOUNTER
	turnobject RADIOTOWER5F_ROCKET, RIGHT
	checkevent EVENT_RADIO_TOWER_ARCHER_BEATEN
	iftrue .GiovanniReturns
	opentext
	writetext RadioTower5FRocketBossBeforeText
	waitbutton
	closetext
	winlosstext RadioTower5FRocketBossWinText, 0
	setlasttalked RADIOTOWER5F_ROCKET
	loadtrainer R1CLASS_EXECUTIVEM, R1PARTY_EXECUTIVEM_EXECUTIVEM_1
	startbattle
	reloadmapafterbattle
	setevent EVENT_RADIO_TOWER_ARCHER_BEATEN
	opentext
	writetext RadioTower5FRocketBossAfterText
	waitbutton
	closetext
.GiovanniReturns:
	; the broadcast has called him: he comes up the corridor (the Director's walk), Silver after him
	special SPECIAL_FADE_OUT_MUSIC
	pause 20
	moveobject RADIOTOWER5F_GIOVANNI, 12, 0
	appear RADIOTOWER5F_GIOVANNI
	playmusic MUSIC_ROCKET_ENCOUNTER
	applymovement RADIOTOWER5F_GIOVANNI, RadioTower5FGiovanniWalksIn
	turnobject PLAYER, RIGHT
	turnobject RADIOTOWER5F_ROCKET, RIGHT
	opentext
	writetext RadioTower5FRocketBossGiovanniText
	waitbutton
	closetext
	opentext
	writetext RadioTower5FGiovanniRefusesText
	waitbutton
	closetext
	moveobject RADIOTOWER5F_SILVER, 12, 0
	appear RADIOTOWER5F_SILVER
	playmusic MUSIC_RIVAL_ENCOUNTER
	applymovement RADIOTOWER5F_SILVER, RadioTower5FSilverWalksIn
	turnobject RADIOTOWER5F_GIOVANNI, DOWN
	opentext
	writetext RadioTower5FSilverFacesFatherText
	waitbutton
	closetext
	turnobject RADIOTOWER5F_GIOVANNI, DOWN
	opentext
	writetext RadioTower5FGiovanniToSilverText
	waitbutton
	closetext
	turnobject PLAYER, DOWN
	opentext
	writetext RadioTower5FSilverChallengesText
	waitbutton
	closetext
	; battle 1: Silver, the starter that beats the player's (Crystal's rule)
	winlosstext RadioTower5FSilverBeatenText, 0
	setlasttalked RADIOTOWER5F_SILVER
	checkevent EVENT_GOT_TOTODILE_FROM_ELM
	iftrue .SilverChikorita
	checkevent EVENT_GOT_CHIKORITA_FROM_ELM
	iftrue .SilverCyndaquil
	loadtrainer R1CLASS_RIVAL1, R1PARTY_RIVAL1_RIVAL1_5_TOTODILE
	sjump .SilverFight

.SilverChikorita:
	loadtrainer R1CLASS_RIVAL1, R1PARTY_RIVAL1_RIVAL1_5_CHIKORITA
	sjump .SilverFight

.SilverCyndaquil:
	loadtrainer R1CLASS_RIVAL1, R1PARTY_RIVAL1_RIVAL1_5_CYNDAQUIL

.SilverFight:
	startbattle
	reloadmapafterbattle
	playmusic MUSIC_ROCKET_ENCOUNTER
	turnobject PLAYER, RIGHT
	opentext
	writetext RadioTower5FSilverAfterText
	waitbutton
	closetext
	opentext
	writetext RadioTower5FGiovanniChallengeText
	waitbutton
	closetext
	; battle 2: Giovanni, at once (no heal: nothing here heals the party)
	winlosstext RadioTower5FGiovanniBeatenText, 0
	setlasttalked RADIOTOWER5F_GIOVANNI
	loadtrainer GIOVANNI, 5
	startbattle
	reloadmapafterbattle
	playmusic MUSIC_ROCKET_ENCOUNTER
	turnobject PLAYER, RIGHT
	opentext
	writetext RadioTower5FGiovanniAfterText
	waitbutton
	closetext
	setevent EVENT_BEAT_ROCKET_EXECUTIVEM_1
	setevent EVENT_RADIO_TOWER_GIOVANNI_ARC_DONE
	opentext
	writetext RadioTower5FGiovanniFarewellText
	waitbutton
	closetext
	applymovement RADIOTOWER5F_SILVER, RadioTower5FSilverWalksOut
	disappear RADIOTOWER5F_SILVER
	opentext
	writetext RadioTower5FGiovanniLastWordText
	waitbutton
	closetext
	applymovement RADIOTOWER5F_GIOVANNI, RadioTower5FGiovanniWalksOut
	disappear RADIOTOWER5F_GIOVANNI
	; Crystal's ending: the executives are gone, the Tower is free, the Director thanks the player and gives the Clear Bell
	special SPECIAL_FADE_OUT_TO_BLACK
	special SPECIAL_RELOAD_SPRITES_NO_PALETTES
	disappear RADIOTOWER5F_ROCKET
	disappear RADIOTOWER5F_ROCKET_GIRL
	pause 15
	special SPECIAL_FADE_IN_FROM_BLACK
	setevent EVENT_CLEARED_RADIO_TOWER
	clearflag ENGINE_ROCKETS_IN_RADIO_TOWER
	setevent EVENT_GOLDENROD_CITY_ROCKET_SCOUT
	setevent EVENT_GOLDENROD_CITY_ROCKET_TAKEOVER
	setevent EVENT_RADIO_TOWER_ROCKET_TAKEOVER
	clearevent EVENT_MAHOGANY_MART_OWNERS
	clearflag ENGINE_ROCKETS_IN_MAHOGANY
	clearevent EVENT_GOLDENROD_CITY_CIVILIANS
	clearevent EVENT_RADIO_TOWER_CIVILIANS_AFTER
	setevent EVENT_BLACKTHORN_CITY_SUPER_NERD_BLOCKS_GYM
	clearevent EVENT_BLACKTHORN_CITY_SUPER_NERD_DOES_NOT_BLOCK_GYM
	special SPECIAL_PLAY_MAP_MUSIC
	disappear RADIOTOWER5F_DIRECTOR
	moveobject RADIOTOWER5F_DIRECTOR, 12, 0
	appear RADIOTOWER5F_DIRECTOR
	applymovement RADIOTOWER5F_DIRECTOR, RadioTower5FDirectorWalksIn
	turnobject PLAYER, RIGHT
	opentext
	writetext RadioTower5FDirectorThankYouText
	promptbutton
	verbosegiveitem CLEAR_BELL
	writetext RadioTower5FDirectorDescribeClearBellText
	waitbutton
	closetext
	setscene SCENE_RADIOTOWER5F_NOOP
	setmapscene SCENE_SLOT_ECRUTEAK_TIN_TOWER_ENTRANCE, SCENE_ECRUTEAKTINTOWERENTRANCE_SAGE_BLOCKS
	setevent EVENT_GOT_CLEAR_BELL
	setevent EVENT_TEAM_ROCKET_DISBANDED
	sjump .UselessJump

.UselessJump:
	applymovement RADIOTOWER5F_DIRECTOR, RadioTower5FDirectorWalksOut
	playsound SFX_EXIT_BUILDING
	disappear RADIOTOWER5F_DIRECTOR
	end

;! replace-block RadioTower5FRocketBossAfterText
RadioTower5FRocketBossAfterText:
	text "Impossible!"

	para "Nos rêves se"
	line "brisent."

	para "Et le BOSS n'est"
	line "toujours pas là."

	para "Il n'a donc pas"
	line "entendu notre"
	cont "appel?"
	done

;! append
RadioTower5FGiovanniCallback:
	; they only exist during the scene: every entry of the map hides them (NEWMAP runs neither after a battle nor on CONTINUE, so the
	; chained fights keep them), also after a blackout in the middle of the scene
	disappear RADIOTOWER5F_GIOVANNI
	disappear RADIOTOWER5F_SILVER
	endcallback


RadioTower5FTrioScript:
	checkevent EVENT_RADIO_TOWER_5F_JESSIE_JAMES
	iftrue .Done
	turnobject PLAYER, RIGHT
	playmusic MUSIC_MEET_JESSIE_JAMES
	showemote EMOTE_SHOCK, RADIOTOWER5F_JESSIE, 15
	opentext
	writetext RadioTower5FJessieJamesText1
	waitbutton
	closetext
	cry MEOWTH
	opentext
	writetext RadioTower5FJessieJamesText2
	waitbutton
	closetext
	winlosstext RadioTower5FJessieJamesBeatenText, 0
	setlasttalked RADIOTOWER5F_JESSIE
	loadtrainer JESSIE_JAMES, 7
	startbattle
	reloadmapafterbattle
	opentext
	writetext RadioTower5FJessieJamesAfterText
	waitbutton
	closetext
	playmusic MUSIC_MEET_JESSIE_JAMES
	opentext
	writetext RadioTower5FJessieJamesBlastOffText
	waitbutton
	closetext
	special SPECIAL_FADE_OUT_TO_BLACK
	special SPECIAL_RELOAD_SPRITES_NO_PALETTES
	disappear RADIOTOWER5F_JESSIE
	disappear RADIOTOWER5F_JAMES
	disappear RADIOTOWER5F_MEOWTH
	pause 15
	special SPECIAL_FADE_IN_FROM_BLACK
	setevent EVENT_RADIO_TOWER_5F_JESSIE_JAMES
	special SPECIAL_PLAY_MAP_MUSIC
.Done:
	end


RadioTower5FGiovanniWalksIn:
	step DOWN
	step DOWN
	step RIGHT
	step RIGHT
	step RIGHT
	step RIGHT
	step DOWN
	step DOWN
	step DOWN
	step LEFT
	step_end


RadioTower5FSilverWalksIn:
	step DOWN
	step DOWN
	step RIGHT
	step RIGHT
	step RIGHT
	step RIGHT
	step DOWN
	step DOWN
	step DOWN
	step DOWN
	step LEFT
	step_end


RadioTower5FSilverWalksOut:
	step RIGHT
	step UP
	step UP
	step UP
	step UP
	step LEFT
	step LEFT
	step LEFT
	step LEFT
	step UP
	step UP
	step_end


RadioTower5FGiovanniWalksOut:
	step RIGHT
	step UP
	step UP
	step UP
	step LEFT
	step LEFT
	step LEFT
	step LEFT
	step UP
	step UP
	step_end


RadioTower5FJessieJamesText1:
	text "JESSIE: Un"
	line "instant, petit!"

	para "Cette TOUR RADIO,"
	line "c'est notre"
	cont "nouveau QG!"

	para "JAMES: Et la pièce"
	line "du fond, c'est le"
	cont "bureau du futur"
	cont "grand patron!"

	para "MIAOUSS: Autrement"
	line "dit: nous!"
	done

RadioTower5FJessieJamesText2:
	text "JESSIE: Le CAID"
	line "passe son temps à"
	cont "appeler le BOSS"
	cont "à la radio."

	para "JAMES: S'il"
	line "revient, adieu"
	cont "notre promotion!"

	para "MIAOUSS: Alors on"
	line "est prêts à le"
	cont "retarder."

	para "JESSIE: Et toi"
	line "aussi, tu vas"
	cont "nous gêner?"

	para "JAMES: Cette fois,"
	line "on ne se laisse"
	cont "pas faire!"
	done

RadioTower5FJessieJamesBeatenText:
	text "Impossible!"
	line "Pas encore!"

	para "On avait tout"
	line "l'équipe!"
	done

RadioTower5FJessieJamesAfterText:
	text "JESSIE: Va, va"
	line "voir le CAID."
	cont "Qu'il se casse les"
	cont "dents lui aussi."

	para "JAMES: Un jour,"
	line "c'est nous qui"
	cont "dirigerons la"
	cont "TEAM ROCKET!"

	para "MIAOUSS: Si le"
	line "BOSS nous laisse"
	cont "la place..."
	done

RadioTower5FJessieJamesBlastOffText:
	text "Le BOSS... le"
	line "BOSS... Nous!"

	para "La TEAM ROCKET"
	line "s'envole encore..."
	cont "A la vitesse de"
	cont "la lumière!"
	done

RadioTower5FRocketBossGiovanniText:
	text "...! Ces pas..."

	para "Le BOSS!"
	line "GIOVANNI!"

	para "Vous avez entendu"
	line "notre appel!"

	para "La TEAM ROCKET va"
	line "renaître de ses"
	cont "cendres!"
	done

RadioTower5FGiovanniRefusesText:
	text "GIOVANNI: Un"
	line "appel à la radio?"

	para "Ce n'était pas un"
	line "appel, c'était du"
	cont "bruit."

	para "J'ai quitté cette"
	line "TEAM. Je ne la"
	cont "reprendrai pas."

	para "Je suis venu pour"
	line "une seule chose:"
	cont "éteindre ce poste."
	done

RadioTower5FSilverFacesFatherText:
	text "SILVER: ..."

	para "Alors c'était"
	line "vrai."

	para "Un simple appel et"
	line "tu reviens."

	para "Tu n'es jamais"
	line "revenu pour moi."
	done

RadioTower5FGiovanniToSilverText:
	text "GIOVANNI: SILVER."

	para "Je ne t'ai pas"
	line "abandonné. Je t'ai"
	cont "laissé libre."

	para "La force ne se"
	line "reçoit pas. Elle"
	cont "se prend."
	done

RadioTower5FSilverChallengesText:
	text "SILVER: Libre?!"

	para "Ne me parle pas"
	line "de force."

	para "Tu as été battu"
	line "par <PLAYER>."

	para "Je ne peux pas te"
	line "défier tant que"
	cont "ce dresseur est"
	cont "plus fort que"
	cont "moi."

	para "Alors on règle ça"
	line "ici et maintenant!"
	done

RadioTower5FSilverBeatenText:
	text "..."

	para "Encore perdu."
	done

RadioTower5FSilverAfterText:
	text "SILVER: ..."

	para "Je n'ai pas fini."

	para "Mon père, c'est à"
	line "toi, maintenant."
	done

RadioTower5FGiovanniChallengeText:
	text "GIOVANNI: Mon fils"
	line "a perdu devant"
	cont "toi, <PLAYER>."

	para "Un tel dresseur ne"
	line "doit pas me"
	cont "quitter sans m'af-"
	cont "fronter."

	para "Sans souffler,"
	line "comme en guerre."

	para "Prépare-toi!"
	done

RadioTower5FGiovanniBeatenText:
	text "Ha! Battu deux"
	line "fois par le même"
	cont "enfant..."

	para "Le monde a donc"
	line "bien changé."
	done

RadioTower5FGiovanniAfterText:
	text "GIOVANNI:"
	line "Ecoutez-moi bien,"
	cont "tous."

	para "La TEAM ROCKET est"
	line "finie. Je ne la"
	cont "rassemble plus."

	para "Mais il y aura"
	line "toujours quelqu'un"
	cont "pour ramasser les"
	cont "morceaux."

	para "J'ai entendu dire"
	line "que deux bons à"
	cont "rien vendent des"
	cont "QUEUES de"
	cont "RAMOLOSS en mon"
	cont "nom."

	para "Qu'ils essaient."
	done

RadioTower5FGiovanniFarewellText:
	text "GIOVANNI: SILVER."

	para "Si tu veux me"
	line "retrouver, sois"
	cont "plus fort."

	para "Je serai là où"
	line "personne ne"
	cont "m'appelle."

	para "SILVER: ...Je te"
	line "retrouverai."

	para "Et ce jour-là,"
	line "tu me regarderas"
	cont "en face."
	done

RadioTower5FGiovanniLastWordText:
	text "GIOVANNI: <PLAYER>."

	para "Ce garçon aura"
	line "besoin d'un"
	cont "rival à sa"
	cont "hauteur."

	para "Ne le laisse pas"
	line "gagner trop"
	cont "facilement."
	done

