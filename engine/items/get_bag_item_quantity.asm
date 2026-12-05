GetQuantityOfItemInBag:
; In: b = item ID
; Out: b = how many of that item are in the bag
	call GetPredefRegisters
; GX: TMs and HMs are in the TM case (an older save may still have some in the bag)
	ld a, b
	cp ITEM_MACHINE ; (Lot 15d: the number is in wMachineNum)
	jr nz, .bag
	callfar TMCaseHasMachine ; e = 1 if owned
	ld b, e
	ret
.bag
	ld hl, wNumBagItems
.loop
	inc hl
	ld a, [hli]
	cp $ff
	jr z, .notInBag
	cp b
	jr nz, .loop
	ld a, [hl]
	ld b, a
	ret
.notInBag
	ld b, 0
	ret
