; The std scripts (Lot 12.3, docs/script-vm.md "Std scripts"): jumpstd/callstd id -> GXStdScripts[id] = address, bank.
; The table is in the VM's section (it reads it with plain loads); the scripts and their texts are in their own bank below.
; The ids are Crystal's order (constants/johto_std_constants.asm). The scripts of the phone, the radio, the Bug-Catching
; Contest and the Rocket take-overs are GXStdParked (they end) until the converter (12.4) has their events: a script that
; jumps there does nothing, instead of breaking.

MACRO std_entry ; the script label
	dw \1
	db BANK(\1)
ENDM

GXStdScripts:
	table_width 3, GXStdScripts
	std_entry GXStdNurse ; PokecenterNurseScript
	std_entry GXStdDifficultBookshelf ; DifficultBookshelfScript
	std_entry GXStdPictureBookshelf ; PictureBookshelfScript
	std_entry GXStdMagazineBookshelf ; MagazineBookshelfScript
	std_entry GXStdTeamRocketOath ; TeamRocketOathScript
	std_entry GXStdIncenseBurner ; IncenseBurnerScript
	std_entry GXStdMerchandiseShelf ; MerchandiseShelfScript
	std_entry GXStdParked ; TownMapScript
	std_entry GXStdWindow ; WindowScript
	std_entry GXStdTV ; TVScript
	std_entry GXStdParked ; HomepageScript
	std_entry GXStdParked ; Radio1Script
	std_entry GXStdParked ; Radio2Script
	std_entry GXStdTrashCan ; TrashCanScript
	std_entry JohtoStrengthScript ; StrengthBoulderScript (Lot 15d: engine/overworld/johto_roam.asm)
	std_entry JWSmashRockScript ; SmashRockScript (Lot 14w: engine/overworld/johto_wild.asm)
	std_entry GXStdPokecenterSign ; PokecenterSignScript
	std_entry GXStdMartSign ; MartSignScript
	std_entry GXStdGoldenrodRockets ; GoldenrodRocketsScript (Lot 15c)
	std_entry GXStdRadioTowerRockets ; RadioTowerRocketsScript (Lot 15c)
	std_entry GXStdElevatorButton ; ElevatorButtonScript
	std_entry GXStdDayToText ; DayToTextScript
	std_entry GXStdParked ; BugContestResultsWarpScript
	std_entry GXStdParked ; BugContestResultsScript
	std_entry GXStdParked ; InitializeEventsScript
	std_entry GXStdParked ; AskNumber1MScript
	std_entry GXStdParked ; AskNumber2MScript
	std_entry GXStdParked ; RegisteredNumberMScript
	std_entry GXStdParked ; NumberAcceptedMScript
	std_entry GXStdParked ; NumberDeclinedMScript
	std_entry GXStdParked ; PhoneFullMScript
	std_entry GXStdParked ; RematchMScript
	std_entry GXStdParked ; GiftMScript
	std_entry GXStdParked ; PackFullMScript
	std_entry GXStdParked ; RematchGiftMScript
	std_entry GXStdParked ; AskNumber1FScript
	std_entry GXStdParked ; AskNumber2FScript
	std_entry GXStdParked ; RegisteredNumberFScript
	std_entry GXStdParked ; NumberAcceptedFScript
	std_entry GXStdParked ; NumberDeclinedFScript
	std_entry GXStdParked ; PhoneFullFScript
	std_entry GXStdParked ; RematchFScript
	std_entry GXStdParked ; GiftFScript
	std_entry GXStdParked ; PackFullFScript
	std_entry GXStdParked ; RematchGiftFScript
	std_entry GXStdParked ; GymStatue1Script
	std_entry GXStdParked ; GymStatue2Script
	std_entry GXStdReceiveItem ; ReceiveItemScript
	std_entry GXStdParked ; ReceiveTogepiEggScript
	std_entry GXStdPC ; PCScript
	std_entry GXStdParked ; GameCornerCoinVendorScript
	std_entry GXStdParked ; HappinessCheckScript
	assert_table_length NUM_STD_SCRIPTS


SECTION "Johto Std Scripts", ROMX

