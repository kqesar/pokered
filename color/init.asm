InitGbcMode:: ; Sets double speed & clears extra memory
; GX (docs/ezflash-goomba.md): the Goomba Color GBA emulator starts the game with a DMG's C, DE and HL (C = $13,
; DE = $00D8, HL = $014D) where a real CGB, or a GBA running a GBC game, has C = 0, DE = $FF56, HL = $000D. D and E
; reach this far untouched (jpfar clobbers a, b, c and hl); InitializeColor checked C and made D non-zero when it was
; not $13. Goomba does not emulate the VRAM lock, so it does not need the VBlank room of double speed, and double
; speed is what slows it down: it stays in single speed.
; b = the flags kept in W2_EzFlags (ClearGbcMemory keeps that byte, so they survive a soft reset).
	ld b, 0
	ld a, d
	and a
	jr nz, .realConsole
	ld a, e
	cp $d8
	jr nz, .realConsole
	ld b, 1 << BIT_EZ_GOOMBA
	jr .keepFlags
.realConsole
	ld a, $01
	; Set double speed mode
	ldh [rSPD], a
	stop
.keepFlags
	ld a, 2
	ldh [rWBK], a
	ld a, b
	ld [W2_EzFlags], a
	xor a
	ldh [rWBK], a

	; Clear memory (banks 2-7), except W2_EzFlags
ClearGbcMemory::
	ld a, 2
	ldh [rWBK], a
	ld a, [W2_EzFlags]
	ld e, a ; (FillMemory keeps de)
	ld d, 7
.clearBank
	ld a, d
	ldh [rWBK], a
	xor a
	ld hl, W2_BgPaletteData
	ld bc, $0f00 ; Leave a bit of space for the stack
	call FillMemory
	dec d
	ld a, d
	dec a
	jr nz, .clearBank

	ld a, 2
	ldh [rWBK], a
	ld a, e
	ld [W2_EzFlags], a
	xor a
	ldh [rWBK], a
	ret
