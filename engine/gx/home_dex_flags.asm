; Pokédex flags of a 16-bit Pokédex number (GX 11.4 e, docs/species16.md "11.4 (e)"). Moved from ROM0 to the "Moved from Home" ROMX
; section by P2 (docs/home-budget.md): home/dex_flags.asm keeps the old names as `gxhook` stubs, these are the real routines.
;
; A number of 1-DEX_WRAM_FLAGS is a bit of the Main Data arrays wPokedexOwned / wPokedexSeen, a number of DEX_WRAM_FLAGS + 1 to
; NUM_DEX_FLAGS (the plan's "flags 201-296") a bit of sGXDexOwnedExt / sGXDexSeenExt in the GX block, SRAM bank 1. Every
; place that tests, sets, resets or counts a Pokédex flag goes through the routines below, so that no caller knows which range
; a number is in.
	ASSERT LOW(wPokedexOwned) != LOW(wPokedexSeen), "DexFlagAction tells the arrays apart by the low byte of hl"
	ASSERT wPokedexOwnedEnd - wPokedexOwned == wPokedexSeenEnd - wPokedexSeen, "the two flag arrays have one size"
	ASSERT DEX_WRAM_FLAGS <= (wPokedexOwnedEnd - wPokedexOwned) * 8, "the first range fits the WRAM array"
	ASSERT DEX_WRAM_FLAGS < 256 && DEX_EXT_FLAGS < 256, "a bit index within a range is one byte"

; Flag action b (FLAG_RESET / FLAG_SET / FLAG_TEST, as FlagAction) on the bit of number de (1-based) of the array hl
; (wPokedexOwned or wPokedexSeen). Out: c = the result as FlagAction gives it (a test: non-zero if the flag was set). A number
; past NUM_DEX_FLAGS (and 0) is no flag: nothing is written, a test finds 0. Keeps b, de, hl (DexFlagActionNum too). The SRAM range opens SRAM for
; the access and closes it again, as every GX SRAM accessor does (rtc.asm).
_DexFlagActionNum::
; the number is in wPokedexNum / wPokedexNumHi (left as they are); keeps de too
	push de
	ld a, [wPokedexNumHi]
	ld d, a
	ld a, [wPokedexNum]
	ld e, a
	call _DexFlagAction
	pop de
	ret

_DexFlagAction::
	push hl
	push de
	dec de
	ld a, d
	and a
	jr nz, .ext
	ld a, e
	cp DEX_WRAM_FLAGS
	jr nc, .ext
	call DexFlagBit ; WRAM: hl is the array, e the bit
	jr .done
.ext ; de = bit index + 0, from DEX_WRAM_FLAGS on
	ld a, e
	sub LOW(DEX_WRAM_FLAGS)
	ld e, a
	ld a, d
	sbc HIGH(DEX_WRAM_FLAGS)
	jr nz, .none ; (also a number 0: de was $ffff)
	ld a, e
	cp DEX_EXT_FLAGS
	jr nc, .none
	ld a, l
	ld hl, sGXDexOwnedExt
	cp LOW(wPokedexOwned)
	jr z, .gotArray
	ld hl, sGXDexSeenExt
.gotArray
	ld a, RAMG_SRAM_ENABLE
	ld [rRAMG], a
	ld a, BANK(sGXDexOwnedExt)
	ld [rRAMB], a
	call DexFlagBit
	push af
	xor a ; RAMG_SRAM_DISABLE
	ld [rRAMG], a
	pop af
	jr .done
.none
	xor a
.done
	pop de
	pop hl
	ld c, a
	ret

; hl = a flag array, e = the bit, b = the action -> a = the result (FlagAction's). Clobbers d, hl. Keeps b, e.
DexFlagBit:
	ld a, e
	srl a
	srl a
	srl a
	add l
	ld l, a
	jr nc, .noCarry
	inc h
.noCarry
	ld a, e
	and 7
	ld d, a
	ld a, 1
	inc d
.shift
	dec d
	jr z, .shifted
	add a
	jr .shift
.shifted ; a = the bit's mask
	ld d, a
	ld a, b
	and a
	jr z, .reset
	cp FLAG_TEST
	jr z, .test
	ld a, [hl] ; set
	or d
	ld [hl], a
	ret
.reset
	ld a, d
	cpl
	and [hl]
	ld [hl], a
	ret
.test
	ld a, [hl]
	and d
	ret

; hl = wPokedexOwned or wPokedexSeen -> de = how many of the NUM_DEX_FLAGS flags are set (16 bits: up to 296).
; Clobbers a, bc, hl and wNumSetBits (= wPokedexNum: the caller that keeps a number sets it again).
_CountDexFlags::
	ld a, l
	push af ; which array
	ld b, wPokedexOwnedEnd - wPokedexOwned
	call CountSetBits
	ld a, [wNumSetBits]
	pop bc ; b = which array
	push af ; the count of the first range
	ld a, b
	ld hl, sGXDexOwnedExt
	cp LOW(wPokedexOwned)
	jr z, .gotArray
	ld hl, sGXDexSeenExt
.gotArray
	ld a, RAMG_SRAM_ENABLE
	ld [rRAMG], a
	ld a, BANK(sGXDexOwnedExt)
	ld [rRAMB], a
	ld b, DEX_EXT_BYTES
	call CountSetBits
	xor a ; RAMG_SRAM_DISABLE
	ld [rRAMG], a
	ld a, [wNumSetBits]
	ld c, a
	pop af
	add c
	ld e, a
	ld a, 0
	adc 0
	ld d, a
	ret

; -> a = the number of owned Pokémon, 255 at most (every threshold of the game is below it: Oak's aides, the posters, the
; Celadon game designer). Clobbers bc, de, hl and wNumSetBits.
_CountDexOwnedSat::
	ld hl, wPokedexOwned
	call _CountDexFlags
	ld a, d
	and a
	ld a, e
	ret z
	ld a, $ff
	ret

; de = a count (or a Pokédex number) -> prints it at hl in 3 digits (a number: with leading zeros, a count: right-aligned).
; Through wSpecies16Tmp, the big-endian word PrintNumber wants.
_PrintDexNum::
; the number in wPokedexNum / wPokedexNumHi
	ld a, [wPokedexNumHi]
	ld d, a
	ld a, [wPokedexNum]
	ld e, a
	ld b, LEADING_ZEROES | 2
	jr PrintDexWord

_PrintDexCount::
	ld b, 2
PrintDexWord:
	ld a, d
	ld [wSpecies16Tmp], a ; species-lo ok (a number word, both bytes)
	ld a, e
	ld [wSpecies16Tmp + 1], a ; species-lo ok (a number word, both bytes)
	ld de, wSpecies16Tmp ; species-lo ok (a number word, both bytes)
	ld c, 3
	call PrintNumber
	xor a ; the scratch word is 0 again (W1's transient range is 0 after a load: the CONTINUE box prints counts)
	ld [wSpecies16Tmp], a ; species-lo ok (a number word, both bytes)
	ld [wSpecies16Tmp + 1], a ; species-lo ok (a number word, both bytes)
	ret