; a script Crystal gives to the phone, the radio or a story that Johto has not got yet: it ends
GXStdParked:
	end

; Lot 15c (docs/johto-story-c.md): the Rocket take-overs of Crystal, called by a gym leader's script (the 6th and the 7th Johto badge).
; Goldenrod: the Rockets take the streets (their objects show). The Radio Tower: the Rockets take the Tower, the civilians of Goldenrod are
; gone, the Tower's shutter closes again, Mahogany's merchant no longer blocks the east; and the broadcast calls Giovanni back (the
; Rocket executive of the Tower says so himself, RadioTower5F). Crystal's phone call of the weird broadcast is replaced by the text.
GXStdGoldenrodRockets:
	clearevent EVENT_GOLDENROD_CITY_ROCKET_TAKEOVER
	end

GXStdRadioTowerRockets:
	setflag ENGINE_ROCKETS_IN_RADIO_TOWER
	setevent EVENT_GOLDENROD_CITY_CIVILIANS
	setevent EVENT_RADIO_TOWER_BLACKBELT_BLOCKS_STAIRS
	clearevent EVENT_RADIO_TOWER_ROCKET_TAKEOVER
	clearevent EVENT_USED_THE_CARD_KEY_IN_THE_RADIO_TOWER
	setevent EVENT_MAHOGANY_TOWN_POKEFAN_M_BLOCKS_EAST
	setmapscene SCENE_SLOT_MAHOGANY_TOWN, SCENE_MAHOGANYTOWN_NOOP
	opentext
	writetext RadioTowerBroadcastText
	waitbutton
	closetext
	end

GXStdNurse: ; Crystal's PokecenterNurseScript (no Pokecom variants, no Pokerus: GX has none)
	opentext
	checktime MORN
	iftrue .morn
	checktime DAY
	iftrue .day
	writetext NurseNiteText
	sjump .greeted
.morn
	writetext NurseMornText
	sjump .greeted
.day
	writetext NurseDayText
.greeted
	promptbutton
	writetext NurseAskHealText
	yesorno
	iffalse .done
	special SPECIAL_SET_BLACKOUT_POINT
	writetext NurseTakePokemonText
	pause 20
	turnobject LAST_TALKED, LEFT
	pause 10
	special SPECIAL_HEAL_PARTY
	playmusic MUSIC_NONE
	special SPECIAL_HEAL_MACHINE_ANIM
	pause 30
	special SPECIAL_RESTART_MAP_MUSIC
	turnobject LAST_TALKED, DOWN
	pause 10
	writetext NurseReturnPokemonText
	pause 20
.done
	writetext NurseGoodbyeText
	turnobject LAST_TALKED, UP
	pause 10
	turnobject LAST_TALKED, DOWN
	pause 10
	waitbutton
	closetext
	end

GXStdDifficultBookshelf:
	jumptext DifficultBookshelfText

GXStdPictureBookshelf:
	jumptext PictureBookshelfText

GXStdMagazineBookshelf:
	jumptext MagazineBookshelfText

GXStdTeamRocketOath:
	jumptext TeamRocketOathText

GXStdIncenseBurner:
	jumptext IncenseBurnerText

GXStdMerchandiseShelf:
	jumptext MerchandiseShelfText

GXStdWindow:
	jumptext WindowText

GXStdTV:
	jumptext TVText

GXStdTrashCan:
	jumptext TrashCanText

GXStdPokecenterSign:
	jumptext PokecenterSignText

GXStdMartSign:
	jumptext JohtoMartSignText

GXStdPC:
	opentext
	special SPECIAL_POKECENTER_PC
	closetext
	end

GXStdElevatorButton:
	playsound SFX_SWITCH
	pause 15
	playsound SFX_SWITCH
	end

; the weekday's name in string buffer 3 (Crystal's DayToTextScript)
GXStdDayToText:
	readvar VAR_WEEKDAY
	ifequal 1, .monday
	ifequal 2, .tuesday
	ifequal 3, .wednesday
	ifequal 4, .thursday
	ifequal 5, .friday
	ifequal 6, .saturday
	getstring STRING_BUFFER_3, .sundayText
	end
.monday
	getstring STRING_BUFFER_3, .mondayText
	end
