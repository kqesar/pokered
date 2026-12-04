; What reads the happiness (GX, batch 5, B5.11), ported from pokecrystal:
; the happiness rater, the haircut brothers, Daisy's grooming, the follower's remark by
; happiness and the clock on the trainer card. Lives in the "Clock" section: the
; weekday helpers are reached with plain calls (callfar loses a, b and c on return).
; See docs/happiness.md and docs/day-night.md.

; ---------------------------------------------------------------- happiness tiers

; Crystal's six tiers of the rater: below 50, 100, 150, 200, 250, and the rest.
DEF NUM_HAPPINESS_TIERS EQU 6

HappinessTierLimits:
	db  50, 100, 150, 200, 250

; a = happiness -> a = tier (0 to 5)
GetHappinessTier:
	ld hl, HappinessTierLimits
	ld b, 0
	ld c, NUM_HAPPINESS_TIERS - 1
.loop
	cp [hl]
	jr c, .done
	inc hl
	inc b
	dec c
	jr nz, .loop
.done
	ld a, b
	ret

; The lead Pokémon's tier in e, for callfar (the follower's remark; a is lost to the
; bankswitch, so it reads the happiness itself).
GetLeadHappinessTier::
	ld a, [wPartyMon1Happiness]
	call GetHappinessTier
	ld e, a
	ret

; hl = table of words, a = index -> hl = the word
GetTableWord:
	add a
	ld c, a
	ld b, 0
	add hl, bc
	ld a, [hli]
	ld h, [hl]
	ld l, a
	ret

; ---------------------------------------------------------------- daily flags

; The flags of wDailyFlags belong to the in-game day wDailyFlagsDay: a new day clears
; them. wCurDay wraps every 140 days, so the same day number comes back after exactly
; 140 days only (the wrap itself, 139 to 0, is a change like any other).
RefreshDailyFlags:
	ld a, [wCurDay]
	ld hl, wDailyFlagsDay
	cp [hl]
	ret z
	ld [hl], a
	xor a
	ld [wDailyFlags], a
	ret

; ---------------------------------------------------------------- happiness rater

; The Fan Club's rater looks at the first Pokémon that is not an egg (as Crystal's does)
; and tells how it feels about the player.
HappinessRater::
	ld a, [wPartyCount]
	and a
	ret z
	callfar GetFirstNonEggHappiness ; GX: e = its happiness (an egg's byte is its hatch counter), d = its index
	ret c
	push de
	ld a, d
	ld [wWhichPokemon], a
	call GetPartyMonName2 ; its name, for the text
	ld hl, HappinessRaterIntroText
	call PrintText
	pop de
	ld a, e
	call GetHappinessTier
	ld hl, HappinessRaterTexts
	call GetTableWord
	jp PrintText

HappinessRaterTexts:
	dw HappinessRaterTier0Text
	dw HappinessRaterTier1Text
	dw HappinessRaterTier2Text
	dw HappinessRaterTier3Text
	dw HappinessRaterTier4Text
	dw HappinessRaterTier5Text

HappinessRaterIntroText:
	text "Si tu traites bien"
	line "tes #MON, ils"
	cont "t'aimeront en"
	cont "retour."
	para "Oh? Voyons ton"
	line "@"
	text_ram wNameBuffer
	text "..."
	prompt

HappinessRaterTier5Text:
	text "Il a l'air très"
	line "content! Il doit"
	cont "t'aimer"
	cont "énormément!"
	done

HappinessRaterTier4Text:
	text "J'ai le sentiment"
	line "qu'il te fait"
	cont "vraiment,"
	cont "vraiment"
	cont "confiance."
	done

HappinessRaterTier3Text:
	text "Il est amical"
	line "envers toi. Il a"
	cont "l'air plutôt"
	cont "heureux."
	done

HappinessRaterTier2Text:
	text "C'est trop chou."
	done

HappinessRaterTier1Text:
	text "Tu devrais mieux"
	line "le traiter, c'est"
	cont "pour ton bien."
	done

HappinessRaterTier0Text:
	text "Il n'a pas l'air"
	line "de t'aimer"
	cont "beaucoup."
	done

; ---------------------------------------------------------------- haircut brothers

; Each brother is a data block: open weekdays, daily flag, price, odds, texts. His
; address stays on the stack while he works (BrotherData / BrotherText read it).
DEF HAIRCUT_DAYS  EQU 0 ; bit n = weekday n (0 = Sunday)
DEF HAIRCUT_FLAG  EQU 1 ; mask of the wDailyFlags bit
DEF HAIRCUT_PRICE EQU 2 ; 3 bytes, BCD
DEF HAIRCUT_ODDS  EQU 5 ; word
DEF HAIRCUT_TEXTS EQU 7 ; words, in the order below

	const_def
	const HAIRCUT_TEXT_OFFER
	const HAIRCUT_TEXT_WHICH
	const HAIRCUT_TEXT_GO
	const HAIRCUT_TEXT_DONE
	const HAIRCUT_TEXT_REFUSED
	const HAIRCUT_TEXT_NO_MONEY
	const HAIRCUT_TEXT_ONCE_A_DAY
	const HAIRCUT_TEXT_CLOSED

; hl = the data of the brother at work, kept on the stack under the return address of
; the routine that uses it (so only the main routine and the helpers it calls directly)
MACRO get_brother_data
	pop de
	pop hl
	push hl
	push de
ENDM

OlderHaircutBrother::
	ld hl, OlderHaircutData
	jr HaircutBrother

YoungerHaircutBrother::
	ld hl, YoungerHaircutData
	; fall through

; hl = the brother's data. Crystal's script: the day's work (open days, one cut a
; day), the offer and the price, the Pokémon, the roll, the payment, the cut.
HaircutBrother:
	push hl
	call RefreshDailyFlags
	call GetWeekday
	inc a
	ld b, a
	pop hl
	push hl
	ld a, [hl]
