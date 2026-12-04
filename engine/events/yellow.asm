; Yellow ("JAUNE"), the straw-hat healer of the manga Pokémon: La Grande Aventure (Hidenori Kusaka, Mato), docs/yellow.md.
; Lives in the "Clock" section: it reads the happiness tiers and their texts (happiness_events.asm) with plain calls and
; shares RefreshDailyFlags with Daisy and the haircut brothers. Every entry point is reached with callfar from a map
; text script (which then ends with TextScriptEnd) or from a map script (the toggles).
;
;   before the League   the "boy" in the Viridian Forest heals the party and tells each Pokémon's nature and happiness
;   after the League    she says she is a girl, and fights once a day (the generated battle of the Indigo lobby, class YELLOW)
;   her uncle           the Vermilion old-rod fisherman: on the quay with her in the morning, a DODUO after the League
;   PETER               after a rematch won against him she waits once at the Indigo Plateau entrance

DEF YELLOW_GIFT_LEVEL   EQU 30 ; the DODUO of her uncle: two levels short of its evolution
DEF YELLOW_PARTY_NUMBER EQU 1  ; the only party of the class YELLOW

; ------------------------------------------------------------------------------------------------- objects by time

; d = a toggle index, e = 1 to show the object, 0 to hide it. Does nothing when it is already so: the map scripts call
; it every frame, the time of day being the only thing that changes while the player stays on the map.
YellowSyncObject:
	ld hl, wToggleableObjectFlags
	ld a, d
	srl a
	srl a
	srl a
	ld c, a
	ld b, 0
	add hl, bc
	ld a, d
	and 7
	ld b, a
	inc b
	ld c, 1
.shift
	dec b
	jr z, .shifted
	sla c
	jr .shift
.shifted
	ld a, [hl]
	and c ; nz: hidden
	jr z, .shown
	ld a, e
	and a
	ret z ; hidden and wanted so
	jr .change
.shown
	ld a, e
	and a
	ret nz ; shown and wanted so
.change
	ld a, d
	ld [wToggleableObjectIndex], a
	ld a, e
	and a
	jr z, .hide
	predef_jump ShowObject
.hide
	predef_jump HideObject

; The quay of Vermilion City: she and her uncle fish there in the morning (04:00-09:59).
YellowSyncVermilion::
	ld a, [wTimeOfDay]
	ld e, 0
	and a ; MORN_F
	jr nz, .set
	inc e
.set
	ld d, TOGGLE_VERMILION_CITY_YELLOW
	push de
	call YellowSyncObject
	pop de
	ld d, TOGGLE_VERMILION_CITY_FISHING_GURU
	jr YellowSyncObject

; His house: he is there when he is not on the quay.
YellowSyncVermilionHouse::
	ld a, [wTimeOfDay]
	ld e, 1
	and a
	jr nz, .set
	dec e
.set
	ld d, TOGGLE_VERMILION_OLD_ROD_HOUSE_FISHING_GURU
	jr YellowSyncObject

; The Indigo Plateau entrance: she waits there from the rematch won against PETER until she has told her story.
YellowSyncPlateau::
	ld e, 0
	CheckEvent EVENT_YELLOW_PETER_WAITING
	jr z, .set
	CheckEvent EVENT_YELLOW_PETER_TOLD
	jr nz, .set
	inc e
.set
	ld d, TOGGLE_INDIGO_PLATEAU_YELLOW
	jr YellowSyncObject

; ------------------------------------------------------------------------------------------------- the forest

YellowForestTalk::
	call YellowRevealIfNeeded
	CheckEvent EVENT_BEAT_ELITE_FOUR
	jr nz, .afterLeague
	CheckEvent EVENT_YELLOW_MET
	jr nz, .known
	ld hl, YellowFirstText
	call PrintText
	SetEvent EVENT_YELLOW_MET
.known
	ld hl, YellowGreetingText
	ld b, 3 ; SOIGNER, PENSEES, RETOUR
	jr YellowMenuLoop
.afterLeague
	ld hl, YellowGreetingLeagueText
	ld b, 4 ; SOIGNER, PENSEES, COMBAT, RETOUR

; hl = the question, b = the number of entries (the last one is RETOUR)
YellowMenuLoop:
.again
	push bc
	call PrintText
	pop bc
	push bc
	call YellowChoose
	pop bc
	ld c, a
	ld a, b
	dec a
	cp c
	jr z, .bye
	ld a, c
	and a
	jr z, .heal
	dec a
	jr z, .minds
	jp YellowCombat
