; GX follower Pokémon (engine/overworld/follower.asm): its icon goes to VRAM bank 1,
; from any ROM bank. ROM0: the source bank is mapped while copying.

; Copy c bytes from a:hl (ROM) to de in VRAM bank 1, with the LCD on: each byte is
; written in HBlank or VBlank (the OAM scan that follows still leaves VRAM open).
; Interrupts are off meanwhile (the interrupt wrapper does not save rVBK).
FarCopyToVRAMBank1::
	ld b, a
	ldh a, [hLoadedROMBank]
	push af
	ld a, b
	call SetRomBank
	di
	ld a, 1
	ldh [rVBK], a
.loop
	ldh a, [rSTAT]
	and STAT_BUSY ; OAM scan or drawing
	jr nz, .loop
	ld a, [hli]
	ld [de], a
	inc de
	dec c
	jr nz, .loop
	xor a
	ldh [rVBK], a
	ei
	pop af
	jp SetRomBank
