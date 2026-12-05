; The Johto League and what follows it (Lot 16a, docs/johto-league.md). Debug ROM only until Lot 16: Johto is not in the release.
;
; The Kanto side of the League is the Indigo lobby (Kanto, region 0). Its League door (warp 3, (8, 0)) leads to Lorelei's room; once the
; player holds the eight badges of Johto it leads to Will's room instead, through the gateway GATEWAY_TO_WILLS_ROOM: the Johto Elite Four
; and Peter are Crystal's own maps (region 1), reached from the Kanto lobby and left to the Kanto Hall of Fame (the gateways of
; data/maps/johto/r1_maps.inc). The Kanto Elite Four stays as it was: it keeps its rematch teams for the player who chooses it.

SECTION "Johto League", ROMX

; out: carry when the player is qualified for the Johto League: the Kanto League beaten and the eight badges of Johto
JohtoLeagueQualified:
	CheckEvent EVENT_BEAT_ELITE_FOUR
	jr z, .no
	ld a, [wJohtoBadges]
	inc a
	jr nz, .no ; not $ff
	scf
	ret
.no
	and a
	ret

; out: carry when the League door leads to Johto: the first visit after the eight badges imposes the Johto League, then the player chooses
; (the hostess, JohtoLeagueHostess) and the last choice stands
JohtoLeagueDoorIsJohto:
	call JohtoLeagueQualified
	ret nc
	CheckEvent EVENT_JOHTO_BEAT_ELITE_FOUR
	jr z, .yes
	CheckEvent EVENT_L16A_LEAGUE_CHOICE_JOHTO
	jr z, .no
.yes
	scf
	ret
.no
	and a
	ret

; Called every frame by the lobby's map script (farcall): the destination of warp 3, written in the copy of the warp table the map
; keeps in WRAM (the ROM's own entry stays Lorelei's room), and the "this is the Johto run" mark cleared: the mark belongs to the
; Elite Four rooms, a lobby that loads again is a new run (a blackout, or the Hall of Fame).
IndigoPlateauLobbyLeagueDoor::
	ResetEvent EVENT_L16A_JOHTO_LEAGUE_ENTERED
	call JohtoLeagueDoorIsJohto
	ld a, LORELEIS_ROOM
	ld b, 0 ; the destination warp is stored minus one (warp_event)
	jr nc, .write
	ld a, GATEWAY
	ld b, GATEWAY_TO_WILLS_ROOM
.write
	ld hl, wWarpEntries + 2 * 4 + 2
	ld [hl], b
	inc hl
	ld [hl], a
	ret

; The woman of the lobby who keeps the League's door (the Cooltrainer F, object 3). Until the player has the eight badges and the Kanto
; League she says what she said before; with them she announces the Johto League the first time, and afterwards asks which League
; the player wants (the choice is a flag: the door follows it).
IndigoPlateauLobbyHostess::
	call JohtoLeagueQualified
	ld hl, JohtoLeagueOrdinaryText
	jr nc, .print
	CheckEvent EVENT_JOHTO_BEAT_ELITE_FOUR
	ld hl, JohtoLeagueFirstText
	jr z, .print
	ld hl, JohtoLeagueQuestionText
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jr nz, .kanto
	SetEvent EVENT_L16A_LEAGUE_CHOICE_JOHTO
	ld hl, JohtoLeagueJohtoText
	jr .print
.kanto
	ResetEvent EVENT_L16A_LEAGUE_CHOICE_JOHTO
	ld hl, JohtoLeagueKantoText
.print
	jp PrintText

