TryLoadSaveFile:
	call ClearScreen
	call LoadFontTilePatterns
	call LoadTextBoxTilePatterns
	call LoadMainData
	jr c, .badsum
	call LoadCurrentBoxData
	jr c, .badsum
	call LoadPartyAndDexData
	jr c, .badsum
	ld a, [wGXSaveVersion]
	and GX_SAVE_VERSION_MASK
	cp GX_SAVE_VERSION + 1
	jr nc, .badsum ; GX: a file of a newer build (a future version) is refused like a damaged one (8.0 refuses a v5 file here)
	callfar UpgradeGXSave ; GX: an older save gets the current format (batch 5)
	push af ; its carry: the save was migrated
	callfar RecalcPartyStats ; GX (B10.6c): modern types and stats of the party, from the base data (docs/types.md)
	call LoadGXExtData ; GX: the saved extension block becomes the play copy (batch 6)
	pop af
	call c, FinishMigration ; GX: the new version is written at once (docs/natures.md, docs/save-v5.md)
	ld a, $2 ; good checksum
	jr .done
.badsum
	ld hl, wStatusFlags5
	push hl
	set BIT_NO_TEXT_DELAY, [hl]
	ld hl, FileDataDestroyedText
	call PrintText
	ld c, 100
	call DelayFrames
	pop hl
	res BIT_NO_TEXT_DELAY, [hl]
	ld a, $1 ; bad checksum
.done
	ld [wSaveFileStatus], a
	ret

FileDataDestroyedText:
	text_far _FileDataDestroyedText
	text_end

LoadMainData:
	ld a, RAMG_SRAM_ENABLE
	ld [rRAMG], a
	ld a, BANK("Save Data")
	ld [rRAMB], a
; It is defined here because it refers to the same labels as the two lines below.
	call CheckMainChecksum
	jp nz, CheckSumFailed
	call RepairPlainSaveVersion ; GX: before anything reads the version byte

	ld hl, sPlayerName
	ld de, wPlayerName
	ld bc, NAME_LENGTH
	call CopyData
	ld hl, sMainData
	ld de, wMainDataStart
	ld bc, wMainDataEnd - wMainDataStart
	call CopyData
; GX: the four sound channels of the sfx (wChannel5-8) are in the saved data with the ROM addresses of the build that
; wrote the file: off, so the audio engine never reads a stale script (docs/save-v5.md)
	ld hl, wChannel5Flags1
	res 0, [hl] ; SOUND_CHANNEL_ON
	ld hl, wChannel6Flags1
	res 0, [hl] ; SOUND_CHANNEL_ON
	ld hl, wChannel7Flags1
	res 0, [hl] ; SOUND_CHANNEL_ON
	ld hl, wChannel8Flags1
	res 0, [hl] ; SOUND_CHANNEL_ON
	ld hl, wCurMapTileset
	set BIT_NO_PREVIOUS_MAP, [hl]
	ld hl, sSpriteData
	ld de, wSpriteDataStart
	ld bc, wSpriteDataEnd - wSpriteDataStart
	call CopyData
	ld a, [sTileAnimations]
	ldh [hTileAnimations], a

; this part is redundant, LoadCurrentBoxData is always called next
	ld hl, sCurBoxData
	ld de, wBoxDataStart
	ld bc, wBoxDataEnd - wBoxDataStart
	call CopyData

	and a
	jp GoodCheckSum

LoadCurrentBoxData:
	ld a, RAMG_SRAM_ENABLE
	ld [rRAMG], a
	ld a, BANK("Save Data")
	ld [rRAMB], a
	call CheckMainChecksum
	jr nz, CheckSumFailed
	ld hl, sCurBoxData
	ld de, wBoxDataStart
	ld bc, wBoxDataEnd - wBoxDataStart
	call CopyData
	and a
	jp GoodCheckSum

LoadPartyAndDexData:
	ld a, RAMG_SRAM_ENABLE
	ld [rRAMG], a
	ld a, BANK("Save Data")
	ld [rRAMB], a
	call CheckMainChecksum
	jp nz, CheckSumFailed
	ld hl, sPartyData
	ld de, wPartyDataStart
	ld bc, wPartyDataEnd - wPartyDataStart
	call CopyData
	ld hl, sMainData
	ld de, wPokedexOwned
	ld bc, wPokedexSeenEnd - wPokedexOwned
	call CopyData
	and a
	jp GoodCheckSum

