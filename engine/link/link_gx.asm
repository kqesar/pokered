; Link cable, Batch 7 (B7.6, docs/natures.md "Link cable (B7.6)"). The Cable Club sends the live party as
; it is in WRAM: Red / Blue / Yellow read bytes 17-26 of a struct as the five stat exp (16 bits each).
; Our v4 struct holds six EVs, a nature byte and 3 reserved bytes there. So, for the exchange only:
; - EncodeLinkParty puts the party in Gen 1 format: the five EVs HP, Atk, Def, Spe, Sp. Atk become their
;   squares (ceil(sqrt(EV * EV)) = EV, and 252 * 252 fits 16 bits: the partner computes the stat the EV gives
;   today); the rest (Sp. Def EV, nature byte, reserved) goes to the side channel: kept in
;   wLinkOwnSideChannel for ourselves and copied at LINK_SIDE_OFFSET of the patch list that is sent,
;   where Red / Blue / Yellow and older GX builds stop reading (after its second terminator);
; - DecodeLinkParties, once both parties are unpatched, puts ours back from wLinkOwnSideChannel, byte for
;   byte, and converts the partner's: from its side channel when the partner is a GX v4 build, else
;   as the save migration does (stat exp -> EVs, DerivedNature).
; Since 8.0 an extension block follows the v4 channel (LinkExtBlock: the last move this build knows, which 7.0 never
; reads); DecodeLinkParties keeps the last move both builds know in wLinkSharedLastMove, which the Trade Center,
; the Colosseum (CheckLinkTradeMon, CheckLinkBattleParty) and Metronome respect (docs/natures.md "Extension block").
; Since 9.0 (B9.9, docs/link-protocol.md) the 3 reserved bytes of each side channel entry carry the held item, the ball
; and 0, and the extension block (n = 4) the last item ID this build knows and the ability slots (bits 5-6 of the nature
; byte, which an 8.0 would reject, so they travel there). A partner without n >= 4 is older than 9.0: whatever it
; sends there is dropped, and a Pokémon of ours that holds an item is not traded to it (CheckLinkTradeMon).
; Since 11.0 (Lot 11.6, docs/save-v6-plan.md "Link v6") entry byte 4 carries (the four high bits of the moves << 3) | the species' high
; byte, the extension block (n = 7) the highest species and move id above $FF this build knows, and our own party comes back whole.
; The party is in Gen 1 format only between the two calls; nothing saves it there. Same bank as natures.asm
; (CeilSqrt16, DerivedNature); the Cable Club (bank 1) reaches the two entry points with callfar.

; EncodeLinkParty: before the patch lists are built (the patching sees the converted bytes).
EncodeLinkParty::
	xor a
	ld [wLinkGXPartner], a ; no GX partner until DecodeLinkParties has seen its side channel (B8.6)
	ld a, LINK_OLD_LAST_MOVE
	ld [wLinkSharedLastMove], a ; until DecodeLinkParties has seen an extension block (8.0) ; move-lo ok (payload byte 0 stays an 8-bit id: the moves above $FF have payload byte 6)
	xor a
	ld [wLinkSharedLastItem], a ; the same for the items (9.0)
	ld [wLinkSharedLastSpeciesHi], a ; and for the species and the moves of 256 and above (11.0): none
	ld [wLinkSharedLastMoveHi], a
	ld hl, LinkExtBlock
	ld de, wSerialPartyMonsPatchList + LINK_SIDE_OFFSET + LINK_SIDE_LENGTH
	ld bc, LINK_EXT_LENGTH
	call CopyData ; our extension block, its slots empty: PackLinkSlot fills them, the sum is fixed after the loop
	ld hl, LinkSideHeader
	ld de, wLinkOwnSideChannel
	ld bc, LINK_SIDE_HEADER
	call CopyData
	ld h, d
	ld l, e
	ld bc, LINK_SIDE_PAYLOAD_LENGTH + 1
	xor a
	call FillMemory ; payload and sum: 0 (the slots after the last Pokémon stay so)
	ld a, [wPartyCount]
	call LinkMonCount
	ld hl, wPartyMons
	ld de, wLinkOwnSideChannel + LINK_SIDE_HEADER
	ld c, 0 ; the index of the Pokémon
.mon
	ld a, b
	and a
	jr z, .slotsSum
	call PackLinkSlot
	call EncodeLinkMon
	dec b
	inc c
	jr .mon
.slotsSum ; the 7-bit sum of the extension block, now that its two slot bytes are in
	ld hl, wSerialPartyMonsPatchList + LINK_EXT_SLOTS_OFFSET
	ld a, [hli]
	add [hl]
	inc hl ; the data level and the two high bounds: already in the sum of the template
	inc hl
	inc hl
	inc hl
	add [hl] ; the sum of the block with empty slots
	and $7f
	ld [hl], a
.sum ; the sum of the version and the payload, 7 bits: never $fd-$ff
	ld hl, wLinkOwnSideChannel + LINK_SIDE_HEADER - 1
	ld c, 1 + LINK_SIDE_PAYLOAD_LENGTH
	xor a
.sumLoop
	add [hl]
	inc hl
	dec c
	jr nz, .sumLoop
	and $7f
	ld [hl], a
	ld hl, wLinkOwnSideChannel
	ld de, wSerialPartyMonsPatchList + LINK_SIDE_OFFSET
	ld bc, LINK_SIDE_LENGTH
	call CopyData
; (11.0: entry byte 4 goes on the wire as it is, EncodeLinkMon made it fit: at most $7F, never $fd-$ff)
	ret

