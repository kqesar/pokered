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
; 11.4 (e): the Pokédex flags 201-296 (docs/save-v6-plan.md), bit n - DEX_WRAM_FLAGS - 1 of the array (DexFlagAction, home/dex_flags.asm).
; Zero in every v3-v5 file, so an old save keeps its dex as it was.
sGXDexOwnedExt::    ds DEX_EXT_BYTES
sGXDexSeenExt::     ds DEX_EXT_BYTES
sGXExtReserved::    ds GX_EXT_SIZE - (@ - sGXExtPlay) ; 0 in every file of a version 3 build (IsV3ExtBlock)
	ASSERT @ - sGXExtPlay == GX_EXT_SIZE, "sGXExtPlay: fields do not fit GX_EXT_SIZE"

sGXExtSaved::       ds GX_EXT_SIZE
sGXExtChecksum::    db ; CalcCheckSum of sGXExtSaved
; ResetGXExtData clears both copies in one fill
	ASSERT sGXExtSaved == sGXExtPlay + GX_EXT_SIZE, "sGXExtSaved must follow sGXExtPlay"

; PC items (save v6, Lot 11.1, docs/save-v6-plan.md): wNumBoxItems and wBoxItems as they were, count + 50 pairs + $FF
; (GX_PC_ITEMS_SIZE bytes), at $b631 right after the block above. The same pattern: a PLAY copy the PC menus read and write
; (SRAM stays enabled with this bank selected while a menu runs), a SAVED copy that only a save writes (a reset without saving
; brings the last saved list back, so a deposit cannot be duplicated), and the checksum of the saved copy. A block is valid by its
; terminator and count (IsPCItemsListOk), never by the checksum alone.
sGXPCItems::         ds GX_PC_ITEMS_SIZE
sGXPCItemsSaved::    ds GX_PC_ITEMS_SIZE
sGXPCItemsChecksum:: db
	ASSERT sGXPCItems == sGXExtChecksum + 1, "the PC block follows the GX block's checksum"
	ASSERT sGXPCItemsSaved == sGXPCItems + GX_PC_ITEMS_SIZE, "sGXPCItemsSaved must follow sGXPCItems"

; The Johto block (Lot 11.6, docs/save-v6-plan.md; its fields are 12.3's: scenes, Fly points, daily flags...): the same pattern at $b6fe, 256 B
; a copy. Valid by its format byte (GX_JOHTO_FORMAT at offset 0), never by the checksum alone. engine/gx/script_vm_cmds.asm reaches the play
; copy by the constant GXJOHTO_PLAY; the assertion below keeps the two in step.
sGXJohto::         ds GX_JOHTO_SIZE
sGXJohtoSaved::    ds GX_JOHTO_SIZE
sGXJohtoChecksum:: db
	ASSERT sGXJohto == sGXPCItemsChecksum + 1, "the Johto block follows the PC block's checksum"
	ASSERT sGXJohtoSaved == sGXJohto + GX_JOHTO_SIZE, "sGXJohtoSaved must follow sGXJohto"
	ASSERT sGXJohto == GXJOHTO_PLAY, "GXJOHTO_PLAY (gx_script_constants.asm) is the play copy"
	ASSERT sGXJohtoChecksum < $c000 - 1, "the Johto block fits SRAM"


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