; GX: the main checksum of version 4 is stored XOR GX_V4_CHECKSUM_KEY, so that a build that does not
; know version 4 (its checksum is the plain one) refuses the file. This build reads both (an old save
; has the plain one) and writes the keyed one, whatever the version in the file: even a version 3 file
; with a version 4 party, as FinishMigration leaves it for a moment, must not load in an old build.
; Z if the checksum of the file is right (either form).
CheckMainChecksum:
	ld hl, sGameData
	ld bc, sGameDataEnd - sGameData
	call CalcCheckSum
	ld c, a
	ld a, [sMainDataCheckSum]
	cp c
	ret z
	xor GX_V4_CHECKSUM_KEY
	cp c
	ret

; The keyed main checksum of the file (SRAM bank of the save data selected).
SealMainChecksum:
	ld hl, sGameData
	ld bc, sGameDataEnd - sGameData
	call CalcCheckSum
	xor GX_V4_CHECKSUM_KEY
	ld [sMainDataCheckSum], a
	ret

CheckSumFailed:
	scf
	; fallthrough

GoodCheckSum:
	ld a, RAMG_SRAM_DISABLE ; (not xor a: preserve flags)
	ld [rRAMG], a
	ret

; GX: a file with the plain main checksum was written by a build of version 3 or older (every version 4
; build seals the keyed one), and up to 6.9 the Cable Club exchange overwrote the version byte with a
; byte of the partner's data before the next save. So the byte of such a file is not trusted
; (docs/natures.md "Version byte of a plain file"):
; - above 3 it can only be that garbage: the file is taken as version 3;
; - below 3 the file is taken as version 3 if its extension block is one a version 3 build wrote
;   (IsV3ExtBlock), else the byte stands (a real older file, or an empty block: no proof either way).
; The new byte goes into the file with the plain checksum it implies, so the migration (and a power cut
; in it) sees one consistent version 3 file. Bit 7, the happiness step phase, is kept.
; SRAM enabled, the save bank selected, the checksum already checked (either form).
RepairPlainSaveVersion:
	ld hl, sGameData
	ld bc, sGameDataEnd - sGameData
	call CalcCheckSum
	ld hl, sMainDataCheckSum
	cp [hl]
	ret nz ; keyed: a version 4 build, whose exchange keeps the byte
	ld a, [sGXSaveVersion]
	and GX_SAVE_VERSION_MASK
	cp GX_LAST_PLAIN_SAVE_VERSION
	ret z
	jr nc, .repair
	call IsV3ExtBlock
	ret nz
.repair
	ld hl, sGXSaveVersion
	ld a, [hl]
	ld b, a
	and 1 << BIT_HAPPINESS_STEP_PHASE
	or GX_LAST_PLAIN_SAVE_VERSION
	ld c, a
	ld a, [sMainDataCheckSum] ; the complement of the sum: replacing b by c lowers it by c - b
	add b
	sub c
	ld [hl], c
	ld [sMainDataCheckSum], a ; right after the byte (a cut between the two stores: "file destroyed")
	ret

; Z if the saved extension block is one that a version 3 or later build wrote: its checksum right, the
; reserved bytes 0 (no build writes them), and not empty (a version 3 build that loads an older file
; writes the empty block at once, ResetGXExtData, before the file is ever saved with version 3).
; Cartridge RAM never written passes only with 69 zero bytes and a matching checksum.
IsV3ExtBlock:
	ld hl, sGXExtSaved
	ld bc, GX_EXT_SIZE
	call CalcCheckSum
	ld hl, sGXExtChecksum
	cp [hl]
	ret nz
	ld hl, sGXExtSaved
	lb bc, GX_EXT_SIZE - (sGXExtReserved - sGXExtPlay), sGXExtReserved - sGXExtPlay
	xor a
.used
	or [hl]
	inc hl
	dec c
	jr nz, .used
	and a
	jr z, .empty
	xor a
