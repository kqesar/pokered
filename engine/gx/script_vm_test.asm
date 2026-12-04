; The script VM's debug content (10.5c, docs/script-vm.md): the bridge from the pokered map engine and three groups of
; real pokecrystal scripts (pokecrystal-mobile-fra for the French text), assembled with the VM's own macros as they stand:
;   New Bark Town    the teacher (event checks, faceplayer, text), the fisher (jumptextfaceplayer), two signs (jumptext)
;   Route 29         the catching tutorial dude: turnobject, showemote, applymovement, yesorno, events
;   Elm's Lab        the intro (ElmsLabWalkUpToElmScript): the player's walk, emotes, a yes/no that loops, sounds, pause
; They run on the sprites of PALLET_TOWN: no map file is touched. The bridge is script_vm_bridge.asm.
;
; Pinned banks $79 (scripts, their text and movement, as in Crystal where they share a bank) and $7a (the far side:
; farwritetext, farscall, farsjump), so that the VM, the scripts and the far data are three banks.

; ================================================================================================ New Bark Town
; maps/NewBarkTown.asm of pokecrystal-mobile-fra, the commands this VM has unchanged (the Crystal map object ids are
; the constants of gx_script_constants.asm)

SECTION "GX Script Test Scripts", ROMX, BANK[$79]

NewBarkTownTeacherScript:
	faceplayer
	opentext
	checkevent EVENT_TALKED_TO_MOM_AFTER_MYSTERY_EGG_QUEST
	iftrue .CallMom
	checkevent EVENT_GAVE_MYSTERY_EGG_TO_ELM
	iftrue .TellMomYoureLeaving
	checkevent EVENT_GOT_A_POKEMON_FROM_ELM
	iftrue .MonIsAdorable
	writetext Text_GearIsImpressive
	waitbutton
	closetext
	end

.MonIsAdorable:
	writetext Text_YourMonIsAdorable
	waitbutton
	closetext
	end

.TellMomYoureLeaving:
	writetext Text_TellMomIfLeaving
	waitbutton
	closetext
	end

.CallMom:
	writetext Text_CallMomOnGear
	waitbutton
	closetext
	end

NewBarkTownFisherScript:
	jumptextfaceplayer Text_ElmDiscoveredNewMon

NewBarkTownSign:
	jumptext VmTestSignText

NewBarkTownElmsLabSign:
	jumptext VmTestElmsLabSignText

Text_GearIsImpressive:
	text "Oh! Ton #MATOS"
	line "est balèze!"

	para "C'est ta mère qui"
	line "l'a acheté?"
	done

Text_YourMonIsAdorable:
	text "Oh! Ton #MON"
	line "est adorable!"
	cont "Je veux le même!"
	done

Text_TellMomIfLeaving:
	text "Salut <PLAYER>!"
	line "Tu pars déjà?"

	para "Tu devrais préve-"
	line "nir ta petite"
	cont "maman."
	done

Text_CallMomOnGear:
	text "Appelle ta maman"
	line "avec ton #-"
	cont "MATOS, donne-lui"

	para "de tes nouvelles."
	done

Text_ElmDiscoveredNewMon:
	text "Yo, <PLAYER>!"

	para "Il paraît que le"
	line "PROF.ORME a"
	cont "découvert de nou-"
	cont "veaux #MON."
	done

VmTestSignText:
	text "BOURG GEON"

	para "La ville où"
	line "souffle le vent"
	cont "d'une nouvelle vie"
	done

VmTestElmsLabSignText:
	text "LABO #MON du"
	line "PROF.ORME"
	done

; ================================================================================================ Route 29
; maps/Route29.asm: Route29Tutorial1, without follow / stopfollow / loadwildmon / catchtutorial (Full set), which
; are replaced by the one fight the VM has (a stub) so that the script still reaches its debriefing

Route29Tutorial1:
	turnobject ROUTE29_COOLTRAINER_M1, UP
	showemote EMOTE_SHOCK, ROUTE29_COOLTRAINER_M1, 15
	applymovement ROUTE29_COOLTRAINER_M1, DudeMovementData1a
	turnobject PLAYER, LEFT
	setevent EVENT_DUDE_TALKED_TO_YOU
	opentext
	writetext CatchingTutorialIntroText
	yesorno
	iffalse Script_RefusedTutorial1
	closetext
	applymovement ROUTE29_COOLTRAINER_M1, DudeMovementData1b
	turnobject ROUTE29_COOLTRAINER_M1, UP
	opentext
	writetext CatchingTutorialDebriefText
	waitbutton
	closetext
	setscene SCENE_ROUTE29_NOOP
	setevent EVENT_LEARNED_TO_CATCH_POKEMON
	end

Script_RefusedTutorial1:
	writetext CatchingTutorialDeclinedText
	waitbutton
	closetext
	applymovement ROUTE29_COOLTRAINER_M1, DudeMovementData1b
	setscene SCENE_ROUTE29_NOOP
	end

; The walks are Crystal's shape on the free cells of Pallet Town (the dude is its fisher, at 11, 14): right 2 and down 1,
; and back up and left 2. Crystal's own data (up 4, right 2; left 2, down 4) leads into Pallet's houses.
DudeMovementData1a:
	step RIGHT
	step RIGHT
	step DOWN
	step_end

DudeMovementData1b:
	step UP
	step LEFT
	step LEFT
	step_end

CatchingTutorialIntroText:
	text "J'te connais toi."
	line "Combien de"
	cont "#MON as-tu"
	cont "attrapés?"

	para "Veux-tu que je te"
	line "montre comment"
	cont "attraper des"
	cont "#MON?"
	done

