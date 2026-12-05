GiveItem::
; Give player quantity c of item b,
; and copy the item's name to wStringBuffer.
; Return carry on success.
	ld a, b
	ld [wNamedObjectIndex], a ; species-lo ok (an item id)
	ld [wCurItem], a
	cp ITEM_MACHINE ; GX (Lot 15d): a machine is given as b = ITEM_MACHINE and c = its number
	call z, GiveMachineArg
	ld a, c
	ld [wItemQuantity], a
	ld hl, wNumBagItems
	call AddItemToInventory
	ret nc
	call GetItemName
	call CopyToStringBuffer
	scf
	ret

GivePokemon::
; Give the player monster b at level c (a species below 256: GivePokemon16 for the others).
	ld d, 0
GivePokemon16::
; Give the player the species word d:b at level c (GX 11.4).
	ld a, b
	ld [wCurPartySpecies], a
	ld a, d
	ld [wCurPartySpeciesHi], a
	ld a, c
	ld [wCurEnemyLevel], a
	xor a ; PLAYER_PARTY_DATA
	ld [wMonDataLocation], a
	farjp _GivePokemon