.heal
	push bc
	call YellowHeal
	pop bc
	jr .more
.minds
	push bc
	call YellowReadMinds
	pop bc
.more
	ld hl, YellowMoreText
	jr .again
.bye
	ld hl, YellowByeText
	jp PrintText

; b = the number of entries (3 or 4). Out: a = the one chosen (b - 1: RETOUR, also B). The box goes away again.
YellowChoose:
	push bc
	call SaveScreenTilesToBuffer2
	pop bc
	push bc
	xor a
	ld [wCurrentMenuItem], a
	ld [wLastMenuItem], a
	ld a, PAD_A | PAD_B
	ld [wMenuWatchedKeys], a
	ld a, b
	dec a
	ld [wMaxMenuItem], a
	ld a, 1
	ld [wTopMenuItemY], a
	ld a, 11
	ld [wTopMenuItemX], a
	ld hl, wStatusFlags5
	set BIT_NO_TEXT_DELAY, [hl]
	ld c, 8
	hlcoord 10, 0
	call TextBoxBorder ; b = the entries: one row each
	ld hl, hUILayoutFlags
	set BIT_SINGLE_SPACED_LINES, [hl]
	hlcoord 12, 1
	pop bc
	push bc
	ld a, b
	ld de, YellowMenu3Text
	cp 3
	jr z, .place
	ld de, YellowMenu4Text
.place
	call PlaceString
	ld hl, hUILayoutFlags
	res BIT_SINGLE_SPACED_LINES, [hl]
	call UpdateSprites
	ld hl, wStatusFlags5
	res BIT_NO_TEXT_DELAY, [hl]
	ld hl, hUILayoutFlags
	set BIT_DOUBLE_SPACED_MENU, [hl] ; (despite its name: one row per item)
	call HandleMenuInput
	ld hl, hUILayoutFlags
	res BIT_DOUBLE_SPACED_MENU, [hl]
	pop bc
	bit B_PAD_B, a
	ld a, [wCurrentMenuItem]
	jr z, .chosen
	ld a, b
	dec a ; B: RETOUR
.chosen
	push af
	call LoadScreenTilesFromBuffer2
	call UpdateSprites
	pop af
	ret

YellowMenu3Text:
	db   "SOIGNER"
	next "PENSEES"
	next "RETOUR@"

YellowMenu4Text:
	db   "SOIGNER"
	next "PENSEES"
	next "COMBAT"
	next "RETOUR@"

