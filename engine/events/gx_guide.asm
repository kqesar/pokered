; GX guide, behind the counter of Celadon Dept. Store 4F: a menu of topics about
; what GX adds, for players who never read the docs. See docs/gx-guide.md.
; Text lines stay within 17 characters: the ▼ of a text wait is drawn over the
; 18th column of the bottom line.

GXGuide::
	ld hl, GXGuideIntroText
	call PrintText
.menu
	ld hl, GXGuideWhichTopicText
	call PrintText
	xor a
	ld [wCurrentMenuItem], a
	ld [wLastMenuItem], a
	ld a, PAD_A | PAD_B
	ld [wMenuWatchedKeys], a
	ld a, NUM_GX_GUIDE_TOPICS ; the last item is CANCEL
	ld [wMaxMenuItem], a
	ld a, 1
	ld [wTopMenuItemY], a
	ld a, 11
	ld [wTopMenuItemX], a
	ld hl, wStatusFlags5
	set BIT_NO_TEXT_DELAY, [hl]
; on the right, like the START menu: the player's sprite stays clear of it
	hlcoord 10, 0
	lb bc, NUM_GX_GUIDE_TOPICS + 1, 8
	call TextBoxBorder
	ld hl, hUILayoutFlags
	set BIT_SINGLE_SPACED_LINES, [hl]
	hlcoord 12, 1
	ld de, GXGuideTopicsText
	call PlaceString
	ld hl, hUILayoutFlags
	res BIT_SINGLE_SPACED_LINES, [hl]
	call UpdateSprites ; hide the sprites behind the box
	ld hl, wStatusFlags5
	res BIT_NO_TEXT_DELAY, [hl]
	ld hl, hUILayoutFlags
	set BIT_DOUBLE_SPACED_MENU, [hl] ; (despite its name: one row per item)
	call HandleMenuInput
	ld hl, hUILayoutFlags
	res BIT_DOUBLE_SPACED_MENU, [hl]
	bit B_PAD_B, a
	jr nz, .bye
	ld a, [wCurrentMenuItem]
	cp NUM_GX_GUIDE_TOPICS
	jr z, .bye
	add a
	ld c, a
	ld b, 0
	ld hl, GXGuideTopicTexts
	add hl, bc
	ld a, [hli]
	ld h, [hl]
	ld l, a
	call PrintText
	jr .menu
.bye
	ld hl, GXGuideByeText
	jp PrintText

GXGuideTopicTexts:
	dw GXGuideItemsText
	dw GXGuideBattleText
	dw GXGuideOptionsText
	dw GXGuideStatusText
	dw GXGuideExtrasText
	dw GXGuideLeagueText
DEF NUM_GX_GUIDE_TOPICS EQU (@ - GXGuideTopicTexts) / 2

GXGuideTopicsText:
	db   "ITEMS"
	next "BATTLE"
	next "OPTIONS"
	next "STATUS"
	next "EXTRAS"
	next "LEAGUE"
	next "CANCEL@"

GXGuideIntroText:
	text "I'm the GX GUIDE!"
	line "I know all about"
	cont "what's new here."
	prompt

GXGuideWhichTopicText:
	text "What do you want"
	line "to know about?"
	done

GXGuideByeText:
	text "Come back if you"
	line "forget anything!"
	done

GXGuideItemsText:
	text "The stones and"
	line "items sold here"
	cont "evolve #MON."
	para "Use them like a"
	line "FIRE STONE."
	cont "The CABLE LINK"
	cont "evolves trade"
	cont "#MON, too!"
	para "The TM CASE in"
	line "the bag lists"
	cont "your TMs and HMs"
	cont "with their moves."
	para "#DEX DATA"
	line "pages show how"
	cont "each one evolves."
	prompt

GXGuideBattleText:
	text "In FIGHT menus,"
	line "P: physical move,"
	cont "S: special move,"
	cont "-: status move."
	para "! means super"
	line "effective, ▼ not"
	cont "very effective,"
	cont "× no effect."
	para "ALPHA #MON are"
	line "rare and strong:"
	cont "perfect DVs and"
	cont "more EXP. Catch"
	cont "them!"
	para "After the LEAGUE,"
	line "OAK's KEY STONE"
	cont "and a MEGA STONE"
	cont "let #MON MEGA"
	cont "EVOLVE: START in"
	cont "the FIGHT menu."
	para "OPTION page 3"
	line "sets the BATTLE"
	cont "RULES: MODERN or"
	cont "GEN 1."
	prompt

GXGuideOptionsText:
	text "OPTION has four"
	line "pages: bike and"
	cont "surf music,"
	cont "sprite and color"
	cont "styles, BATTLE"
	cont "RULES, EXP."
	cont "SHARE, OVERWORLD"
	cont "FPS and FOLLOWER"
	cont "#MON."
	para "With EXP. SHARE"
	line "ON, the whole"
	cont "party gets EXP."
	para "OVERWORLD FPS 60"
	line "makes the map"
	cont "scroll smoothly."
	para "Your lead #MON"
	line "walks with you."
	cont "Face it, press A!"
	prompt

GXGuideStatusText:
	text "On STATS pages,"
	line "press SELECT to"
	cont "see the DVs."
	para "#DEX DATA has"
	line "more pages: press"
	cont "A for base stats"
	cont "and evolutions."
	para "A shiny #MON"
	line "sparkles when it"
	cont "enters battle!"
	para "Complete the"
	line "#DEX: the GAME"
	cont "DESIGNER gives a"
	cont "SHINY CHARM!"
	prompt

GXGuideExtrasText:
	text "MR.PSYCHIC's"
	line "house in SAFFRON"
	cont "teaches new"
	cont "moves, reminds"
	cont "old ones and"
	cont "deletes moves."
	para "The DAY CARE on"
	line "ROUTE 5 trains"
	cont "faster for each"
	cont "BADGE you have."
	para "TMs can be used"
	line "again and again!"
	para "Own an HM and"
	line "#MON that can"
	cont "learn it use it"
	cont "in the field. No"
	cont "need to teach it!"
	para "BILL adds a PC"
	line "to the START"
	cont "menu: use it"
	cont "anywhere!"
	para "Hold B to surf"
	line "faster!"
	prompt

GXGuideLeagueText:
	text "After the LEAGUE,"
	line "the ELITE FOUR"
	cont "fight with new"
	cont "teams."
	para "In the lobby, a"
	line "BATTLE MANIAC and"
	cont "PROF.OAK want to"
	cont "battle you too!"
	para "The CINNABAR LAB"
	line "has a gift for"
	cont "fossil fans."
	prompt