.reserved
	or [hl]
	inc hl
	dec b
	jr nz, .reserved
	and a
	ret
.empty
	inc a ; nz
	ret
	ASSERT BANK(sGXExtSaved) == BANK(sGameData), "IsV3ExtBlock reads the block in the save bank"
	ASSERT sGXExtReserved > sGXExtPlay && sGXExtReserved < sGXExtPlay + GX_EXT_SIZE

TryLoadSaveFileIgnoreChecksum: ; unreferenced
; don't update wSaveFileStatus upon success or failure
; don't display warning in case of failed checksum
	call LoadMainData
	call LoadCurrentBoxData
	jp LoadPartyAndDexData

SaveMenu:
	farcall PrintSaveScreenText
	ld hl, WouldYouLikeToSaveText
	call SaveTheGame_YesOrNo
	and a   ;|0 = Yes|1 = No|
	ret nz
	ld a, [wSaveFileStatus]
	dec a
	jr z, .save
	call CheckPreviousSaveFile
	jr z, .save
	ld hl, OlderFileWillBeErasedText
	call SaveTheGame_YesOrNo
	and a
	ret nz
.save
	call SaveGameData
	hlcoord 1, 13
	lb bc, 4, 18
	call ClearScreenArea
	hlcoord 1, 14
	ld hl, GameSavedText
	call PrintText
	ld a, SFX_SAVE
	call PlaySoundWaitForCurrent
	call WaitForSoundToFinish
	ld c, 10
	jp DelayFrames

NowSavingString:
	db "Sauvegarde...@"

SaveTheGame_YesOrNo:
	call PrintText
	hlcoord 0, 7
	lb bc, 8, 1
	ld a, TWO_OPTION_MENU
	ld [wTextBoxID], a
	call DisplayTextBoxID
	ld a, [wCurrentMenuItem]
	ret

WouldYouLikeToSaveText:
	text_far _WouldYouLikeToSaveText
	text_end

GameSavedText:
	text_far _GameSavedText
	text_end

OlderFileWillBeErasedText:
	text_far _OlderFileWillBeErasedText
	text_end

SaveMainData:
	ld a, RAMG_SRAM_ENABLE
	ld [rRAMG], a
	ld a, BANK("Save Data")
	ld [rRAMB], a

	ld hl, wPlayerName
	ld de, sPlayerName
	ld bc, NAME_LENGTH
	call CopyData
	ld hl, wMainDataStart
	ld de, sMainData
	ld bc, wMainDataEnd - wMainDataStart
	call CopyData
	ld hl, wSpriteDataStart
	ld de, sSpriteData
	ld bc, wSpriteDataEnd - wSpriteDataStart
	call CopyData

; this part is redundant, SaveCurrentBoxData is always called next
	ld hl, wBoxDataStart
	ld de, sCurBoxData
	ld bc, wBoxDataEnd - wBoxDataStart
	call CopyData

	ldh a, [hTileAnimations]
	ld [sTileAnimations], a
	call SealMainChecksum
	xor a
	ld [rRAMG], a
	ret

SaveCurrentBoxData:
	ld a, RAMG_SRAM_ENABLE
	ld [rRAMG], a
	ld a, BANK("Save Data")
	ld [rRAMB], a
	ld hl, wBoxDataStart
	ld de, sCurBoxData
	ld bc, wBoxDataEnd - wBoxDataStart
	call CopyData
	call SealMainChecksum
	xor a
	ld [rRAMG], a
	ret

SavePartyAndDexData:
	ld a, RAMG_SRAM_ENABLE
	ld [rRAMG], a
	ld a, BANK("Save Data")
	ld [rRAMB], a
	ld hl, wPartyDataStart
	ld de, sPartyData
	ld bc, wPartyDataEnd - wPartyDataStart
	call CopyData
	ld hl, wPokedexOwned ; pokédex only
	ld de, sMainData
	ld bc, wPokedexSeenEnd - wPokedexOwned
	call CopyData
	call SealMainChecksum
	xor a
	ld [rRAMG], a
	ret

