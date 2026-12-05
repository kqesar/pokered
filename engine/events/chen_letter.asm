; The Kanto side of the way to Johto (Lot 16, docs/johto-chen-letter.md; roadmap "Validé (2026-12-03)"): after the Kanto League the player's
; mother calls him from her door in Pallet Town (the gym of Viridian has reopened, or Prof. Oak is looking for him), a girl of Viridian
; repeats the rumour, Prof. Oak gives the letter for Prof. Elm once Giovanni has left his gym, and the east guard of the Route 22 hub steps
; aside for the letter (scripts/Route22Gate.asm). A guard met too early points the player back along the same chain (the safety net).

SECTION "Chen Letter", ROMX

; PalletTown_Script, every frame (a farcall): out: d = 1 once, at the first return to Pallet Town after the Kanto League, when the mother
; calls (the script shows her text). Nothing happens while a step, a script or a text is in progress.
ChenLetterMomDue::
	ld d, 0
	CheckEvent EVENT_BEAT_ELITE_FOUR
	ret z
	CheckEvent EVENT_MOM_JADIELLE_NEWS
	ret nz
	ld a, [wWalkCounter]
	and a
	ret nz
	ld a, [wJoyIgnore]
	and a
	ret nz
	SetEvent EVENT_MOM_JADIELLE_NEWS
	inc d
	ret

; PalletTownMomText (a farcall): out: e = what she says, 0 the gym has reopened, 1 Prof. Oak is looking for the player (the text itself is in the
; script's bank: PrintText reads it from there)
ChenLetterMomPick::
	ld e, 0
	CheckEvent EVENT_GIOVANNI_LEFT_GYM
	ret z
	inc e
	ret

; OaksLabOak1Text, first thing (a farcall: the flags do not survive it): out: d = 1 when Prof. Oak has said everything he had to say
; (the letter), 0 for his usual talk; his hint of Giovanni's gym (the safety net) is a text he says before that talk, whenever the player
; has not met Giovanni again yet.
ChenLetterOakTalk::
	ld d, 0
	CheckEvent EVENT_BEAT_ELITE_FOUR
	ret z
	CheckEvent EVENT_GOT_CHEN_LETTER
	ret nz
	CheckEvent EVENT_GIOVANNI_LEFT_GYM
	jr nz, .letter
	ld hl, ChenLetterOakHintText
	jp PrintText
.letter
	SetEvent EVENT_GOT_CHEN_LETTER
	ld hl, ChenLetterOakLetterText
	call PrintText
	ld d, 1
	ret

ChenLetterOakHintText:
	text_far _ChenLetterOakHintText
	text_end

ChenLetterOakLetterText:
	text_far _ChenLetterOakLetterText
	sound_get_item_1
	text_end

; Route22Gate east guard (TEXT_ROUTE22GATE_GUARD_EAST, a farcall): out: e = which sentence: 0 before the League, 1 Giovanni first, 2 Prof. Oak first
ChenLetterGuardPick::
	ld e, 0
	CheckEvent EVENT_BEAT_ELITE_FOUR
	ret z
	inc e
	CheckEvent EVENT_GIOVANNI_LEFT_GYM
	ret z
	inc e
	ret

; ---------------------------------------------------------------------------------------------------------------------------- the words

_ChenLetterMomGymText::
	text "MERE: <PLAYER>!"
	line "<PLAYER>, viens!"

	para "Bravo pour la"
	line "LIGUE! Tout le"
	cont "bourg est fier de"
	cont "toi!"

	para "Au fait, on dit"
	line "que l'ARENE de"
	cont "JADIELLE a"
	cont "rouvert."

	para "Son chef est de"
	line "retour. Passe le"
	cont "voir, tu es le"
	cont "mieux placé!"
	done

_ChenLetterMomChenText::
	text "MERE: <PLAYER>!"
	line "<PLAYER>, viens!"

	para "Bravo pour la"
	line "LIGUE!"

	para "Le PROF. CHEN te"
	line "cherche partout:"
	cont "il a une lettre à"
	cont "te confier."

	para "Passe à son"
	line "LABO, vite!"
	done

_ChenLetterOakHintText::
	text "CHEN: Ah,"
	line "<PLAYER>!"

	para "J'ai un service à"
	line "te demander, mais"
	cont "il faut d'abord"
	cont "que tu règles"
	cont "l'affaire de"
	cont "l'ARENE de"
	cont "JADIELLE."

	para "On dit qu'elle a"
	line "rouvert. Va y"
	cont "voir de plus près"
	cont "et reviens me"
	cont "trouver."
	prompt

_ChenLetterOakLetterText::
	text "CHEN: Ah,"
	line "<PLAYER>!"
	cont "Te voilà!"

	para "Le chef de"
	line "JADIELLE a quitté"
	cont "l'ARENE pour"
	cont "l'ouest..."
	cont "Il y a du"
	cont "remue-ménage"
	cont "dans la région"
	cont "voisine."

	para "Mon ami le PROF."
	line "ORME, à JOHTO,"
	cont "est inquiet."

	para "Porte-lui cette"
	line "lettre de ma"
	cont "part!"

	para "<PLAYER> reçoit la"
	line "LETTRE DE CHEN!@"
	text_end

_ChenLetterGuardGiovanniText::
	text "La ROUTE 26 mène"
	line "à JOHTO."

	para "Mais le chef de"
	line "l'ARENE de"
	cont "JADIELLE est de"
	cont "retour: règle"
	cont "d'abord cette"
	cont "affaire, puis va"
	cont "voir le PROF."
	cont "CHEN."
	done

_ChenLetterGuardChenText::
	text "La ROUTE 26 mène"
	line "à JOHTO."

	para "Le PROF. CHEN a"
	line "demandé de te"
	cont "laisser passer"
	cont "avec sa lettre."

	para "Passe d'abord le"
	line "voir à BOURG"
	cont "PALETTE!"
	done

_ChenLetterGirlRumourText::
	text "Tu as entendu?"
	line "L'ARENE de"
	cont "JADIELLE a"
	cont "rouvert!"

	para "Son chef est de"
	line "retour. Il paraît"
	cont "qu'il attend un"
	cont "champion..."
	done