LinkSideHeader:
	db $47, $58, $34, LINK_SIDE_VERSION ; "GX4": none of $00, $fd, $fe, $ff

; The extension block (8.0: docs/natures.md "Extension block (8.0)"; 9.0 n = 4: docs/link-protocol.md), a template: none of its
; bytes is $fd-$ff, and the sum is that of the block with its two slot bytes at 0 (PackLinkSlot adds them).
; 11.0: the species and moves above $FF this build has, as the payload advertises them (id - $FF, at most $7F so that the byte is never $fd-$ff:
; $17E is the highest id a block can name). The release has none until Lot 13 (NUM_NEW_SPECIES, NUM_NEW_MOVES = 0); a build that gains
; them advertises them by itself, so no release gate is needed (the review of 11.0, I2).
IF NUM_NEW_SPECIES > 0
DEF LINK_LAST_SPECIES_HI EQU FIRST_NEW_SPECIES + NUM_NEW_SPECIES - 1 - $FF
ELSE
DEF LINK_LAST_SPECIES_HI EQU 0
ENDC
IF NUM_NEW_MOVES > 0
DEF LINK_LAST_MOVE_HI EQU LAST_NEW_MOVE - $FF
ELSE
DEF LINK_LAST_MOVE_HI EQU 0
ENDC
	ASSERT LINK_LAST_SPECIES_HI <= $7f && LINK_LAST_MOVE_HI <= $7f, "a high bound is a 7-bit byte"
LinkExtBlock:
	db $47, $58, $45 ; "GXE"
	db LINK_EXT_PAYLOAD_LENGTH
.payload
	db NUM_ATTACKS ; the last move this build knows
	db NUM_ITEMS ; the last item this build knows (9.0)
	db 0, 0 ; the ability slots of the Pokémon 1-3 and 4-6
	db LINK_DATA_LEVEL ; the data level (10.0): modern types and base stats
	db LINK_LAST_SPECIES_HI ; the highest species id above $FF this build knows, minus $FF (0: none) (11.0)
	db LINK_LAST_MOVE_HI ; the same for moves (11.0)
.end
	db (LINK_EXT_PAYLOAD_LENGTH + NUM_ATTACKS + NUM_ITEMS + LINK_DATA_LEVEL + LINK_LAST_SPECIES_HI + LINK_LAST_MOVE_HI) & $7f
	ASSERT .end - LinkExtBlock == LINK_EXT_LENGTH - 1 && .end - .payload == LINK_EXT_PAYLOAD_LENGTH
	ASSERT .payload + LINK_EXT_SLOTS - LinkExtBlock == LINK_EXT_HEADER + LINK_EXT_SLOTS
	ASSERT LINK_OLD_LAST_MOVE == FRUSTRATION && LINK_OLD_LAST_MOVE < NUM_ATTACKS
	ASSERT NUM_ATTACKS < SERIAL_PREAMBLE_BYTE && NUM_ITEMS < SERIAL_PREAMBLE_BYTE

; hl = a party struct (v4), c = its index (0-5). ORs its ability slot into the slot bytes of the extension block we
; send, 2 bits per Pokémon: byte LINK_EXT_SLOTS for 1-3, the next for 4-6. Keeps hl, bc and de.
PackLinkSlot:
	push hl
	push de
	push bc
	ld de, MON_NATURE
	add hl, de
	ld a, [hl]
	and ABILITY_SLOT_MASK
	swap a
	srl a ; %0SS00000 -> %000000SS
	ld b, a
	ld a, c
	ld hl, wSerialPartyMonsPatchList + LINK_EXT_SLOTS_OFFSET
	call LinkSlotByte
	and a
	jr z, .put
.shift
	sla b
	dec a
	jr nz, .shift
.put
	ld a, [hl]
	or b
	ld [hl], a
	pop bc
	pop de
	pop hl
	ret

; hl = the 2 slot bytes, a = a Pokémon index (0-5). Out: hl = the byte of its slot, a = the shift of its 2 bits
; (0, 2 or 4). Keeps bc and de.
LinkSlotByte:
	cp 3
	jr c, .first
	sub 3
	inc hl
.first
	add a
	ret

; a = a party count; b = min(a, 6)
LinkMonCount:
	cp PARTY_LENGTH + 1
	jr c, .ok
	ld a, PARTY_LENGTH
.ok
	ld b, a
	ret

; a = min(a, 252): an EV above it is not one (a hacked save), and its square could hold $fe
ClampEV:
	cp MAX_EV + 1
	ret c
	ld a, MAX_EV
	ret

; hl = a party struct (v4), de = where its 5 bytes of side channel go. Out: hl = the next struct, de = the
; next 5 bytes. Keeps b. The struct is changed in place: byte 17 + 2 k and 18 + 2 k get the square of the
; EV k (k = 4 down to 0: each EV is read before a square lands on it; the Sp. Def EV and the nature byte,
; which the squares cover, are read first).
EncodeLinkMon:
	ld a, c
	call IsPartyMonEgg ; B10.6c: an egg is not touched
	call nz, LinkGen1MonTypes ; Gen 1 types on the wire (keeps hl, bc, de)
	push bc
	push hl
	ld bc, MON_SPDEF_EV
	add hl, bc
	ld a, [hli]
	call ClampEV
	ld [de], a ; the Sp. Def EV
	inc de
	ld a, [hl] ; the nature byte
	and LOW(~ABILITY_SLOT_MASK) ; save v5: the ability slot is not sent here (an 8.0 takes $80-$98 only): PackLinkSlot
	sub 1 << BIT_NATURE_V4
	cp NUM_NATURES
	jr c, .nature
	pop hl ; not a nature (a hacked save): the derived one, which the partner and our copy get
	push hl
	call DerivedNature