; TryLoadSaveFile, a save that UpgradeGXSave migrated: the second Day Care slot is converted in the
; play copy of the extension block, then the whole file is written. Nothing has been played since
; the load, so the order is free, and it is chosen so that a power cut at any point still loads right
; (docs/natures.md, "The migration save and a power cut"): the party first, the extension block second, the main data
; (which holds the version byte, and the current box) last. A cut leaves
; - after the party: version 3 and a v4 party, the next load converts again and skips the party;
; - after the block: version 3 and a v4 party and block, the same;
; - during a copy: a wrong checksum ("file destroyed"), as a cut in any save of this game.
; The checksum written each time is the keyed one, so an old build never reads the half-written file.
; Version 5 (docs/save-v5.md): MigrateToV5 gives the Day Care Pokémon their Everstone (slot 1 in WRAM, slot 2 in
; the play copy); the version byte, in the main data, is still written last: a cut before it leaves a v4 file
; that migrates again to the same bytes.
FinishMigration:
	callfar ConvertDayCare2Play
	gxhook HOOK_MIGRATE_TO_V5 ; MigrateToV5 (save_v5.asm), after LoadGXExtData: the Everstone bits are in the block
	ld a, $2
	ld [wSaveFileStatus], a
	call SavePartyAndDexData
	call SaveGXExtData
	jp SaveMainData ; (it copies the current box too: SaveCurrentBoxData would write the same)

SaveGameData::
	ld a, $2
	ld [wSaveFileStatus], a
	call SaveMainData
	call SaveCurrentBoxData
	call SavePartyAndDexData
	; fallthrough: GX, the extension block last, after the party it trades Pokemon with (a
	; power cut before it leaves the old party with the old block, docs/breeding.md "Limits")

; GX extension block (batch 6, docs/breeding.md "Save v3"). Each routine enables SRAM and
; selects its bank itself: the RTC latch leaves rRAMB on a clock register.

; Play copy -> saved copy, then its checksum.
SaveGXExtData::
	call SelectGXExtSRAM
	ld hl, sGXExtPlay
	ld de, sGXExtSaved
	ld bc, GX_EXT_SIZE
	call CopyData
	jr SealGXExtSaved

; After a load: saved copy -> play copy. A saved copy whose checksum is wrong (the block
; is corrupted) is cleared, with the play copy, and the game goes on without it.
LoadGXExtData::
	call SelectGXExtSRAM
	ld hl, sGXExtSaved
	ld bc, GX_EXT_SIZE
	call CalcCheckSum
	ld c, a
	ld a, [sGXExtChecksum]
	cp c
	jr nz, ResetGXExtData
	ld hl, sGXExtSaved
	ld de, sGXExtPlay
	ld bc, GX_EXT_SIZE
	call CopyData
	jr CloseGXExtSRAM

; Both copies zeroed, the saved one with its checksum. Called by UpgradeGXSave (a save
; from before version 3 has no block) and on a corrupted block.
ResetGXExtData::
	call SelectGXExtSRAM
	ld hl, sGXExtPlay
	ld bc, GX_EXT_SIZE * 2 ; the saved copy follows the play copy (ram/sram.asm)
	xor a
	call FillMemory
	; fallthrough

SealGXExtSaved:
	ld hl, sGXExtSaved
	ld bc, GX_EXT_SIZE
	call CalcCheckSum
	ld [sGXExtChecksum], a
	jr CloseGXExtSRAM

; New game: the play copy must not keep the previous game's block (the saved copy stays,
; a reset before the first save loads it back).
ClearGXExtPlay::
	call SelectGXExtSRAM
	ld hl, sGXExtPlay
	ld bc, GX_EXT_SIZE
	xor a
	call FillMemory
	; fallthrough

CloseGXExtSRAM:
	xor a
	ld [rRAMG], a
	ret

SelectGXExtSRAM:
	ld a, RAMG_SRAM_ENABLE
	ld [rRAMG], a
	ld a, BANK(sGXExtPlay)
	ld [rRAMB], a
	ret

CalcCheckSum:
;Check Sum (result[1 byte] is complemented)
	ld d, 0
.loop
	ld a, [hli]
	add d
	ld d, a
	dec bc
	ld a, b
	or c
	jr nz, .loop
	ld a, d
	cpl
	ret

