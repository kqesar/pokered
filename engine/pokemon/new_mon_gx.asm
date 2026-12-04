; The GX bytes of a new Pokémon (Batch 9, step B9.3, docs/save-v5.md "New Pokémon"): the nature byte with its
; ability slot (byte 23, bits 5-6), the held item (24), the ball (25) and the spare byte (26).
;
; Every Pokémon the game creates comes through here, once, from three places:
; - _AddPartyMon (gift, starter, fossil, egg, in-game trade, a caught Pokémon put in the party, a trainer's party):
;   WriteNewMonNature, natures.asm;
; - SendNewMonToBox (a caught Pokémon or a gift sent to a box): WriteEnemyMonNature, natures.asm;
; - _AddEnemyMonToPlayerParty (the cable): add_mon.asm.
; The routine decides the slot; the item (B9.5) and the ball (B9.7) are asked to GetNewMonItem and GetNewMonBall, except
; for NEW_MON_LINK: bytes 24-25 are the ones that came over the cable, already checked by FinishLinkParty (B9.9), and stay.
;
; de = the nature byte of the new struct (struct + MON_NATURE); the species is already in the struct.
; a = its nature, or a nature byte: bits 0-4 are the nature (a value that is not a nature becomes 0, the rule
;     WriteNatureByte had since B7.3), bits 5-6 the ability slot, read only for NEW_MON_CAUGHT, NEW_MON_BOSS
;     (the boss_natures byte) and NEW_MON_LINK.
; c = the origin, NEW_MON_* (constants/ability_constants.asm).
; Writes byte 26 (the species' high byte: wCurPartySpeciesHi), the ball, the item (none of them for NEW_MON_LINK: kept, 11.6), then the nature byte
; ($80 | slot | nature). Keeps de.
; Clobbers a, bc, hl.
InitMonGXBytes::
	push de
	push af
	ld hl, MON_SPECIES - MON_NATURE
	add hl, de
	ld b, [hl] ; b = the species
	pop af
	ld l, a ; l = the byte given
	ld d, a ; d = the same, the boss byte of GetNewMonAbilitySlot
	ld a, c
	cp NEW_MON_LINK
	jr z, .slotGiven
	ld a, [wCurPartySpeciesHi] ; GX 11.4: the species word (AbilityRow takes the high byte from wCurSpeciesHi and consumes it)
	ld [wCurSpeciesHi], a
	ld a, c
	cp NEW_MON_CAUGHT
	jr nz, .newSlot ; c is GetNewMonAbilitySlot's origin
; the enemy battle mon: the slot PickEnemyMonDVsAndNature drew for a wild one, kept if the species has it (the rule of
; a boss byte); none (a byte that this routine did not write, as the gift's union byte of B7.3) is drawn as a gift's
	push bc
	ld a, l
	and ABILITY_SLOT_MASK
	ld c, ABILITY_ORIGIN_BOSS
	jr nz, .checkedSlot
	ld c, ABILITY_ORIGIN_WILD
.checkedSlot
	gxhook HOOK_NEW_MON_ABILITY_SLOT ; GetNewMonAbilitySlot: keeps bc, de, hl
	pop bc
	jr .gotSlot
.newSlot
	gxhook HOOK_NEW_MON_ABILITY_SLOT
	jr .gotSlot
.slotGiven
	ld a, l
	and ABILITY_SLOT_MASK
.gotSlot
	ld h, a ; h = the slot
	ld a, l
	and NATURE_MASK
	cp NUM_NATURES
	jr c, .nature
	xor a
.nature
	or h
	or 1 << BIT_NATURE_V4
	ld h, a ; h = the nature byte
	pop de
	push hl
	ld hl, MON_SPECIES_HI - MON_NATURE
	add hl, de
	ld a, c
	cp NEW_MON_LINK
	jr nz, .writeHi
	dec hl ; received over the cable: byte 26 (the species' high byte, 11.6), the high bits of the moves and the ball and item all came
	dec hl ; with the struct, bounded by FinishLinkParty (B9.9, 11.6), and stay
	dec hl
	jr .natureByte
.writeHi
	ld a, [wCurPartySpeciesHi] ; GX 11.4: byte 26 is the high byte of the species of the new Pokémon
	ld [hld], a ; byte 26
	; the ball, the move bits and the item of a new Pokémon
	push hl
	call GetNewMonBall
	pop hl
	and BALL_MASK
	ld [hl], a
	ld a, [wMovesHi] ; GX 11.5: byte 25 also holds the high bit of each move (WriteMonMoves has just left them here)
	and MOVE_HI_MASK
	or [hl]
	ld [hld], a
	push hl
	call GetNewMonItem
	pop hl
	ld [hld], a
.natureByte
	pop af ; a = h, the nature byte
	ld [hl], a ; last, as every writer of this byte
	ret
	ASSERT MON_ITEM == MON_NATURE + 1 && MON_BALL == MON_NATURE + 2 && MON_SPECIES_HI == MON_NATURE + 3