.nature
	or 1 << BIT_NATURE_V4
	ld [de], a
	inc de
	pop hl
	push hl
	ld bc, MON_ITEM
	add hl, bc
	ld a, [hli]
	cp NUM_ITEMS + 1
	jr c, .item
	xor a ; not an item (a hacked save): none, and never $fd-$ff in the wire
.item
	ld [de], a
	inc de
	ld a, [hl]
	ld b, a
	and BALL_MASK ; the ball alone (the high nibble of byte 25 is the moves' high bits: entry byte 4)
	ld [de], a
	inc de
	inc hl ; byte 26 (MON_BALL + 1): the species' high byte (11.4 b)
	ld a, b
	and MOVE_HI_MASK
	srl a ; the four high bits of the moves, in bits 3-6 (11.0: the link carries them, docs/save-v6-plan.md "Link v6")
	ld b, a
	ld a, [hl]
	and %111 ; the species' high byte: 3 bits (at most $7FF); the byte is at most $7F, never $fd-$ff
	or b
	ld [de], a
	inc de
	pop hl
	push hl
	ld bc, MON_SPA_EV
	add hl, bc ; the EV k = 4
	push de
	ld c, 5
.square
	ld a, [hl]
	call ClampEV
	ldh [hMultiplicand + 2], a
	ldh [hMultiplier], a
	xor a
	ldh [hMultiplicand], a
	ldh [hMultiplicand + 1], a
	call Multiply ; keeps hl and bc
	ld a, c
	dec a ; k
	add l
	ld e, a
	ld d, h
	jr nc, .noCarry
	inc d
.noCarry ; de = hl + k = struct + 17 + 2 k
	ldh a, [hProduct + 2]
	ld [de], a
	inc de
	ldh a, [hProduct + 3]
	ld [de], a
	dec hl ; the EV before
	dec c
	jr nz, .square
	pop de
	pop hl
	ld bc, PARTYMON_STRUCT_LENGTH
	add hl, bc
	pop bc
	ret

; DecodeLinkParties: after the exchange and the unpatching of both parties. Ours comes back from the side
; channel kept at the start; the partner's from the one it sent or, without one, by the migration's rules.
DecodeLinkParties::
	ld a, LINK_ITEMS_TRUSTED
	ld [wLinkSharedLastItem], a ; our own party: its item and ball are not checked again
	ld a, [wPartyCount]
	call LinkMonCount
	ld hl, wPartyMons
	ld de, wLinkOwnSideChannel + LINK_SIDE_HEADER
	call DecodeLinkParty
	call RefreshPartyTypes ; B10.6c: our types back to the species' ones (the Gen 1 ones went on the wire); a battle sets them again
	ld a, [wPartyCount]
	call LinkMonCount
	ld hl, wPartyMons
	ld de, wSerialPartyMonsPatchList + LINK_EXT_SLOTS_OFFSET ; the slots we sent
	call FinishLinkParty
	xor a
	ld [wLinkSharedLastItem], a ; until the partner's block says
	call FindLinkSideChannel ; de = the partner's payload, or 0
	ld a, d
	or e
	jr z, .noChannel ; a = 0: no valid side channel (Red / Blue / Yellow, an older GX build, a damaged transfer)
	call FindLinkExtension ; 8.0: the partner's last move; 9.0: its last item, hl = its slot bytes (else 0); a = the shared data level
	add LINK_PARTNER_GX ; no level (9.0.1 and older): 1; level 1 (10.0 and later): LINK_PARTNER_MODERN
	jr .storeGXPartner
.noChannel
	ld h, a ; a = 0: no slot bytes
	ld l, a
.storeGXPartner
	ld [wLinkGXPartner], a ; B8.6: a GX v4 partner sends its real happiness, the trade keeps it
	push hl
	ld a, [wEnemyPartyCount]
	call LinkMonCount
	ld hl, wEnemyMons
	call DecodeLinkParty
	ld a, [wLinkGXPartner]
	cp LINK_PARTNER_MODERN
	call nc, RefreshEnemyTypes ; I2: a partner with the modern data: its party has its species' types, as ours
	ld a, [wEnemyPartyCount]
	call LinkMonCount
	ld hl, wEnemyMons
	pop de ; the partner's slot bytes, or 0: a partner older than 9.0
	; fall through

; hl = the first of b party structs just decoded, de = the 2 slot bytes of their sender's extension block, or 0 (a
; sender older than 9.0). The bytes 24-26 came from the side channel unchecked: each Pokémon of a 9.0 sender keeps its
; item when it can be held and the sender knows it (at most wLinkSharedLastItem), and its ball when it is a ball code;
; byte 26 was set by DecodeLinkMon and is cleared above the shared species bound by LinkBoundBigIds (a sender without the 11.0 block keeps 0); the slot
; joins the nature byte. From an older sender they are all 0. Our own party (wLinkSharedLastItem =
; LINK_ITEMS_TRUSTED) gets its slots back and nothing else is checked: a held item that a later rule of the game
; refuses is not ours to take away here.
FinishLinkParty:
	ld c, 0 ; the index
.mon
	ld a, b
	and a
	ret z
	push bc
	push hl
	push de
	call FinishLinkMon
	pop de
	pop hl
	ld bc, PARTYMON_STRUCT_LENGTH
	add hl, bc
	pop bc
	dec b
	inc c
	jr .mon