; GX: writes the checksums of the 6 boxes of the SRAM bank in use again, after
; UpgradeGXSave edited them (same as the end of CopyBoxToOrFromSRAM)
RecalcBoxChecksums::
	ld hl, sBox1 ; sBox7
	ld bc, sBank2AllBoxesChecksum - sBox1
	call CalcCheckSum
	ld [sBank2AllBoxesChecksum], a ; sBank3AllBoxesChecksum
	; fallthrough

CalcIndividualBoxCheckSums:
	ld hl, sBox1 ; sBox7
	ld de, sBank2IndividualBoxChecksums ; sBank3IndividualBoxChecksums
	ld b, NUM_BOXES / 2
.loop
	push bc
	push de
	ld bc, wBoxDataEnd - wBoxDataStart
	call CalcCheckSum
	pop de
	ld [de], a
	inc de
	pop bc
	dec b
	jr nz, .loop
	ret

GetBoxSRAMLocation:
; in: a = box num
; out: b = box SRAM bank, hl = pointer to start of box
	ld hl, BoxSRAMPointerTable
	ld a, [wCurrentBoxNum]
	and BOX_NUM_MASK
	cp NUM_BOXES / 2
	ld b, 2
	jr c, .next
	inc b
	sub NUM_BOXES / 2
.next
	ld e, a
	ld d, 0
	add hl, de
	add hl, de
	ld a, [hli]
	ld h, [hl]
	ld l, a
	ret

BoxSRAMPointerTable:
	dw sBox1 ; sBox7
	dw sBox2 ; sBox8
	dw sBox3 ; sBox9
	dw sBox4 ; sBox10
	dw sBox5 ; sBox11
	dw sBox6 ; sBox12

ChangeBox::
; GX: no "the game will be saved" question; the save itself stays (it is what
; keeps party and boxes consistent if the game is reset), see
; docs/quality-of-life.md
	ld hl, wCurrentBoxNum
	bit BIT_HAS_CHANGED_BOXES, [hl] ; is it the first time player is changing the box?
	call z, EmptyAllSRAMBoxes ; if so, empty all boxes in SRAM
	call DisplayChangeBoxMenu
	call UpdateSprites
	ld hl, hUILayoutFlags
	set BIT_DOUBLE_SPACED_MENU, [hl]
	call HandleMenuInput
	ld hl, hUILayoutFlags
	res BIT_DOUBLE_SPACED_MENU, [hl]
	bit B_PAD_B, a
	ret nz
	call GetBoxSRAMLocation
	ld e, l
	ld d, h
	ld hl, wBoxDataStart
	call CopyBoxToOrFromSRAM ; copy old box from WRAM to SRAM
	ld a, [wCurrentMenuItem]
	set BIT_HAS_CHANGED_BOXES, a
	ld [wCurrentBoxNum], a
	call GetBoxSRAMLocation
	ld de, wBoxDataStart
	call CopyBoxToOrFromSRAM ; copy new box from SRAM to WRAM
	ld hl, wCurMapTextPtr
	ld de, wChangeBoxSavedMapTextPointer
	ld a, [hli]
	ld [de], a
	inc de
	ld a, [hl]
	ld [de], a
	call RestoreMapTextPointer
	call SaveGameData
	ld hl, wChangeBoxSavedMapTextPointer
	call SetMapTextPointer
	ld a, SFX_SAVE
	call PlaySoundWaitForCurrent
	call WaitForSoundToFinish
	ret

CopyBoxToOrFromSRAM:
; copy an entire box from hl to de with b as the SRAM bank
	push hl
	ld a, RAMG_SRAM_ENABLE
	ld [rRAMG], a
	ld a, b
	ld [rRAMB], a
	ld bc, wBoxDataEnd - wBoxDataStart
	call CopyData
	pop hl

; mark the source box as an empty box
	xor a
	ld [hli], a
	dec a
	ld [hl], a

	ld hl, sBox1 ; sBox7
	ld bc, sBank2AllBoxesChecksum - sBox1
	call CalcCheckSum
	ld [sBank2AllBoxesChecksum], a ; sBank3AllBoxesChecksum
	call CalcIndividualBoxCheckSums
	xor a
	ld [rRAMG], a
	ret

