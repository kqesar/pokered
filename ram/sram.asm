SECTION "Sprite Buffers", SRAM

sSpriteBuffer0:: ds SPRITEBUFFERSIZE
sSpriteBuffer1:: ds SPRITEBUFFERSIZE
sSpriteBuffer2:: ds SPRITEBUFFERSIZE

	ds $100

sHallOfFame:: ds HOF_TEAM * HOF_TEAM_CAPACITY


SECTION "Save Data", SRAM

	ds $598

sGameData::
sPlayerName::  ds NAME_LENGTH
sMainData::    ds wGXSaveVersion - wMainDataStart
sGXSaveVersion:: db ; GX: wGXSaveVersion in the file (RepairPlainSaveVersion, engine/menus/save.asm)
               ds wMainDataEnd - wGXSaveVersion - 1
sSpriteData::  ds wSpriteDataEnd - wSpriteDataStart
sPartyData::   ds wPartyDataEnd - wPartyDataStart
sCurBoxData::  ds wBoxDataEnd - wBoxDataStart
sTileAnimations:: db
sGameDataEnd::
sMainDataCheckSum:: db


; GX extension block (batch 6, docs/breeding.md "Save v3"), right after the checksum
; above in the same bank ($b530, layout.link). GX_EXT_SIZE bytes, kept twice:
; - the play copy, which the game reads and writes while playing;
; - the saved copy + its checksum, written by SaveGXExtData (end of SaveGameData) and copied back
;   to the play copy by LoadGXExtData after a load, so a reset without saving brings back
;   the last saved state (a mon put in the second Day Care slot cannot be duplicated).
; Layout of one copy, 56 bytes of the second Day Care slot in the order of wDayCare*:
SECTION "GX Save Data", SRAM

sGXExtPlay::
sGXDayCare2InUse::  db ; 0 or 1
sGXDayCare2MonName:: ds NAME_LENGTH
sGXDayCare2MonOT::  ds NAME_LENGTH
sGXDayCare2Mon::    ds BOXMON_STRUCT_LENGTH
sGXBreedFlags::     db ; BIT_BREED_*
sGXStepsToEgg::     db
sGXCompatibility::  db ; cached compatibility of the two Day Care mons
sGXExtReserved::    ds GX_EXT_SIZE - (@ - sGXExtPlay) ; 0 in every file of a version 3 build (IsV3ExtBlock)
	ASSERT @ - sGXExtPlay == GX_EXT_SIZE, "sGXExtPlay: fields do not fit GX_EXT_SIZE"

sGXExtSaved::       ds GX_EXT_SIZE
sGXExtChecksum::    db ; CalcCheckSum of sGXExtSaved
; ResetGXExtData clears both copies in one fill
	ASSERT sGXExtSaved == sGXExtPlay + GX_EXT_SIZE, "sGXExtSaved must follow sGXExtPlay"


; The PC boxes will not fit into one SRAM bank,
; so they use multiple SECTIONs
DEF box_n = 0
MACRO boxes
	REPT \1
		DEF box_n += 1
	sBox{d:box_n}:: ds wBoxDataEnd - wBoxDataStart
	ENDR
ENDM

SECTION "Saved Boxes 1", SRAM

; sBox1 - sBox6
	boxes 6
sBank2AllBoxesChecksum:: db
sBank2IndividualBoxChecksums:: ds 6

SECTION "Saved Boxes 2", SRAM

; sBox7 - sBox12
	boxes 6
sBank3AllBoxesChecksum:: db
sBank3IndividualBoxChecksums:: ds 6

; All 12 boxes fit within 2 SRAM banks
	ASSERT box_n == NUM_BOXES, \
		"boxes: Expected {d:NUM_BOXES} total boxes, got {d:box_n}"

ENDSECTION