; hl = a party struct, de = the slot bytes or 0, c = its index.
FinishLinkMon:
	ld a, d
	or e
	jr nz, .known
	ld bc, MON_ITEM
	add hl, bc
	xor a
	ld [hli], a
	ld [hli], a
	ld [hl], a
	ret
.known
	push hl
	push de
	push bc
	ld a, [wLinkSharedLastItem]
	cp LINK_ITEMS_TRUSTED
	jr z, .own ; our own party: what we sent is what comes back (EncodeLinkMon made it fit the wire)
	ld bc, MON_ITEM
	add hl, bc
	ld a, [hl]
	and a
	jr z, .ball
	call LinkItemKept
	jr c, .ball
	xor a
	ld [hl], a ; an item the receiving build cannot use: none
.ball
	inc hl
	ld a, [hl]
	and BALL_MASK
	cp NUM_BALL_CODES
	jr c, .ballKept
	xor a ; a code that no 9.0 gives
.ballKept
	ld b, a
	ld a, [hl]
	and MOVE_HI_MASK
	or b
	ld [hl], a
	call LinkBoundBigIds ; hl = byte 25: the species' high byte and the moves' high bits that the partner's build does not advertise: 0
.own
	pop bc
	pop de
	pop hl
	push hl
	ld h, d
	ld l, e
	ld a, c
	call LinkSlotByte
	ld b, a
	ld a, [hl]
	inc b
.slot
	dec b
	jr z, .slotShifted
	srl a
	jr .slot
.slotShifted
	and %11
	swap a
	sla a ; %000000SS -> %0SS00000
	pop hl
	ld bc, MON_NATURE
	add hl, bc
	or [hl]
	ld [hl], a
	ret

; hl = byte 25 (MON_BALL) of a struct that the partner sent. Its species' high byte (byte 26) stays only if the species is at most what both builds
; know (wLinkSharedLastSpeciesHi, the partner's advertisement clamped to ours: none for a partner older than 11.0, whose block has no such byte), and
; each high bit of a move only if that move is (wLinkSharedLastMoveHi). A conforming partner never sends more, because it refuses its own party first
; (CheckLinkTradeMon, CheckLinkBattleParty); this is the guard against one that does not. Clobbers a, bc, de, hl.
LinkBoundBigIds:
	ld de, MON_SPECIES - MON_BALL
	add hl, de
	ld d, h
	ld e, l ; de = the struct
	ld hl, MON_SPECIES_HI
	add hl, de
	ld a, [hl]
	and a
	jr z, .moves
	dec a
	jr nz, .noSpecies ; $0200 and above: no block names it
	ld a, [de] ; the low byte of the species
	and a
	jr z, .noSpecies ; $0100 is no id (FIRST_NEW_SPECIES is $101): review M3
	ld c, a
	ld a, [wLinkSharedLastSpeciesHi]
	cp c
	jr c, .noSpecies
	jr nz, .moves ; the bound is above the low byte: known
.noSpecies
	xor a
	ld [hl], a
.moves
	ld hl, MON_BALL
	add hl, de
	ld a, [hl]
	and MOVE_HI_MASK
	ret z
	push hl
	ld hl, MON_MOVES
	add hl, de
	ld d, a ; the bits still to look at
	ld e, a ; the bits that stay
	ld b, 1 << MOVE_HI_SHIFT
	ld c, NUM_MOVES
.slot
	ld a, d
	and b
	jr z, .next
	ld a, [hl] ; move-lo ok (the low byte of a move of 256 and above)
	and a
	jr z, .clear ; $100 is no move (FIRST_NEW_MOVE is $101): review M3
	ld a, [wLinkSharedLastMoveHi]
	cp [hl]
	jr c, .clear
	jr nz, .next
.clear
	ld a, b
	cpl
	and e
	ld e, a
.next
	inc hl
	sla b
	dec c
	jr nz, .slot
	pop hl
	ld a, [hl]
	and BALL_MASK
	or e
	ld [hl], a
	ret

; a = an item ID, not 0. Carry if a Pokémon may keep it: the partner's build knows it (at most wLinkSharedLastItem) and
; it is holdable (LinkItemHoldable). Keeps hl.
LinkItemKept:
	ld b, a
	ld a, [wLinkSharedLastItem]
	cp b
	jr c, .no
	ld a, b
	jr LinkItemHoldable
.no
	and a
	ret

; a = an item ID. Carry if a Pokémon can hold it: B9.6's rule (IsItemHoldable: not a key item, a Mega Stone, COIN, a floor
; or a TM), so the cable and OBJET agree on what "holds nothing" means. Keeps bc, de and hl, and wCurItem (the same byte as
; wCurPartySpecies and wCurListMenuItem, which the callers may be using). The flags of the restore are those of the call.
LinkItemHoldable:
	push bc
	push hl
	ld b, a
	ld a, [wCurItem]
	push af
	ld a, b
	ld [wCurItem], a
	callfar IsCurItemHoldable ; (a is lost by the bank switch: it reads wCurItem)
	pop bc ; b = the saved wCurItem (ld and pop leave the carry alone)
	ld a, b
	ld [wCurItem], a
	pop hl
	pop bc
	ret

; hl = the first of b party structs in Gen 1 format, de = their side channel payload or 0.
DecodeLinkParty:
.mon
	ld a, b
	and a
	ret z
	push bc
	call DecodeLinkMon
	pop bc
	dec b
	jr .mon

