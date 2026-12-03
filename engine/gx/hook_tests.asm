; The dispatcher's own tests (debug build only, tooling/b91_hook_dispatch.py, docs/hooks.md). Three
; banks, pinned in the empty end of the ROM so the test knows them: sites in $7d, a hook in $7e, a
; hook that runs another hook in $7c.

SECTION "GX Hook Tests Regs", ROMX, BANK[$7e]

; HOOK_TEST_REGS: every register it got, + 1, so the test sees what reached it and what came back.
; Returns a + 1, bc + 1, de + 1, hl + 1, carry = (a + 1 < $80), zero = (a + 1 = $80).
GXHookTestRegs::
	inc bc
	inc de
	inc hl
	inc a
	cp $80
	ret


SECTION "GX Hook Tests Nested", ROMX, BANK[$7c]

; HOOK_TEST_NESTED: runs HOOK_TEST_REGS from bank $7c, then a + 1 again (inc a keeps the carry).
; Returns a + 2, bc + 1, de + 1, hl + 1, the carry of HOOK_TEST_REGS.
GXHookTestNested::
	gxhook HOOK_TEST_REGS
.after:: ; bank $7c must be mapped again here
	inc a
	ret


SECTION "GX Hook Tests Sites", ROMX, BANK[$7d]

; The sites. Entering at SiteN3 / N2 / N1 runs 3 / 2 / 1 nops first: the interrupt sweep shifts the
; timer interrupt by one M-cycle that way (the timer counts in steps of 4).

; The hook's a, f, bc, de and hl.
GXHookTestSiteX3:: nop
GXHookTestSiteX2:: nop
GXHookTestSiteX1:: nop
GXHookTestSiteX::
	gxhook HOOK_TEST_REGS
.done::
	ret

GXHookTestSiteNested3:: nop
GXHookTestSiteNested2:: nop
GXHookTestSiteNested1:: nop
GXHookTestSiteNested::
	gxhook HOOK_TEST_NESTED
.done::
	ret

; The hook's a, f, de and hl; b = a byte read in the mapped bank ($7d when it is this one),
; c = hLoadedROMBank.
GXHookTestSiteBank3:: nop
GXHookTestSiteBank2:: nop
GXHookTestSiteBank1:: nop
GXHookTestSiteBank::
	gxhook HOOK_TEST_REGS
	jr GXHookTestReportBank

GXHookTestSiteNestedBank3:: nop
GXHookTestSiteNestedBank2:: nop
GXHookTestSiteNestedBank1:: nop
GXHookTestSiteNestedBank::
	gxhook HOOK_TEST_NESTED
	; fallthrough

GXHookTestReportBank:
	push af
	ld a, [.bank]
	ld b, a
	ldh a, [hLoadedROMBank]
	ld c, a
	pop af
	ret

.bank
	db BANK(@)