DisplayChangeBoxMenu:
	xor a
	ldh [hAutoBGTransferEnabled], a
	ld a, PAD_A | PAD_B
	ld [wMenuWatchedKeys], a
	ld a, 11
	ld [wMaxMenuItem], a
	ld a, 1
	ld [wTopMenuItemY], a
	ld a, 10
	ld [wTopMenuItemX], a
	xor a
	ld [wMenuWatchMovingOutOfBounds], a
	ld a, [wCurrentBoxNum]
	and BOX_NUM_MASK
	ld [wCurrentMenuItem], a
	ld [wLastMenuItem], a
	hlcoord 0, 0
	ld b, 2
	ld c, 7
	call TextBoxBorder
	ld hl, ChooseABoxText
	call PrintText
	hlcoord 9, 0
	ld b, 12
	ld c, 9
	call TextBoxBorder
	ld hl, hUILayoutFlags
	set BIT_SINGLE_SPACED_LINES, [hl]
	ld de, BoxNames
	hlcoord 11, 1
	call PlaceString
	ld hl, hUILayoutFlags
	res BIT_SINGLE_SPACED_LINES, [hl]
	ld a, [wCurrentBoxNum]
	and BOX_NUM_MASK
	cp 9
	jr c, .singleDigitBoxNum
	sub 9
	hlcoord 6, 2
	ld [hl], '1'
	add '0'
	jr .next
.singleDigitBoxNum
	add '1'
.next
	ldcoord_a 7, 2
	hlcoord 1, 2
	ld de, BoxNoText
	call PlaceString
	call GetMonCountsForAllBoxes
	hlcoord 18, 1
	ld de, wBoxMonCounts
	ld bc, SCREEN_WIDTH
	ld a, NUM_BOXES
.loop
	push af
	ld a, [de]
	and a ; is the box empty?
	jr z, .skipPlacingPokeball
	ld [hl], $78 ; place pokeball tile next to box name if box not empty
.skipPlacingPokeball
	add hl, bc
	inc de
	pop af
	dec a
	jr nz, .loop
	ld a, 1
	ldh [hAutoBGTransferEnabled], a
	ret

ChooseABoxText:
	text_far _ChooseABoxText
	text_end

BoxNames:
	db   "BOITE 1"
	next "BOITE 2"
	next "BOITE 3"
	next "BOITE 4"
	next "BOITE 5"
	next "BOITE 6"
	next "BOITE 7"
	next "BOITE 8"
	next "BOITE 9"
	next "BOITE10"
	next "BOITE11"
	next "BOITE12@"

BoxNoText:
	db "BOITE@"

EmptyAllSRAMBoxes:
; marks all boxes in SRAM as empty (initialisation for the first time the
; player changes the box)
	ld a, RAMG_SRAM_ENABLE
	ld [rRAMG], a
	ld a, BANK("Saved Boxes 1")
	ld [rRAMB], a
	call EmptySRAMBoxesInBank
	ld a, BANK("Saved Boxes 2")
	ld [rRAMB], a
	call EmptySRAMBoxesInBank
	xor a
	ld [rRAMG], a
	ret

EmptySRAMBoxesInBank:
; marks every box in the current SRAM bank as empty
	ld hl, sBox1 ; sBox7
	call EmptySRAMBox
	ld hl, sBox2 ; sBox8
	call EmptySRAMBox
	ld hl, sBox3 ; sBox9
	call EmptySRAMBox
	ld hl, sBox4 ; sBox10
	call EmptySRAMBox
	ld hl, sBox5 ; sBox11
	call EmptySRAMBox
	ld hl, sBox6 ; sBox12
	call EmptySRAMBox
	ld hl, sBox1 ; sBox7
	ld bc, sBank2AllBoxesChecksum - sBox1
	call CalcCheckSum
	ld [sBank2AllBoxesChecksum], a ; sBank3AllBoxesChecksum
	call CalcIndividualBoxCheckSums
	ret

EmptySRAMBox:
	xor a
	ld [hli], a
	dec a
	ld [hl], a
	ret