CatchingTutorialDebriefText:
	text "Voilà comment il"
	line "faut faire."

	para "Si tu affaiblis"
	line "d'abord le #-"
	cont "MON, il sera plus"
	cont "facile à attraper."
	done

CatchingTutorialDeclinedText:
	text "Oh. Bon."

	para "En tout cas, tu"
	line "dois beaucoup"
	cont "marcher pour"
	cont "attraper des"
	cont "#MON."
	done

; ================================================================================================ Elm's Lab
; maps/ElmsLab.asm: ElmsLabWalkUpToElmScript, whole

ElmsLabWalkUpToElmScript:
	applymovement PLAYER, ElmsLab_WalkUpToElmMovement
	showemote EMOTE_SHOCK, ELMSLAB_ELM, 15
	turnobject ELMSLAB_ELM, RIGHT
	opentext
	writetext ElmText_Intro
.MustSayYes:
	yesorno
	iftrue .ElmGetsEmail
	writetext ElmText_Refused
	sjump .MustSayYes

.ElmGetsEmail:
	writetext ElmText_Accepted
	promptbutton
	writetext ElmText_ResearchAmbitions
	waitbutton
	closetext
	playsound SFX_GLASS_TING
	pause 30
	showemote EMOTE_SHOCK, ELMSLAB_ELM, 10
	turnobject ELMSLAB_ELM, DOWN
	opentext
	writetext ElmText_GotAnEmail
	waitbutton
	closetext
	opentext
	turnobject ELMSLAB_ELM, RIGHT
	writetext ElmText_MissionFromMrPokemon
	waitbutton
	closetext
	applymovement ELMSLAB_ELM, ElmsLab_ElmToDefaultPositionMovement1
	turnobject PLAYER, UP
	applymovement ELMSLAB_ELM, ElmsLab_ElmToDefaultPositionMovement2
	turnobject PLAYER, RIGHT
	opentext
	writetext ElmText_ChooseAPokemon
	waitbutton
	setscene SCENE_ELMSLAB_CANT_LEAVE
	closetext
	end

ElmsLab_WalkUpToElmMovement:
	step UP
	step UP
	step UP
	step UP
	step UP
	step UP
	step UP
	turn_head LEFT
	step_end

ElmsLab_ElmToDefaultPositionMovement1:
	step UP
	step_end

ElmsLab_ElmToDefaultPositionMovement2:
	step RIGHT
	step RIGHT
	step UP
	turn_head DOWN
	step_end

ElmText_Intro:
	text "ORME: <PLAYER>!"
	line "Te voilà!"

	para "J'ai un service à"
	line "te demander."

	para "Je fais des"
	line "recherches sur"

	para "les #MON, mais"
	line "il me manque"
	cont "certains points."

	para "Vois-tu..."

	para "J'écris un article"
	line "pour une grande"
	cont "conférence."

	para "Mais certains"
	line "points restent"
	cont "mystérieux."

	para "Donc!"

	para "J'aimerais que tu"
	line "entraînes un de"

	para "mes nouveaux"
	line "#MON."
	done

ElmText_Accepted:
	text "Merci, <PLAYER>!"

	para "Tu es chic!"
	done

ElmText_Refused:
	text "Mais..."
	line "J'en ai besoin!"
	done

ElmText_ResearchAmbitions:
	text "Mes recherches"
	line "terminées, nous"

	para "en saurons un peu"
	line "plus sur le"
	cont "mystère des"
	cont "#MON."

	para "Et ça c'est pas"
	line "rien!"
	done

ElmText_GotAnEmail:
	text "Oh! J'ai reçu un"
	line "e-mail!"

	para "......"
	line "Hmm... Oui..."

	para "OK..."
	done

ElmText_MissionFromMrPokemon:
	text "Ecoute voir."

	para "J'ai un ami du nom"
	line "de M.#MON."

	para "Il découvre sans"
	line "cesse de drôles"
	cont "de trucs."

	para "Il vient de m'en-"
	line "voyer un e-mail"

	para "disant qu'il a"
	line "quelque chose à"
	cont "me montrer."

	para "C'est tentant mais"
	line "j'ai vraiment trop"
	cont "de travail..."

	para "Attends!"

	para "Je sais!"

	para "<PLAYER>, peux-tu"
	line "y aller pour moi?"
	done

ElmText_ChooseAPokemon:
	text "Je veux que tu"
	line "entraînes l'un"

	para "des #MON dans"
	line "ces BALLS."

	para "Il sera ton"
	line "nouvel ami,"
	cont "<PLAYER>!"

	para "Allez! Choisis!"
	done

; ================================================================================================ the far side
; Not a Crystal script: it crosses banks every way the VM allows (farwritetext, farscall, farsjump, a return from a far
; scall), and a battle after the call.

GXTestFarScript:
	opentext
	farwritetext GXTestFarText
	waitbutton
	closetext
	farscall GXTestFarSub
	ifequal 3, .Back
	end

.Back:
	setevent EVENT_GXVM_6
	farsjump GXTestFarEnd

; A trainer battle from a script in ROM (a script in WRAM would be wiped by the map reload after the battle).
GXTestBattleScript:
	loadtrainer YOUNGSTER, 1
	startbattle
	setevent EVENT_GXVM_6
	end

; A wild battle (12.3: loadwildmon, then startbattle waits for it like a trainer's)
GXTestWildScript:
	loadwildmon RATTATA, 5
	startbattle
	setevent EVENT_GXVM_6
	end

SECTION "GX Script Test Far", ROMX, BANK[$7a]

GXTestFarSub:
	setevent EVENT_GXVM_5
	setval 3
	end

GXTestFarEnd:
	setevent EVENT_GXVM_7
	end

GXTestFarText:
	text "Ce texte est dans"
	line "une autre banque."
	done
