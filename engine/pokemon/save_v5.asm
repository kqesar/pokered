; Save version 5 (Batch 9, step B9.3, docs/save-v5.md): the v4 -> v5 step of the migration.
;
; Version 5 gives a meaning to bytes 24-26 of the struct (item, ball, spare) and to bits 5-6 of the nature byte (the
; ability slot). A v4 file has 0 in all of them (WriteNatureByte, ConvertBoxMon and the cable decode never wrote
; anything else), and 0 means "no item, a POKé BALL, the derived slot": no Pokémon of the party, the boxes or the
; Hall of Fame changes. The one thing to convert is the PIERRE STASE given to a Day Care keeper in 7.0 / 8.0
; (docs/batch9-plan.md D16): the Pokémon of that slot now holds one, and the stone of the bag stays.
;
; FinishMigration (save.asm), a file older than version 5, after LoadGXExtData: the Everstone bits and the Day Care
; slot 2 live in the extension block, which is only loaded after UpgradeGXSave, so the step cannot run there. Slot 1
; (wDayCareMon) is in WRAM and reaches the file with the main data. Slot 2 is written in the play copy and in the
; saved copy, the saved byte and its checksum in two consecutive stores (one byte of 0 -> EVERSTONE moves the
; checksum by a known amount, unlike ConvertDayCare2Play's rewrite): the block copy of SaveGXExtData then changes
; nothing, so a power cut inside it no longer loses the slot (M1 of the B9.3 review).
; Idempotent: it writes the same byte at every run, and only into an empty hand, so a power cut between the copies of
; FinishMigration and a second load give the same file. The bits (BIT_BREED_EVERSTONE_SLOT1 / _SLOT2) are not cleared:
; nothing writes them from version 5 on, B9.6 stops reading them. Clobbers a, b, hl.
MigrateToV5::
	ld a, RAMG_SRAM_ENABLE
	ld [rRAMG], a
	ld a, BANK(sGXBreedFlags)
	ld [rRAMB], a
; Lot 11.1: FinishMigration also runs for a v5 file (the v5 -> v6 step), and this routine is not meant for it: the bits are
; never cleared, so a player who took the stone away from a Day Care Pokémon in 9.0 or 10.0 would get it back. Gated by the
; file's own version byte (the commit has not run yet), as ConvertDayCare2Play is.
	ld a, [sGXSaveVersion]
	and GX_SAVE_VERSION_MASK
	cp 5
	jr nc, .done
	ASSERT BANK(sGXSaveVersion) == BANK(sGXBreedFlags)
	ld a, [sGXBreedFlags]
	ld b, a
	bit BIT_BREED_EVERSTONE_SLOT1, b
	jr z, .slot2
	ld a, [wDayCareInUse]
	and a
	jr z, .slot2 ; a stale bit with no Pokémon
	ld a, [wDayCareMon + MON_ITEM]
	and a
	jr nz, .slot2 ; never overwrite an item
	ld a, EVERSTONE
	ld [wDayCareMon + MON_ITEM], a
.slot2
	bit BIT_BREED_EVERSTONE_SLOT2, b
	jr z, .done
	ld a, [sGXDayCare2InUse]
	and a
	jr z, .done
	ld a, [sGXDayCare2Mon + MON_ITEM]
	and a
	jr nz, .done
	ld a, EVERSTONE
	ld [sGXDayCare2Mon + MON_ITEM], a
; the saved copy too, byte and checksum in two consecutive stores (as RepairPlainSaveVersion): SaveGXExtData then
; rewrites identical bytes, so the saved checksum stays right through its copy and a power cut there keeps the slot.
; The saved byte is 0 like the play one: LoadGXExtData copied it and nothing else touches the slot of a v4 file.
	ld a, [sGXExtChecksum] ; the complement of the sum: the byte goes from 0 to EVERSTONE
	sub EVERSTONE
	ld hl, sGXExtSaved + (sGXDayCare2Mon - sGXExtPlay) + MON_ITEM
	ld [hl], EVERSTONE
.sealSaved ; (a cut here, one instruction: a wrong block checksum, the block is reset at the next load)
	ld [sGXExtChecksum], a
.done
	xor a ; RAMG_SRAM_DISABLE
	ld [rRAMG], a
	ret
	ASSERT BANK(sGXDayCare2Mon) == BANK(sGXBreedFlags) && BANK(sGXExtChecksum) == BANK(sGXBreedFlags)
