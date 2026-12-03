; GX hook dispatcher (Batch 9, B9.1, docs/hooks.md).
;
; A hook site is `gxhook HOOK_ID` (rst $30 / db HOOK_ID), 2 bytes in any bank. rst $30 jumps here with
; the address of the id byte on the stack. The dispatcher reads the id with the caller's bank still
; mapped, makes the site return after the id byte, looks the hook up in GXHookTable (bank, address)
; and runs it with a, f, bc, de and hl as they were at the site. When the hook returns, the caller's
; ROM bank is mapped again and the site gets the hook's a, f, bc, de and hl.
;
; Everything lives on the stack (nested hooks work), never in RAM; bc is never touched; SVBK is never
; touched. Each bank switch goes through SetRomBank (hLoadedROMBank first, then rROMB): an interrupt
; restores hLoadedROMBank, so it always puts back the bank being switched to.
;
; The frame while the hook runs, from sp up: the return to .return, the caller's bank (high byte of
; a word), the site's return address. 69 bytes of ROM0 with the vector.
GXHookDispatch::
	push af ; becomes the caller's bank
	call .dispatch
; .return: the hook is done. Map the caller's bank again, keep the hook's a, f, bc, de and hl.
	push hl
	push af
	ld hl, sp + 5 ; the caller's bank
	ld a, [hl]
	call SetRomBank
	pop af
	pop hl
	inc sp ; drop the bank's word: inc sp keeps f
	inc sp
	ret ; after the id byte

.dispatch
	push af ; becomes the hook's address
	push af ; a and f for the hook
	push hl
	push de
; sp + 0 de, + 2 hl, + 4 af, + 6 the hook's address, + 8 .return, + 10 the caller's bank (+ 11),
; + 12 the site's return address (the id byte)
	ld hl, sp + 11
	ldh a, [hLoadedROMBank]
	ld [hli], a
	ld e, [hl]
	inc hl
	ld d, [hl]
	ld a, [de] ; the hook id: the caller's bank is still mapped (or the site is in ROM0)
	inc de
	ld [hl], d ; the site returns after the id byte
	dec hl
	ld [hl], e
	ld l, a
	ld h, 0
	ld e, l
	ld d, h
	add hl, hl
	add hl, de
	ld de, GXHookTable
	add hl, de ; GXHookTable + 3 * id
	ld a, BANK(GXHookTable)
	call SetRomBank
	ld a, [hli] ; the hook's bank
	ld e, [hl]
	inc hl
	ld d, [hl]
	ld hl, sp + 7
	ld [hl], d ; the hook's address, where the ret below goes
	dec hl
	ld [hl], e
	call SetRomBank
	pop de
	pop hl
	pop af
	ret ; to the hook; its ret goes to .return

IF DEF(_DEBUG)
; tooling/b91_hook_dispatch.py: a hook site in ROM0 (the debug build only)
GXHookTestSite0::
	gxhook HOOK_TEST_REGS
.done::
	ret
ENDC
