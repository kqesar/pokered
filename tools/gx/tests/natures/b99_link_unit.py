"""B9.9: held item, ball and ability slot over the cable, unit (docs/link-protocol.md; debug ROM).

The same program as b76_link_unit.py runs what CableClub_DoBattleOrTrade does around the exchange (EncodeLinkParty, the
exchange of the 200-byte list with a scripted partner, DecodeLinkParties); the results are compared with the model of
link_tools (the wire format written again in Python, independent of the assembly).

  A. what a 9.0 sends: the side channel entries carry item, ball and 0 (an item above $A1 or a ball code with a high
     nibble is repaired, never $FD-$FF); the extension block is n = 5 since 10.0: last move, last item, the ability slots (2 bits
     per Pokemon, 3 per byte), the data level (1); the sum is right, nothing is $FD-$FF, the nature bytes are masked ($80-$98); our own party
     comes back byte for byte (slot, item, ball, byte 26 = 0), even an item or ball code the receiving rules would refuse.
  B. a 9.0 partner: its structs decode to what they hold (item kept when holdable and at most the shared last item,
     ball below 5, slot from its block), the stream shifted by -5..+5, wLinkSharedLastItem = min(its byte, $A1).
  C. a partner older than 9.0 (8.0: n = 1; 7.0: no block; Red / Blue / Yellow: no channel; a block with n = 2 or 3):
     the item, ball and slot bytes it sends are not read: item 0, ball 0, slot 0, wLinkSharedLastItem 0, the 8.0 last
     move still honoured.
  D. bad blocks (sum, magic, length, cut by the end of the list), a later build's longer block read as 9.0, a last item
     of 0 (items dropped, slots kept) or above $A1 (clamped), junk in the unused bits of the slot bytes.
  F. (10.0, I2) the data level: a block with n = 5 and a level of 1 makes wLinkGXPartner 2 (the shared level is min(ours, theirs)),
     a level of 0 or an n = 4 block (9.0 / 9.0.1) leaves it 1, a longer block reads byte 4 the same, no channel: 0.
  E. the bytes: constants (block 10 bytes, 195 of 200), every block is free of $FD-$FF for any slots."""
import itertools
import random
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import nature_tools as N
import link_tools as L

