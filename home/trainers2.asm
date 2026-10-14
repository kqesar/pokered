GetTrainerInformation::
	call GetTrainerName
	ld a, [wLinkState]
	and a
	jr nz, .linkBattle
	ld a, BANK(TrainerPicAndMoneyPointers)
	call BankswitchHome
	ld a, [wTrainerClass]
	dec a
	ld hl, TrainerPicAndMoneyPointers
	ld bc, $5
	call AddNTimes
	ld de, wTrainerPicPointer
	ld a, [hli]
	ld [de], a
	inc de
	ld a, [hli]
	ld [de], a
	ld de, wTrainerBaseMoney
	ld a, [hli]
	ld [de], a
	inc de
	ld a, [hli]
	ld [de], a
	jp BankswitchBack
.linkBattle
	ld hl, wTrainerPicPointer
	ld de, RedPicFront
	ld [hl], e
	inc hl
	ld [hl], d
	ret

GetTrainerName::
	farjp GetTrainerName_

; The Elite Four use their rematch party (the next one in their list) once the
; player has entered the Hall of Fame. Called with wCurOpponent and wTrainerNo set.
EliteFourRematchTeam::
	CheckEvent EVENT_BEAT_ELITE_FOUR
	ret z
	ld a, [wCurOpponent]
	cp OPP_LORELEI
	jr z, RematchTeam
	cp OPP_BRUNO
	jr z, RematchTeam
	cp OPP_AGATHA
	jr z, RematchTeam
	cp OPP_LANCE
	ret nz
	; fallthrough

; We get the offset of trainer's team and we get the next line (the second team to rematch)
RematchTeam::
	ld a, [wTrainerNo]
	inc a
	ld [wTrainerNo], a
	ret
