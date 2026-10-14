BankswitchHome::
; switches to bank # in a
; Only use this when in the home bank!
	ld [wBankswitchHomeTemp], a
	ldh a, [hLoadedROMBank]
	ld [wBankswitchHomeSavedROMBank], a
	ld a, [wBankswitchHomeTemp]
	ldh [hLoadedROMBank], a
	ld [rROMB], a
	ret

BankswitchBack::
; returns from BankswitchHome
	ld a, [wBankswitchHomeSavedROMBank]
	ldh [hLoadedROMBank], a
	ld [rROMB], a
	ret

Bankswitch::
; self-contained bankswitch, use this when not in the home bank
; switches to the bank in b
	ldh a, [hLoadedROMBank]
	push af
	ld a, b
	ldh [hLoadedROMBank], a
	ld [rROMB], a
	ld bc, .Return
	push bc
	jp hl
.Return
	pop bc
	ld a, b
	ldh [hLoadedROMBank], a
	ld [rROMB], a
	ret

; Returns in a the byte at a:hl. Preserves bc, de and hl.
GetFarByte::
	push bc
	ld b, a
	ldh a, [hLoadedROMBank]
	ld c, a
	ld a, b
	ldh [hLoadedROMBank], a
	ld [rROMB], a
	ld b, [hl]
	ld a, c
	ldh [hLoadedROMBank], a
	ld [rROMB], a
	ld a, b
	pop bc
	ret
