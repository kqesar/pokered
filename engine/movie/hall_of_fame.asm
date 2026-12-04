AnimateHallOfFame:
	call HoFFadeOutScreenAndMusic
	call ClearScreen
	ld c, 100
	call DelayFrames
	call LoadFontTilePatterns
	call LoadTextBoxTilePatterns
	call DisableLCD
	ld hl, vBGMap0
	ld bc, 2 * TILEMAP_AREA
	ld a, ' '
	call FillMemory
	call EnableLCD
	ld hl, rLCDC
	set B_LCDC_BG_MAP, [hl]
	xor a
	ld hl, wHallOfFame
	ld bc, HOF_TEAM
	call FillMemory
	xor a
	ld [wUpdateSpritesEnabled], a
	ldh [hTileAnimations], a
	ld [wSpriteFlipped], a
	ld [wLetterPrintingDelayFlags], a ; no delay
	ld [wHoFMonOrPlayer], a ; mon
	inc a
	ldh [hAutoBGTransferEnabled], a
	ld hl, wNumHoFTeams
	ld a, [hl]
	inc a
	jr z, .skipInc ; don't wrap around to 0
	inc [hl]
.skipInc
	ld a, $90
	ldh [hWY], a
	ld c, 0 ; BANK(Music_HallOfFame)
	ld a, MUSIC_HALL_OF_FAME
	call PlayMusic
	ld hl, wPartySpecies ; species-lo ok (the list of the party: GetPartyMonSpecies16 reads struct byte 26)
	ld c, $ff