; The side channel of the party received in wSerialEnemyMonsPatchList: skip what the two parts of the patch
; list hold (up to the second terminator), the zeros after it ($00, and a stray $FD / $FE, skipped as the stock
; parsers do), then the header, the payload and its sum. Whatever is wrong (a Red / Blue / Yellow or older GX
; partner sends zeros there, a damaged transfer anything), there is none. Out: de = the payload, or 0.
FindLinkSideChannel:
	ld hl, wSerialEnemyMonsPatchList
	ld b, 200 ; bytes left in the list
	ld c, 2 ; terminators left
.terminator
	ld a, [hli]
	dec b
	jr z, .none
	cp SERIAL_PATCH_LIST_PART_TERMINATOR
	jr nz, .terminator
	dec c
	jr nz, .terminator
.zeros
	ld a, b
	cp LINK_SIDE_LENGTH
	jr c, .none ; the whole side channel must lie inside the list
	ld a, [hl]
	and a
	jr z, .skip
	cp SERIAL_PREAMBLE_BYTE
	jr z, .skip
	cp SERIAL_NO_DATA_BYTE
	jr nz, .header
.skip
	inc hl
	dec b
	jr .zeros
.header
	ld de, LinkSideHeader
	ld c, LINK_SIDE_HEADER
.headerLoop
	ld a, [de]
	cp [hl]
	jr nz, .none
	inc de
	inc hl
	dec c
	jr nz, .headerLoop
	ld d, h
	ld e, l ; the payload
	ld a, LINK_SIDE_VERSION
	ld c, LINK_SIDE_PAYLOAD_LENGTH
.sum
	add [hl]
	inc hl
	dec c
	jr nz, .sum
	and $7f
	cp [hl]
	ret z ; hl = the sum byte, b = the bytes of the list from the magic on
.none
	ld de, 0
	ret

; After a valid v4 channel: hl = its sum byte, b = the bytes of the list from its magic on. When an extension block follows it
; (magic, a length n >= 1 that fits in the list, the 7-bit sum of the length and the n bytes),
; wLinkSharedLastMove = min(its first byte, NUM_ATTACKS), if that is at least LINK_OLD_LAST_MOVE; otherwise it
; stays LINK_OLD_LAST_MOVE (a 7.0 partner sends zeros there). With n >= 4 (9.0) the second byte gives
; wLinkSharedLastItem = min(it, NUM_ITEMS), and hl = the slot bytes (payload bytes 2-3, more bytes are for later builds).
; With n >= 5 (10.0) payload byte 4 is the partner's data level and a = min(ours, theirs) (LINK_DATA_LEVEL, else 0). With n >= 7 (11.0) bytes 5 and
; 6 are the highest species and move above $FF it knows (minus $FF): wLinkSharedLastSpeciesHi and wLinkSharedLastMoveHi = min(ours, theirs), else 0.
; Out: hl = the slot bytes, or 0 (a partner older than 9.0, wLinkSharedLastItem stays 0), a = the shared data level. Keeps de.
FindLinkExtension:
	push de
	ld a, b
	sub LINK_SIDE_LENGTH + LINK_EXT_HEADER
	jr c, .none
	jr z, .none
	ld b, a ; the bytes after the length byte
	ld de, LinkExtBlock
	ld c, LINK_EXT_HEADER - 1
.magic
	inc hl
	ld a, [de]
	cp [hl]
	jr nz, .none
	inc de
	dec c
	jr nz, .magic
	inc hl
	ld a, [hl] ; n
	and a
	jr z, .none
	cp b
	jr nc, .none ; n payload bytes and the sum must lie inside the list
	ld c, a
	ld b, a ; n
	ld d, a ; the sum
	inc hl
	push hl ; the payload
.sum
	ld a, d
	add [hl]
	ld d, a
	inc hl
	dec c
	jr nz, .sum
	ld a, d
	and $7f
	cp [hl]
	pop hl
	jr nz, .none
	ld a, [hl] ; payload byte 0
	cp LINK_OLD_LAST_MOVE
	jr c, .none
	cp NUM_ATTACKS + 1 ; move-lo ok (the same)
	jr c, .store
	ld a, NUM_ATTACKS ; move-lo ok (the same)
.store
	ld [wLinkSharedLastMove], a ; move-lo ok (payload byte 0 stays an 8-bit id: the moves above $FF are advertised by payload byte 6, wLinkSharedLastMoveHi, since 11.6)
	ld a, b
	cp LINK_EXT_MIN_V9
	jr c, .none ; 8.0: the last move only
	inc hl
	ld a, [hli] ; payload byte 1: the last item
	cp NUM_ITEMS + 1
	jr c, .storeItem
	ld a, NUM_ITEMS
.storeItem
	ld [wLinkSharedLastItem], a
	ld a, b
	cp LINK_EXT_MIN_V10
	jr c, .noLevel ; 9.0.1: no data level
	push hl
	inc hl
	inc hl
	ld c, [hl] ; payload byte 4: the data level of the partner
	ld a, b
	cp LINK_EXT_MIN_V11
	jr c, .levelRead ; 10.0: no high bounds, wLinkSharedLastSpeciesHi and wLinkSharedLastMoveHi stay 0
	inc hl
	ld a, [hli] ; payload byte 5: the highest species above $FF the partner knows, minus $FF
	cp LINK_LAST_SPECIES_HI + 1
	jr c, .speciesBound
	ld a, LINK_LAST_SPECIES_HI ; min(ours, theirs)
.speciesBound
	ld [wLinkSharedLastSpeciesHi], a
	ld a, [hl] ; payload byte 6: the same for moves
	cp LINK_LAST_MOVE_HI + 1
	jr c, .moveBound
	ld a, LINK_LAST_MOVE_HI
