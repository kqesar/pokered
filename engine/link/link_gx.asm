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
; The party is in Gen 1 format only between the two calls; nothing saves it there. Same bank as natures.asm
; (CeilSqrt16, DerivedNature); the Cable Club (bank 1) reaches the two entry points with callfar.

; EncodeLinkParty: before the patch lists are built (the patching sees the converted bytes).
EncodeLinkParty::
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
.mon
	ld a, b
	and a
	jr z, .sum
	call EncodeLinkMon
	dec b
	jr .mon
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
	jp CopyData

LinkSideHeader:
	db $47, $58, $34, LINK_SIDE_VERSION ; "GX4": none of $00, $fd, $fe, $ff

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
	push bc
	push hl
	ld bc, MON_SPDEF_EV
	add hl, bc
	ld a, [hli]
	call ClampEV
	ld [de], a ; the Sp. Def EV
	inc de
	ld a, [hl] ; the nature byte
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
	xor a ; the 3 reserved bytes: 0 (the day they are used, they go here)
	ld [de], a
	inc de
	ld [de], a
	inc de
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
	ld a, [wPartyCount]
	call LinkMonCount
	ld hl, wPartyMons
	ld de, wLinkOwnSideChannel + LINK_SIDE_HEADER
	call DecodeLinkParty
	call FindLinkSideChannel ; de = the partner's payload, or 0
	ld a, [wEnemyPartyCount]
	call LinkMonCount
	ld hl, wEnemyMons
	; fall through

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
	ret z
.none
	ld de, 0
	ret

; hl = a party struct in Gen 1 format, de = its 5 bytes of side channel or 0 (none). Out: hl = the next
; struct, de = the next 5 bytes (0 stays 0). The five stat exp (EVs squared by EncodeLinkMon, or a Red / Blue
; / Yellow Pokémon's) become EVs as the migration makes them: min(252, ceil(sqrt(x))); the Sp. Def EV
; and the nature byte come from the side channel, else are the Special's EV and DerivedNature (the DVs and the
; OT ID, which are the same in both formats). What the side channel says is range-checked: an EV is at most 252,
; a nature byte $80 | 0-24 or the derived nature. The 3 reserved bytes are 0 (the side channel's are not read:
; they are 0 until a later batch uses them). The stored stats (bytes 34-43) are not touched, never recomputed.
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
	xor a
	ld [hli], a
	ld [hli], a
	ld [hl], a ; the 3 reserved bytes
	ld a, d
	or e
	jr z, .noSideChannel
	inc de ; the payload of this Pokémon is 5 bytes: 2 were read
	inc de
	inc de
.noSideChannel
	ld hl, PARTYMON_STRUCT_LENGTH
	add hl, bc
	ret
