; Giving and taking held items outside battle (Batch 9, B9.6, docs/held-items-ui.md).
;
; OBJET in the Pokémon menu opens DONNER / PRENDRE / RETOUR. A held item is byte 24 of the struct (MON_ITEM): 0 = none.
; The texts and the order of the menu are Crystal's (DONNER / PRENDRE, "Cet objet ne peut être tenu.").
;
; Every routine is called with callfar. The held byte of a Pokémon is never trusted (it can come from a link partner or a
; damaged file): one that is not holdable (a key item, a floor, a TM, a Mega Stone, an unknown number) counts as "nothing"
; and is dropped, never put into the bag (B9.3 review, M4).

; a = an item ID: carry if a Pokémon can hold it. Not holdable: 0, a floor or a TM / HM ($A2 and up), COIN, a Mega Stone,
; a key item (D1: the Mega Stones stay in the bag). Keeps bc, de and hl; clobbers a and wCurItem.
IsItemHoldable::
	and a
	ret z ; no carry
	cp NUM_ITEMS + 1
	jr nc, .no
	cp COIN ; (not a key item, but no item of the bag either: the Game Corner's coins)
	jr z, .no
	cp FIRST_MEGA_STONE
	jr c, .notMegaStone
	cp LAST_MEGA_STONE + 1
	jr c, .no
.notMegaStone
	ld [wCurItem], a
	call IsKeyItem ; (keeps bc, de, hl)
	ld a, [wIsKeyItem]
	and a
	jr nz, .no
	scf
	ret
.no
	and a
	ret

; Same as IsItemHoldable for the item in wCurItem (B9.9: the link code calls it with a farcall, which loses a).
IsCurItemHoldable::
	ld a, [wCurItem]
	jr IsItemHoldable

; hl = the held byte of party Pokémon [wWhichPokemon]. Clobbers a and bc.
PartyMonHeldPtr:
	ld hl, wPartyMon1Item
	ld bc, PARTYMON_STRUCT_LENGTH
	ld a, [wWhichPokemon]
	jp AddNTimes

; hl = the held byte of a Pokémon: a = the item if it is holdable (zero flag clear, wCurItem clobbered), else the byte is
; cleared and a = 0 (zero flag set). Clobbers bc.
GetHeldItem:
	call PartyMonHeldPtr
	ld a, [hl]
; (fall through)
CheckHeldByte:
	and a
	ret z
	push hl
	call IsItemHoldable
	pop hl
	jr c, .holdable
	xor a
	ld [hl], a
	ret
.holdable
	ld a, [wCurItem]
	and a
	ret

; the name of party Pokémon [wWhichPokemon] in wNameBuffer (the texts below print it with text_ram); keeps hl (the text to
; print: GetPartyMonName2 itself loads hl)
GetHolderName:
	push hl
	call GetPartyMonName2
	pop hl
	ret

; [wWhichPokemon] = the party Pokémon (an egg never gets here: its menu has no OBJET). Called with callfar by
; StartMenu_Pokemon, which then shows the party menu again.
HeldItemMenu::
	hlcoord 10, 11 ; (one column wider than the Pokémon menu: "PRENDRE" is 7 letters)
	ld b, 5
	ld c, 8
	call TextBoxBorder
	call UpdateSprites
	hlcoord 12, 12
	ld de, HeldItemMenuEntries
	call PlaceString
	ld hl, wTopMenuItemY
	ld a, 12
	ld [hli], a ; top menu item Y
	ld a, 11
	ld [hli], a ; top menu item X
	xor a
	ld [hli], a ; current menu item ID
	inc hl
	ld a, 2
	ld [hli], a ; max menu item ID
	ld a, PAD_A | PAD_B
	ld [hli], a ; menu watched keys
	xor a
	ld [hl], a
	call HandleMenuInput
	bit B_PAD_B, a
	ret nz
	ld a, [wCurrentMenuItem]
	and a
	jr z, GiveHeldItem
	dec a
	jr z, TakeHeldItem
	ret ; RETOUR

HeldItemMenuEntries:
	db   "DONNER"
	next "PRENDRE"
	next "RETOUR@"

; PRENDRE: the item goes back to the bag, if there is room
TakeHeldItem:
	call GetHeldItem
	jr nz, .holding
	ld hl, NotHoldingText
.print
	call GetHolderName
	jp PrintText
.holding
	ld b, a
	ld c, 1
	push hl
	call GiveItem ; (wStringBuffer = the item's name)
	pop hl
	jr c, .moved
	ld hl, BagFullText
	jp PrintText
.moved
	ld [hl], 0
	ld hl, TookItemText
	jr .print

; DONNER: pick an item in the bag. A Pokémon that already holds one is asked, and the two items trade places: the new
; one leaves the bag first, so the old one finds a slot; if the bag is full all the same (the new item had a stack), the
; new one goes back and nothing moved. Nothing is kept in WRAM across the YES / NO box (it overwrites wBuffer, and the HRAM
; bytes that look free are unions of the overworld): the pick is found again from the scroll offset of the list and the
; cursor row saved in wBagSavedMenuItem, and the new item travels on the stack.
GiveHeldItem:
	call ClearSprites ; the party would show around the bag: the party menu is drawn again afterwards
	call ClearScreen
	ld hl, wNumBagItems
	ld a, l
	ld [wListPointer], a
	ld a, h
	ld [wListPointer + 1], a
	xor a
	ld [wPrintItemPrices], a
	ld a, ITEMLISTMENU
	ld [wListMenuID], a
	ld a, [wBagSavedMenuItem]
	ld [wCurrentMenuItem], a
	call DisplayListMenuID
	ret c ; the bag was left with B
	ld a, [wCurrentMenuItem]
	ld [wBagSavedMenuItem], a
	ld a, [wPartyAndBillsPCSavedMenuItem] ; the Pokémon, the same as before the bag
	ld [wWhichPokemon], a
	call HeldPickItem
	call IsItemHoldable
	jr c, .holdable
	ld hl, CantHoldText
	jp PrintText
.holdable
	call GetHeldItem
	jr z, .exchange
	call NameItem ; (the old item's name, for the question)
	ld hl, AlreadyHoldingText
	call GetHolderName
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	ret nz
.exchange
	call HeldPickItem
	push af ; the new item
	call HeldPickIndex
	ld [wWhichPokemon], a
	ld a, 1
	ld [wItemQuantity], a
	ld hl, wNumBagItems
	call RemoveItemFromInventory
	ld a, [wPartyAndBillsPCSavedMenuItem]
	ld [wWhichPokemon], a
	call GetHeldItem ; the old item again (nothing changed since the question)
	jr z, .noOldItem
	ld b, a
	ld c, 1
	call GiveItem ; (wStringBuffer = the old item's name)
	jr nc, .noRoom
	pop af
	call .store
	ld [wNamedObjectIndex], a
	call GetItemName
	ld hl, wNameBuffer ; the new item's name, in wBuffer (the old one is in wStringBuffer, the Pokémon's goes in wNameBuffer)
	ld de, wBuffer
	ld bc, ITEM_NAME_LENGTH
	call CopyData
	ld hl, SwapItemText
	call GetHolderName
	jp PrintText
.noOldItem
	pop af
	call .store
.holding
	call NameItem
	ld hl, HoldingItemText
	call GetHolderName
	jp PrintText
.noRoom
	pop af ; no room for the old item: the new one goes back into the bag
	ld b, a
	ld c, 1
	call GiveItem
	ld hl, BagFullText
	jp PrintText
.store
; a = the item: written in the held byte of party Pokémon [wWhichPokemon]; keeps a
	push af
	call PartyMonHeldPtr
	pop af
	ld [hl], a
	ret

; a = the index in the bag of the item picked in the list menu: the scroll offset and the cursor row (saved by GiveHeldItem).
; Clobbers b.
HeldPickIndex:
	ld a, [wListScrollOffset]
	ld b, a
	ld a, [wBagSavedMenuItem]
	add b
	ret

; a = the item picked in the list menu. Clobbers bc, de and hl.
HeldPickItem:
	call HeldPickIndex
	ld e, a
	ld d, 0
	ld hl, wBagItems
	add hl, de
	add hl, de
	ld a, [hl]
	ret

; a = an item ID: wStringBuffer = its name
NameItem:
	ld [wNamedObjectIndex], a
	call GetItemName
	jp CopyToStringBuffer

; Releasing a Pokémon from the PC (BillsPCRelease): [wWhichPokemon] = its index in the current box. A holdable item goes
; to the bag first; with no room "Le SAC est plein." and carry: the Pokémon stays. wCurItem is wCurPartySpecies (the
; list menu's choice): it is kept. Called with callfar.
BoxMonItemToBag::
	ld a, [wCurItem]
	push af
	call .move
	pop bc
	ld a, b
	ld [wCurItem], a
	ret
.move
	ld hl, wBoxMon1Item
	ld bc, BOXMON_STRUCT_LENGTH
	ld a, [wWhichPokemon]
	call AddNTimes
	ld a, [hl]
	call CheckHeldByte
	ret z ; no carry: nothing to give back
	ld b, a
	ld c, 1
	push hl
	call GiveItem
	pop hl
	jr c, .moved
	ld hl, BagFullText
	call PrintText
	scf
	ret
.moved
	ld [hl], 0
	ld hl, wBoxMonNicks
	ld a, [wWhichPokemon]
	call GetPartyMonName
	ld hl, TookItemText
	call PrintText
	and a
	ret

; Crystal's text for a swap: "Pris <old> de <Pokémon> et fait tenir <new>." (wStringBuffer, wNameBuffer, wBuffer)
SwapItemText:
	text "Pris @"
	text_ram wStringBuffer
	text_start
	line "de @"
	text_ram wNameBuffer
	text " et"

	para "fait tenir"
	line "@"
	text_ram wBuffer
	text "."
	prompt

HoldingItemText:
	text_ram wNameBuffer
	text " tient"
	line "@"
	text_ram wStringBuffer
	text "."
	prompt

NotHoldingText:
	text_ram wNameBuffer
	text " ne"
	line "tient rien."
	prompt

TookItemText:
	text "Pris @"
	text_ram wStringBuffer
	text_start
	line "de @"
	text_ram wNameBuffer
	text "."
	prompt

AlreadyHoldingText:
	text_ram wNameBuffer
	text_start
	line "tient déjà"

	para "@"
	text_ram wStringBuffer
	text "."
	line "Changer d'objet?"
	done

CantHoldText:
	text "Cet objet ne peut"
	line "être tenu."
	prompt

BagFullText:
	text "Le SAC est plein."
	prompt