.moveBound
	ld [wLinkSharedLastMoveHi], a
.levelRead
	pop hl
	ld a, c
	and a
	jr z, .noLevel
	ld a, LINK_DATA_LEVEL ; min(ours, theirs): the one level there is
	pop de
	ret
.noLevel
	xor a
	pop de
	ret
.none
	ld hl, 0
	xor a
	pop de
	ret

; B10.6c (docs/types.md): the types a Gen 1 game knows. The party goes on the wire with them, so Red / Blue / Yellow (which has no
; FAIRY and no STEEL) and every older GX build see the Pokémon they always saw, and both Game Boys of a
; link battle compute STAB and type effectiveness from the same bytes. Species not listed keep the types of their struct.
LinkGen1Types:
	db CLEFAIRY,   NORMAL,       NORMAL
	db CLEFABLE,   NORMAL,       NORMAL
	db JIGGLYPUFF, NORMAL,       NORMAL
	db WIGGLYTUFF, NORMAL,       NORMAL
	db MR_MIME,    PSYCHIC_TYPE, PSYCHIC_TYPE
	db MAGNEMITE,  ELECTRIC,     ELECTRIC
	db MAGNETON,   ELECTRIC,     ELECTRIC
	db -1

; hl = a party struct. If its species is in LinkGen1Types its two types become the Gen 1 ones. Keeps hl, bc and de.
LinkGen1MonTypes:
	push bc
	push de
	push hl
	ld e, l
	ld d, h
	ld a, [de] ; MON_SPECIES ; species-lo ok (byte 0 is the low byte, which is harmless: a partner of 11.0 or later refreshes the types by species word, and for an older one a species of 256 and above never survives the bounds)
	ld b, a
	ld hl, LinkGen1Types
.find
	ld a, [hli]
	cp -1
	jr z, .done
	cp b
	jr z, .found
	inc hl
	inc hl
	jr .find
.found
	ld a, e
	add MON_TYPE1
	ld e, a
	jr nc, .noCarry
	inc d
.noCarry
	ld a, [hli]
	ld [de], a
	inc de
	ld a, [hl]
	ld [de], a
.done
	pop hl
	pop de
	pop bc
	ret

; The Colosseum, once both parties are exchanged and accepted: our own Pokémon take the Gen 1 types too, the ones the partner
; read on the wire, so that STAB and the type chart give the same damage on both Game Boys. RefreshPartyTypes undoes it when the
; battle is over. Clobbers a, bc, de, hl.
LinkBattleGen1Types::
	ld a, [wPartyCount]
	call LinkMonCount
	ld hl, wPartyMons
	ld c, 0 ; the index of the Pokémon
.mon
	ld a, b
	and a
	ret z
	ld a, c
	call IsPartyMonEgg ; an egg is left as it is, as RefreshPartyTypes will
	call nz, LinkGen1MonTypes
	ld de, PARTYMON_STRUCT_LENGTH
	add hl, de
	dec b
	inc c
	jr .mon

; CheckLinkTradeMon: carry if the Pokémon [wTradingWhichPlayerMon] knows a move the partner's build does not
; (above wLinkSharedLastMove: Hidden Power for a 7.0 or Red / Blue / Yellow partner, the weather moves for an 8.0), or holds
; an item it does not know (above wLinkSharedLastItem: any item for a partner older than 9.0), after the refusal text,
; which names the move or the Pokémon. The Trade Center then goes back to the party menu without sending anything.
CheckLinkTradeMon::
	ld a, [wTradingWhichPlayerMon]
	call GetPartyMonSpecies16 ; GX 11.4: de = the species word
	ld a, d
	and a
	jr z, .eightBit
	call LinkBigSpeciesUnknown ; a species of 256 and above: refused unless the partner advertises it (11.6)
	jr .speciesRefused
.eightBit
	ld a, e
	call LinkSpeciesUnknownGen1 ; a species a Gen 1 game does not have: refused, by name
.speciesRefused
	jr nc, .speciesKnown
	ld hl, LinkTradeRefusedText
	jp PrintLinkRefusal
.speciesKnown
	ld a, [wTradingWhichPlayerMon]
	ld hl, wPartyMon1Moves ; move-lo ok (the high bits are checked by LinkMovesUnknown)
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	call LinkMovesUnknown
	jr nc, .moves
	ld hl, LinkTradeRefusedText
	jr PrintLinkMoveRefusal
.moves
	ld bc, MON_ITEM - (MON_MOVES + NUM_MOVES) ; hl is after the 4 moves ; move-lo ok (the same)
	add hl, bc
	ld a, [hl]
	and a
	jr z, .kept
	call LinkItemHoldable
	jr nc, .kept ; not holdable: "holds nothing" (OBJET says the same, B9.6), the partner drops it
	ld a, [hl]
	ld b, a
	ld a, [wLinkSharedLastItem]
	cp b
	jr nc, .kept ; at most what the partner knows
	ld a, [wTradingWhichPlayerMon]
	ld hl, wPartyMonNicks
	call GetPartyMonName ; wNameBuffer
	ld hl, LinkItemRefusedText
	jp PrintLinkRefusal
.kept
	and a ; no carry
	ret

; a = the move, hl = the text that follows it: names the move (wNameBuffer), then PrintLinkRefusal.
PrintLinkMoveRefusal:
	ld [wNamedObjectIndex], a
	push hl
	call GetMoveName ; move-lo ok (wMoveArgHi is set by LinkMovesUnknown for a move of 256 and above)
	pop hl
	jp PrintLinkRefusal