; Her power: the party is healed as in a Pokémon Center (and her mother's bed), then she dozes off for a second.
YellowHeal:
	ld hl, YellowHealText
	call PrintText
	call GBFadeOutToWhite
	call ReloadMapData
	predef HealParty
	ld a, MUSIC_PKMN_HEALED
	call PlayMusic
	call WaitForSongToFinish
	ld a, [wMapMusicSoundID]
	call PlayMusic
	call GBFadeInFromWhite
	ld hl, YellowHealedText
	jp PrintText

; Her other power: she reads what each Pokémon feels. The nature comes from the status screen's table (NatureNames) and
; the happiness from the Fan Club rater's six tiers and texts.
YellowReadMinds:
	ld hl, YellowMindsText
	call PrintText
	xor a
	ld [wWhichPokemon], a
.loop
	ld a, [wWhichPokemon]
	ld c, a
	ld b, 0
	ld hl, wPartySpecies ; species-lo ok (EGG test of the list)
	add hl, bc
	ld a, [hl]
	cp EGG
	jr z, .egg
	call GetPartyMonName2 ; wNameBuffer
; the nature, as GetLoadedMonNature reads it: 0 (HARDI) if the byte is not one
	ld a, [wWhichPokemon]
	ld hl, wPartyMon1 + MON_NATURE
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld a, [hl]
	bit BIT_NATURE_V4, a
	jr nz, .hasNature
	xor a
.hasNature
	and NATURE_MASK
	cp NUM_NATURES
	jr c, .validNature
	xor a
.validNature
	ld l, a
	ld h, 0
	ASSERT NATURE_NAME_LENGTH == 8
	add hl, hl
	add hl, hl
	add hl, hl
	ld de, NatureNames
	add hl, de
	ld de, wStringBuffer
	ld bc, NATURE_NAME_LENGTH
	ld a, BANK(NatureNames)
	call FarCopyData
	ld hl, YellowNatureText
	call PrintText
; the happiness
	ld a, [wWhichPokemon]
	ld hl, wPartyMon1Happiness
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld a, [hl]
	call GetHappinessTier
	ld hl, HappinessRaterTexts
	call GetTableWord
	call PrintText
	call WaitForTextScrollButtonPress
	jr .next
.egg
	ld hl, YellowEggText
	call PrintText
.next
	ld a, [wWhichPokemon]
	inc a
	ld [wWhichPokemon], a
	ld hl, wPartyCount
	cp [hl]
	jr c, .loop
	ret

; After the League: the fight, once a day (the daily flag is set when it starts, won or lost). A generated battle, as
; the lobby's: no trainer header, so the map script must clear BIT_TALKED_TO_TRAINER and BIT_PRINT_END_BATTLE_TEXT
; once back on the map; it knows the battle has started by wCurOpponent.
YellowCombat:
	call RefreshDailyFlags
	ld a, [wDailyFlags]
	bit BIT_DAILY_YELLOW, a
	jr nz, .tired
	ld hl, YellowChallengeText
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jr nz, .no
	SetEvent EVENT_YELLOW_BATTLED
	ld hl, wDailyFlags
	set BIT_DAILY_YELLOW, [hl]
	ld a, YELLOW
	ld [wTrainerClass], a
	ld a, OPPONENT_TRAINER
	ld [wCurOpponent], a ; species-lo ok: the marker OPPONENT_TRAINER, not a species
	ld a, YELLOW_PARTY_NUMBER
	ld [wTrainerNo], a
	ld hl, wStatusFlags3
	set BIT_TALKED_TO_TRAINER, [hl]
	set BIT_PRINT_END_BATTLE_TEXT, [hl]
	ld hl, YellowWinText
	ld de, YellowLoseText
	call SaveEndBattleTextPointers
	ld hl, YellowGoText
	jp PrintText
.tired
	ld hl, YellowTiredText
	jp PrintText
.no
	ld hl, YellowByeText
	jp PrintText

; Once the League is beaten and she has not yet said so: the secret, wherever the player meets her first.
YellowRevealIfNeeded:
	CheckEvent EVENT_BEAT_ELITE_FOUR
	ret z
	CheckEvent EVENT_YELLOW_REVEALED
	ret nz
	ld hl, YellowRevealText
	call PrintText
	SetEvent EVENT_YELLOW_MET
	SetEvent EVENT_YELLOW_REVEALED
	ret

; ------------------------------------------------------------------------------------------------- Vermilion

; She fishes next to her uncle in the morning.
YellowQuayTalk::
	call YellowRevealIfNeeded
	ld hl, YellowQuayBoyText
	CheckEvent EVENT_BEAT_ELITE_FOUR
	jr z, .say
	ld hl, YellowQuayGirlText
.say
	jp PrintText

; The old-rod fisherman, on his quay or in his house (the texts differ, the rest is the same: the rod first, then, once the
; League is beaten, the DODUO for the player). hl = three texts: the boy before the League, the gift, the talk after it.
YellowUncleHouseTalk::
	ld hl, YellowUncleHouseTexts
	jr YellowUncleTalk

YellowUncleQuayTalk::
	ld hl, YellowUncleQuayTexts
YellowUncleTalk:
	push hl
	ld a, [wStatusFlags1]
	bit BIT_GOT_OLD_ROD, a
	jr z, .rod
	ld b, 0
	CheckEvent EVENT_BEAT_ELITE_FOUR
	jr z, .say
	inc b
	CheckEvent EVENT_YELLOW_GOT_DODUO
	jr z, .say
	inc b
.say
	pop hl
	push bc
	ld a, b
	call GetTableWord
	call PrintText
	pop bc
	ld a, b
	cp 1
	ret nz
; the gift
	lb bc, DODUO, YELLOW_GIFT_LEVEL ; species-lo ok (a Kanto species: GivePokemon passes the high byte 0)
	call GivePokemon
	jr nc, .noRoom
	ld a, [wAddedToParty]
	and a
	call z, WaitForTextScrollButtonPress
	call EnableAutoTextBoxDrawing
	SetEvent EVENT_YELLOW_GOT_DODUO
	ld hl, YellowUncleGiftDoneText
	jp PrintText
.noRoom
	ld hl, YellowUncleNoRoomText
	jp PrintText
; the old rod, as before (it was the house's text script)
.rod
	pop hl
	ld hl, YellowRodOfferText
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jr nz, .refused
	lb bc, OLD_ROD, 1
	call GiveItem
	jr nc, .bagFull
	ld hl, wStatusFlags1
	set BIT_GOT_OLD_ROD, [hl]
	ld hl, YellowRodTakeThisText
	jp PrintText
.bagFull
	ld hl, YellowRodNoRoomText
	jp PrintText
.refused
	ld hl, YellowRodRefusedText
	jp PrintText

YellowUncleHouseTexts:
	dw YellowUncleHouseBoyText
	dw YellowUncleGiftText
	dw YellowUncleHouseAfterText

YellowUncleQuayTexts:
	dw YellowUncleQuayBoyText
	dw YellowUncleGiftText
	dw YellowUncleQuayAfterText

YellowRodOfferText:
	text_far _VermilionOldRodHouseFishingGuruDoYouLikeToFishText
	text_end

YellowRodTakeThisText:
	text_far _VermilionOldRodHouseFishingGuruTakeThisText
	sound_get_item_1
	text_far _VermilionOldRodHouseFishingGuruFishingIsAWayOfLifeText
	text_end

YellowRodRefusedText:
	text_far _VermilionOldRodHouseFishingGuruThatsSoDisappointingText
	text_end

YellowRodNoRoomText:
	text_far _VermilionOldRodHouseFishingGuruNoRoomText
	text_end

; ------------------------------------------------------------------------------------------------- Indigo Plateau

YellowPlateauTalk::
	call YellowRevealIfNeeded
	ld hl, YellowPlateauText
	call PrintText
	SetEvent EVENT_YELLOW_PETER_TOLD
	ret

; ------------------------------------------------------------------------------------------------- texts
; Her lines before the League are those of a boy (no feminine agreement), after it she speaks as herself. Every line
; stays within 17 characters: the ▼ of a text wait is drawn over the 18th column of the bottom line.

YellowFirstText:
	text "Oh, salut!"
	line "Je suis ici pour"
	cont "les #MON de la"
	cont "forêt."
	para "Ils se confient à"
	line "moi. Je sens ce"
	cont "qu'ils éprouvent."
	para "Je peux aussi les"
	line "soigner. Ca me"
	cont "fatigue, mais ça"
	cont "me fait plaisir!"
	prompt

YellowGreetingText:
	text "Salut, <PLAYER>!"
	line "Un coup de main"
	cont "pour tes #MON?"
	done

YellowGreetingLeagueText:
	text "Salut, <PLAYER>!"
	line "Soins, pensées"
	cont "ou combat?"
	done

YellowMoreText:
	text "Autre chose?"
	done

YellowByeText:
	text "A bientôt!"
	line "Les #MON de la"
	cont "forêt t'attendent."
	done

YellowHealText:
	text "Donne-moi tes"
	line "#MON..."
	cont "Ne bouge pas."
	prompt

YellowHealedText:
	text "Voilà! Ils sont"
	line "en pleine forme!"
	para "Pfff... Soigner"
	line "me fatigue un"
	cont "peu..."
	para "Hein? J'ai fermé"
	line "les yeux une"
	cont "seconde..."
	prompt

YellowMindsText:
	text "Voyons ce que"
	line "ressentent tes"
	cont "#MON..."
	prompt

YellowNatureText:
	text_ram wNameBuffer
	text "..."
	line "Sa nature:"
	cont "@"
	text_ram wStringBuffer
	text "."
	prompt

YellowEggText:
	text "Cet OEUF..."
	line "J'y entends un"
	cont "petit coeur."
	prompt

YellowRevealText:
	text "<PLAYER>!"
	line "Je t'ai suivi de"
	cont "loin jusqu'à la"
	cont "LIGUE."
	para "Te voilà CHAMPION!"
	line "Bravo à toi!"
	para "Il faut que je te"
	line "dise un secret."
	para "Je ne suis pas un"
	line "garçon... Je suis"
	cont "une fille!"
	para "Je me déguisais"
	line "pour voyager"
	cont "tranquille."
	para "Je m'appelle JAUNE."
	line "Les #MON de la"
	cont "forêt m'ont tout"
	cont "appris."
	prompt

YellowChallengeText:
	text "Mes #MON ont"
	line "bien grandi."
	cont "Un combat?"
	done

YellowGoText:
	text "Allez, CHUCHU!"
	line "En avant!"
	done

YellowTiredText:
	text "Mes #MON sont"
	line "épuisés. Ils ont"
	cont "besoin de repos."
	cont "Reviens demain!"
	done

YellowWinText:
	text "Bravo, <PLAYER>!"
	line "On a tout donné."
	cont "Merci!"
	prompt

YellowLoseText:
	text "CHUCHU et les"
	line "autres sont en"
	cont "pleine forme!"
	prompt

YellowQuayBoyText:
	text "Chut! Les poissons"
	line "se méfient..."
	para "C'est mon oncle"
	line "qui m'a appris à"
	cont "pêcher."
	para "Et c'est lui qui"
	line "m'a donné mon"
	cont "DODUO!"
	done

YellowQuayGirlText:
	text "Chut!... Ah,"
	line "<PLAYER>!"
	para "Le matin, je pêche"
	line "avec mon oncle."
	cont "C'est notre"
	cont "moment à nous."
	para "CHUCHU et DODOUNET"
	line "adorent regarder"
	cont "le flotteur."
	done

YellowUncleHouseBoyText:
	text "B'jour à toi,"
	line "<PLAYER>!"
	cont "Ca mord? Hein?"
	para "Tu as croisé le"
	line "petit au chapeau"
	cont "de paille? C'est"
	cont "mon... neveu!"
	cont "Euh... enfin..."
	para "Chut! Pas un mot!"
	done

YellowUncleQuayBoyText:
	text "Chut! Tu vas"
	line "faire fuir les"
	cont "poissons!"
	para "Le petit à côté de"
	line "moi? C'est mon..."
	cont "neveu!"
	cont "Euh... enfin..."
	para "Pas un mot, hein?"
	done

YellowUncleGiftText:
	text "<PLAYER>! Alors"
	line "c'est toi, le"
	cont "CHAMPION!"
	para "Ma nièce JAUNE m'a"
	line "tout raconté."
	cont "Oui, ma NIECE!"
	cont "Plus besoin de"
	cont "cacher ça!"
	para "Prends ce DODUO."
	line "J'en avais donné"
	cont "un pareil à elle."
	prompt

YellowUncleGiftDoneText:
	text "Prends-en soin!"
	line "Elle a appelé le"
	cont "sien DODOUNET."
	done

YellowUncleNoRoomText:
	text "Oh... Tes BOITES"
	line "sont pleines!"
	cont "Fais de la place"
	cont "et reviens me"
	cont "voir."
	done

YellowUncleHouseAfterText:
	text "B'jour, <PLAYER>!"
	line "Ma nièce JAUNE"
	cont "pêche avec moi,"
	cont "le matin au port."
	para "Passe la saluer!"
	done

YellowUncleQuayAfterText:
	text "Ca mord? Hein?"
	line "Hein?"
	para "Ma nièce a fait"
	line "des progrès. Elle"
	cont "tient ça de moi!"
	done

YellowPlateauText:
	text "J'ai entendu dire"
	line "que tu avais"
	cont "encore battu"
	cont "PETER."
	para "Moi aussi, j'ai"
	line "affronté PETER,"
	cont "sur une île."
	para "Il voulait user"
	line "d'un #MON"
	cont "légendaire pour"
	cont "détruire les"
	cont "hommes."
	para "Mes #MON ont"
	line "tous évolué"
	cont "pendant le"
	cont "combat: CHENIPOU,"
	cont "RATTINOU,"
	cont "DODOUNET..."
	para "Ils ont tout donné"
	line "pour protéger"
	cont "ceux qu'ils"
	cont "aiment."
	para "Bon, je retourne"
	line "dans ma forêt."
	cont "Viens me voir:"
	cont "on se battra!"
	done

_YellowMomText::
	text "MERE: Au fait,"
	line "on m'a parlé d'un"
	cont "garçon au chapeau"
	cont "de paille."
	para "Il soigne les"
	line "#MON dans la"
	cont "FORET DE JADE."
	para "Il a demandé des"
	line "nouvelles du"
	cont "CHAMPION. Va donc"
	cont "lui rendre visite!"
	done

_YellowRumourCityText::
	text "Tu sais? On dit"
	line "qu'un garçon au"
	cont "chapeau de paille"
	cont "aide les #MON"
	cont "dans la FORET."
	para "Il s'endort"
	line "n'importe où."
	cont "Passe le voir!"
	done

_YellowRumourGateText::
	text "Au fait, mon"
	line "poussin, un"
	cont "garçon au chapeau"
	cont "de paille demande"
	cont "après le CHAMPION"
	cont "dans la FORET DE"
	cont "JADE. Va le voir!"
	done
