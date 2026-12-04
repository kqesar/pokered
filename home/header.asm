SECTION "rst0", ROM0[$0000]
_LoadMapVramAndColors::
	ldh a, [hLoadedROMBank]
	push af
	ld a, BANK(LoadMapVramAndColors)
	ld [rROMB], a
	call LoadMapVramAndColors
	pop af
	ld [rROMB], a
	ret

;SECTION "rst8", ROM0[$0008]

; HAX: rst10 is used for the vblank hook
SECTION "rst10", ROM0[$0010]
	ld b, BANK(GbcVBlankHook)
	ld hl, GbcVBlankHook
	jp Bankswitch

; HAX: rst18 can be used for "Bankswitch"
SECTION "rst18", ROM0[$0018]
	jp Bankswitch

; memory for rst vectors $20-$38 used by color hack

SetRomBank::
	ldh [hLoadedROMBank], a
	ld [rROMB], a
	ret

; GX: the hook dispatcher (`gxhook`, home/gx_hook.asm, docs/hooks.md). $0028 holds IsPartyMonEgg (the
; floating "Egg ROM0" section), so rst $28 is not usable; $0038-$003f stays padding (the crash vector).
SECTION "rst30", ROM0[GX_HOOK_RST]
	jp GXHookDispatch


; Game Boy hardware interrupts

SECTION "vblank", ROM0[$0040]
	push hl
	ld hl, VBlank
	jp InterruptWrapper

SECTION "lcd", ROM0[$0048] ; HAX: interrupt wasn't used in original game
	push hl
	ld hl, _GbcPrepareVBlank
	jp InterruptWrapper

SECTION "timer", ROM0[$0050]
	push hl
	ld hl, Timer
	jp InterruptWrapper

SECTION "serial", ROM0[$0058]
	push hl
	ld hl, Serial
	jp InterruptWrapper

SECTION "joypad", ROM0[$0060]
	reti


SECTION "Header", ROM0[$0100]

Start::
jp InitializeColor

; The Game Boy cartridge header data is patched over by rgbfix.
; This makes sure it doesn't get used for anything else.

	ds $0150 - @

ENDSECTION