.shift
	rrca
	dec b
	jr nz, .shift ; carry = the bit of today
	ld a, HAIRCUT_TEXT_CLOSED
	jp nc, .say
	pop hl
	push hl
	inc hl
	ld a, [wDailyFlags]
	and [hl]
	ld a, HAIRCUT_TEXT_ONCE_A_DAY
	jp nz, .say
	ld a, MONEY_BOX
	ld [wTextBoxID], a
	call DisplayTextBoxID
	ld a, HAIRCUT_TEXT_OFFER
	call BrotherText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	ld a, HAIRCUT_TEXT_REFUSED
	jp nz, .say
	call BrotherPriceToMoney
	call HasEnoughMoney
	ld a, HAIRCUT_TEXT_NO_MONEY
	jp c, .say
	ld a, HAIRCUT_TEXT_WHICH
	call BrotherText
	call SaveScreenTilesToBuffer2
	callfar ChooseMonForGrooming
	ld a, HAIRCUT_TEXT_REFUSED
	jp c, .say
	; the day's cut is used from here on (Crystal sets it when a mon was chosen)
	pop hl
	push hl
	inc hl
	ld a, [wDailyFlags]
	or [hl]
	ld [wDailyFlags], a
	call BrotherPriceToMoney
	call SubtractAmountPaidFromMoney
	ld a, HAIRCUT_TEXT_GO
	call BrotherText
	call GroomingAnimation
	ld a, HAIRCUT_TEXT_DONE
	call BrotherText
	; the roll: b = row of the odds (0 to 2), e = the HAPPINESS_* event
	pop hl
	push hl
	ld de, HAIRCUT_ODDS
	add hl, de
	ld a, [hli]
	ld h, [hl]
	ld l, a
	call Random
	call HaircutRoll
	push bc
	ld a, [wWhichPokemon]
	ld d, a
	callfar ChangeHappiness
	pop bc
	ld a, b
	ld hl, HaircutHappierTexts
	call GetTableWord
	push hl
	call PlayCurPartyCry ; (GX 11.4: the species is 16 bits)
	pop hl
	call PrintText
	pop hl
	ret
.say
	call BrotherText
	pop hl
	ret

; a = a random byte, hl = odds (threshold, event) per row, cumulative like Crystal's:
; the row where a falls, and its event. -> b = row, e = event
HaircutRoll:
	ld b, 0
.loop
	sub [hl]
	jr c, .found
	inc hl
	inc hl
	inc b
	jr .loop
.found
	inc hl
	ld e, [hl]
	ret


; the price of the brother at work in hMoney
BrotherPriceToMoney:
	get_brother_data
	inc hl
	inc hl
	ld de, hMoney
	ld bc, 3
	jp CopyData

