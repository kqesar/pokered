GetMachinePrice::
; Input:  [wCurItem] = Item ID of a TM
; Output: Stores the TM price at hItemPrice
	ld a, [wCurItem]
	sub TM01 ; underflows below 0 for HM items (before TM items)
	ret c ; HMs are priceless
	ld d, a
	ld hl, TechnicalMachinePrices
	srl a
	ld c, a
	ld b, 0
	add hl, bc
	ld a, [hl] ; a contains byte whose high or low nybble is the TM price (in thousands)
	srl d
	jr nc, .highNybbleIsPrice ; is TM id odd?
	swap a
.highNybbleIsPrice
	and $f0
	swap a
; GX: TMs are reusable, so they cost twice the Gen 1 price (2000-10000)
	add a
	ld d, 0 ; ten thousands
	cp 10
	jr c, .gotThousands
	sub 10
	inc d
.gotThousands
	swap a
	ldh [hItemPrice + 1], a
	ld a, d
	ldh [hItemPrice], a
	xor a
	ldh [hItemPrice + 2], a
	ret

INCLUDE "data/items/tm_prices.asm"
