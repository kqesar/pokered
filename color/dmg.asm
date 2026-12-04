; This gets run when you try to play it on a DMG. Shows an error message and waits.
; (pokered-gbc played a jingle here from an audio engine copy in bank $31; its call
; was commented out and nothing read the bank, so Lot 10.1 removed the copy.)

RunDmgError::
	ld hl, Code_d000
	ld de, $d000
	ld b, Code_d000_end - Code_d000

.codeCopyLoop
	ld a, [hli]
	ld [de], a
	inc de
	dec b
	jr nz, .codeCopyLoop

	di
	call DisableLCD

	; Load font
	ld de, FontCopy
	ld bc, (FontCopyEnd - FontCopy) / 2
	ld hl, vFont

.nextByte
	ld a, [de]
	ld [hli], a
	ld [hli], a
	inc de
	dec bc
	ld a, c
	or b
	jr nz, .nextByte

	; Load text

	ld de, DmgText
	lb bc, 4, 20
	hlbgcoord 0, 7

.nextCharacter
	ld a, [de]
	inc de
	ld [hli], a
	dec c
	jr nz, .nextCharacter

	push de
	ld de, 32 - 20
	add hl, de
	pop de
	ld c, 20
	dec b
	jr nz, .nextCharacter

	call EnableLCD
	ei
	jp $d000


; Copied to RAM at $d000
Code_d000:
	ld hl, rSTAT
.frameWait
	bit 2, [hl]
	jr z, .frameWait
	jr Code_d000
Code_d000_end:



FontCopy:
	INCBIN "gfx/font/font.1bpp"
FontCopyEnd:

DmgText:
	db "  Ce jeu ne marche  "
	db "     que sur la     "
	db "   Game Boy Color   "
	db "     ou la GBA      "