; prints text a of the brother at work
BrotherText:
	get_brother_data
	add a
	add HAIRCUT_TEXTS
	ld e, a
	ld d, 0
	add hl, de
	ld a, [hli]
	ld h, [hl]
	ld l, a
	jp PrintText

; the white fade with the healing jingle, then the map's music again
GroomingAnimation:
	call GBFadeOutToWhite
	ld a, MUSIC_PKMN_HEALED
	call PlayMusic
	ld c, 60
	call DelayFrames
	call GBFadeInFromWhite
	xor a
	ld [wMusicFade], a
	ld a, [wMapMusicSoundID]
	ld [wLastMusicSoundID], a
	jp PlayMusic

; Crystal's data/events/happiness_probabilities.asm (the rolls are cumulative)
OlderHaircutData:
	db %01010100 ; Tuesday, Thursday, Saturday
	db 1 << BIT_DAILY_OLDER_CUT
	db $00, $05, $00 ; 500 yen
	dw .odds
	dw OlderOfferText, OlderWhichText, OlderGoText, OlderDoneText
	dw OlderRefusedText, OlderNoMoneyText, OlderOnceADayText, HaircutClosedText
.odds
	db 30 percent,     HAPPINESS_OLDERCUT1 ; 30 %
	db 50 percent + 1, HAPPINESS_OLDERCUT2 ; 50 %
	db -1,             HAPPINESS_OLDERCUT3 ; 20 %

YoungerHaircutData:
	db %00101001 ; Sunday, Wednesday, Friday
	db 1 << BIT_DAILY_YOUNGER_CUT
	db $00, $03, $00 ; 300 yen
	dw .odds
	dw YoungerOfferText, YoungerWhichText, YoungerGoText, YoungerDoneText
	dw YoungerRefusedText, YoungerNoMoneyText, YoungerOnceADayText, HaircutClosedText
.odds
	db 60 percent + 1, HAPPINESS_YOUNGCUT1 ; 60 %
	db 30 percent,     HAPPINESS_YOUNGCUT2 ; 30 %
	db -1,             HAPPINESS_YOUNGCUT3 ; 10 %

HaircutHappierTexts:
	dw HaircutLittleHappierText, HaircutHappierText, HaircutMuchHappierText

OlderOfferText:
	text "Bienvenue!"
	para "C'est moi qui"
	line "tiens le SALON"
	cont "#MON!"
	para "Je suis l'aîné et"
	line "le meilleur des"
	cont "FRERES COIFFEURS."
	para "Je rends ton"
	line "#MON superbe"
	cont "pour seulement"
	cont "500¥."
	para "Cela te tente?"
	done

OlderWhichText:
	text "Quel #MON"
	line "dois-je coiffer?"
	done

OlderGoText:
	text "OK! Regarde-le"
	line "devenir superbe!"
	done

OlderDoneText:
	text "Voilà! C'est fini!"
	prompt

OlderRefusedText:
	text "Ah bon? Quel"
	line "dommage!"
	done

OlderNoMoneyText:
	text "Il te faudra plus"
	line "d'argent que ça."
	done

OlderOnceADayText:
	text "Je ne fais qu'une"
	line "coupe par jour."
	cont "J'ai fini pour"
	cont "aujourd'hui."
	done

YoungerOfferText:
	text "Bienvenue au"
	line "SALON #MON!"
	para "Je suis le cadet,"
	line "le moins cher des"
	cont "FRERES COIFFEURS."
	para "Je fais briller"
	line "ton #MON pour"
	cont "300¥ seulement."
	para "Qu'en dis-tu?"
	done

YoungerWhichText:
	text "OK, quel #MON"
	line "dois-je coiffer?"
	done

YoungerGoText:
	text "OK! Je vais le"
	line "rendre super"
	cont "classe!"
	done

YoungerDoneText:
	text "Et voilà!"
	line "C'est terminé!"
	prompt

YoungerRefusedText:
	text "Non? Quelle"
	line "déception!"
	done

YoungerNoMoneyText:
	text "Tu es un peu"
	line "juste en argent."
	done

YoungerOnceADayText:
	text "Je ne peux faire"
	line "qu'une coupe par"
	cont "jour."
	para "Désolé, j'ai fini"
	line "pour aujourd'hui."
	done

HaircutClosedText:
	text "Nous sommes"
	line "fermés"
	cont "aujourd'hui."
	done

HaircutLittleHappierText:
	text_ram wNameBuffer
	text " a l'air"
	line "un peu plus"
	cont "heureux."
	done