; hl = the 4 moves of a party struct. Carry and a = the move if one is above wLinkSharedLastMove; else hl = after them.
; Keeps de.
LinkMovesUnknown:
	push de
	push hl
	ld de, MON_BALL - MON_MOVES ; GX 11.5: a move of 256 and above is exchanged only up to what the partner advertises (payload byte 6, 11.6)
	add hl, de
	ld a, [hl]
	swap a
	ld d, a ; the four high bits, in bits 0-3
	pop hl
	ld a, [wLinkSharedLastMove]
	ld b, a
	ld c, NUM_MOVES
.move
	bit 0, d
	jr nz, .big
	ld a, b
	cp [hl]
	jr c, .unknown
.next
	inc hl
	srl d
	dec c
	jr nz, .move
	pop de
	and a ; no carry (srl d left bit 0 of the last slot in it)
	ret
.big
	ld a, [hl]
	and a
	jr z, .unknownBig ; $100 is no move (FIRST_NEW_MOVE is $101): review M3
	ld a, [wLinkSharedLastMoveHi] ; the move is $100 + its low byte: known when the shared bound (the highest id minus $FF) is above that byte
	cp [hl]
	jr c, .unknownBig
	jr nz, .next
.unknownBig
	ld a, 1
	ld [wMoveArgHi], a ; the refusal text names the move of 256 and above (GetMoveName consumes it)
	scf
.unknown
	ld a, [hl]
	pop de
	ret

; CheckLinkBattleParty: carry if a Pokémon of the party knows a move the partner's build does not, after the
; refusal text. The Colosseum then does not start the battle: the partner's game would read a move it does not
; have (a desync).
CheckLinkBattleParty::
	call LinkPartySpeciesUnknownGen1
	jr nc, .speciesKnown
	call ClearScreen
	ld hl, LinkBattleRefusedText
	call PrintLinkRefusal
	jr .refused
.speciesKnown
	call LinkPartyMovesUnknown
	ret nc
	push af
	call ClearScreen ; the "please wait" box no longer applies
	pop af
	ld hl, LinkBattleRefusedText
	call PrintLinkMoveRefusal
.refused
	; The exchange stopped the music. Back in the room, CableClub_Run fades the current music into the Pokémon
	; Center's, which needs one playing (silent, the game froze there in the tests): the trade menu's, as after a trade.
	ld c, 0 ; BANK(Music_GameCorner)
	ld a, MUSIC_GAME_CORNER
	call PlayMusic
	scf
	ret

; a = a species. Carry if the partner is a Gen 1 game (wLinkGXPartner 0) and has no such species: not one of the 151 (a GX species, or an
; egg: no Pokédex number 1-151), wNameBuffer = its name. Every other partner knows what we send (GX builds share their species). A cable
; to a Red / Blue / Yellow with a species it does not have would give it a Pokémon of another kind, with types it has no name for.
; Clobbers a, bc, de, hl.
LinkSpeciesUnknownGen1:
	ld b, a
	ld a, [wLinkGXPartner]
	and a
	ret nz ; no carry
	ld a, b
	ld [wNamedObjectIndex], a
	ld [wPokedexNum], a
	predef IndexToPokedex
	ld a, [wPokedexNum]
	dec a
	cp 151 ; the Pokémon of Red / Blue / Yellow
	ccf
	ret nc
	call GetMonName ; of [wNamedObjectIndex]
	scf
	ret

; CheckLinkBattleParty's species test: carry for the first Pokémon of the party that LinkSpeciesUnknownGen1 refuses.
LinkPartySpeciesUnknownGen1:
	ld a, [wPartyCount]
	call LinkMonCount
	ld c, 0 ; the index
.mon
	ld a, b
	and a
	ret z ; no carry
	push bc
	ld a, c
	call GetPartyMonSpecies16 ; GX 11.4: de = the species word
	ld a, d
	and a
	jr z, .eightBit
	call LinkBigSpeciesUnknown ; 256 and above: refused unless the partner advertises it (carry)
	jr .checked
.eightBit
	ld a, e
	call LinkSpeciesUnknownGen1
.checked
	pop bc
	ret c
	dec b
	inc c
	jr .mon

; de = a species of 256 and above -> carry if the partner's build does not know it, wNameBuffer = its name (the refusal texts print it). GX 11.6: the
; exchange carries the high byte to an 11.0 partner (entry byte 4) and advertises the highest id each side has (payload byte 5, clamped to ours
; in wLinkSharedLastSpeciesHi): the id is known when it is $01xx with xx below that byte. Every older partner, a Gen 1 game included, has none:
; the byte stays 0 and every such species is refused, so no build ever reads a low byte as another species (D4, docs/species16.md).
; Clobbers a, bc, de, hl.
LinkBigSpeciesUnknown:
	ld a, d
	dec a
	jr nz, .unknown ; $0200 and above: no block names it
	ld a, e
	and a
	jr z, .unknown ; $0100 is no id (FIRST_NEW_SPECIES is $101): review M3
	ld a, [wLinkSharedLastSpeciesHi]
	cp e
	jr c, .unknown
	jr z, .unknown
	and a ; no carry
	ret
.unknown
	ld a, d
	ld [wNamedObjectIndexHi], a
	ld a, e
	ld [wNamedObjectIndex], a
	call GetMonName
	scf
	ret

; hl = a text of this bank, printed in a Cable Club box at the bottom of the screen, after the "denied" sound.
; Returns with carry after its last button press.
PrintLinkRefusal:
	push hl
	ld a, SFX_DENIED
	call PlaySoundWaitForCurrent
	hlcoord 0, 12
	lb bc, 4, 18
	predef Diploma_TextBoxBorder ; CableClub_TextBoxBorder (bank 1), the tiles the Cable Club screens load
	pop hl
	bccoord 1, 14
	call TextCommandProcessor
	scf
	ret

