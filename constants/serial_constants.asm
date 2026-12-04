DEF ESTABLISH_CONNECTION_WITH_INTERNAL_CLOCK EQU $01
DEF ESTABLISH_CONNECTION_WITH_EXTERNAL_CLOCK EQU $02

DEF USING_EXTERNAL_CLOCK       EQU $01
DEF USING_INTERNAL_CLOCK       EQU $02
DEF CONNECTION_NOT_ESTABLISHED EQU $ff

; signals the start of an array of bytes transferred over the link cable
DEF SERIAL_PREAMBLE_BYTE EQU $FD

; this byte is used when there is no data to send
DEF SERIAL_NO_DATA_BYTE  EQU $FE

; signals the end of one part of a patch list (there are two parts) for player/enemy party data
DEF SERIAL_PATCH_LIST_PART_TERMINATOR EQU $FF

DEF SERIAL_PREAMBLE_LENGTH    EQU 6
DEF SERIAL_RN_PREAMBLE_LENGTH EQU 7
DEF SERIAL_RNS_LENGTH         EQU 10

DEF LINK_STATE_NONE          EQU $00 ; not using link
DEF LINK_STATE_IN_CABLE_CLUB EQU $01 ; in a cable club room (Colosseum or Trade Centre)
DEF LINK_STATE_START_TRADE   EQU $02 ; pre-trade selection screen initialisation
DEF LINK_STATE_START_BATTLE  EQU $03 ; pre-battle initialisation
DEF LINK_STATE_BATTLING      EQU $04 ; in a link battle
DEF LINK_STATE_RESET         EQU $05 ; reset game (unused)
DEF LINK_STATE_TRADING       EQU $32 ; in a link trade

DEF LINKBATTLE_RUN       EQU $F
DEF LINKBATTLE_STRUGGLE  EQU $E
DEF LINKBATTLE_NO_ACTION EQU $D

; GX side channel of the Cable Club party exchange (Batch 7, B7.6, docs/natures.md "Link cable (B7.6)"): the data a Gen 1 party
; struct has no room for, sent after the two patch lists (offset LINK_SIDE_OFFSET of the list that is sent)
DEF LINK_SIDE_VERSION        EQU 4  ; the struct version it describes (save version 4)
DEF LINK_SIDE_HEADER         EQU 4  ; magic (3 bytes) and version
DEF LINK_SIDE_PER_MON        EQU 5  ; Sp. Def EV, nature byte (slot masked off), item, ball, 0 (9.0: the 3 bytes 8.0 sent as 0, B9.9)
DEF LINK_SIDE_PAYLOAD_LENGTH EQU LINK_SIDE_PER_MON * 6 ; PARTY_LENGTH (not defined yet here)
DEF LINK_SIDE_LENGTH         EQU LINK_SIDE_HEADER + LINK_SIDE_PAYLOAD_LENGTH + 1 ; and a 7-bit sum
DEF LINK_SIDE_OFFSET         EQU 150

; GX 8.0 extension block, sent right after the v4 side channel (docs/natures.md "Extension block (8.0)"): 7.0 stops
; reading at the v4 sum byte, so it never sees it. Magic (3 bytes), a length n >= 1, n payload bytes, a 7-bit sum of
; the length and the payload. Payload byte 0: the last move ID the sender knows. Later builds append their fields.
; 9.0 (B9.9, docs/link-protocol.md) sends n = 4: byte 1 the last item ID it knows, bytes 2-3 the ability slots of the
; Pokemon 1-3 and 4-6 (2 bits each, from bit 0). An 8.0 reads byte 0 only; a 9.0 reads 4 bytes when n >= 4.
; 10.0 (I2 of the 10.0 review) sends n = 5: byte 4 the data level (1: modern types and base stats).
DEF LINK_EXT_HEADER          EQU 4  ; magic (3 bytes) and length
; 11.0 (Lot 11.6, docs/link-protocol.md "Link v6") sends n = 7: byte 5 the highest species id above $FF it knows minus $FF, byte 6 the same for moves (0 = none).
; (The plan of 11.0 numbered them 4 and 5, but 10.0 shipped with the data level at byte 4: the new bytes follow it.)
DEF LINK_EXT_PAYLOAD_LENGTH  EQU 7  ; 11.0: last move, last item, the slots of Pokemon 1-3 and 4-6, data level, species high bound, move high bound (10.0 sent 5, 9.0 sent 4, 8.0 sent 1)
DEF LINK_EXT_MIN_V9          EQU 4  ; a block of at least this many payload bytes is read as 9.0 (a later build may send more)
DEF LINK_EXT_MIN_V10         EQU 5  ; a block of at least this many payload bytes carries a data level (10.0)
DEF LINK_EXT_MIN_V11         EQU 7  ; a block of at least this many payload bytes carries the species and move high bounds (11.0)
DEF LINK_EXT_LENGTH          EQU LINK_EXT_HEADER + LINK_EXT_PAYLOAD_LENGTH + 1 ; and a 7-bit sum
DEF LINK_DATA_LEVEL          EQU 1  ; 10.0 (payload byte 4): 1 = modern types and base stats, 0 (never sent) = Gen 1 data. docs/link-protocol.md
DEF LINK_PARTNER_GX          EQU 1  ; wLinkGXPartner: a GX 7.0-9.0.1 partner (a valid side channel)
DEF LINK_PARTNER_MODERN      EQU 2  ; wLinkGXPartner: a partner whose data level is 1, so min(ours, theirs) = 1 (10.0 and later)
DEF LINK_ITEMS_TRUSTED      EQU $ff ; wLinkSharedLastItem while our own party is decoded: its item and ball are not checked
DEF LINK_EXT_SLOTS           EQU 2  ; payload byte of the ability slots of the first 3 Pokemon
DEF LINK_OLD_LAST_MOVE       EQU $bf ; FRUSTRATION: the last move of a partner without the block (GX 7.0 and older, Red / Blue / Yellow)
DEF LINK_EXT_SLOTS_OFFSET    EQU LINK_SIDE_OFFSET + LINK_SIDE_LENGTH + LINK_EXT_HEADER + LINK_EXT_SLOTS ; in the list we send
ASSERT LINK_SIDE_OFFSET + LINK_SIDE_LENGTH + LINK_EXT_LENGTH <= 200, "the extension block must fit in the patch list sent"