.partyMonLoop
	ld a, [hli]
	cp $ff
	jr z, .doneShowingParty
	inc c
	cp EGG ; GX: an egg is not in the Hall of Fame
	jr z, .partyMonLoop
	push hl
	push bc
	ld a, c
	ld [wHoFPartyMonIndex], a
	call GetPartyMonSpecies16 ; GX 11.4 f: the species word of the member (the list's low byte, struct byte 26)
	ld a, e
	ld [wHoFMonSpecies], a
	ld a, d
	ld [wHoFMonSpeciesHi], a
	ld a, [wHoFPartyMonIndex]
	ld hl, wPartyMon1Level
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld a, [hl]
	ld [wHoFMonLevel], a
	call HoFShowMonOrPlayer
	call HoFDisplayAndRecordMonInfo
	ld c, 80
	call DelayFrames
	hlcoord 2, 13
	ld b, 3
	ld c, 14
	call TextBoxBorder
	hlcoord 4, 15
	ld de, HallOfFameText
	call PlaceString
	ld c, 180
	call DelayFrames
	call GBFadeOutToWhite
	pop bc
	pop hl
	jr .partyMonLoop
.doneShowingParty
	callfar EggHoFRecordCount ; GX: the recorded mons are the party without its eggs
	ld a, e
	ld hl, wHallOfFame
	ld bc, HOF_MON
	call AddNTimes
	ld [hl], $ff
	call SaveHallOfFameTeams
	xor a
	ld [wHoFMonSpecies], a
	ld [wHoFMonSpeciesHi], a
	inc a
	ld [wHoFMonOrPlayer], a ; player
	call HoFShowMonOrPlayer
	call HoFDisplayPlayerStats
	call HoFFadeOutScreenAndMusic
	xor a
	ldh [hWY], a
	ld hl, rLCDC
	res B_LCDC_BG_MAP, [hl]
	ret

HallOfFameText:
	db "CELEBRITE@"

HoFShowMonOrPlayer:
	call ClearScreen
	ld a, $d0
	ldh [hSCY], a
	ld a, $c0
	ldh [hSCX], a
	ld a, [wHoFMonSpecies] ; species-lo ok (the high bytes are set below)
	ld [wCurPartySpecies], a ; species-lo ok (idem)
	ld [wCurSpecies], a ; species-lo ok (wCurSpeciesHi is set right before GetMonHeader)
	ld [wBattleMonSpecies2], a
	ld [wWholeScreenPaletteMonSpecies], a
	ld a, [wHoFMonSpeciesHi] ; GX 11.4 f: the species word of the record (0 for the player)
	ld [wCurPartySpeciesHi], a
	ld [wBattleMonSpecies2Hi], a
	ld [wWholeScreenPaletteMonSpeciesHi], a
	ld a, [wHoFMonOrPlayer]
	and a
	jr z, .showMon
; show player
	call HoFLoadPlayerPics
	jr .next1
.showMon
	hlcoord 12, 5
	ld a, [wHoFMonSpeciesHi]
	ld [wCurSpeciesHi], a ; (GetMonHeader consumes it)
	call GetMonHeader
	call LoadFrontSpriteByMonIndex
	predef LoadMonBackPic
.next1
	ld b, SET_PAL_POKEMON_WHOLE_SCREEN
	ld c, 0
	call RunPaletteCommand
	ld a, %11100100
	ldh [rBGP], a
	ld c, $31 ; back pic
	call HoFLoadMonPlayerPicTileIDs
	ld d, $a0
	ld e, 4
	ld a, [wOnSGB]
	and a
	jr z, .next2
	sla e ; scroll more slowly on SGB
.next2
	call .ScrollPic ; scroll back pic left
	xor a
	ldh [hSCY], a
	ld c, a ; front pic
	call HoFLoadMonPlayerPicTileIDs
	ld d, 0
	ld e, -4
; scroll front pic right

.ScrollPic
	call DelayFrame
	ldh a, [hSCX]
	add e
	ldh [hSCX], a
	cp d
	jr nz, .ScrollPic
	ret

HoFDisplayAndRecordMonInfo:
	ld a, [wHoFPartyMonIndex]
	ld hl, wPartyMonNicks
	call GetPartyMonName
	call HoFDisplayMonInfo
	jp HoFRecordMonInfo

HoFDisplayMonInfo:
	hlcoord 0, 2
	ld b, 9
	ld c, 10
	call TextBoxBorder
	hlcoord 2, 6
	ld de, HoFMonInfoText
	call PlaceString
	hlcoord 1, 4
	ld de, wNameBuffer
	call PlaceString
	ld a, [wHoFMonLevel]
	hlcoord 8, 7
	call PrintLevelCommon
	ld a, [wHoFMonSpecies]
	ld [wCurSpecies], a
	ld a, [wHoFMonSpeciesHi] ; (PrintMonType's GetMonHeader and PlayCry each consume it)
	ld [wCurSpeciesHi], a
	hlcoord 3, 9
	predef PrintMonType
	ld a, [wHoFMonSpeciesHi]
	ld [wCurSpeciesHi], a
	ld a, [wHoFMonSpecies]
	jp PlayCry

HoFMonInfoText:
	db   "NIVEAU/"
	next "TYPE1/"
	next "TYPE2/@"

HoFLoadPlayerPics:
	ld de, RedPicFront
	ld a, BANK(RedPicFront)
	call UncompressSpriteFromDE
	ld hl, sSpriteBuffer1
	ld de, sSpriteBuffer0
	ld bc, 2 * SPRITEBUFFERSIZE
	call CopyData
	ld de, vFrontPic
	call InterlaceMergeSpriteBuffers
	ld de, RedPicBack
	ld a, BANK(RedPicBack)
	call UncompressSpriteFromDE

IF GEN_2_GRAPHICS ; Use uncompressed red sprite
	ld a, $66
	ld c, a
	ld de, vBackPic
	call LoadUncompressedSpriteData
	nop
	nop
	nop
	nop
ELSE
	predef ScaleSpriteByTwo
	ld de, vBackPic
	call InterlaceMergeSpriteBuffers
	ld c, $1
ENDC

HoFLoadMonPlayerPicTileIDs:
; c = base tile ID
	ld b, TILEMAP_MON_PIC
	hlcoord 12, 5
	predef_jump CopyTileIDsFromList

HoFDisplayPlayerStats:
	SetEvent EVENT_HALL_OF_FAME_DEX_RATING
	predef DisplayDexRating
	hlcoord 0, 4
	ld b, 6
	ld c, 10
	call TextBoxBorder
	hlcoord 5, 0
	ld b, 2
	ld c, 9
	call TextBoxBorder
	hlcoord 7, 2
	ld de, wPlayerName
	call PlaceString
	hlcoord 1, 6
	ld de, HoFPlayTimeText
	call PlaceString
	hlcoord 5, 7
	ld de, wPlayTimeHours
	lb bc, 1, 3
	call PrintNumber
	ld [hl], '<COLON>'
	inc hl
	ld de, wPlayTimeMinutes
	lb bc, LEADING_ZEROES | 1, 2
	call PrintNumber
	hlcoord 1, 9
	ld de, HoFMoneyText
	call PlaceString
	hlcoord 4, 10
	ld de, wPlayerMoney
	ld c, 3 | LEADING_ZEROES
	call PrintBCDNumber
	ld [hl], '¥'
	ld hl, DexSeenOwnedText
	call HoFPrintTextAndDelay
	ld hl, DexRatingText
	call HoFPrintTextAndDelay
	ld hl, wDexRatingText

HoFPrintTextAndDelay:
	call PrintText
	ld c, 120
	jp DelayFrames

HoFPlayTimeText:
	db "DUREE JEU@"

HoFMoneyText:
	db "ARGENT@"

DexSeenOwnedText:
	text_far _DexSeenOwnedText
	text_end

DexRatingText:
	text_far _DexRatingText
	text_end

HoFRecordMonInfo:
	callfar EggHoFRecordIndex ; GX: e = its place among the recorded mons
	ld hl, wHallOfFame
	ld bc, HOF_MON
	ld a, e
	call AddNTimes
	ld a, [wHoFMonSpecies] ; species-lo ok (wHoFMonSpeciesHi is set above)
	ld [hli], a
	ld a, [wHoFMonLevel]
	ld [hli], a
	ld e, l
	ld d, h
	ld hl, wNameBuffer
	ld bc, NAME_LENGTH
	call CopyData
	ASSERT HOF_MON_SPECIES_HI == 2 + NAME_LENGTH
	ld a, [wHoFMonSpeciesHi] ; de is at the first spare byte now: the high byte of the species (GX 11.4 f; 0 in every older record)
	ld [de], a
	ret

HoFFadeOutScreenAndMusic:
	ld a, 10
	ld [wMusicFade], a
	xor a
	ld [wMusicFadeID], a
	jp GBFadeOutToWhite