; GX (8.0): a move above the partner's last one (Hidden Power for 7.0 and Red / Blue / Yellow: docs/natures.md "Extension
; block (8.0)"); B9.9 names it, since 9.0 adds moves too. The move name is at most 13 letters: 14 tiles with the colon.
LinkTradeRefusedText:
	text "Le jeu de ton ami"
	line "ne connaît pas"
	para "@"
	text_ram wNameBuffer
	text ":"
	line "échange refusé."
	prompt

LinkBattleRefusedText:
	text "Le jeu de ton ami"
	line "ne connaît pas"
	para "@"
	text_ram wNameBuffer
	text ":"
	line "combat annulé."
	prompt

; GX (9.0): a Pokémon that holds an item is not traded to a partner older than 9.0 (docs/link-protocol.md).
LinkItemRefusedText:
	text_ram wNameBuffer
	text_start
	line "tient un objet."
	para "Retire-le avant"
	line "l'échange."
	prompt

; Carry if a Pokémon of the party knows a move above wLinkSharedLastMove.
LinkPartyMovesUnknown:
	ld a, [wPartyCount]
	call LinkMonCount
	ld hl, wPartyMon1Moves ; move-lo ok (the high bits are checked by LinkMovesUnknown)
	ld de, PARTYMON_STRUCT_LENGTH
.mon
	ld a, b
	and a
	ret z ; no carry
	push bc
	push hl
	call LinkMovesUnknown
	pop hl
	pop bc
	ret c
	add hl, de
	dec b
	jr .mon

; hl = a party struct in Gen 1 format, de = its 5 bytes of side channel or 0 (none). Out: hl = the next
; struct, de = the next 5 bytes (0 stays 0). The five stat exp (EVs squared by EncodeLinkMon, or a Red / Blue
; / Yellow Pokémon's) become EVs as the migration makes them: min(252, ceil(sqrt(x))); the Sp. Def EV
; and the nature byte come from the side channel, else are the Special's EV and DerivedNature (the DVs and the
; OT ID, which are the same in both formats). What the side channel says is range-checked: an EV is at most 252,
; a nature byte $80 | 0-24 or the derived nature. Byte 26 and the high nibble of byte 25 come from entry byte 4 (11.0; FinishLinkParty bounds
; the partner's); the item and the ball are the side channel's, 0 without one (FinishLinkParty checks them). The stored stats (bytes 34-43) are not touched, never recomputed.
DecodeLinkMon:
	push de
	push hl
	ld bc, MON_EVS
	add hl, bc
	ld b, h
	ld c, l
	ld d, 5
.stat
	ld a, [bc]
	ld h, a
	inc bc
	ld a, [bc]
	ld l, a
	inc bc
	call CeilSqrt16 ; keeps bc and de
	call ClampEV
	push af
	dec d
	jr nz, .stat
	ld hl, MON_SPA_EV - MON_DVS ; bc = struct + MON_DVS: all ten bytes are read
	add hl, bc
	pop af
	ld [hld], a ; Sp. Atk EV
	pop af
	ld [hld], a ; Speed EV
	pop af
	ld [hld], a ; Defense EV
	pop af
	ld [hld], a ; Attack EV
	pop af
	ld [hl], a ; HP EV
	pop bc ; the struct
	pop de ; its side channel
	ld hl, MON_SPA_EV
	add hl, bc
	ld a, d
	or e
	ld a, [hli] ; the Sp. Atk EV: the Sp. Def EV without a side channel (the flags are those of d | e)
	jr z, .gotSpDef
	ld a, [de]
	inc de
	call ClampEV
.gotSpDef
	ld [hli], a ; the Sp. Def EV
	ld a, d
	or e
	jr z, .derive
	ld a, [de]
	inc de
	and LOW(~ABILITY_SLOT_MASK) ; save v5: a slot in the channel is not a reason to derive (B9.9 decides what it means)
	sub 1 << BIT_NATURE_V4
	cp NUM_NATURES
	jr c, .nature
.derive
	push hl
	ld h, b
	ld l, c
	call DerivedNature
	pop hl
.nature
	or 1 << BIT_NATURE_V4
	ld [hli], a
	ld a, d
	or e
	jr z, .noSideChannel
	ld a, [de] ; the item and the ball as sent: FinishLinkParty decides what they are worth
	inc de
	ld [hli], a
	ld a, [de]
	inc de
	and BALL_MASK
	ld [hli], a ; byte 25: the ball (a hacked partner's ball above $0F is not one; FinishLinkMon checks the rest)
	ld a, [de] ; entry byte 4 (11.0): (the moves' four high bits << 3) | the species' high byte
	inc de
	and $7f
	push af
	and %111
	ld [hl], a ; byte 26: the species' high byte. Our own party gets back what EncodeLinkMon sent; the partner's is bounded by FinishLinkMon
	pop af
	and %01111000
	add a ; bits 3-6 -> 4-7: the layout of byte 25 (MOVE_HI_SHIFT)
	dec hl
	or [hl]
	ld [hl], a ; byte 25: ball | the moves' high bits
	jr .done
.noSideChannel
	xor a
	ld [hli], a
	ld [hli], a
	ld [hl], a ; item, ball, byte 26
.done
	ld hl, PARTYMON_STRUCT_LENGTH
	add hl, bc
	ret
