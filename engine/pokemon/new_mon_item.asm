; The held item of a new Pokémon (save v5, docs/save-v5.md "New Pokémon"; B9.5, docs/held-items.md).
; Called by InitMonGXBytes: b = the species, c = the origin (NEW_MON_*), de = the nature byte of the new struct.
; - NEW_MON_CAUGHT: a wild Pokémon that is caught (or sent to a box with its battle data): wEnemyMonItem, the one it
;   held in the battle, which HeldLoadEnemy cleared if it ate it, and which is 0 outside a wild battle (a gift for a
;   full party goes through LoadEnemyMonData too);
; - NEW_MON_BOSS: the boss_items.asm record of the trainer, at the slot of the Pokémon being added;
; - every other origin (gift, egg, trainer, in-game trade): none. It is not called for NEW_MON_LINK: the cable item is kept
;   (B9.9, FinishLinkParty).
; When it runs, InitMonGXBytes has already written byte 26 and the ball (byte 25).
; Returns a = the item, 0 for none. Keeps bc and de.
GetNewMonItem:
	ld a, c
	cp NEW_MON_CAUGHT
	jr z, .caught
	cp NEW_MON_BOSS
	jr nz, .none
	push bc
	push de
	call FindBossItem
	pop de
	pop bc
	ret
.caught
	ld a, [wEnemyMonItem]
	ret
.none
	xor a
	ret

; The item of the boss Pokémon being added: the record of the opponent's class and trainer number
; (data/trainers/boss_items.asm), entry (hNewPartyLength - 1), the party slot. A trainer without a record, or a slot
; past the party, gives 0. Clobbers bc, de, hl.
FindBossItem:
	ld a, [wCurOpponent]
	sub OPP_ID_OFFSET
	ld b, a ; the trainer class
	ld a, [wTrainerNo]
	ld c, a
	ld hl, BossItems
.loop
	ld a, [hl]
	and a
	ret z ; the end of the table
	cp b
	jr nz, .next
	inc hl
	ld a, [hld]
	cp c
	jr z, .found
.next
	ld a, BOSS_ITEM_RECORD_SIZE
	add l
	ld l, a
	jr nc, .loop
	inc h
	jr .loop
.found
	ldh a, [hNewPartyLength]
	dec a ; the slot
	cp BOSS_ITEM_SLOTS
	jr c, .slotKnown
	xor a
	ret
.slotKnown
	add 2 ; after the class and the trainer number
	add l
	ld l, a
	jr nc, .read
	inc h
.read
	ld a, [hl]
	ret

INCLUDE "data/trainers/boss_items.asm"