GetMonCountsForAllBoxes:
	ld hl, wBoxMonCounts
	push hl
	ld a, RAMG_SRAM_ENABLE
	ld [rRAMG], a
	ld a, BANK("Saved Boxes 1")
	ld [rRAMB], a
	call GetMonCountsForBoxesInBank
	ld a, BANK("Saved Boxes 2")
	ld [rRAMB], a
	call GetMonCountsForBoxesInBank
	xor a
	ld [rRAMG], a
	pop hl

; copy the count for the current box from WRAM
	ld a, [wCurrentBoxNum]
	and BOX_NUM_MASK
	ld c, a
	ld b, 0
	add hl, bc
	ld a, [wBoxCount]
	ld [hl], a

	ret

GetMonCountsForBoxesInBank:
	ld a, [sBox1] ; sBox7
	ld [hli], a
	ld a, [sBox2] ; sBox8
	ld [hli], a
	ld a, [sBox3] ; sBox9
	ld [hli], a
	ld a, [sBox4] ; sBox10
	ld [hli], a
	ld a, [sBox5] ; sBox11
	ld [hli], a
	ld a, [sBox6] ; sBox12
	ld [hli], a
	ret

; check if we're trying to save over a different playthrough
; return result in zero flag
; z set: a valid save file was found, and saved PlayerID is different from wPlayerID
CheckPreviousSaveFile:
	ld a, RAMG_SRAM_ENABLE
	ld [rRAMG], a
	ld a, BANK("Save Data")
	ld [rRAMB], a
	ld a, [sPlayerName]
	and a
	jr z, .next
	call CheckMainChecksum
	jr nz, .next ; return z set if save data is corrupted
	ld hl, sMainData + (wPlayerID - wMainDataStart) ; player ID
	ld a, [hli]
	ld h, [hl]
	ld l, a
	ld a, [wPlayerID]
	cp l
	jr nz, .next
	ld a, [wPlayerID + 1]
	cp h
.next
	ld a, RAMG_SRAM_DISABLE
	ld [rRAMG], a
	ret

SaveHallOfFameTeams:
	ld a, [wNumHoFTeams]
	dec a
	cp HOF_TEAM_CAPACITY
	jr nc, .shiftHOFTeams
	ld hl, sHallOfFame
	ld bc, HOF_TEAM
	call AddNTimes
	ld e, l
	ld d, h
	ld hl, wHallOfFame
	ld bc, HOF_TEAM
	jr HallOfFame_Copy

.shiftHOFTeams
; if the space designated for HOF teams is full, then shift all HOF teams to the next slot, making space for the new HOF team
; this deletes the last HOF team though
	ld hl, sHallOfFame + HOF_TEAM
	ld de, sHallOfFame
	ld bc, HOF_TEAM * (HOF_TEAM_CAPACITY - 1)
	call HallOfFame_Copy
	ld hl, wHallOfFame
	ld de, sHallOfFame + HOF_TEAM * (HOF_TEAM_CAPACITY - 1)
	ld bc, HOF_TEAM
	jr HallOfFame_Copy

LoadHallOfFameTeams:
	ld hl, sHallOfFame
	ld bc, HOF_TEAM
	ld a, [wHoFTeamIndex]
	call AddNTimes
	ld de, wHallOfFame
	ld bc, HOF_TEAM
	; fallthrough

HallOfFame_Copy:
	ld a, RAMG_SRAM_ENABLE
	ld [rRAMG], a
	xor a
	ld [rRAMB], a
	call CopyData
	xor a
	ld [rRAMG], a
	ret

; Fill SRAM with $ff, erasing save data. Used by DoClearSaveDialogue
ClearAllSRAMBanks:
	ld a, RAMG_SRAM_ENABLE
	ld [rRAMG], a
	xor a
	call .PadSRAM_FF
	ld a, 1
	call .PadSRAM_FF
	ld a, 2
	call .PadSRAM_FF
	ld a, 3
	call .PadSRAM_FF
	xor a
	ld [rRAMG], a
	ret

.PadSRAM_FF
	ld [rRAMB], a
	ld hl, STARTOF(SRAM)
	ld bc, SIZEOF(SRAM)
	ld a, $ff
	jp FillMemory