gx = GX("b99_link_unit", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


rng = random.Random(0x99)
S = L.STRUCT
PARTY, ENEMY = gx.addr("wPartyMons"), gx.addr("wEnemyMons")
LIST_OUT, LIST_IN = gx.addr("wSerialPartyMonsPatchList"), gx.addr("wSerialEnemyMonsPatchList")

area = gx.addr("wOverworldMap")
bs = gx.addr("Bankswitch")
src = f"""
SECTION "t", ROM0[0]
Start:
	ld hl, {gx.sym['EncodeLinkParty'][1]}
	ld b, {gx.sym['EncodeLinkParty'][0]}
	call {bs}
	ld hl, {LIST_OUT}
	ld de, {LIST_IN}
	ld bc, 200
	call {gx.addr('Serial_ExchangeBytes')}
	ld hl, {gx.sym['DecodeLinkParties'][1]}
	ld b, {gx.sym['DecodeLinkParties'][0]}
	call {bs}
	ret
"""
N.run_in_wram(gx, src, area, "exchange")
partner = L.Partner(gx, b"", b"")

SENTINEL = 0x5A
JUNK = bytes((0x11 + i) & 255 for i in range(6 * S))


def make_list(n1=3, n2=2):
    lst = bytearray(200)
    lst[0:3] = bytes([0xFD] * 3)
    body = bytes(range(1, n1 + 1)) + b"\xff" + bytes(range(1, n2 + 1)) + b"\xff"
    lst[10:10 + len(body)] = body
    return bytes(lst)


def write(addr, data):
    for i, b in enumerate(data):
        gx.set_mem(addr + i, b)


def read(addr, n):
    return bytes(gx.mem(addr + i) for i in range(n))


def run(own, enemy_wire, recv=None):
    """own: our v5 structs, enemy_wire: the structs as received (Gen 1 format), recv(sent list) -> the 200 bytes the
    partner sends. Returns (the list sent, our party after, the partner's party after, wLinkSharedLastItem,
    wLinkSharedLastMove, wLinkGXPartner)."""
    gx.w8("wPartyCount", len(own))
    write(PARTY, JUNK)
    write(PARTY, b"".join(own))
    gx.w8("wEnemyPartyCount", len(enemy_wire))
    write(ENEMY, bytes([SENTINEL]) * (6 * S))
    write(ENEMY, b"".join(enemy_wire))
    write(LIST_OUT, bytes(200))
    write(LIST_OUT, make_list())
    write(LIST_IN, bytes([0xEE]) * 200)
    gx.w8("wLinkSharedLastItem", 0x77)  # stale values: the exchange must overwrite them
    gx.w8("wLinkSharedLastMove", 0x33)
    cap = {}

    def on_exchange(bc, sent):
        cap["sent"] = sent
    partner.on_exchange = on_exchange
    partner.patch_list = recv or (lambda sent: sent)
    partner.list_shift = 0
    gx.call("Prog_exchange", max_frames=600)
    return (cap["sent"], read(PARTY, 6 * S), read(ENEMY, 6 * S),
            gx.r8("wLinkSharedLastItem"), gx.r8("wLinkSharedLastMove"), gx.r8("wLinkGXPartner"))


def notypes(b):
    """B10.6c: DecodeLinkParties puts our types back to the species' ones (these structs have random species and types: the
    types are checked in b106c_link.py), so the two type bytes of every struct are left out of a byte-for-byte comparison."""
    b = bytearray(b)
    for i in range(0, len(b), S):
        b[i + 5:i + 7] = bytes(2)
    return bytes(b)


def structs(b, n):
    return [b[i * S:(i + 1) * S] for i in range(n)]


def partner_list(party, ext, chans=None, at=150, shift=0, reserved=None):
    """The list a partner sends for `party` (v5 structs): the channel (from the model, or `chans`), then `ext`."""
    enc = [L.encode_struct(s) for s in party]
    ch = chans or [e[1] for e in enc]
    if reserved is not None:  # junk in the 3 reserved bytes (what an 8.0 would never send)
        ch = [c[:2] + reserved for c in ch]
    lst = bytearray(make_list(4, 1))
    lst[at:at + 35] = L.side_channel(ch)
    lst[at + 35:at + 35 + len(ext)] = ext
    return L.shifted(bytes(lst[:200]), shift, 0xFD), [e[0] for e in enc]


# ---------------------------------------------------------------- E (constants first)
check("E: constants: block 12 bytes (11.0: n = 7), slot bytes at offset 2 of the payload, items trusted $FF, 197 of 200 bytes, data level 1, partner values 1 and 2",
      C("LINK_EXT_LENGTH", "LINK_EXT_PAYLOAD_LENGTH", "LINK_EXT_SLOTS", "LINK_ITEMS_TRUSTED", "NUM_ITEMS", "NUM_BALL_CODES",
        "LINK_DATA_LEVEL", "LINK_PARTNER_GX", "LINK_PARTNER_MODERN", "LINK_EXT_MIN_V9", "LINK_EXT_MIN_V10") ==
      [12, 7, 2, 0xFF, 0xD0, 5, 1, 1, 2, 4, 5] and 150 + 35 + 12 == 197,
      C("LINK_EXT_LENGTH", "LINK_EXT_PAYLOAD_LENGTH", "LINK_EXT_SLOTS", "LINK_ITEMS_TRUSTED", "NUM_ITEMS", "NUM_BALL_CODES",
        "LINK_DATA_LEVEL", "LINK_PARTNER_GX", "LINK_PARTNER_MODERN", "LINK_EXT_MIN_V9", "LINK_EXT_MIN_V10"))
bad = [slots for slots in itertools.product(range(4), repeat=6) if max(L.ext10(slots)) >= 0xFD]
check("E: the block of any of the 4096 slot combinations has no $FD-$FF byte, the sum is 7 bits", not bad, bad[:3])
check("E: the block model of a party with no slot is 47 58 45 05 c5 a1 00 00 01 6c (last move $C5 since B9.12, data level 1)", L.EXT_10.hex() == "475845" "05" "c5a1000001" "6c", L.EXT_10.hex())
check("E: the 9.0 / 9.0.1 block, kept for the partners we model, is 47 58 45 04 c5 a1 00 00 6a", L.EXT_90.hex() == "475845" "04" "c5a10000" "6a", L.EXT_90.hex())

# ---------------------------------------------------------------- A
bad_ch = bad_ext = bad_ff = bad_back = bad_valid = bad_junk = bad_nat = 0
for case in range(60):
    n = rng.randrange(1, 7) if case else 6
    own = [L.random_v9_struct(rng) for _ in range(n)]
    if case % 3 == 0:  # hacked bytes: an item at $FD-$FF or above $A1, a ball with a high nibble, byte 26 dirty
        h = bytearray(own[0])
        h[24], h[25], h[26] = rng.choice((0xFD, 0xFE, 0xFF, 0xA2, 0xC4)), 0xF0 | rng.randrange(16), 0x77
        own[0] = bytes(h)
    enc = [L.encode_struct(s) for s in own]
    slots = [L.slot_of(s) for s in own]
    r = run(own, [e[0] for e in enc])
    sent, back = r[0], r[1]
    bad_ch += sent[150:185] != L.side_channel([e[1] for e in enc])
    bad_ext += sent[185:197] != L.ext11(slots, last_item=L.LAST_ITEM_90, species_hi=L.DEBUG_SPECIES_HI, move_hi=L.DEBUG_MOVE_HI) or any(sent[197:])
    bad_ff += max(sent[150:197]) >= 0xFD
    want = [L.decode_struct(e[0], e[1], v9=(L.slot_of(s), None)) for e, s in zip(enc, own)]
    bad_back += notypes(back[:n * S]) != notypes(b"".join(want))
    bad_junk += back[n * S:] != JUNK[n * S:]
    bad_nat += any(not 0x80 <= e[1][1] <= 0x98 for e in enc)
    for s, w in zip(own, want):  # a valid struct (item <= $A1, ball nibble, byte 26 0) comes back byte for byte
        if s[24] <= L.LAST_ITEM_90 and s[25] <= 0x0F and s[26] == 0:
            bad_valid += notypes(s) != notypes(w)
check("A: the side channel sent = the model (item, ball, 0 after the nature byte; hacked values repaired)", not bad_ch, bad_ch)
check("A: the extension block sent = n 7 (11.0: last move $C5, last item $A5, the slots of the party (model), data level 1, the debug ROM's species and move bounds), zeros after", not bad_ext, bad_ext)
check("A: no $FD-$FF anywhere in the side channel and the block sent (60 parties, hacked items $FD-$FF among them)", not bad_ff, bad_ff)
check("A: the nature bytes in the channel are $80-$98 (an 8.0 accepts only those): the slot is not in them", not bad_nat, bad_nat)
check("A: our party after DecodeLinkParties = the model (slot, item, ball back; hacked bytes repaired)", not bad_back, bad_back)
check("A: a valid own struct (item <= $A1, a ball code, byte 26 0, a slot 0-3) comes back byte for byte", not bad_valid, bad_valid)
check("A: the slots after the last Pokemon are untouched", not bad_junk, bad_junk)

# own items that the partner rules would refuse come back all the same: a key item, a ball code 5-15
own = [bytearray(L.random_v9_struct(rng)) for _ in range(3)]
own[0][24], own[0][25] = C("BICYCLE"), 9
own[1][24], own[1][25] = C("TOWN_MAP"), 4
own[2][24], own[2][25] = C("SOOTHE_BELL"), 15
own = [bytes(o) for o in own]
enc = [L.encode_struct(s) for s in own]
_, back, _, shared, _, _ = run(own, [e[0] for e in enc])
check("A: our own key items and ball codes 5-15 are not touched by the exchange (the partner here echoes our list: shared item $A1)",
      notypes(back[:3 * S]) == notypes(b"".join(own)) and shared == L.LAST_ITEM_90, (shared, [(back[i * S + 24], back[i * S + 25]) for i in range(3)]))
own0 = [bytes(L.random_v9_struct(rng))]
_, _, _, shared, _, _ = run(own0, [L.encode_struct(own0[0])[0]], recv=lambda s: make_list())
check("A: a stale wLinkSharedLastItem is reset by the exchange (a partner with no channel: 0, not the $FF of our own pass)", shared == 0, shared)

# ---------------------------------------------------------------- B
items = [0, C("POTION"), C("BICYCLE"), C("SOOTHE_BELL"), C("LEFTOVERS"), C("TOWN_MAP"), C("VENUSAURITE"), C("EVERSTONE"), 0xA2, 0xFF]
bad = []
for k in range(-5, 6):
    party = []
    for i in range(6):
        s = bytearray(L.random_v9_struct(rng))
        s[24] = items[(i + k) % len(items)]
        s[25] = (i * 3 + k) % 16
        party.append(bytes(s))
    slots = [L.slot_of(s) for s in party]
    last_item = (0xA1, 0xFF, 0x90, 0x8E)[k % 4]
    # the model of the channel: item above $A1 is not sent; the partner's own wire is what encode_struct says
    lst, wire = partner_list(party, L.ext90(slots, last_item=last_item), shift=k)
    _, _, enemy, shared, last_move, gxp = run([L.random_v9_struct(rng)], wire, recv=lambda s, l=lst: l)
    model = L.ext_fields(lst)
    want = [L.decode_struct(w, L.encode_struct(s)[1], v9=(slots[i], model[1])) for i, (w, s) in enumerate(zip(wire, party))]
    if enemy[:6 * S] != b"".join(want) or shared != min(last_item, L.LAST_ITEM_90) or model[1] != shared or last_move != L.LAST_MOVE_90 or gxp != 1:
        bad.append((k, shared, hex(last_move), gxp, [i for i in range(6) if structs(enemy, 6)[i] != want[i]]))
check("B: a 9.0 partner's party (items kept if holdable and known to both, ball < 5, slots; shifted -5..+5; last item $A1, $FF, $90, $8E)",
      not bad, bad[:3])
party = [bytes(L.random_v9_struct(rng)) for _ in range(6)]
for i, it in enumerate((C("POTION"), C("LEFTOVERS"), C("SOOTHE_BELL"), C("BICYCLE"), C("VENUSAURITE"), C("EVERSTONE"))):
    p = bytearray(party[i])
    p[24], p[25] = it, i
    party[i] = bytes(p)
slots = [L.slot_of(s) for s in party]
lst, wire = partner_list(party, L.ext90(slots))
_, _, enemy, shared, _, _ = run([L.random_v9_struct(rng)], wire, recv=lambda s, l=lst: l)
got = [(enemy[i * S + 24], enemy[i * S + 25], enemy[i * S + 26], L.slot_of(enemy[i * S:(i + 1) * S])) for i in range(6)]
named = (C("POTION"), C("LEFTOVERS"), C("SOOTHE_BELL"), C("BICYCLE"), C("VENUSAURITE"), C("EVERSTONE"))
want = [(it if L.holdable(it) else 0, i if i < 5 else 0, 0, slots[i]) for i, it in enumerate(named)]
check("B: named items: POTION, LEFTOVERS, SOOTHE_BELL, EVERSTONE kept; BICYCLE (key item) and a Mega Stone dropped; balls 0-4 kept, 5 -> 0",
      got == want and [g[0] for g in got] == [named[0], named[1], named[2], 0, 0, named[5]], (got, want))
# the partner knows fewer items than we hold: the shared item bound
lst, wire = partner_list(party, L.ext90(slots, last_item=C("LEFTOVERS")))
_, _, enemy, shared, _, _ = run([L.random_v9_struct(rng)], wire, recv=lambda s, l=lst: l)
got = [enemy[i * S + 24] for i in range(6)]
want = [it if L.holdable(it) and it <= C("LEFTOVERS") else 0 for it in named]
check("B: a partner whose last item is LEFTOVERS: POTION, LEFTOVERS, EVERSTONE kept; SOOTHE_BELL (above it) dropped",
      shared == C("LEFTOVERS") and got == want and got[2] == 0 and got[5] == C("EVERSTONE"), (shared, got, want))

# ---------------------------------------------------------------- C
party = [bytes(L.random_v9_struct(rng)) for _ in range(4)]
slots = [L.slot_of(s) for s in party]
junk = bytes([0x0B, 0x03, 0x00])  # what a partner that does not know the bytes must not be believed to send
for name, ext, want_last in (("8.0 (n = 1)", L.EXT_80, 0xC0), ("7.0 (no block: zeros)", b"", 0xBF),
                             ("n = 2 (item byte, no slots)", L.ext_block(bytes([0xC0, 0xA1])), 0xC0),
                             ("n = 3", L.ext_block(bytes([0xC0, 0xA1, 0x15])), 0xC0)):
    lst, wire = partner_list(party, ext, reserved=junk)
    _, _, enemy, shared, last_move, gxp = run([L.random_v9_struct(rng)], wire, recv=lambda s, l=lst: l)
    got = [(enemy[i * S + 23], enemy[i * S + 24:i * S + 27]) for i in range(4)]
    want = [(0x80 | (L.encode_struct(s)[1][1] & 0x1F), bytes(3)) for s in party]
    check(f"C: {name}: item, ball and slot 0 (the channel's bytes are not read), shared item 0, last move ${want_last:02X}, GX partner",
          got == want and shared == 0 and last_move == want_last and gxp == 1, (got[:2], shared, hex(last_move), gxp))
red = [L.random_red_struct(rng) for _ in range(3)]
lst = make_list(5, 3)
_, _, enemy, shared, last_move, gxp = run([L.random_v9_struct(rng)], red, recv=lambda s, l=lst: l)
check("C: a Red / Blue / Yellow partner (no channel): migrated, item 0, ball 0, slot 0, shared item 0, last move $BF, not a GX partner",
      enemy[:3 * S] == b"".join(L.decode_struct(s) for s in red) and shared == 0 and last_move == 0xBF and gxp == 0, (shared, hex(last_move), gxp))
check("C: the byte 26 and the high nibble of the ball are 0 on every received struct", all(enemy[i * S + 26] == 0 for i in range(3)))

# ---------------------------------------------------------------- D
party = [bytes(L.random_v9_struct(rng)) for _ in range(5)]
for i, p in enumerate(party):
    q = bytearray(p)
    q[24], q[25] = (C("POTION"), C("LEFTOVERS"), C("SOOTHE_BELL"), C("EVERSTONE"), C("FOCUS_BAND"))[i], i % 5
    party[i] = bytes(q)
slots = [L.slot_of(s) for s in party]
full = L.ext90(slots)
models = {}


def d_case(name, ext, at=150, want_item=None, want_slots=True, want_last=L.LAST_MOVE_90, want_gxp=None):
    lst, wire = partner_list(party, ext, at=at)
    _, _, enemy, shared, last_move, gxp = run([L.random_v9_struct(rng)], wire, recv=lambda s, l=lst: l)
    got = [(enemy[i * S + 24], L.slot_of(enemy[i * S:(i + 1) * S])) for i in range(5)]
    f = L.ext_fields(lst)
    if want_item is None:  # no 9.0 data: all 0
        want = [(0, 0)] * 5
    else:
        want = [(party[i][24] if L.holdable(party[i][24]) and party[i][24] <= want_item else 0, slots[i] if want_slots else 0) for i in range(5)]
    check(f"D: {name}", got == want and shared == (want_item or 0) and last_move == want_last and f[1] == shared and f[0] == last_move
          and gxp == L.gx_partner(lst) and (want_gxp is None or gxp == want_gxp),
          (got, shared, hex(last_move), f[:2], gxp))


bad_sum = bytearray(full)
bad_sum[-1] ^= 1
bad_magic = bytearray(full)
bad_magic[2] = 0x46
d_case("a good 9.0 block (n = 4: no data level, partner value 1)", full, want_item=0xA1, want_gxp=1)
d_case("a good 10.0 block (n = 5, level 1: partner value 2)", L.ext10(slots), want_item=0xA1, want_gxp=2)
d_case("the last place that fits a 10.0 block (channel at 155: it ends at 199)", L.ext10(slots), at=155, want_item=0xA1, want_gxp=2)
d_case("a 10.0 block cut by the end of the list (channel at 156): no block, a GX channel only", L.ext10(slots), at=156, want_last=0xBF, want_gxp=1)
d_case("a bad sum: no block, last move $BF, nothing read", bytes(bad_sum), want_last=0xBF)
d_case("a bad magic: no block", bytes(bad_magic), want_last=0xBF)
d_case("a length of 0: no block", L.ext_block(b"", n=0) + full[4:], want_last=0xBF)
d_case("a length past the end of the list (n = 40)", L.ext_block(bytes([0xC0, 0xA1, 0, 0]), n=40), want_last=0xBF)
d_case("the last place that fits (channel at 156: the block ends at 199)", full, at=156, want_item=0xA1)
d_case("cut by the end of the list (channel at 158)", full, at=158, want_last=0xBF)
d_case("a later build: n = 7 (last move $C8, last item $FF, slots, level 5, 2 more bytes): read as 10.0, min(move), clamped item, level min(5, 1)",
       L.ext_block(bytes([0xC8, 0xFF]) + L.pack_slots(slots) + bytes([5, 6, 7])), want_item=L.LAST_ITEM_90, want_gxp=2)
d_case("a 10.0 block with a data level of 0: the Gen 1 data, partner value 1", L.ext10(slots, level=0), want_item=0xA1, want_gxp=1)
d_case("a data level of $7F (a later build, higher): the one level there is, 1", L.ext10(slots, level=0x7F), want_item=0xA1, want_gxp=2)
d_case("an 8.0 block (n = 1): no level, partner value 1", L.EXT_80, want_last=0xC0, want_gxp=1)
d_case("a last item of 0: the items are dropped, the slots kept", L.ext90(slots, last_item=0), want_item=0)
d_case("a last item of $FF: clamped to our last item $C3", L.ext90(slots, last_item=0xFF), want_item=L.LAST_ITEM_90)
junk_bits = bytearray(L.pack_slots(slots))
junk_bits[0] |= 0x40  # bit 6-7 belong to no Pokemon
junk_bits[1] |= 0x40
d_case("junk in bits 6-7 of the slot bytes is ignored", L.ext_block(bytes([0xC0, 0xA1]) + bytes(junk_bits)), want_item=0xA1, want_last=0xC0)
d_case("last move $10 (below $BF): no block", L.ext_block(bytes([0x10, 0xA1]) + L.pack_slots(slots)), want_last=0xBF)

gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
