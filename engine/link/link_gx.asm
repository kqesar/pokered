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
; The party is in Gen 1 format only between the two calls; nothing saves it there. Same bank as natures.asm
; (CeilSqrt16, DerivedNature); the Cable Club (bank 1) reaches the two entry points with callfar.

; EncodeLinkParty: before the patch lists are built (the patching sees the converted bytes).
EncodeLinkParty::
	xor a
	ld [wLinkGXPartner], a ; no GX partner until DecodeLinkParties has seen its side channel (B8.6)
	ld a, LINK_OLD_LAST_MOVE
	ld [wLinkSharedLastMove], a ; until DecodeLinkParties has seen an extension block (8.0)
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
	call CopyData ; de = right after the v4 channel
	ld hl, LinkExtBlock
	ld bc, LINK_EXT_LENGTH
	jp CopyData

LinkSideHeader:
	db $47, $58, $34, LINK_SIDE_VERSION ; "GX4": none of $00, $fd, $fe, $ff

; The 8.0 extension block (docs/natures.md "Extension block (8.0)"), a constant: none of its bytes is $fd-$ff.
LinkExtBlock:
	db $47, $58, $45 ; "GXE"
	db LINK_EXT_PAYLOAD_LENGTH
.payload
	db NUM_ATTACKS ; the last move this build knows
.end
	db (LINK_EXT_PAYLOAD_LENGTH + NUM_ATTACKS) & $7f
	ASSERT .end - LinkExtBlock == LINK_EXT_LENGTH - 1 && .end - .payload == LINK_EXT_PAYLOAD_LENGTH
	ASSERT LINK_OLD_LAST_MOVE == FRUSTRATION && LINK_OLD_LAST_MOVE < NUM_ATTACKS
	ASSERT NUM_ATTACKS < SERIAL_PREAMBLE_BYTE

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
	ld a, d
	or e
	jr z, .storeGXPartner ; a = 0: no valid side channel (Red / Blue / Yellow, an older GX build, a damaged transfer)
	call FindLinkExtension ; 8.0: the partner's last move, when an extension block follows the channel
	ld a, 1
.storeGXPartner
	ld [wLinkGXPartner], a ; B8.6: a GX v4 partner sends its real happiness, the trade keeps it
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
	ret z ; hl = the sum byte, b = the bytes of the list from the magic on
.none
	ld de, 0
	ret

; After a valid v4 channel: hl = its sum byte, b = the bytes of the list from its magic on. When an extension
; block follows it (magic, a length n >= 1 that fits in the list, the 7-bit sum of the length and the n bytes),
; wLinkSharedLastMove = min(its first byte, NUM_ATTACKS), if that is at least LINK_OLD_LAST_MOVE; otherwise it
; stays LINK_OLD_LAST_MOVE (a 7.0 partner sends zeros there). The bytes after byte 0 are for later builds. Keeps de.
FindLinkExtension:
	ld a, b
	sub LINK_SIDE_LENGTH + LINK_EXT_HEADER
	ret c
	ret z
	ld b, a ; the bytes after the length byte
	push de
	ld de, LinkExtBlock
	ld c, LINK_EXT_HEADER - 1
.magic
	inc hl
	ld a, [de]
	cp [hl]
	jr nz, .done
	inc de
	dec c
	jr nz, .magic
	inc hl
	ld a, [hl] ; n
	and a
	jr z, .done
	cp b
	jr nc, .done ; n payload bytes and the sum must lie inside the list
	ld c, a
	ld d, a ; the sum
	inc hl
	ld e, [hl] ; payload byte 0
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
	jr nz, .done
	ld a, e
	cp LINK_OLD_LAST_MOVE
	jr c, .done
	cp NUM_ATTACKS + 1
	jr c, .store
	ld a, NUM_ATTACKS
.store
	ld [wLinkSharedLastMove], a
.done
	pop de
	ret

; CheckLinkTradeMon: carry if the Pokémon [wTradingWhichPlayerMon] knows a move the partner's build does not
; (above wLinkSharedLastMove: Hidden Power for a 7.0 or Red / Blue / Yellow partner), after the refusal text.
; The Trade Center then goes back to the party menu without sending anything.
CheckLinkTradeMon::
	ld a, [wTradingWhichPlayerMon]
	ld hl, wPartyMon1Moves
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	call LinkMovesUnknown
	ret nc
	ld hl, LinkTradeRefusedText
	jr PrintLinkRefusal

; hl = the 4 moves of a party struct. Carry if one is above wLinkSharedLastMove. Keeps de.
LinkMovesUnknown:
	ld a, [wLinkSharedLastMove]
	ld b, a
	ld c, NUM_MOVES
.move
	ld a, b
	cp [hl]
	ret c
	inc hl
	dec c
	jr nz, .move
	ret

; CheckLinkBattleParty: carry if a Pokémon of the party knows a move the partner's build does not, after the
; refusal text. The Colosseum then does not start the battle: the partner's game would read a move it does not
; have (a desync).
CheckLinkBattleParty::
	call LinkPartyMovesUnknown
	ret nc
	call ClearScreen ; the "please wait" box no longer applies
	ld hl, LinkBattleRefusedText
	call PrintLinkRefusal
	; The exchange stopped the music. Back in the room, CableClub_Run fades the current music into the Pokémon
	; Center's, which needs one playing (silent, the game froze there in the tests): the trade menu's, as after a trade.
	ld c, 0 ; BANK(Music_GameCorner)
	ld a, MUSIC_GAME_CORNER
	call PlayMusic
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

; GX (8.0): Hidden Power (move $C0) is unknown to 7.0 and Red / Blue / Yellow (docs/natures.md "Extension block (8.0)")
LinkTradeRefusedText:
	text "Le jeu de ton ami"
	line "ne connaît pas"
	para "PUISS. CACHEE:"
	line "échange refusé."
	prompt

LinkBattleRefusedText:
	text "Le jeu de ton ami"
	line "ne connaît pas"
	para "PUISS. CACHEE:"
	line "combat annulé."
	prompt

; Carry if a Pokémon of the party knows a move above wLinkSharedLastMove.
LinkPartyMovesUnknown:
	ld a, [wPartyCount]
	call LinkMonCount
	ld hl, wPartyMon1Moves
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
