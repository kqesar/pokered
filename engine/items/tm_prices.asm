GetMachinePrice::
; Input:  [wMachineNum] = the machine (1-NUM_MACHINES)
; Output: Stores the TM price at hItemPrice (an HM is priceless: 0). The table has TM01-TM50 then TM51-TM83 (the HMs sit between
; them in the machine numbers).
	ld a, [wMachineNum]
	cp NUM_TMS + 1
	jr c, .tm ; TM01-TM50: index number - 1
	cp NUM_TM_HM + 1
	jr c, .free ; HM01-HM05
	cp NUM_TM_HM + NUM_TMS_2 + 1
	jr nc, .free ; HM06-HM07
	dec a
	sub NUM_HMS ; TM51-TM83: index number - 6
	jr .gotIndex
.free
	xor a
	ldh [hItemPrice], a
	ldh [hItemPrice + 1], a
	ldh [hItemPrice + 2], a
	ret
.tm
	dec a
.gotIndex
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