HaircutHappierText:
	text_ram wNameBuffer
	text " a l'air"
	line "heureux."
	done

HaircutMuchHappierText:
	text_ram wNameBuffer
	text " a l'air"
	line "ravi!"
	done

; ---------------------------------------------------------------- Daisy's grooming

; Blue's house, from 15:00 to 15:59 (the caller checks the hour), once a day: Daisy
; grooms a Pokémon of the player's choice. Crystal rolls a table with a single row
; (255 of 256: its bug), here the gain is always HAPPINESS_GROOMING.
DaisysGrooming::
	call RefreshDailyFlags
	ld hl, DaisyAlreadyGroomedText
	ld a, [wDailyFlags]
	bit BIT_DAILY_GROOMING, a
	jp nz, PrintText
	ld hl, DaisyOfferGroomingText
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	ld hl, DaisyRefusedText
	jp nz, PrintText
	ld hl, DaisyWhichMonText
	call PrintText
	call SaveScreenTilesToBuffer2
	callfar ChooseMonForGrooming
	ld hl, DaisyRefusedText
	jp c, PrintText
	ld hl, wDailyFlags
	set BIT_DAILY_GROOMING, [hl]
	ld a, [wWhichPokemon]
	ld d, a
	ld e, HAPPINESS_GROOMING
	callfar ChangeHappiness
	ld hl, DaisyAlrightText
	call PrintText
	call GroomingAnimation
	call PlayCurPartyCry ; (GX 11.4: the species is 16 bits)
	ld hl, GroomedMonLooksContentText
	call PrintText
	ld hl, DaisyAllDoneText
	jp PrintText

DaisyOfferGroomingText:
	text "Salut! Ca tombe"
	line "bien, j'allais"
	cont "faire du thé."
	para "En veux-tu?"
	para "Oh, tes #MON"
	line "sont sales."
	para "Tu veux que j'en"
	line "bichonne un?"
	done

DaisyWhichMonText:
	text "Lequel dois-je"
	line "bichonner?"
	done

DaisyAlrightText:
	text "OK, je vais le"
	line "faire beau en"
	cont "deux secondes."
	done

GroomedMonLooksContentText:
	text_ram wNameBuffer
	text " a l'air"
	line "content."
	prompt

DaisyAllDoneText:
	text "Voilààà!"
	line "C'est fini!"
	para "Regarde, il est"
	line "joli, non?"
	para "Quel #MON"
	line "mignon."
	done

DaisyAlreadyGroomedText:
	text "Je me fais du thé"
	line "toujours à cette"
	cont "heure. Tu es le"
	cont "bienvenu."
	done

DaisyRefusedText:
	text "Tu ne veux pas"
	line "que je m'en"
	cont "occupe? OK."
	para "Un peu de thé,"
	line "alors..."
	done

; ---------------------------------------------------------------- trainer card clock

; the weekday and the time flank the BADGES title (row 9, columns 6-14)
DEF TRAINER_CARD_DAY_X   EQU 1
DEF TRAINER_CARD_TIME_X  EQU 15
DEF TRAINER_CARD_CLOCK_Y EQU 9

; The trainer card (DrawTrainerInfo) shows the weekday and the time at the moment the
; card opens. UpdateTime first: menus do not refresh the clock.
DrawTrainerCardClock::
	call UpdateTime
	call GetWeekday
	ld hl, WeekdayAbbreviations
	call GetTableWord
	ld d, h
	ld e, l
	hlcoord TRAINER_CARD_DAY_X, TRAINER_CARD_CLOCK_Y
	call PlaceString
	hlcoord TRAINER_CARD_TIME_X, TRAINER_CARD_CLOCK_Y
	ld de, hHours
	lb bc, LEADING_ZEROES | 1, 2
	call PrintNumber
	ld [hl], $d6 ; colon tile ID (as the play time)
	inc hl
	ld de, hMinutes
	lb bc, LEADING_ZEROES | 1, 2
	jp PrintNumber

WeekdayAbbreviations:
	dw .sunday, .monday, .tuesday, .wednesday, .thursday, .friday, .saturday
.sunday:    db "DIM@"
.monday:    db "LUN@"
.tuesday:   db "MAR@"
.wednesday: db "MER@"
.thursday:  db "JEU@"
.friday:    db "VEN@"
.saturday:  db "SAM@"
