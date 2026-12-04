; The held item of a new Pokémon (save v5, docs/save-v5.md "New Pokémon"; B9.5, docs/held-items.md).
; Called by InitMonGXBytes: b = the species, c = the origin (NEW_MON_*), de = the nature byte of the new struct.
; - NEW_MON_CAUGHT: a wild Pokémon that is caught (or sent to a box with its battle data): wEnemyMonItem, the one it
;   held in the battle, which HeldLoadEnemy cleared if it ate it, and which is 0 outside a wild battle (a gift for a
;   full party goes through LoadEnemyMonData too);
; - NEW_MON_BOSS and NEW_MON_TRAINER: the item field of the party record of the Pokémon being added (wTrainerMonItem,
;   put there by ReadTrainer; 0 for a party without items and for the generated ones; Lot 11.2);
; - every other origin (gift, egg, in-game trade): none. It is not called for NEW_MON_LINK: the cable item is kept
;   (B9.9, FinishLinkParty).
; When it runs, InitMonGXBytes has already written byte 26 and the ball (byte 25).
; Returns a = the item, 0 for none. Keeps bc and de.
GetNewMonItem:
	ld a, c
	cp NEW_MON_CAUGHT
	jr z, .caught
	cp NEW_MON_BOSS
	jr z, .party
	cp NEW_MON_TRAINER
	jr nz, .none
.party
	ld a, [wTrainerMonItem]
	ret
.caught
	ld a, [wEnemyMonItem]
	ret
.none
	xor a
	ret