; The Hall of Fame script of Kanto (scripts/HallOfFame.asm) calls this once the team is inducted, for either League: the lairs of Jessie and
; James are fought once per League won, and a Johto run (the mark set by Will's room) is the Johto League won.
HallOfFameLeagueDone::
	ResetEvent EVENT_L16A_VIRIDIAN_LAIR_BEATEN
	ResetEvent EVENT_L16A_MAHOGANY_LAIR_BEATEN
	CheckEvent EVENT_L16A_JOHTO_LEAGUE_ENTERED
	ret z
	ResetEvent EVENT_L16A_JOHTO_LEAGUE_ENTERED
	SetEvent EVENT_JOHTO_BEAT_ELITE_FOUR
	ret

JohtoLeagueOrdinaryText:
	text_far _IndigoPlateauLobbyCooltrainerFText
	text_end

JohtoLeagueFirstText:
	text "Tu portes les 8"
	line "badges de JOHTO!"

	para "Alors la LIGUE de"
	line "JOHTO t'attend,"
	cont "toi, CHAMPION de"
	cont "KANTO."

	para "Le CONSEIL 4 de"
	line "JOHTO et son"
	cont "MAITRE sont au"
	cont "bout du couloir."

	para "Ici, la porte du"
	line "fond mène à eux."
	done

JohtoLeagueQuestionText:
	text "CHAMPION, deux"
	line "LIGUES s'offrent à"
	cont "toi."

	para "OUI: celle de"
	line "JOHTO."
	cont "NON: celle de"
	cont "KANTO."
	done

JohtoLeagueJohtoText:
	text "Va pour la LIGUE"
	line "de JOHTO!"

	para "La porte du fond"
	line "s'ouvrira sur"
	cont "leur couloir."
	done

JohtoLeagueKantoText:
	text "Va pour la LIGUE"
	line "de KANTO!"

	para "La porte du fond"
	line "s'ouvrira sur"
	cont "leur couloir."
	done

; ------------------------------------------------------------------------------------------------- the pair in the Viridian gym

DEF LAIR_VIRIDIAN_PARTY EQU 9 ; JessieJamesData: 1-4 Kanto, 5 the Well, 6-7 the Johto saga, 8 the League, 9 this lair, 10 the Mahogany one

; Called every frame by the gym's map script (farcall): Jessie, James and Meowth stand in Giovanni's gym from the moment they have
; settled in it (EVENT_L16A_PAIR_SETTLED, set at the end of the surprise in Peter's room) once Giovanni is gone for good. YellowSyncObject
; shows or hides an object only when it differs.
ViridianGymPairSync::
	ld e, 0
	CheckEvent EVENT_GIOVANNI_LEFT_GYM
	jr z, .go
	CheckEvent EVENT_L16A_PAIR_SETTLED
	jr z, .go
	inc e
.go
	ld d, TOGGLE_VIRIDIAN_GYM_JESSIE
	farcall YellowSyncObject
	ld d, TOGGLE_VIRIDIAN_GYM_JAMES
	farcall YellowSyncObject
	ld d, TOGGLE_VIRIDIAN_GYM_MEOWTH
	farcall YellowSyncObject
	ret

; Talking to any of the three (hSpriteIndex set by the text script). Once beaten this League they only talk; otherwise their challenge, then
; the generated battle of the class JESSIE_JAMES (party LAIR_VIRIDIAN_PARTY: a trainer header would be one-shot). out: carry = a battle is engaged.
ViridianGymPairTalk::
	CheckEvent EVENT_L16A_VIRIDIAN_LAIR_BEATEN
	jr z, .fight
	ld hl, ViridianLairBeatenText
	call PrintText
	and a
	ret
.fight
	ld hl, ViridianLairChallengeText
	call PrintText
	ld hl, wStatusFlags3
	set BIT_TALKED_TO_TRAINER, [hl]
	set BIT_PRINT_END_BATTLE_TEXT, [hl]
	ld hl, ViridianLairWinText
	ld de, ViridianLairLoseText
	call SaveEndBattleTextPointers
	ldh a, [hSpriteIndex]
	ld [wSpriteIndex], a
	call EngageMapTrainer
	call InitBattleEnemyParameters
	ld a, LAIR_VIRIDIAN_PARTY
	ld [wTrainerNo], a
	scf
	ret

; The gym's script step after the fight, when it was not lost (no blackout): the flags the generated battle left, the win recorded.
ViridianGymPairLairEnd::
	ld hl, wStatusFlags3
	res BIT_PRINT_END_BATTLE_TEXT, [hl]
	res BIT_TALKED_TO_TRAINER, [hl]
	SetEvent EVENT_L16A_VIRIDIAN_LAIR_BEATEN
	ret

ViridianLairChallengeText:
	text "JESSIE: Tiens,"
	line "tiens! Voilà le"
	cont "CHAMPION en"
	cont "personne!"

	para "JAMES: Bienvenue"
	line "au QG de la"
	cont "nouvelle TEAM"
	cont "ROCKET!"

	para "MIAOUSS: Des murs"
	line "nus, mais une"
	cont "équipe en or!"

	para "JESSIE: Un"
	line "combat? Avec"
	cont "plaisir!"
	done

; after "JESSIE JAMES: " (4 tiles left on the first line)
ViridianLairWinText:
	text "Non!"
	line "Pas encore!"

	para "On se refera!"
	line "Reviens après ta"
	cont "prochaine LIGUE."
	prompt

ViridianLairLoseText:
	text "Ha!"
	line "Notre QG est"
	cont "imprenable!"
	prompt

ViridianLairBeatenText:
	text "JESSIE: On se"
	line "refait une santé."

	para "JAMES: Reviens"
	line "quand tu auras"
	cont "gagné une autre"
	cont "LIGUE, CHAMPION!"

	para "MIAOUSS: Et prends"
	line "de quoi manger!"
	done

; ------------------------------------------------------------------------------------------------- Kanto rumours after the Johto League

; The invitation to see Yellow again (docs/yellow.md, "Johto"): after the Johto League and until her last fight (Lot 16b sets
; EVENT_L16A_YELLOW_FINAL_DONE) three people of Kanto say where she went: the mother (after her healing), the girl of Viridian City and the girl
; of the forest's south gate. No name and no "she": the player may not have met her in the Viridian Forest (the lines of yellow.md are a
; boy's before the secret is told, a neutral "enfant" reads right in either case). The mother and the girl of the city also say what
; Kanto says about the League: the gym leaders ask for a rematch, and the Viridian gym is noisy since the pair settled in it.
; out: d = 1 when the rumour is due, else 0 (a register that survives the farcall; its flags do not)
JohtoLeagueRumourDue::
	ld d, 0
	CheckEvent EVENT_JOHTO_BEAT_ELITE_FOUR
	ret z
	CheckEvent EVENT_L16A_YELLOW_FINAL_DONE
	ret nz
	inc d
	ret

_L16aMomText::
	text "MERE: <PLAYER>!"
	line "Tout le monde dit"
	cont "grand bien de ta"
	cont "victoire à JOHTO!"

	para "Les CHAMPIONS"
	line "d'ARENE de KANTO"
	cont "demandent de tes"
	cont "nouvelles: ils"
	cont "veulent leur"
	cont "revanche!"

	para "Et l'ENFANT au"
	line "chapeau de paille"
	cont "est parti pour"
	cont "ACAJOU, à JOHTO,"
	cont "chez le vieux"
	cont "FREDO."

	para "Va le voir, il te"
	line "cherche sûrement!"
	done

_L16aRumourCityText::
	text "Tu as entendu?"
	line "On crie dans"
	cont "l'ARENE de"
	cont "JADIELLE. Un"
	cont "chat y parle!"

	para "Et l'ENFANT au"
	line "chapeau de paille"
	cont "de la FORET est"
	cont "parti à ACAJOU,"
	cont "à JOHTO."
	done

_L16aRumourGateText::
	text "Au fait, mon"
	line "poussin: l'ENFANT"
	cont "au chapeau de"
	cont "paille a quitté"
	cont "la FORET DE JADE."

	para "Il est à ACAJOU,"
	line "à JOHTO, avec le"
	cont "vieux FREDO."
	cont "Va le retrouver!"
	done