.tuesday
	getstring STRING_BUFFER_3, .tuesdayText
	end
.wednesday
	getstring STRING_BUFFER_3, .wednesdayText
	end
.thursday
	getstring STRING_BUFFER_3, .thursdayText
	end
.friday
	getstring STRING_BUFFER_3, .fridayText
	end
.saturday
	getstring STRING_BUFFER_3, .saturdayText
	end
.sundayText
	db "DIMANCHE@"
.mondayText
	db "LUNDI@"
.tuesdayText
	db "MARDI@"
.wednesdayText
	db "MERCREDI@"
.thursdayText
	db "JEUDI@"
.fridayText
	db "VENDREDI@"
.saturdayText
	db "SAMEDI@"

; The item of the last giveitem (the script var is 1 when it went in), announced with the receive jingle (Crystal's
; ReceiveItemScript: the name is in string buffer 4).
GXStdReceiveItem:
	opentext
	writetext ReceivedItemText
	playsound SFX_GET_ITEM_1
	waitsfx
	itemnotify
	closetext
	end

; The item ball (Crystal's FindItemInBallScript): wGXScriptTrainerHdr names `item, quantity` in the map's bank; the item
; disappears (its event flag, its hidden bit) once it is in the bag.
GXStdItemBall:
	callasm GXItemBallGive
	iffalse .bagFull
	disappear LAST_TALKED
	opentext
	writetext ReceivedItemText
	playsound SFX_GET_ITEM_1
	waitsfx
	itemnotify
	closetext
	end
.bagFull
	opentext
	pocketisfull
	closetext
	end

; A hidden item (BGEVENT_ITEM): `flag, item` in the map's bank; the flag says it was found.
GXStdHiddenItem:
	callasm GXHiddenItemGive
	iffalse .bagFull
	opentext
	writetext GXFoundItemText
	playsound SFX_GET_ITEM_1
	waitsfx
	itemnotify
	closetext
	end
.bagFull
	opentext
	pocketisfull
	closetext
	end

; Crystal FR's _PlayerFoundItemText (pokecrystal-mobile-fra, data/text/common_1.asm), full stop included
GXFoundItemText:
	text "<PLAYER> trouve"
	line "@"
	text_ram wStringBuffer4
	text "."
	done

; Crystal's trainer scripts (engine/events/trainer_scripts.asm): the header is wGXScriptTrainerHdr, the trainer is the last
; talked-to object. Talking: face him, the beaten trainer only talks; else the battle. Sight: the trainer's script, which
; starts with the surprise and the walk (GXS2_ENGAGED).
GXStdTalkToTrainer:
	faceplayer
	trainerflagaction CHECK_FLAG
	iftrue GXStdAlreadyBeaten
	loadtemptrainer
	sjump GXStdTrainerBattle

GXStdSeenByTrainer:
	loadtemptrainer
	showemote EMOTE_SHOCK, LAST_TALKED, 30
	trainerwalk
	faceobject PLAYER, LAST_TALKED
	faceobject LAST_TALKED, PLAYER
	sjump GXStdTrainerBattle

GXStdTrainerBattle:
	opentext
	trainertext TRAINERTEXT_SEEN
	waitbutton
	closetext
	startbattle
	reloadmapafterbattle
	trainerflagaction SET_FLAG

GXStdAlreadyBeaten:
	scripttalkafter

; Crystal's FruitTreeScript (engine/events/fruit_trees.asm): the tree is wGXScriptFruit (1-based), its flag a bit of the Johto block
GXStdFruitTree:
	callasm GXFruitTreeItem
	opentext
	writetext FruitBearingTreeText
	promptbutton
	callasm GXFruitTreeCheck
	iffalse .fruit
	writetext GXNothingHereText
	waitbutton
	sjump .end
.fruit
	writetext HeyItsFruitText
	callasm GXFruitTreeGive
	iffalse .packFull
	promptbutton
	writetext ObtainedFruitText
	playsound SFX_GET_ITEM_1
	waitsfx
	itemnotify
	sjump .end
.packFull
	promptbutton
	writetext FruitPackIsFullText
	waitbutton
.end
	closetext
	end

INCLUDE "data/text/johto_std_text.asm"
