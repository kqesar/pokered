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
	db   "OBJETS"
	next "COMBAT"
	next "OPTION"
	next "STATS"
	next "EXTRAS"
	next "LIGUE"
	next "RETOUR@"

GXGuideIntroText:
	text "Je suis le"
	line "GUIDE GX! Je sais"
	cont "tout sur les"
	cont "nouveautés ici."
	prompt

GXGuideWhichTopicText:
	text "Que veux-tu"
	line "savoir?"
	done

GXGuideByeText:
	text "Reviens si tu"
	line "oublies quelque"
	cont "chose!"
	done

GXGuideItemsText:
	text "Les pierres et"
	line "objets vendus ici"
	cont "font évoluer les"
	cont "#MON."
	para "Utilise-les comme"
	line "la PIERRE FEU."
	cont "Le CABLE LINK"
	cont "fait évoluer les"
	cont "#MON échangés!"
	para "D'autres #MON"
	line "évoluent par"
	cont "bonheur: MENTALI"
	cont "le jour, NOCTALI"
	cont "la nuit."
	para "La BOITE CT du"
	line "sac liste tes CT"
	cont "et CS avec leurs"
	cont "attaques."
	para "Les pages INFO du"
	line "#DEX montrent"
	cont "comment chacun"
	cont "évolue."
	prompt

GXGuideBattleText:
	text "Dans le menu"
	line "ATTAQ: P pour une"
	cont "attaque physique,"
	cont "S pour spéciale,"
	cont "- pour statut."
	para "! : très efficace"
	line "▼ : peu efficace"
	cont "× : sans effet."
	para "Les #MON ALPHA"
	line "sont rares et"
	cont "puissants: DV"
	cont "parfaits et plus"
	cont "d'EXP."
	cont "Attrape-les!"
	para "Après la LIGUE,"
	line "la GEMME SESAME"
	cont "de CHEN et une"
	cont "MEGA-GEMME font"
	cont "MEGA-EVOLUER un"
	cont "#MON: START"
	cont "dans ATTAQ."
	para "La page 3 d'OPTION"
	line "fixe les REGLES"
	cont "COMBAT: MODERNE"
	cont "ou GEN 1."
	prompt

GXGuideOptionsText:
	text "OPTION a quatre"
	line "pages: musiques"
	cont "vélo et surf,"
	cont "sprites et"
	cont "couleurs, REGLES"
	cont "COMBAT, MULTI"
	cont "EXP, FPS"
	cont "EXPLORATION et"
	cont "#MON SUIVEUR."
	para "Avec MULTI EXP"
	line "sur OUI, toute"
	cont "l'équipe gagne"
	cont "de l'EXP."
	para "FPS EXPLORATION"
	line "à 60 fluidifie"
	cont "le défilement"
	cont "de la carte."
	para "Ton premier"
	line "#MON te suit."
	cont "Face à lui,"
	cont "appuie sur A!"
	prompt

GXGuideStatusText:
	text "Sur les pages"
	line "STATS, appuie sur"
	cont "SELECT pour voir"
	cont "les DV et les EV."
	para "Chaque #MON a"
	line "une NATURE: la"
	cont "stat en rouge"
	cont "monte, celle en"
	cont "bleu baisse."
	para "INFO du #DEX a"
	line "plus de pages:"
	cont "appuie sur A pour"
	cont "voir les stats de"
	cont "base et les"
	cont "évolutions."
	para "Un #MON"
	line "chromatique"
	cont "scintille quand"
	cont "il entre en"
	cont "combat!"
	para "Complète le"
	line "#DEX et le"
	cont "DESIGNER te donne"
	cont "un CHARME CHROMA!"
	prompt

GXGuideExtrasText:
	text "MR. PSY, à"
	line "SAFRANIA,"
	cont "enseigne des"
	cont "attaques,"
	cont "rappelle les"
	cont "anciennes et"
	cont "en fait oublier."
	para "La PENSION de la"
	line "ROUTE 5 entraîne"
	cont "plus vite pour"
	cont "chaque BADGE."
	para "Les CT sont"
	line "réutilisables!"
	para "Si tu as une CS,"
	line "tout #MON"
	cont "compatible peut"
	cont "l'utiliser sur"
	cont "le terrain, sans"
	cont "l'apprendre!"
	para "BILL ajoute le PC"
	line "au menu START:"
	cont "utilise-le"
	cont "partout!"
	para "Maintiens B pour"
	line "surfer plus vite!"
	prompt

GXGuideLeagueText:
	text "Après la LIGUE,"
	line "le CONSEIL des 4"
	cont "combat avec de"
	cont "nouvelles"
	cont "équipes."
	para "Dans le hall, un"
	line "FAN DE COMBAT et"
	cont "le PROF. CHEN"
	cont "veulent aussi"
	cont "t'affronter!"
	para "Le LABO de"
	line "CRAMOIS'ILE a un"
	cont "cadeau pour les"
	cont "fans de fossiles."
	prompt
